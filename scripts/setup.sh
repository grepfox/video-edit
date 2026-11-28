#!/usr/bin/env bash
# setup.sh WORKDIR - one-time: python venv (faster-whisper, opencv, pillow) + OFL fonts.
# Prints the python path to use for every script in this skill.
set -euo pipefail
work="${1:-$PWD}"
venv="$work/.edit-venv"
if [ ! -x "$venv/bin/python" ]; then
  uv venv -q "$venv" 2>/dev/null || python3 -m venv "$venv"
  VIRTUAL_ENV="$venv" uv pip install -q faster-whisper opencv-python-headless pillow numpy 2>/dev/null \
    || "$venv/bin/pip" install -q faster-whisper opencv-python-headless pillow numpy
fi
fonts="$work/fonts"; mkdir -p "$fonts"
base=https://raw.githubusercontent.com/google/fonts/main/ofl
for p in "intertight/InterTight%5Bwght%5D.ttf" "intertight/InterTight-Italic%5Bwght%5D.ttf" \
         "instrumentserif/InstrumentSerif-Regular.ttf" "instrumentserif/InstrumentSerif-Italic.ttf" \
         "archivo/Archivo%5Bwdth,wght%5D.ttf" "anton/Anton-Regular.ttf"; do
  f="$fonts/$(basename "$p")"
  [ -s "$f" ] || curl -sfL "$base/$p" -o "$f" || echo "font download failed: $p"
done
echo "PY=$venv/bin/python"
echo "FONTS=$fonts"
