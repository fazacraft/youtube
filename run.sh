#!/bin/sh
# Build the scene for a song, render, synthesize audio and produce <song>_stairs.mp4: a
# seamless loop (last frame flows into the first) for YouTube Shorts, with the cat logo in
# the background.
#   SONG=fur_elise sh run.sh          (default)
#   SONG=game_of_thrones sh run.sh
# ALPHA=1 also writes <song>_stairs_alpha.mov (ProRes 4444, transparent background).
set -e
cd "$(dirname "$0")"
SONG=${SONG:-fur_elise}
export SONG
for tool in blender uv ffmpeg; do
  command -v "$tool" >/dev/null || { echo "$tool is not installed or not on PATH (see README.md)" >&2; exit 1; }
done

# fetch the Python packages before the long render, then stay offline so that a flaky
# network cannot break it halfway
if ! uv run --offline --quiet --python 3.12 --with pillow --with numpy python -c "import numpy, PIL" 2>/dev/null; then
  uv run --python 3.12 --with pillow --with numpy python -c "import numpy, PIL"
fi
uv run --offline --quiet --python 3.12 --with numpy python -c "import numpy" 2>/dev/null ||
  uv run --python 3.12 --with numpy python -c "import numpy"
export UV_OFFLINE=1

# logo placement on the 1080x1920 frame: top-left, clear of the Shorts UI and the stairs
LOGO_W=425
LOGO_X=55
LOGO_Y=225
LOGO_OPACITY=0.5

uv run --quiet --python 3.12 --with pillow --with numpy make_assets.py
blender --background --factory-startup --python-exit-code 1 --python build_scene.py
if [ "$SKIP_RENDER" != 1 ]; then
  rm -rf "frames_$SONG"
  blender --background "${SONG}_stairs.blend" --render-anim
fi
blender --background "${SONG}_stairs.blend" --python render_backdrop.py --render-frame 1
uv run --quiet --python 3.12 --with numpy make_audio.py

ffmpeg -y -loglevel error -loop 1 -framerate 30 -i bg/b_0001.png -i assets/cat_logo.png \
  -framerate 30 -i "frames_$SONG/f_%04d.png" -i "$SONG.wav" \
  -filter_complex "[1:v]scale=${LOGO_W}:-1,format=rgba,colorchannelmixer=aa=${LOGO_OPACITY}[logo];\
[0:v][logo]overlay=${LOGO_X}:${LOGO_Y}[bg];\
[bg][2:v]overlay=format=auto:shortest=1,format=yuv420p[v]" \
  -map "[v]" -map 3:a -c:v libx264 -preset slow -crf 17 -c:a aac -b:a 192k \
  -movflags +faststart -shortest "${SONG}_stairs.mp4"

if [ "$ALPHA" = 1 ]; then
  ffmpeg -y -loglevel error -framerate 30 -i "frames_$SONG/f_%04d.png" -i "$SONG.wav" \
    -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le -c:a pcm_s16le "${SONG}_stairs_alpha.mov"
fi
echo "done: $(pwd)/${SONG}_stairs.mp4"
