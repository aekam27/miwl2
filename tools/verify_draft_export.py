"""Capture real Qt draft export with disposable fictional sources, without a model."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import cast

from PySide6.QtCore import QMetaObject, QObject, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete

from miwl2.bridge import WorkspaceBridge
from miwl2.documents import DocumentIndex
from miwl2.documents_ui import DocumentsBridge
from miwl2.providers import TEST_LABEL, DeterministicProvider
from miwl2.service import WorkspaceService
from miwl2.storage import Store


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "tests"))
    from test_qt import click, item, settle_documents

    app = QGuiApplication([])
    QQuickStyle.setStyle("Basic")
    with tempfile.TemporaryDirectory(prefix="miwl-export-fixture-") as directory:
        data = Path(directory)
        source = data / "Cedar-notes.md"
        source.write_text(
            "# Fictional Cedar review\n"
            "The reading room opens on Tuesday.\n"
            "Bring the revised reading list to the review.\n"
        )
        service = WorkspaceService(Store(data / "writing.sqlite3"), DeterministicProvider(0, 0))
        bridge = WorkspaceBridge(service)
        bridge.renameSession("Cedar library review")
        documents = DocumentsBridge(DocumentIndex(data / "documents.sqlite3"), bridge)
        engine = QQmlApplicationEngine()
        engine.rootContext().setContextProperty("bridge", bridge)
        engine.rootContext().setContextProperty("documentsContext", documents)
        warnings: list[str] = []
        engine.warnings.connect(lambda errors: warnings.extend(e.toString() for e in errors))
        engine.load(QUrl.fromLocalFile(str(root / "src/miwl2/ui/Main.qml")))
        window = cast(QQuickWindow, engine.rootObjects()[0])
        try:
            documents.importFile(QUrl.fromLocalFile(str(source)))
            settle_documents(app, documents)
            click(app, window, "documentsTab")
            item(window, "documentsQuestion").setProperty("text", "review")
            click(app, window, "documentsSearch")
            settle_documents(app, documents)
            quotation = documents.quotationForDraft(documents.results[0]["citation"])
            draft = "# Library review\n\nCompare the pilot notes before deciding the next step.\n"
            bridge.updateResult(draft + quotation)
            click(app, window, "researchExportDraft")
            dialog = window.findChild(QObject, "draftExportDialog")
            assert dialog is not None and bridge.draftExportPending
            target = data / "Cedar library review.md"
            dialog.setProperty("selectedFile", QUrl.fromLocalFile(str(target)))
            assert QMetaObject.invokeMethod(dialog, "accepted")
            assert QMetaObject.invokeMethod(dialog, "close")
            assert target.read_text() == TEST_LABEL + "\n\n" + draft + quotation
            assert bridge.resultText == draft + quotation
            captures = []
            for name, view, width, height in [
                ("research-export", 5, 1380, 900),
                ("editable-export", 1, 1380, 900),
                ("compact-export", 1, 960, 720),
            ]:
                window.setProperty("activeView", view)
                window.resize(width, height)
                QTest.qWait(100)
                path = output / (name + ".png")
                assert window.grabWindow().save(str(path))
                captures.append({"file": path.name, "viewport": [width, height]})
            assert not warnings, warnings
            report = {
                "platform": app.platformName(),
                "fictionalFixture": True,
                "exportMatchesCapturedDraft": True,
                "provenancePreserved": True,
                "modelCalls": 0,
                "qmlWarnings": warnings,
                "captures": captures,
                "scope": "Real Qt views; file chooser acceptance simulated with a temporary target",
            }
            (output / "visual-verification.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(report))
        finally:
            window.setVisible(False)
            documents.shutdown()
            service.shutdown()
            delete(engine)


if __name__ == "__main__":
    main()
