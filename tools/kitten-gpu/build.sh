#!/usr/bin/env bash
# Build Kitten-TTS 2 for the GPU, into .kitten-gpu/. Needs .venv-tts first, see the README.
# Run it again to continue if it stops. JOBS=4 is faster, and hotter.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
OUT="$ROOT/.kitten-gpu"
SRC="$OUT/source"
PYTHON="$ROOT/.venv-tts/bin/python"
MODEL="${XDG_CACHE_HOME:-$HOME/.cache}/kitten-tts/KittenML/kitten-tts-2/main/cpp/model-tq2_1.gguf"

# The versions main.cpp.patch was made for
KITTEN=2b9912e72245f5597c664d2be44a6e7ba0a3f293
TEXT=1988d61ca82d51ad11cb4a541ac61e1f46677eb4

for tool in cmake g++ glslc curl patch; do
    command -v "$tool" > /dev/null || { echo "Install $tool first, see the README."; exit 1; }
done
[ -x "$PYTHON" ] || { echo "Create .venv-tts first, see the README."; exit 1; }
"$PYTHON" -c "import kitten_tts_cpp, torch, yaml" || { echo "Install the .venv-tts packages first, see the README."; exit 1; }

if [ ! -f "$SRC/.patched" ]; then
    echo "Downloading the source..."
    rm -rf "$SRC"
    mkdir -p "$SRC/vendor/kitten-text-processing"
    curl -fL "https://github.com/KittenML/kitten-tts-2-cpp/archive/$KITTEN.tar.gz" | tar xz --strip-components=1 -C "$SRC"
    curl -fL "https://github.com/KittenML/kitten-text-processing/archive/$TEXT.tar.gz" | tar xz --strip-components=1 -C "$SRC/vendor/kitten-text-processing"
    patch -d "$SRC" -p1 < "$HERE/main.cpp.patch"
    touch "$SRC/.patched"
fi

echo "Building, this takes a while..."
TORCH="$("$PYTHON" -c 'import torch; print(torch.utils.cmake_prefix_path)')"
DATA="$("$PYTHON" -c 'import kitten_tts_cpp, os; print(os.path.join(os.path.dirname(kitten_tts_cpp.__file__), "data"))')"
cmake -S "$SRC" -B "$SRC/build" -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_STANDARD=20 -DCMAKE_CXX_STANDARD_REQUIRED=ON -DBUILD_SHARED_LIBS=OFF \
    -DGGML_VULKAN=ON -DGGML_CUDA=OFF -DLLAMA_BUILD_KITTEN_TTS=ON \
    -DLLAMA_BUILD_SERVER=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
    "-DCMAKE_PREFIX_PATH=$TORCH" "-DKITTEN_DATA_DIR=$DATA"
nice cmake --build "$SRC/build" --target kitten-tts -j "${JOBS:-2}"
cp "$SRC/build/bin/kitten-tts" "$OUT/kitten-tts"

echo "Downloading the voice model..."
"$OUT/kitten-tts" --download-only --decoder default
[ -f "$OUT/model-q4_0.gguf" ] || "$PYTHON" "$HERE/convert.py" "$SRC" "$MODEL" "$OUT/model-q4_0.gguf"

echo "Done. You can delete $SRC to free some space."
