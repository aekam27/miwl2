from pathlib import Path

import pytest
from PySide6.QtCore import QSaveFile, QUrl

import miwl2.draft_export as exports
from miwl2.draft_export import DraftExport, write_markdown


def test_markdown_export_preserves_unicode_whitespace_and_complete_provenance(
    tmp_path: Path,
) -> None:
    text = "  # Fictional owl 🦉\n\n> A verified passage.  \n\nSource: Cedar.md · lines 2–4\n"
    text += "Imported snapshot SHA-256: " + "a" * 64 + "\n\n"
    target = tmp_path / "Fictional review.md"
    assert write_markdown(QUrl.fromLocalFile(str(target)), text) == target.name
    assert target.read_bytes() == text.encode("utf-8")
    assert write_markdown(QUrl.fromLocalFile(str(target)), text + "Revised.\n") == target.name
    assert target.read_bytes() == (text + "Revised.\n").encode("utf-8")
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.parametrize("failure", ["partial_write", "commit"])
def test_failed_atomic_export_keeps_previous_file_and_removes_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    class FailingSaveFile(QSaveFile):
        def write(self, data: bytes) -> int:
            result = super().write(data)
            return result - 1 if failure == "partial_write" else result

        def commit(self) -> bool:
            if failure == "commit":
                return False
            return super().commit()

        def errorString(self) -> str:
            return "Fictional disk failure"

    target = tmp_path / "Existing.md"
    target.write_text("Previous export")
    monkeypatch.setattr(exports, "QSaveFile", FailingSaveFile)
    with pytest.raises(OSError, match="Fictional disk failure"):
        write_markdown(QUrl.fromLocalFile(str(target)), "Replacement draft")
    assert target.read_text() == "Previous export"
    assert list(tmp_path.iterdir()) == [target]


def test_invalid_destinations_and_missing_parent_do_not_write(tmp_path: Path) -> None:
    existing = tmp_path / "Existing.md"
    existing.write_text("Previous export")
    link = tmp_path / "Linked.md"
    link.symlink_to(existing)
    folder = tmp_path / "Folder.md"
    folder.mkdir()
    for url in [
        QUrl("https://example.invalid/draft.md"),
        QUrl("file://server/draft.md"),
        QUrl("file:relative.md"),
        QUrl.fromLocalFile(str(tmp_path / "wrong.sqlite3")),
        QUrl.fromLocalFile(str(link)),
        QUrl.fromLocalFile(str(folder)),
    ]:
        with pytest.raises(ValueError):
            write_markdown(url, "Fictional replacement")
    with pytest.raises(OSError):
        write_markdown(QUrl.fromLocalFile(str(tmp_path / "missing" / "Draft.md")), "Fictional")
    assert existing.read_text() == "Previous export"
    assert not (tmp_path / "missing").exists()


def test_export_filename_is_only_a_bounded_filename() -> None:
    snapshot = DraftExport("../../Fictional / Review: 🦉\n", "unchanged")
    assert snapshot.filename == "Fictional - Review.md"
    assert DraftExport("...///", "").filename == "Miwl draft.md"
    assert len(DraftExport("a" * 1000, "").filename) == 83
