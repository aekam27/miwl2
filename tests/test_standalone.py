import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

from miwl2 import __version__
from miwl2.runtime_paths import runtime_paths


def test_packaged_runtimes_resolve_after_relocation(tmp_path: Path) -> None:
    contents = tmp_path / "ਪਤਾ and notes" / "Miwl 2.app" / "Contents"
    voice, vision = runtime_paths(contents)
    assert voice.whisper == contents / "Helpers/whisper-cli"
    assert voice.recorder == contents / "Helpers/MiwlVoice.app"
    assert voice.model == contents / "Resources/models/ggml-base.bin"
    assert vision.detector.parent == vision.recognizer.parent == voice.model.parent
    for path in (
        voice.whisper,
        voice.model,
        voice.recorder / "Contents/MacOS/MiwlVoice",
        vision.recognizer,
        vision.detector,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    assert voice.recording_available and vision.available


def test_release_versions_agree() -> None:
    root = Path(__file__).resolve().parents[1]
    assert tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"] == __version__
    assert (
        f'"CFBundleShortVersionString": "{__version__}"' in (root / "native/Miwl.spec").read_text()
    )


def test_offline_self_test_never_opens_an_existing_workspace(tmp_path: Path) -> None:
    env = dict(
        os.environ,
        QT_QPA_PLATFORM="offscreen",
        QT_QUICK_BACKEND="software",
        PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"),
    )
    cmd = [sys.executable, "-m", "miwl2", "--self-test"]
    denied = subprocess.run(cmd + ["--data-dir", str(tmp_path)], capture_output=True, env=env)
    assert denied.returncode == 2
    assert not list(tmp_path.iterdir())
    run = subprocess.run(cmd, capture_output=True, text=True, env=env, check=True, timeout=40)
    report = json.loads(run.stdout)
    assert not report["standalone"] and len(report["passed"]) == 6
