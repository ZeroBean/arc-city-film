#!/bin/zsh
# Usage: zsh examples/guangzhou/render.sh [1920|3840]
set -euo pipefail
cd "$(dirname "$0")"
width=${1:-1920}
case "$width" in
  1920) height=1080; name=Guangzhou ;;
  3840) height=2160; name=Guangzhou-4K ;;
  *) echo 'Choose 1920 (1080p) or 3840 (4K)' >&2; exit 2 ;;
esac
for tool in python3 clang++ ffmpeg ffprobe; do
  command -v "$tool" >/dev/null || { echo "Required tool missing: $tool" >&2; exit 1; }
done

python3 src/prepare.py
clang++ -std=c++17 -O3 -fobjc-arc -Ibuild -framework CoreGraphics -framework Foundation \
  -framework Metal -framework CoreText -framework ImageIO src/film.mm -o build/film

if [[ ! -s build/base/score.wav || src/score.py -nt build/base/score.wav ]]; then
  python3 src/score.py
fi
if [[ ! -s build/audio/score.wav || src/sound.py -nt build/audio/score.wav || build/base/score.wav -nt build/audio/score.wav ]]; then
  python3 src/sound.py
fi

# Render to a temporary movie so the last successful export survives a failure.
build/film "$width" | ffmpeg -nostdin -y -loglevel error -filter_threads 3 -threads 1 \
  -f rawvideo -pixel_format rgba -video_size "${width}x${height}" -framerate 25 -i - \
  -i build/audio/score.wav -map 0:v -map 1:a \
  -vf 'scale=iw:ih:in_range=pc:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd,format=yuv420p,setsar=1' \
  -metadata title='广州 · 一穗，万家饭' -metadata artist='ZeroBean' \
  -metadata comment='ImageGen 与数字合成 · 原创合成配乐 · https://github.com/ZeroBean/arc-city-film · CC BY 4.0' \
  -c:v libx264 -preset fast -crf 15 -profile:v high -threads 6 -g 25 \
  -force_key_frames "$(cat build/keyframes.txt)" -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart "build/$name.partial.mp4"
python3 src/quality.py "build/$name.partial.mp4"
mv "build/$name.partial.mp4" "build/$name.mp4"
echo "Saved $PWD/build/$name.mp4"
