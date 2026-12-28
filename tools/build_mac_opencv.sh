#!/bin/sh
# Build only the OpenCV modules Miwl uses. Avoid packaging video backends and codecs.
set -eu
cd "$(dirname "$0")/.."
base="$PWD/.build/macos"
archive="$base/opencv-4.14.0.tar.gz"
src="$base/opencv-4.14.0"
build="$base/opencv-build"
python="$PWD/.venv/bin/python"
mkdir -p "$base"
if [ ! -f "$archive" ]; then
    curl -fSL --retry 2 https://codeload.github.com/opencv/opencv/tar.gz/refs/tags/4.14.0 -o "$archive"
fi
echo "ee8fb9b30eb60850431b4656447080e3737b56e45719c92b67f245950609f86e  $archive" | shasum -a 256 -c -
if [ ! -f "$src/CMakeLists.txt" ]; then
    tar -xzf "$archive" -C "$base"
fi
cmake -S "$src" -B "$build" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=14.0 \
    -DCMAKE_INSTALL_PREFIX="$base/opencv-install" -DBUILD_LIST=python3,objdetect,dnn,imgproc \
    -DBUILD_SHARED_LIBS=OFF -DBUILD_TESTS=OFF -DBUILD_PERF_TESTS=OFF -DBUILD_EXAMPLES=OFF \
    -DBUILD_opencv_apps=OFF -DBUILD_JAVA=OFF -DBUILD_opencv_python3=ON \
    -DWITH_FFMPEG=OFF -DWITH_GSTREAMER=OFF -DWITH_AVFOUNDATION=OFF -DWITH_OPENCL=OFF \
    -DWITH_LAPACK=OFF -DWITH_EIGEN=OFF -DWITH_IPP=OFF -DWITH_QUIRC=OFF -DWITH_OPENEXR=OFF \
    -DWITH_ADE=OFF -DWITH_OPENVINO=OFF -DWITH_OPENJPEG=OFF -DWITH_JPEG=OFF -DWITH_PNG=OFF \
    -DWITH_TIFF=OFF -DWITH_WEBP=OFF -DWITH_AVIF=OFF -DWITH_JASPER=OFF -DWITH_OPENVX=OFF \
    -DBUILD_PROTOBUF=ON -DWITH_PROTOBUF=ON -DWITH_FLATBUFFERS=ON -DBUILD_ZLIB=OFF \
    -DPYTHON3_EXECUTABLE="$python" -DPYTHON_DEFAULT_EXECUTABLE="$python" \
    -DPYTHON3_NUMPY_INCLUDE_DIRS="$("$python" -c 'import numpy; print(numpy.get_include())')" \
    -DCMAKE_CXX_FLAGS="-ffile-prefix-map=$base=." -DCMAKE_C_FLAGS="-ffile-prefix-map=$base=."
# CMake records absolute build-host paths in two runtime diagnostics.
"$python" - "$build" "$PWD" <<'PYTHON'
import sys
from pathlib import Path
for name in ("modules/core/version_string.inc", "opencv_data_config.hpp"):
    path = Path(sys.argv[1]) / name
    path.write_text(path.read_text().replace(sys.argv[2], "/MiwlBuild"))
PYTHON
cmake --build "$build" --target opencv_python3 --parallel "${JOBS:-6}"
