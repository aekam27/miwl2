import hashlib
import sqlite3
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path

import pytest

from miwl2.documents import DocumentError, DocumentIndex

# Exact legacy external-content table and triggers from the pre-Unicode search index.
LEGACY_SCHEMA = """
    CREATE TABLE documents(id TEXT PRIMARY KEY,path TEXT UNIQUE,name TEXT,sha256 TEXT,size INTEGER);
    CREATE TABLE chunks(id INTEGER PRIMARY KEY AUTOINCREMENT,
        document_id TEXT REFERENCES documents(id) ON DELETE CASCADE,
        start INTEGER,end INTEGER,line_start INTEGER,line_end INTEGER,text TEXT);
    CREATE VIRTUAL TABLE chunk_search USING fts5(
        text,content='chunks',content_rowid='id',tokenize='porter unicode61');
    CREATE TRIGGER chunk_insert AFTER INSERT ON chunks BEGIN
        INSERT INTO chunk_search(rowid,text) VALUES(new.id,new.text); END;
    CREATE TRIGGER chunk_delete AFTER DELETE ON chunks BEGIN
        INSERT INTO chunk_search(chunk_search,rowid,text) VALUES('delete',old.id,old.text); END;
    INSERT INTO chunk_search(chunk_search,rank) VALUES('secure-delete',1);
"""

# These two spellings are canonically equivalent, but their original lengths differ.
SINGLE = "\u0a59ਬਰ"
COMBINING = "ਖ\u0a3cਬਰ"
FILES = {
    "address": "Fictional archive\n    ਪਤਾ  \n",
    "leaf": "Fictional herbarium\n    ਪੱਤਾ  \n",
    "single": f"🌱 {SINGLE}\r\n    {SINGLE} blue  \r\n",
    "combining": f"🌱 {COMBINING}\r\n    {COMBINING} green  \r\n",
    "undotted": "Fictional spelling card\n    ਖਬਰ  \n",
    "distractor": "Fictional tiles\n    ਪਤੀ ਪ ਤ ਖ ਬਰ  \n",
}


def create_legacy(path: Path) -> None:
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(LEGACY_SCHEMA)
        for index, (name, text) in enumerate(FILES.items(), 31):
            raw = text.encode()
            db.execute(
                "INSERT INTO documents VALUES(?,?,?,?,?)",
                (
                    name,
                    str(path.parent / (name + ".md")),
                    name,
                    hashlib.sha256(raw).hexdigest(),
                    len(raw),
                ),
            )
            db.execute(
                "INSERT INTO chunks VALUES(?,?,?,?,?,?,?)",
                (index, name, 0, len(text), 1, 2, text),
            )


def snapshot(db: sqlite3.Connection) -> list[tuple[object, ...]]:
    return list(
        db.execute(
            "SELECT d.*,c.id,c.start,c.end,c.line_start,c.line_end,c.text "
            "FROM documents d JOIN chunks c ON c.document_id=d.id ORDER BY c.id"
        )
    )


def test_legacy_upgrade_preserves_raw_citations_and_restarts_without_rebuilding(
    tmp_path: Path,
) -> None:
    path = tmp_path / "documents.sqlite3"
    create_legacy(path)
    with closing(sqlite3.connect(path)) as db:
        original = snapshot(db)
    index = DocumentIndex(path)
    for query, expected in (
        ("ਪਤਾ", {"address"}),
        ("ਪੱਤਾ", {"leaf"}),
        (SINGLE, {"single", "combining"}),
        (COMBINING, {"single", "combining"}),
        ("ਖਬਰ", {"undotted"}),
    ):
        for any_word in (False, True):
            hits = index.search(query, tuple(FILES), match_any=any_word)
            assert {hit.document_id for hit in hits} == expected
    assert [hit.document_id for hit in index.search(SINGLE, ("combining", "undotted"))] == [
        "combining"
    ]
    assert index.search(SINGLE, ()) == []
    assert [hit.document_id for hit in index.search(SINGLE + " green", tuple(FILES))] == [
        "combining"
    ]
    # Preserve English stemming and both multi-keyword modes on the upgraded data.
    assert index.search("archives herbariums", tuple(FILES)) == []
    assert {
        h.document_id for h in index.search("archives herbariums", tuple(FILES), match_any=True)
    } == {"address", "leaf"}
    for hit in index.search(COMBINING, tuple(FILES)):
        text = FILES[hit.document_id]
        quote = text.split("\r\n")[1]
        row = hit.display(quote)
        assert row["text"] == text[row["start"] : row["end"]] == quote
        assert row["start"] == text.index(quote)
        assert row["lineStart"] == row["lineEnd"] == 2
        assert row["sha256"] == hashlib.sha256(text.encode()).hexdigest()
    with closing(sqlite3.connect(path)) as db:
        assert snapshot(db) == original
        schema_cookie = db.execute("PRAGMA schema_version").fetchone()[0]
    reopened = DocumentIndex(path)
    assert {h.document_id for h in reopened.search(SINGLE, tuple(FILES))} == {"single", "combining"}
    with reopened.connection() as db:
        assert db.execute("PRAGMA schema_version").fetchone()[0] == schema_cookie
        db.execute("INSERT INTO chunk_search(chunk_search,rank) VALUES('integrity-check',1)")


def test_failed_upgrade_rolls_back_legacy_terms_triggers_and_version(tmp_path: Path) -> None:
    path = tmp_path / "documents.sqlite3"
    create_legacy(path)
    before = path.read_bytes()

    class InterruptedIndex(DocumentIndex):
        @contextmanager
        def connection(self) -> Iterator[sqlite3.Connection]:
            with super().connection() as db:
                # Refuse the version stamp after the replacement index is built.
                def deny_stamp(action: int, key: str, value: str | None, *_: object) -> int:
                    if action == sqlite3.SQLITE_PRAGMA and key == "user_version" and value:
                        return sqlite3.SQLITE_DENY
                    return sqlite3.SQLITE_OK

                db.set_authorizer(deny_stamp)
                yield db

    with pytest.raises(sqlite3.DatabaseError):
        InterruptedIndex(path)
    assert path.read_bytes() == before
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 0
        assert db.execute(
            "SELECT rowid FROM chunk_search WHERE chunk_search MATCH ?", (SINGLE,)
        ).fetchall() == [(33,)]
        assert (
            db.execute("SELECT count(*) FROM sqlite_schema WHERE type='trigger'").fetchone()[0] == 2
        )
    assert len(DocumentIndex(path).search(SINGLE)) == 2


def test_secure_delete_and_reimport_remove_normalized_terms(tmp_path: Path) -> None:
    path = tmp_path / "documents.sqlite3"
    create_legacy(path)
    index = DocumentIndex(path)
    with index.connection() as db:
        assert db.execute("PRAGMA secure_delete").fetchone()[0] == 1
        assert (
            db.execute("SELECT v FROM chunk_search_config WHERE k='secure-delete'").fetchone()[0]
            == 1
        )
    file = tmp_path / "single.md"
    file.write_bytes((SINGLE + " uniquelyfictionalmarker").encode())
    old = index.search(SINGLE, ("single",))[0]
    assert index.import_file(file) == "single"
    with pytest.raises(DocumentError, match="removed"):
        index.chunk(old.identifier)
    file.write_bytes("Replacement · ਖਬਰ".encode())
    assert index.import_file(file) == "single"
    assert index.search(COMBINING, ("single",)) == []
    assert index.search("uniquelyfictionalmarker") == []
    assert index.search("ਖਬਰ", ("single",))
    index.delete("combining")
    reopened = DocumentIndex(path)
    assert reopened.search(SINGLE) == []
    assert file.read_bytes() == "Replacement · ਖਬਰ".encode()
    with reopened.connection() as db:
        db.execute("INSERT INTO chunk_search(chunk_search,rank) VALUES('integrity-check',1)")
    for removed in (SINGLE.encode(), COMBINING.encode(), b"uniquelyfictionalmarker"):
        assert removed not in path.read_bytes()
    assert not list(tmp_path.glob("documents.sqlite3-*"))


def test_concurrent_open_upgrades_one_legacy_index(tmp_path: Path) -> None:
    path = tmp_path / "documents.sqlite3"
    create_legacy(path)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = list(pool.map(DocumentIndex, [path, path]))
    assert first.search(SINGLE) == second.search(COMBINING)
    assert len(first.search(SINGLE)) == 2
