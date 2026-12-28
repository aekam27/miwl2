# PyInstaller runs this from tools/build_standalone.py on Apple silicon.
from pathlib import Path

root = Path(SPECPATH).parent
build = root / ".build/macos"
src = root / "src/miwl2"
cv2, = (build / "opencv-build/lib/python3").glob("cv2.*.so")

a = Analysis(
    [str(src / "__main__.py")],
    pathex=[str(root / "src")],
    binaries=[(str(cv2), ".")],
    datas=[(str(src / "ui"), "miwl2/ui"), (str(src / "assets"), "miwl2/assets")],
    # Include the minimal native cv2 extension above instead of the development wheel.
    excludes=["cv2", "pytest", "tkinter", "unittest", "setuptools", "mypy", "pip"],
    noarchive=False,
)

# Only ship the QML imports used by this app and the Basic controls style.
def needed(record):
    dest, source, kind = record
    if kind == "SYMLINK" and "/Qt/lib/" in source:
        dest = source
    if "/Qt/qml/" in dest:
        module = dest.split("/Qt/qml/")[1].rsplit("/", 1)[0]
        return module in {
            "QtCore", "QtQml", "QtQml/Models", "QtQml/WorkerScript",
            "QtQuick", "QtQuick/Window", "QtQuick/Layouts", "QtQuick/Dialogs",
            "QtQuick/Dialogs/quickimpl", "QtQuick/Controls", "QtQuick/Controls/Basic",
            "QtQuick/Controls/Basic/impl", "QtQuick/Controls/impl", "QtQuick/Templates",
            "QtQuick/Effects", "QtQuick/Shapes", "Qt/labs/folderlistmodel",
        }
    if "/Qt/plugins/" in dest:
        return dest.split("/Qt/plugins/")[1].startswith(
            ("platforms/libqcocoa.", "platforms/libqoffscreen.", "imageformats/libqjpeg.",
             "imageformats/libqgif.", "imageformats/libqico.", "styles/libqmacstyle.",
             "iconengines/libqsvgicon.", "imageformats/libqsvg.")
        )
    if "/Qt/lib/Qt" in dest and ".framework/" in dest:
        framework = dest.split("/Qt/lib/")[1].split(".framework/")[0]
        return not framework.startswith((
            "QtQuickTimeline", "QtDesigner", "QtLottie", "QtQuickControls2Imagine",
            "QtQuickControls2Material", "QtQuickControls2Fusion", "QtQuickControls2IOS",
            "QtQuickControls2Universal", "QtQuickControls2Fluent", "QtQuickControls2MacOS",
            "QtQuickParticles", "QtQuickVector", "QtQuickShapesDesign", "QtQuickTest",
            "QtLabsWavefront",
        ))
    return "/Qt/translations/" not in dest


a.binaries = [entry for entry in a.binaries if needed(entry)]
a.datas = [entry for entry in a.datas if needed(entry)]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name="Miwl 2", console=False,
    debug=False, strip=False, upx=False, target_arch="arm64",
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Miwl 2")
app = BUNDLE(
    coll, name="Miwl 2.app", icon=str(src / "assets/Miwl-2-app-icon.icns"),
    bundle_identifier="org.aekam.miwl2",
    info_plist={
        "CFBundleDisplayName": "Miwl 2",
        "CFBundleShortVersionString": "0.2.0", "CFBundleVersion": "3",
        "LSMinimumSystemVersion": "15.0",
        "LSApplicationCategoryType": "public.app-category.productivity",
        "NSHighResolutionCapable": True,
        "NSMicrophoneUsageDescription": "Record a voice note only when you choose Record.",
        "NSLocalNetworkUsageDescription": "Connect to a camera or service you configure.",
        "NSHumanReadableCopyright": "Miwl 2 by Aekam Dhillon. Includes Qt and PySide under LGPLv3.",
    },
)
