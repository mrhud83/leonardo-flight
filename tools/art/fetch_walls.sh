#!/bin/bash
# Downloads the CC0 scans that bake_walls.py needs. usage: bash fetch_walls.sh DIR   (about 0.9 GB; Poly Haven 4K JPG, ambientCG 2K JPG)
set -e; mkdir -p "$1/src" "$1/leak/x"; cd "$1"
for a in damaged_plaster worn_plaster_wall plaster_stone_wall_01 plaster_stone_wall_02 yellow_plaster red_plaster_weathered rough_plasterbrick_05 old_stone_wall broken_wall rough_plaster_brick_02 painted_plaster_wall \
  castle_wall_varriation rustic_stone_wall rough_block_wall castle_wall_slates medieval_red_brick castle_brick_02_red large_sandstone_blocks_01 medieval_blocks_03; do for m in diff nor_gl rough disp; do
  f=${a}_${m}_4k.jpg; [ -s "src/$f" ] || curl -sSf --retry 3 "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/$a/$f" -o "src/$f" || { [ $m = diff ] && curl -sSf --retry 3 "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/$a/${a}_diffuse_4k.jpg" -o "src/$f"; }; done; done
for a in 001 002 003 004 005 007 008 009 010A 010B 011A 011B; do n=Leaking$a; [ -s "leak/x/$n/${n}_2K-JPG_Opacity.jpg" ] || { curl -sSfL --retry 3 "https://ambientcg.com/get?file=${n}_2K-JPG.zip" -o "leak/$n.zip"; mkdir -p "leak/x/$n"; unzip -qoj "leak/$n.zip" "*_Opacity.jpg" -d "leak/x/$n"; }; done
echo done; du -sh .
