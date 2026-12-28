"""Find read-only assets without using the launch directory or a developer's machine."""

from __future__ import annotations

import sys
from pathlib import Path

from miwl2.vision import VisionPaths
from miwl2.voice import VoicePaths


def runtime_paths(contents: Path | None) -> tuple[VoicePaths, VisionPaths]:
    if contents is None:
        checkout = Path(__file__).resolve().parents[2]
        return VoicePaths.local(checkout), VisionPaths.local(checkout)
    models = contents / "Resources" / "models"
    return (
        VoicePaths(
            contents / "Helpers" / "whisper-cli",
            models / "ggml-base.bin",
            contents / "Helpers" / "MiwlVoice.app",
        ),
        VisionPaths(
            models / "face_detection_yunet_2023mar.onnx",
            models / "face_recognition_sface_2021dec.onnx",
        ),
    )


def bundle_contents() -> Path | None:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parents[1]
    return None
