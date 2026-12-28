"""Exercise the installed app using only disposable data, without live inputs."""

from __future__ import annotations

import json
import subprocess
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from threading import Event

from PySide6.QtCore import QMetaObject, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem, QQuickWindow

from miwl2 import __version__
from miwl2.bridge import WorkspaceBridge
from miwl2.documents_ui import DocumentsBridge
from miwl2.providers import TEST_LABEL
from miwl2.runtime_paths import bundle_contents
from miwl2.storage import Store
from miwl2.vision_ui import VisionBridge
from miwl2.voice_ui import VoiceBridge


def _speech(folder: Path, voice: VoiceBridge) -> None:
    """Render synthetic speech to a file only, then use the bundled recognizer."""
    if not voice.recordingAvailable:
        raise RuntimeError("Voice components missing")
    aiff, wav = folder / "example.aiff", folder / "example.wav"
    subprocess.run(
        ["/usr/bin/say", "-v", "Samantha", "-o", str(aiff)],
        input=b"The library opens on Tuesday. Please bring your library card.",
        check=True,
        timeout=30,
    )
    subprocess.run(
        ["/usr/bin/afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(aiff), str(wav)],
        check=True,
        timeout=30,
    )
    transcript = voice.engine.runtime.transcribe(wav, Event())
    if "library" not in transcript.casefold():
        raise RuntimeError("Speech fixture was not recognized")


def schedule_check(
    app: QGuiApplication,
    window: QQuickWindow,
    bridge: WorkspaceBridge,
    documents: DocumentsBridge,
    voice: VoiceBridge,
    vision: VisionBridge,
    warnings: list[str],
) -> None:
    """The caller always creates a new temporary workspace in this mode."""
    passed: list[str] = []
    folder = bridge.service.store.path.parent

    def wait_for(condition: Callable[[], bool]) -> None:
        deadline = time.monotonic() + 10
        while not condition():
            if time.monotonic() > deadline:
                raise TimeoutError(f"Check timed out after {passed}")
            app.processEvents()
            time.sleep(0.01)
        app.processEvents()

    def item(name: str) -> QQuickItem:
        found = window.findChild(QQuickItem, name)
        if found is None:
            raise RuntimeError(f"Missing control: {name}")
        return found

    def run() -> None:
        try:
            if not bridge.providerIsTest or not window.isVisible():
                raise RuntimeError("Expected a fresh desktop fixture")
            for view in range(6):
                window.setProperty("activeView", view)
                app.processEvents()
            if window.grabWindow().isNull():
                raise RuntimeError("The window did not render")
            passed.append("six views")
            bridge.updateSource("Fictional Cedar Library. The trial ran for six weeks.")
            bridge.summarize()
            wait_for(lambda: not bridge.busy and TEST_LABEL in str(bridge.resultText))
            passed.append("fixture writing")
            source = folder / "Notes.md"
            source.write_text("The library counted 21 visitors. ਪੱਤਾ\n", encoding="utf-8")
            documents.importFile(QUrl.fromLocalFile(str(source)))
            wait_for(lambda: not documents.busy)
            documents.search("library ਪੱਤਾ")
            wait_for(lambda: not documents.busy)
            quotation = documents.quotationForDraft(documents.property("results")[0]["citation"])
            if not quotation or "21 visitors" not in quotation:
                raise RuntimeError("Import, search or citation failed")
            passed.append("Punjabi search")
            bridge.updateResult(quotation.replace("21 visitors", "24 visitors"))
            if not QMetaObject.invokeMethod(item("reviewQuotes"), "click"):
                raise RuntimeError("Review action unavailable")
            wait_for(lambda: item("reviewSummary").property("text") == "0 of 1 matched")
            if "21 visitors" not in item("reviewSourcePassage").property("text"):
                raise RuntimeError("Incorrect reference")
            QMetaObject.invokeMethod(item("locateQuote"), "click")
            wait_for(lambda: bool(item("researchDraftEditor").property("selectedText")))
            bridge.updateResult(quotation)
            passed.append("quote review")
            target = folder / "Draft.md"
            if not bridge.prepareDraftExport() or not bridge.saveDraftExport(
                QUrl.fromLocalFile(str(target))
            ):
                raise RuntimeError("Markdown export failed")
            if not target.read_bytes().endswith(quotation.encode()):
                raise RuntimeError("Export mismatch")
            backup = bridge.service.store.backup()
            if Store(backup).session(str(bridge.currentSessionId))["result"] != quotation:
                raise RuntimeError("Could not reopen the saved draft")
            passed.append("export and backup")
            gallery = vision.gallery
            gallery.unlock("Disposable sample password", True, gallery.generation)
            gallery.lock()
            gallery.unlock("Disposable sample password", False, gallery.generation)
            gallery.lock()
            passed.append("gallery round trip")
            if bundle_contents() is not None:
                result = vision.runtime.synthetic_smoke()
                if not result["finite"] or result["descriptor_dimensions"] != 128:
                    raise RuntimeError("Vision check failed")
                passed.append("synthetic vision")
                _speech(folder, voice)
                passed.append("offline transcription")
            if warnings:
                raise RuntimeError(str(warnings))
            print(
                json.dumps(
                    {
                        "version": __version__,
                        "platform": app.platformName(),
                        "standalone": bundle_contents() is not None,
                        "passed": passed,
                    }
                ),
                flush=True,
            )
            app.exit(0)
        except Exception:
            traceback.print_exc()
            app.exit(1)

    QTimer.singleShot(350, run)
