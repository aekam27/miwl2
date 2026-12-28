# Miwl 2 for Mac · 0.2.0

[Download the disk image](https://github.com/aekam27/miwl2/releases/download/v0.2.0/Miwl-2-0.2.0-macOS-arm64.dmg) · [Release and checksums](https://github.com/aekam27/miwl2/releases/tag/v0.2.0)

**Apple silicon · macOS 15 or later.** This build is ad-hoc signed. It has no
Developer ID signature or Apple notarization ticket. macOS may block the
downloaded app. Verify the checksum and source before installing. See
[Apple's guidance on app security](https://support.apple.com/en-us/102445).
Leave system protections enabled.

## Installation and first use

1. Download the disk image and the matching `.sha256` file into the same folder.
   In that folder run `shasum -a 256 -c Miwl-2-0.2.0-macOS-arm64.dmg.sha256`.
2. Open the image. Drag **Miwl 2** into **Applications**. Eject the image and
   open the copy in Applications. The app includes its Python runtime, Qt,
   local speech recognizer, recorder and vision models.
3. Choose **Documents**. Import a UTF-8 text or Markdown file, search,
   insert a passage, edit the draft, then use **Check quotes** and **Export…**.
   For a compact window use **Draft** to see the editor.
4. The default **Test mode · No AI** provider demonstrates the writing tools
   with labelled examples. Document search, quotation review, Markdown export
   and local WAV transcription work without setting up an AI writing provider.
   To generate text, choose a local Ollama installation or configure the
   optional OpenAI provider and confirm each request. Neither is required at launch.
5. Open **About** from the sessions sidebar for version and license details.

Sessions, imported copies and gallery data live outside the bundle under
`~/Library/Application Support/Aekam/Miwl 2`. The app uses the same default
workspace as the source version. Close the previous app before upgrading.
Back up important data first. **Back up writing** covers writing only. To
preserve imported copies and the gallery too, quit and copy the entire workspace.
Writing and imported documents are plaintext. Removing the app leaves the data.

## Check the installed copy

Run the following from Terminal. This creates a disposable workspace, renders
fictional speech to a file and exercises both vision networks using generated
shapes. It neither records microphone input nor connects to a camera or provider.

```sh
"/Applications/Miwl 2.app/Contents/MacOS/Miwl 2" --self-test
```

A successful run exits with status zero and prints a JSON report containing
eight checks. The voice check uses the macOS Samantha voice. To use a separate
workspace, launch the executable with `--data-dir /absolute/path/to/folder`.
Add `--documents` to open the research view on startup.

## Build from the tagged source

Use Apple silicon, Apple Command Line Tools, CMake, Git and the python.org
Python 3.13 framework. The reference build used Python 3.13.9. From the root
of a clean checkout, prepare a virtual environment.

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements-macos.txt
.venv/bin/python -m pip install --no-build-isolation --no-deps -e .
tools/build_mac_opencv.sh
tools/build_mac_voice.sh
.venv/bin/python tools/mac_library_sources.py
```

The first tool builds the OpenCV 4.14 Python extension with the modules
needed for face inference, excluding the development wheel's FFmpeg chain.
The second builds the pinned whisper.cpp revision for CPU inference and
compiles the Swift recorder. The third verifies the Qt and PySide source
archives and collects attribution records. Sources and build products stay
in `.build/macos`.

Place the three files listed under **voice** and **vision** in
[models.json](models.json) directly in `.build/macos/models/`. Use the
listed upstream links and licenses. Their names are `ggml-base.bin`,
`face_detection_yunet_2023mar.onnx` and `face_recognition_sface_2021dec.onnx`.
The packager verifies each SHA-256 and refuses missing or changed files.
No Ollama binaries, Gemma weights, credentials or development workspaces
belong in this folder.

```sh
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software .venv/bin/python -m pytest -q
.venv/bin/python tools/build_standalone.py
.venv/bin/python tools/package_mac.py
```

The final command verifies the nested signatures, checks the architecture,
deployment targets, absolute library dependencies and symlinks, then builds
a read-only DMG. It mounts the image, copies out the app, detaches the
image and runs the installed self-test from a fresh directory. The app is
under `.build/macos/dist/`. The disk image, checksum and dependency source
archive are under `.build/macos/`.

## Library sources and replacement

Miwl's project code is MIT licensed. The Mac app uses shared Qt, PySide and
Shiboken libraries under LGPLv3. The [release](https://github.com/aekam27/miwl2/releases/tag/v0.2.0)
includes **Qt-and-PySide-6.11.2-sources.zip** with the corresponding upstream
archives and checksums. The exact upstream URLs are also in
[native/qt-sources.json](../native/qt-sources.json). The app includes the
LGPLv3, GPLv3 and notices in `Contents/Resources/Licenses`.

You may modify, replace, relink and debug these libraries, including reverse
engineering for debugging your modifications. To use a compatible modified
build, replace the matching libraries and bindings in the build environment
with your own arm64 build, remove only the generated `.build/macos/freeze`
cache, then repeat the two Python packaging commands. Preserve the expected
module names and framework layout. The builder signs the new copy ad hoc
on your Mac. No developer key is needed to run that local build. The
application source, native helper source, packaging specification and
rebuild scripts are included in the tagged source tree.
