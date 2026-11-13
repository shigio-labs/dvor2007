#!/usr/bin/env bash
# Rough 2D mockups of possible game-wide filters, made from in-game screenshots.
# Only screen-space traits can be shown here (PS1 vertex wobble / affine texture warp need the real shader).
# usage: style_mockups.sh <out_dir> <name> <screenshot.png> [<name> <screenshot.png> ...]
set -e
OUT="$1"; shift
mkdir -p "$OUT/tmp"
cd "$OUT"   # label files are read relative to the output folder (no drive colon inside filter strings)
F="C\\:/Windows/Fonts/arial.ttf"; M="C\\:/Windows/Fonts/consola.ttf"
lab() { printf '%s' "$2" > "$OUT/tmp/lab_$1.txt"; }
lab orig "Как сейчас"; lab film "Кино-2007 (зерно, цвет)"; lab phone "Камера телефона 2007"
lab psx "PS1 (256x144, 40 цветов, дизеринг)"; lab vhs "VHS-кассета"; lab ink "Комикс-нуар (контур, Ч/Б)"
LBL="drawbox=x=0:y=0:w=iw:h=30:color=black@0.55:t=fill,drawtext=fontfile='$F':textfile='tmp/lab_%s.txt':fontcolor=white:fontsize=19:x=10:y=6"
while [ $# -gt 1 ]; do
  N="$1"; IN="$2"; shift 2
  T="$OUT/tmp/$N"
  ffmpeg -loglevel error -y -i "$IN" -vf "scale=640:360,$(printf "$LBL" orig)" "${T}_1orig.png"
  ffmpeg -loglevel error -y -i "$IN" -vf "scale=640:360,curves=r='0/0.05 0.5/0.53 1/0.97':g='0/0.06 0.5/0.52 1/0.96':b='0/0.07 0.5/0.46 1/0.86',eq=saturation=0.86:contrast=1.07,noise=alls=9:allf=t+u,vignette=angle=PI/5,$(printf "$LBL" film)" "${T}_2film.png"
  ffmpeg -loglevel error -y -i "$IN" -vf "scale=640:360,eq=contrast=1.2:brightness=0.03:saturation=0.78:gamma=1.04,colorbalance=rs=0.02:bs=0.07:rh=0.06:bh=-0.05,unsharp=5:5:1.6,noise=c0s=8:c0f=t+u:c1s=18:c1f=t+u:c2s=18:c2f=t+u,vignette=angle=PI/4,drawtext=fontfile='$M':text='27.10.2007  23\\:41':fontcolor=0xFFA020:fontsize=20:x=w-tw-16:y=h-th-14" -q:v 24 "${T}_phone.jpg"
  ffmpeg -loglevel error -y -i "${T}_phone.jpg" -vf "$(printf "$LBL" phone)" "${T}_3phone.png"
  ffmpeg -loglevel error -y -i "$IN" -filter_complex "[0]scale=256:144:flags=bilinear,eq=saturation=1.12:contrast=1.06,split[a][b];[a]palettegen=max_colors=40:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=2,scale=640:360:flags=neighbor,$(printf "$LBL" psx)" "${T}_4psx.png"
  ffmpeg -loglevel error -y -i "$IN" -vf "scale=640:360,eq=saturation=0.72:contrast=1.06:brightness=0.02,format=yuv420p,chromashift=cbh=5:crh=-5,boxblur=luma_radius=1:luma_power=1:chroma_radius=4:chroma_power=1,noise=alls=10:allf=t,geq=lum='lum(X,Y)*(0.88+0.12*mod(Y,2))':cb='cb(X,Y)':cr='cr(X,Y)',drawbox=x=0:y=ih-34:w=iw:h=5:color=white@0.3:t=fill,drawtext=fontfile='$M':text='PLAY':fontcolor=white:fontsize=22:x=24:y=44,drawtext=fontfile='$M':text='SP  0\\:12\\:47':fontcolor=white:fontsize=20:x=w-tw-24:y=h-th-46,format=rgb24,$(printf "$LBL" vhs)" "${T}_5vhs.png"
  ffmpeg -loglevel error -y -i "$IN" -f lavfi -i "color=c=black:s=640x360" -filter_complex "[0]scale=640:360,split[a][b];[a]format=gray,edgedetect=low=0.06:high=0.2:mode=wires[ed];[1][ed]alphamerge[ink];[b]format=rgb24,lutrgb=r='val-mod(val\,48)':g='val-mod(val\,48)':b='val-mod(val\,48)',eq=saturation=1.25[p];[p][ink]overlay=shortest=1:format=auto,format=rgb24,$(printf "$LBL" ink)" -frames:v 1 "${T}_6ink.png"
  ffmpeg -loglevel error -y -i "${T}_1orig.png" -i "${T}_2film.png" -i "${T}_3phone.png" -i "${T}_4psx.png" -i "${T}_5vhs.png" -i "${T}_6ink.png" \
    -filter_complex "[0][1][2]hstack=3[t];[3][4][5]hstack=3[u];[t][u]vstack" -q:v 3 "$OUT/style_$N.jpg"
  echo "sheet $OUT/style_$N.jpg"
done
