"""Prepare Qt notices and publishable copies of the exact, unmodified library sources."""

from __future__ import annotations

import hashlib
import json
import subprocess
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".build/macos"


def main() -> None:
    sources = BASE / "sources"
    sources.mkdir(exist_ok=True, parents=True)
    manifest = ROOT / "native/qt-sources.json"
    distribution = BASE / "Qt-and-PySide-6.11.2-sources.zip"
    with zipfile.ZipFile(distribution, "w") as bundle:
        bundle.write(manifest, manifest.name)
        for url, digest in json.loads(manifest.read_text()).items():
            path = sources / url.rsplit("/", 1)[1]
            if not path.exists():
                subprocess.run(["curl", "-fsSL", "--retry", "2", url, "-o", str(path)], check=True)
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"Source checksum mismatch for {path.name}")
            bundle.write(path, path.name)
            print(f"Verified {path.name}", flush=True)
            # Keep notices and attribution records alongside the executable as well.
            with tarfile.open(path, "r|xz") as archive:
                for entry in archive:
                    parts = Path(entry.name).parts
                    if (
                        not entry.isfile()
                        or ".." in parts
                        or not entry.name.startswith(path.name.removesuffix(".tar.xz") + "/")
                    ):
                        continue
                    if (
                        not parts[-1]
                        .lower()
                        .startswith(
                            (
                                "license",
                                "licence",
                                "copying",
                                "copyright",
                                "notice",
                                "qt_attribution",
                            )
                        )
                        and "LICENSES" not in parts
                    ):
                        continue
                    output = BASE / "qt-notices" / entry.name
                    output.parent.mkdir(parents=True, exist_ok=True)
                    contents = archive.extractfile(entry)
                    if contents is not None:
                        output.write_bytes(contents.read())
    print(distribution)


if __name__ == "__main__":
    main()
