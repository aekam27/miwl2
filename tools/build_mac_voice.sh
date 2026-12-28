#!/bin/sh
# Pin the runtime. --ng in VoiceRuntime uses CPU inference on all supported Macs.
set -eu
cd "$(dirname "$0")/.."
base="$PWD/.build/macos"
src="$base/whisper.cpp"
build="$base/whisper-build"
rev=60c0be6ac8fa71b1a2ae2dd938a31a34a508e774
if [ ! -d "$src/.git" ]; then
    git init -q "$src"
    git -C "$src" fetch --depth=1 https://github.com/ggml-org/whisper.cpp.git "$rev"
    git -C "$src" switch --detach FETCH_HEAD
fi
test "$(git -C "$src" rev-parse HEAD)" = "$rev"
test -z "$(git -C "$src" status --porcelain)"
cmake -S "$src" -B "$build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=arm64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=14.0 -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF \
    -DGGML_METAL=OFF -DGGML_ACCELERATE=ON -DGGML_OPENMP=OFF -DWHISPER_BUILD_TESTS=OFF \
    -DWHISPER_BUILD_EXAMPLES=ON -DWHISPER_BUILD_SERVER=OFF -DWHISPER_CURL=OFF \
    -DCMAKE_CXX_FLAGS="-ffile-prefix-map=$base=." -DCMAKE_C_FLAGS="-ffile-prefix-map=$base=."
cmake --build "$build" --target whisper-cli --parallel "${JOBS:-4}"
helper="$base/MiwlVoice.app"
mkdir -p "$helper/Contents/MacOS"
cp native/Info.plist "$helper/Contents/Info.plist"
xcrun swiftc -O -target arm64-apple-macosx14.0 -module-cache-path "$base/swift-cache" \
    native/MiwlVoice.swift -o "$helper/Contents/MacOS/MiwlVoice"
codesign --force --sign - --entitlements native/entitlements.plist "$helper"
codesign --verify --deep --strict "$helper"
