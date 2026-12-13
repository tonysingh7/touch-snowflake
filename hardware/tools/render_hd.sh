#!/bin/bash
# 4K raytraced renders in the ordered colours (white mask, ENIG, black silk), with floor and shadows.
# usage: tools/render_hd.sh [board.kicad_pcb] [outdir]      (about a minute per view; the raytracer is CPU-only)
set -e
cd "$(dirname "$0")/.."
B=${1:-touch-snowflake.kicad_pcb}; O=${2:-../docs/img}
mkdir -p "$O"
C=(--quality high --use-board-stackup-colors --floor --background opaque --light-side-elevation 45)
kicad-cli pcb render "${C[@]}" --width 3840 --height 2560 --perspective --rotate '-38,0,18' --zoom 1.05 -o "$O/hd_iso.png" "$B" | tail -1
kicad-cli pcb render "${C[@]}" --width 3840 --height 2560 --perspective --rotate '-55,0,-25' --zoom 1.6 -o "$O/hd_detail.png" "$B" | tail -1
kicad-cli pcb render "${C[@]}" --width 3840 --height 3840 --side top -o "$O/hd_top.png" "$B" | tail -1
kicad-cli pcb render "${C[@]}" --width 3840 --height 3840 --side bottom -o "$O/hd_bottom.png" "$B" | tail -1
