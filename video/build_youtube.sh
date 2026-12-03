#!/usr/bin/env bash
# The 16:9 narrated cut for YouTube:
# simulation -> narration + ducked music (-14 LUFS) -> 1920x1080 frames -> MP4 + subtitles.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build ../media
[ -f build/sim.npz ] || python3 sim.py build/sim.npz
python3 voiceover.py build/sim.npz build/soundtrack_16x9.wav ../media/resonate-synthesis-film-16x9.srt
python3 render.py --aspect 16x9 --sim build/sim.npz --out build/film_video_16x9.mp4 "$@"
# YouTube upload settings: H.264 High, 2 B-frames, closed GOP of half the frame rate, AAC-LC 48 kHz
ffmpeg -y -loglevel error -i build/film_video_16x9.mp4 -i build/soundtrack_16x9.wav \
  -c:v libx264 -preset slow -crf 19 -maxrate 8M -bufsize 16M -pix_fmt yuv420p \
  -profile:v high -level 4.2 -g 15 -bf 2 -flags +cgop \
  -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest \
  ../media/resonate-synthesis-film-16x9.mp4
echo "wrote media/resonate-synthesis-film-16x9.mp4 and media/resonate-synthesis-film-16x9.srt"
