#!/usr/bin/env bash
# generate.sh — write each app's installer background from src/ (generate.py)
# in the pinned renderer, so every machine writes the same bytes. The renderer
# (renderer/Dockerfile) is named by what it is made from: pulled from
# ghcr.io/xynolog/ci-brand where that has it, and built here where it does not.
# Text is drawn in fonts/ alone: fontconfig is shown fonts/ and refuses the
# fonts the packages bring.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd -P)"

source "$ROOT/build-tools/container-runtime.sh"
RUNTIME="$(detect_container_runtime)"
# -B: bytecode in build-tools would show as a change to it.
RENDERER="$(python3 -B "$ROOT/build-tools/ci-images.py" --root "$ROOT" built renderer)"
"$RUNTIME" run --rm --platform linux/amd64 \
  --volume "$ROOT:/brand" \
  "$RENDERER" python3 /brand/generate.py /brand
