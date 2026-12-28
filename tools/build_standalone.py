"""Build an arm64 app from an explicit list of source files, tools and verified models."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import sysconfig
from importlib.metadata import distribution
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".build/macos"
DIST = BASE / "dist"
APP = DIST / "Miwl 2.app"


def checked_models() -> list[Path]:
    manifest = json.loads((ROOT / "docs/models.json").read_text())
    voice = manifest["voice"]
    expected = {voice["model_file"]: voice["model_sha256"]}
    expected.update({entry["file"]: entry["sha256"] for entry in manifest["vision"]["models"]})
    paths = []
    for name, digest in expected.items():
        source = BASE / "models" / name
        if not source.is_file():
            raise FileNotFoundError(f"Missing {name}. See docs/MAC_RELEASE.md.")
        with source.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Unexpected model checksum for {name}")
        paths.append(source)
    return paths


def notices(folder: Path) -> None:
    shutil.copytree(ROOT / "third_party", folder)
    for name in ["LICENSE", "THIRD_PARTY_NOTICES.md", "docs/models.json", "docs/MAC_RELEASE.md"]:
        shutil.copy2(ROOT / name, folder)
    shutil.copy2(Path(sysconfig.get_path("stdlib")) / "LICENSE.txt", folder / "Python.txt")
    for name in ["numpy", "certifi", "cryptography", "cffi", "pycparser", "pyinstaller"]:
        package = distribution(name)
        for path in package.files or ():
            if ".dist-info/licenses/" in str(path):
                target = folder / name / str(path).split(".dist-info/licenses/")[1]
                target.parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(path.locate(), target)
        if not (folder / name).exists():
            raise FileNotFoundError(f"No notices for {name}")
    subprocess.run(
        ["cmake", "--install", str(BASE / "opencv-build"), "--component", "licenses"], check=True
    )
    cv = folder / "OpenCV"
    shutil.copytree(BASE / "opencv-install/share/licenses/opencv4", cv)
    for filename in ["LICENSE", "COPYRIGHT"]:
        shutil.copy2(BASE / "opencv-4.14.0" / filename, cv)
    (kleidi,) = (BASE / "opencv-build/3rdparty/kleidicv").glob("*/LICENSES")
    shutil.copytree(kleidi, cv / "KleidiCV")
    shutil.copy2(BASE / "whisper.cpp/LICENSE", folder / "whisper.cpp-LICENSE.txt")
    for name in ["stb_vorbis.c", "miniaudio.h"]:
        lines = (BASE / "whisper.cpp/examples" / name).read_text().splitlines()
        (folder / (name + "-license.txt")).write_text("\n".join(lines[-60:]) + "\n")
    shutil.copy2(ROOT / "native/qt-sources.json", folder)
    shutil.copytree(BASE / "qt-notices", folder / "Qt")


def build() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-freeze", action="store_true", help="Reuse the current code bundle")
    args = parser.parse_args()
    if sys.platform != "darwin" or platform.machine() != "arm64":
        parser.error("Build on an Apple silicon Mac.")
    models = checked_models()
    if not args.reuse_freeze:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                "--noconfirm",
                "--distpath",
                str(DIST),
                "--workpath",
                str(BASE / "freeze"),
                "native/Miwl.spec",
            ],
            cwd=ROOT,
            check=True,
        )
    contents = APP / "Contents"
    helpers = contents / "Helpers"
    resources = contents / "Resources"
    # Always stage from the build tree. Never modify an installed copy of the app.
    for target in [helpers, resources / "models", resources / "Licenses"]:
        if target.exists():
            shutil.rmtree(target)
    helpers.mkdir()
    shutil.copytree(BASE / "MiwlVoice.app", helpers / "MiwlVoice.app")
    whisper = helpers / "whisper-cli"
    shutil.copy2(BASE / "whisper-build/bin/whisper-cli", whisper)
    subprocess.run(["codesign", "--force", "--sign", "-", str(whisper)], check=True)
    (resources / "models").mkdir()
    for model in models:
        shutil.copy2(model, resources / "models")
    notices(resources / "Licenses")
    subprocess.run(["codesign", "--force", "--sign", "-", str(APP)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(APP)], check=True)
    print(APP)


if __name__ == "__main__":
    build()
