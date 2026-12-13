#!/bin/sh
# Photoreal stills and the touch video. Needs Blender 4.2+ and ffmpeg. About 15 minutes on a laptop GPU.
set -e
cd "$(dirname "$0")/.."
export SNOWFLAKE_TMP="${TMPDIR:-/tmp}/touch-snowflake-render"
rm -rf "$SNOWFLAKE_TMP" && mkdir -p "$SNOWFLAKE_TMP"
kicad-cli pcb export glb --subst-models --include-tracks --include-pads --include-zones \
  --include-silkscreen --include-soldermask -o "$SNOWFLAKE_TMP/touch-snowflake.glb" touch-snowflake.kicad_pcb
for shot in hero studio macro back video; do
  blender -b --factory-startup -P tools/render_blender.py -- "$shot"
done
F="$SNOWFLAKE_TMP/frames/f_%04d.png"
# VP9 WebM for browsers that take it, H.264 MP4 for the rest (libopenh264 works with Fedora's ffmpeg)
ffmpeg -y -loglevel error -framerate 30 -i "$F" -c:v libvpx-vp9 -crf 32 -b:v 0 -row-mt 1 -pix_fmt yuv420p ../docs/img/touch-demo.webm
ffmpeg -y -loglevel error -framerate 30 -i "$F" -c:v libopenh264 -b:v 2500k -pix_fmt yuv420p -movflags +faststart ../docs/img/touch-demo.mp4
