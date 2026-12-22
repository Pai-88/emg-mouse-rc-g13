#!/bin/sh
# MP4 to GIF for the README. Needs ffmpeg.
cd "$(dirname "$0")" || exit 1
for f in *.mp4; do ffmpeg -v error -y -i "$f" -vf "fps=12,scale=900:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];[b][p]paletteuse=dither=none" "${f%.mp4}.gif"; done
