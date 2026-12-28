"""Audit a standalone build, then build and test its read-only disk image."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import plistlib
import subprocess
import tempfile
from pathlib import Path

from macholib.mach_o import LC_BUILD_VERSION, LC_VERSION_MIN_MACOSX
from macholib.MachO import MachO

from miwl2 import __version__

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".build/macos"
APP = BASE / "dist/Miwl 2.app"
NAME = f"Miwl-2-{__version__}-macOS-arm64.dmg"


def check_bundle(app: Path) -> None:
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)
    contents = app / "Contents"
    plist = plistlib.loads((contents / "Info.plist").read_bytes())
    if plist["CFBundleShortVersionString"] != __version__:
        raise ValueError("Version mismatch")
    minimum = tuple(map(int, plist["LSMinimumSystemVersion"].split(".")))
    count = 0
    for path in contents.rglob("*"):
        if path.is_symlink():
            if not path.exists() or not path.resolve().is_relative_to(app.resolve()):
                raise ValueError(f"External or broken link: {path.name}")
            continue
        if not path.is_file():
            continue
        if path.name.endswith((".sqlite3", ".db", ".env", ".key", ".pem", ".log")):
            if path.name != "cacert.pem":
                raise ValueError(f"Unexpected private file: {path.name}")
        data = path.read_bytes()
        if os.fsencode(ROOT) in data or os.fsencode(Path.home()) + b"/" in data:
            raise ValueError(f"Local build path in {path.name}")
        if data[:4] not in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
            continue
        count += 1
        for header in MachO(str(path)).headers:
            if header.header.cputype != 0x0100000C:
                raise ValueError(f"Unexpected architecture: {path.name}")
            for command, info, _payload in header.commands:
                if command.cmd in (LC_BUILD_VERSION, LC_VERSION_MIN_MACOSX):
                    value = info.minos if command.cmd == LC_BUILD_VERSION else info.version
                    if (value >> 16, value >> 8 & 255) > minimum:
                        raise ValueError(f"Minimum system version too low for {path.name}")
            for _, _, linked in header.walkRelocatables():
                if not linked.startswith(("@", "/usr/lib/", "/System/Library/")):
                    raise ValueError(f"External linkage: {path.name} -> {linked}")
    if not count:
        raise ValueError("No Mac executable found")
    print(f"Verified {count} Mach-O binaries and all internal links", flush=True)


def run_checks(app: Path, tmp: Path) -> None:
    # Use a minimal system path and remove all development Qt/Python variables.
    environment = {
        name: os.environ[name] for name in ("HOME", "USER", "TMPDIR") if name in os.environ
    }
    environment.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LANG="en_US.UTF-8")
    result = subprocess.run(
        [str(app / "Contents/MacOS/Miwl 2"), "--self-test"],
        cwd=tmp,
        env=environment,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        timeout=180,
    )
    report = json.loads(result.stdout)
    if not report["standalone"] or report["platform"] != "cocoa" or len(report["passed"]) != 8:
        raise ValueError(report)
    print(result.stdout, flush=True)


def verify_image(image: Path) -> None:
    subprocess.run(["hdiutil", "verify", str(image)], check=True)
    with tempfile.TemporaryDirectory(prefix="miwl-install-") as directory:
        temp = Path(directory)
        mount = temp / "Mounted image"
        subprocess.run(
            ["hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", str(mount), str(image)],
            check=True,
        )
        try:
            if (mount / "Applications").readlink() != Path("/Applications"):
                raise ValueError("Missing Applications shortcut")
            relocated = temp / "Fresh install • ਪਤਾ" / "Miwl 2.app"
            relocated.parent.mkdir()
            subprocess.run(["ditto", str(mount / APP.name), str(relocated)], check=True)
        finally:
            subprocess.run(["hdiutil", "detach", str(mount)], check=True)
        check_bundle(relocated)
        run_checks(relocated, temp)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, help="Only check an existing DMG")
    args = parser.parse_args()
    if args.verify:
        verify_image(args.verify.resolve())
        return
    check_bundle(APP)
    image = BASE / NAME
    with tempfile.TemporaryDirectory(prefix="miwl-dmg-") as directory:
        staging = Path(directory)
        subprocess.run(["ditto", str(APP), str(staging / APP.name)], check=True)
        (staging / "Applications").symlink_to("/Applications")
        (staging / "Read Me.txt").write_text(
            f"Miwl 2 • {__version__} • Apple silicon • macOS 15 or later\n\n"
            "Drag Miwl 2 to Applications, eject the disk image and launch the copied app.\n"
            "This build is ad-hoc signed and has no Apple notarization ticket.\n"
            "Check the published checksum and install only if you trust the source.\n\n"
            "Documents, quotation checks and Markdown export work offline. A new workspace\n"
            "uses Test mode. Select Local Ollama or Cloud in the provider menu for AI writing.\n\n"
            "Includes Qt, PySide and Shiboken under LGPLv3. See About → Open notices for\n"
            "licenses, source locations and rebuild instructions. Library sources are on\n"
            f"https://github.com/aekam27/miwl2/releases/tag/v{__version__}\n",
            encoding="utf-8",
        )
        subprocess.run(
            [
                "hdiutil",
                "create",
                "-ov",
                "-fs",
                "HFS+",
                "-format",
                "UDZO",
                "-volname",
                "Miwl 2",
                "-srcfolder",
                str(staging),
                str(image),
            ],
            check=True,
        )
    verify_image(image)
    with image.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    image.with_suffix(".dmg.sha256").write_text(f"{digest}  {image.name}\n")
    print(f"{image.name}  {digest}")


if __name__ == "__main__":
    main()
