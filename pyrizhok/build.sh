#!/bin/sh
# Rebuilds the film from the finished textures and voice. Needs python with numpy, opencv, pillow, scipy, soundfile, and ffmpeg 7+.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); LIB=${LIB:-$HOME/lemo-opuscar}; PY=${PY:-python3}; export LIB; cd "$HERE"; mkdir -p out
$PY timeline.py; $PY render.py 4; "$LIB/.venv/bin/python" mix.py
sh "$LIB/core/render/mux.sh" out/video.mp4 out/mix.wav pyrizhok.mp4 24 0
