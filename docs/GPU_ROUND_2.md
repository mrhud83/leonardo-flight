# Second run on the graphics chip (M1 Max, commit b6ed5c2, with the first machine)

Same views as round 1, now at **2560x1440** `high`, no scaling. Need: under 34 ms.

| View | ms | calls | M triangles |
|---|---|---|---|
| V1 chase | 35.3 | 236 | 3.2 |
| V1 gopro | 29.5 | 295 | 3.7 |
| V2 | 38.0 | 265 | 3.5 |
| V3 | 31.6 | 282 | 3.6 |
| V4 | 39.5 | 469 | 4.5 |
| V5 | 26.8 | 232 | 2.6 |
| V6 | 34.0 | 215 | 3.2 |

Geometry is solved: V2 at 480x270 takes 11.7 ms (was 21.4). Without plants 9.9, landmarks 10.9, ground 10.4, building tiles 10.2, river 11.1.
The rest is per pixel: V2 takes 25.9 ms at 1920x1080 and 38.0 at 2560x1440. That is where the last 6 to 10 ms must come from.

## Better than round 1
Clouds, tile rows in low sun, spread of roof colours, trees, midday contrast, smaller houses, river banks with life.

## Still wrong
1. Stray cloud puffs: small, perfectly round white discs in a clear sky (V3 right, V4 upper left). Remove or break them up.
2. Smoke: short white blobs like light bulbs over the roofs (V3 left). Should be thin, grey-blue, drifting downwind and tearing apart, 10 to 40 m long.
3. Some sunlit roofs are strong orange with a corduroy look (V3 right edge). Less saturation; tile rows irregular.
4. V3, left of centre: a wall stub with a tower seems to stand in the river. Check its footing.
5. V4, lower right: a row of evenly spaced white dashes on the water.
6. Fields are even green rectangles without crop rows, ditches, vines on trees, or wear (V6). In April: young wheat, ploughed strips, vines strung between maples, olives on the slopes.
7. V6, left: a building with a strong red and blue stripe pattern (`cloth` display?). Too large and too bright for its distance.
8. Large plain roofs remain (V3 centre, V6 lower right).
9. Streets from above lack ground detail and people at 100 to 200 m.
