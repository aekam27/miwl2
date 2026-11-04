from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QIODevice, QSaveFile, QUrl


@dataclass(frozen=True)
class DraftExport:
    """The saved draft the user chose, independent of subsequent session changes."""

    title: str
    text: str

    @property
    def filename(self) -> str:
        name = re.sub(r"[^\w .-]", "-", self.title).strip(" .-")[:80].rstrip(" .-")
        return (name or "Miwl draft") + ".md"


def write_markdown(destination: QUrl, text: str) -> str:
    """Commit a complete UTF-8 snapshot, or retain the existing destination."""
    if not destination.isLocalFile() or destination.host() or destination.hasQuery():
        raise ValueError("Choose a local Markdown file.")
    target = Path(destination.toLocalFile())
    if (
        not target.is_absolute()
        or destination.hasFragment()
        or target.suffix.lower() not in {".md", ".markdown"}
    ):
        raise ValueError("Choose a local file ending in .md or .markdown.")
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError("Choose a regular file, not a folder or symbolic link.")

    output = QSaveFile(str(target))
    # Never fall back to truncating the destination when a temporary file cannot be made.
    output.setDirectWriteFallback(False)
    if not output.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError(output.errorString())
    try:
        data = text.encode("utf-8")
        if output.write(data) != len(data):
            raise OSError(output.errorString())
        if not output.commit():
            raise OSError(output.errorString())
    except BaseException:
        output.cancelWriting()
        raise
    return target.name
