#!/usr/bin/env bash
set -euo pipefail
SRC="$WORK/valhalla-src"
git init -q "$SRC"
cd "$SRC"
git remote add origin https://github.com/valhalla/valhalla.git
git fetch -q --depth 1 origin "$VALHALLA_COMMIT"
git checkout -q FETCH_HEAD
git submodule update --init --recursive --depth 1 -q
cmake -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$HOME/valhalla-instalado" \
  -DENABLE_SERVICES=OFF -DENABLE_PYTHON_BINDINGS=OFF -DENABLE_TESTS=OFF -DENABLE_BENCHMARKS=OFF \
  -DENABLE_GEOTIFF=OFF -DENABLE_CCACHE=OFF -DENABLE_SINGLE_FILES_WERROR=OFF
make -C build -j"$(nproc)" --no-print-directory
make -C build install --no-print-directory > /dev/null
cd "$WORK"
rm -rf "$SRC"
df -h /
