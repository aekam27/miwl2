"""Verify LaunchServices opens the real app through a temporary auto-quit QA wrapper."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--documents", action="store_true", help="Verify the research example")
    documents = parser.parse_args().documents
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="miwl2-launcher-qa-") as directory:
        data = Path(directory)
        wrapper = data / "qa-python"
        receipt = data / "ready.json"
        preview = root / "evidence/Miwl-2-daily-use-launcher.png"
        if documents:
            from research_example import create_example

            create_example(data / "workspace")
            preview = root / "evidence/Miwl-2-research-review.png"
        wrapper.write_text(f"""#!{sys.executable}
import os,sys,json
if '-c' in sys.argv:
    os.execv({sys.executable!r}, [{sys.executable!r},*sys.argv[1:]])
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest
from miwl2.app import main
sys.argv=['miwl2',*sys.argv[3:]]
def ready(window):
    def item(name):
        return window.findChild(QQuickItem, name)
    def check():
        if window.property("activeView")==5 and item("reviewQuotes").isVisible():
            button=item("reviewQuotes")
            center=button.mapToScene(button.boundingRect().center()).toPoint()
            QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, center)
        QTimer.singleShot(500, finish)
    def finish():
        window.grabWindow().save({str(preview)!r})
        from pathlib import Path
        value={{'platform':QGuiApplication.platformName(), 'launcher_pid':os.getppid(),
               'viewport':[window.width(),window.height()]}}
        if {documents!r}:
            value['summary']=item("reviewSummary").property("text")
            value['draft']=item("reviewDraftPassageText").property("selectedText")
            value['source']=item("reviewSourcePassageText").property("selectedText")
        Path({str(receipt)!r}).write_text(json.dumps(value))
        window.close()
    QTimer.singleShot(300, check if {documents!r} else finish)
raise SystemExit(main(ready))
""")
        wrapper.chmod(0o700)
        bundle = data / "Miwl QA.app"
        subprocess.run(
            [
                sys.executable,
                str(root / "tools/build_mac_launcher.py"),
                "--python",
                str(wrapper),
                "--data-dir",
                str(data / "workspace"),
                "--output",
                str(bundle),
                *(["--documents"] if documents else []),
            ],
            check=True,
        )
        environment = dict(os.environ)
        environment.pop("QT_QPA_PLATFORM", None)
        environment.pop("QT_QUICK_BACKEND", None)
        subprocess.run(
            ["/usr/bin/open", "-n", str(bundle)], env=environment, check=True, timeout=10
        )
        deadline = time.monotonic() + 20
        while not receipt.is_file() and time.monotonic() < deadline:
            time.sleep(0.05)
        if not receipt.is_file():
            raise RuntimeError("LaunchServices returned without the real app ready receipt.")
        report = json.loads(receipt.read_text())
        launcher_pid = report.pop("launcher_pid")
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            try:
                os.kill(launcher_pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        else:
            raise RuntimeError("The QA launcher stayed alive after the app closed.")
        assert report["platform"] == "cocoa"
        if documents:
            assert report["summary"] == "2 of 3 matched", report
            assert (report["draft"], report["source"]) == ("24", "21"), report
        report.update(
            {
                "launch_services": True,
                "signature": "ad-hoc verified",
                "workspace": "temporary fictional QA workspace",
                "limitations": (
                    "Source-backed launcher and prepared environment; not standalone, "
                    "Developer ID signed or notarized. Dock identity and permission "
                    "attribution need manual verification."
                ),
            }
        )
        filename = "mac-review-verification.json" if documents else "mac-launcher-verification.json"
        (root / "evidence" / filename).write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report), flush=True)


if __name__ == "__main__":
    run()
