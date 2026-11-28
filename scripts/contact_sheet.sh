#!/usr/bin/env bash
# contact_sheet.sh CLIP_DIR OUT.png [COLS]
# One row per clip: 3 frames (15% / 48% / 81%) labelled with the clip's number and length,
# so you can SEE every candidate shot before writing the plan. Read OUT.png afterwards.
set -euo pipefail
dir="$1"; out="$2"; cols="${3:-3}"
tmp="$(mktemp -d)"
i=0
for f in "$dir"/*.mp4; do
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  id=$(basename "$f" .mp4 | grep -o '([0-9]*)' | tr -d '()' || true)
  [ -z "$id" ] && id=$(basename "$f" .mp4 | cut -c1-14)
  step=$(awk "BEGIN{print $d*0.33}")
  ss=$(awk "BEGIN{print $d*0.15}")
  len=$(printf %.1f "$d")
  ffmpeg -y -v error -ss "$ss" -i "$f" \
    -vf "fps=1/$step,scale=240:-2,pad=240:136:(ow-iw)/2:(oh-ih)/2,tile=3x1,drawtext=text='$id ${len}s':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black" \
    -frames:v 1 "$tmp/$(printf %03d $i).png"
  i=$((i+1))
done
rows=$(( (i + cols - 1) / cols ))
ffmpeg -y -v error -pattern_type glob -i "$tmp/*.png" -vf "tile=${cols}x${rows}:padding=4" -frames:v 1 "$out"
rm -rf "$tmp"
echo "$i clips -> $out"
