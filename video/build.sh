#!/usr/bin/env bash
# Rebuild the film from scratch: simulation -> soundtrack -> frames -> final MP4.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build ../media
python3 sim.py build/sim.npz
python3 audio.py build/sim.npz build/soundtrack.wav
python3 render.py --sim build/sim.npz --out build/film_video.mp4 "$@"
ffmpeg -y -loglevel error -i build/film_video.mp4 -i build/soundtrack.wav \
  -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p -profile:v high -level 4.2 \
  -c:a aac -b:a 192k -movflags +faststart -shortest \
  ../media/resonate-synthesis-film.mp4
echo "wrote media/resonate-synthesis-film.mp4"
