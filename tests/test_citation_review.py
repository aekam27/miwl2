import hashlib
from pathlib import Path
from threading import Event

import pytest

from miwl2.citation_review import quotation_block, review_draft
from miwl2.documents import DocumentError, DocumentIndex


def citation(source: Path, text: str, first: int = 1, last: int = 1) -> str:
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    return quotation_block(source.name, first, last, digest, text)


def test_review_legacy_block_after_reopen_uses_only_imported_bytes(tmp_path: Path) -> None:
    path = tmp_path / "index.sqlite3"
    source = tmp_path / "Harbor · field notes.md"
    raw = "🌊 First line.\r\n  ਪੱਤਾ ਅਤੇ ਪਤਾ  \r\nCafé reading.\r\nFinal entry."
    source.write_bytes(raw.encode())
    DocumentIndex(path).import_file(source)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    # The original can disappear entirely. The pre-review plain-text format still works.
    source.unlink()
    block = (
        ">   ਪੱਤਾ ਅਤੇ ਪਤਾ  \n> Café reading.\n\n\n"
        f"Source: {source.name} · lines 2–3\nImported snapshot SHA-256: {digest}"
    )
    draft = f"Draft 🪴\n\n{block}\n\nEnd."
    (result,) = review_draft(DocumentIndex(path), draft, Event())
    assert result["status"] == "matched"
    assert result["text"] == "  ਪੱਤਾ ਅਤੇ ਪਤਾ  \nCafé reading.\n"
    assert result["excerpt"] == raw.replace("\r\n", "\n")
    assert str(tmp_path) not in str(result)
    selection = draft.encode("utf-16-le")[2 * result["start"] : 2 * result["end"]]
    assert selection.decode("utf-16-le") == block.split("\n\n")[0]


def test_repeated_quotes_partial_lines_wrong_ranges_and_unicode_are_distinct(
    tmp_path: Path,
) -> None:
    index = DocumentIndex(tmp_path / "docs.db")
    path = tmp_path / "garden.txt"
    path.write_text("Entry one.\nThe ਪੱਤਾ and ਖ਼ਬਰ readings agree.\nEntry three.")
    index.import_file(path)
    block = citation(path, "ਪੱਤਾ and ਖ਼ਬਰ", 2, 2)
    draft = "".join(
        (
            block,
            block.replace("ਪੱਤਾ", "ਪਤਾ"),
            block.replace("ਖ਼ਬਰ", "ਖ਼ਬਰ"),
            block.replace("2–2", "1–2"),
            block.replace("2–2", "2–3"),
            block.replace("2–2", "4–4"),
            block.replace("2–2", "3–3"),
            block,
        )
    )
    results = review_draft(index, draft, Event())
    assert [row["status"] for row in results] == ["matched"] + ["different"] * 6 + ["matched"]
    assert results[0]["start"] < results[-1]["start"]


def test_replaced_removed_and_same_name_different_contents(tmp_path: Path) -> None:
    index = DocumentIndex(tmp_path / "docs.db")
    a, b = tmp_path / "a" / "readings.txt", tmp_path / "b" / "readings.txt"
    for path in a, b:
        path.parent.mkdir()
        path.write_text(f"Same first sentence.\n{path.parent.name}")
        index.import_file(path)
    block = citation(a, "Same first sentence.")
    assert review_draft(index, block, Event())[0]["status"] == "matched"
    a.write_text("Same first sentence.\nNew edition.")
    identifier = index.import_file(a)
    for removed in (False, True):
        if removed:
            index.delete(identifier)
        (row,) = review_draft(index, block, Event())
        assert row["status"] == "unavailable"
        assert not row["excerpt"]
    a.write_text("Same first sentence.\na")
    index.import_file(a)
    assert review_draft(index, block, Event())[0]["status"] == "matched"


def test_overlapping_import_chunks_and_corrupt_index(tmp_path: Path) -> None:
    index = DocumentIndex(tmp_path / "docs.db")
    path = tmp_path / "long.md"
    path.write_text("a" * 1150 + "Rare passage.\n" + "b" * 1800)
    index.import_file(path)
    chunk = index.search("passage")[0]
    draft = citation(path, chunk.text, chunk.line_start, chunk.line_end)
    (quote,) = review_draft(index, draft, Event())
    assert quote["status"] == "matched"
    assert len(quote["excerpt"]) <= 1602
    # Damage elsewhere in the copy also prevents a match.
    with index.connection() as db:
        db.execute("UPDATE chunks SET text=replace(text,'a','c') WHERE start=0")
    assert review_draft(index, draft, Event())[0]["status"] == "unavailable"


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (" · lines 1–1", " · lines 0–1"),
        (" · lines 1–1", " · lines 3–2"),
        (" · lines 1–1", " · lines " + "1" * 5000 + "–1"),
        ("Source: note.txt · lines 1–1\n", ""),
        ("\nImported snapshot SHA-256: " + "a" * 64, ""),
        ("SHA-256: ", "SHA-256: invalid"),
        ("> First line.", "First line."),
        ("> First line.\n\n", ""),
    ],
)
def test_broken_attribution_never_shows_as_verified(
    tmp_path: Path, before: str, after: str
) -> None:
    index = DocumentIndex(tmp_path / "docs.db")
    original = quotation_block("note.txt", 1, 1, "a" * 64, "First line.")
    (result,) = review_draft(index, original.replace(before, after), Event())
    assert result["status"] == "incomplete" and not result["excerpt"]


def test_plain_markdown_and_cancellation(tmp_path: Path) -> None:
    index = DocumentIndex(tmp_path / "docs.db")
    assert review_draft(index, "# Title\n\n> Ordinary blockquote\n\nSource: me", Event()) == []
    cancel = Event()
    cancel.set()
    with pytest.raises(DocumentError, match="stopped"):
        review_draft(index, quotation_block("a", 1, 1, "a" * 64, "text"), cancel)
