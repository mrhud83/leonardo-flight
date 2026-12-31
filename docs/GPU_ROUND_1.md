# First run on a real graphics chip (M1 Max, Chrome, Metal, commit 0eefab1)

Views are set with `flight.reset({x, y, z, heading})`, then 90 steps of 1/60 s.
V1 start at Monte Ceceri; V2 (-350, 190, 900, -0.35) golden; V3 (-330, 120, 260, -1.0) golden; V4 (-150, 110, 700, -0.25) golden, gopro; V5 (-900, 130, 620, -1.5) dawn; V6 (350, 170, 450, 0.7) midday.

## Speed: too slow
Quality `high`, 1920x1080, resolution scaling off, GPU finished before the clock stops.

| View | ms | calls | M triangles |
|---|---|---|---|
| V1 chase | 35.0 | 577 | 4.0 |
| V1 gopro | 31.7 | 676 | 4.5 |
| V2 | 45.9 | 907 | 8.0 |
| V3 | 38.2 | 768 | 6.9 |
| V4 | 49.4 | 1493 | 10.7 |
| V5 | 27.2 | 581 | 4.0 |
| V6 | 32.4 | 566 | 5.0 |

Need (owner: film cadence of 24 fps, sharpness first): under 34 ms at 2560x1440 with no scaling. With scaling on, the page holds 60 fps only by dropping to 0.5 resolution.
V2 still takes 21 to 24 ms at 480x270, so geometry is the limit, not pixels. Taking one part away in V2 at 480x270 (21.4 ms in all):

| Without | ms | calls | M triangles |
|---|---|---|---|
| landmarks (519 meshes) | 12.7 | 344 | 4.7 |
| river (its mirror pass redraws the city) | 13.1 | 721 | 5.8 |
| plants | 22.1 | 839 | 7.0 |
| ground | 22.1 | 849 | 7.5 |
| building tiles | 21.7 | 752 | 6.5 |

The machine costs about 2 ms. The two big rows overlap, because the mirror also draws the landmarks.

Budget per frame in V2 and V4 at `high`: landmarks 0.6 M triangles and 60 calls in the main view; mirror pass 0.4 M triangles and 60 calls; shadows 100 calls; whole frame under 450 calls and 3 M triangles.

## Look: faults seen in the frames
1. Clouds (all views): small, separate cotton balls with smooth edges and a bright halo near the sun. No flat bases, no cauliflower tops, no wisps, no large masses. MAJOR.
2. Roofs in raking light (V3): sunlit slopes are flat tan planes. Tile rows vanish exactly when low sun should make every row cast a shadow. MAJOR.
3. Giant single roofs over whole blocks (V5 foreground, V6 left edge), with soft dark rectangles as stains. Real blocks are many narrow houses round courtyards. MAJOR.
4. Blossom trees read as white balls and garden trees as mushrooms, evenly dotted and too bright a green (V3, V5, V6). MAJOR.
5. Midday (V6) is flat and low in contrast: shade too light, one orange for all roofs, one cream for all walls, haze lifts the blacks. Looks like a game, not a photograph. MAJOR.
6. Windows are flat grey marks at one spacing with no reveal, shutter depth or variety; houses look copied (V4, V6). MAJOR.
7. Monte Ceceri quarry (V1 gopro) reads as a smooth sand dune. It should be broken grey sandstone: ledges, blocks, spoil, scrub. MAJOR.
8. River banks (V2, V4): long, smooth, empty ramps. In 1505 the banks have mud, gravel, weeds, boats, dyers' and tanners' racks, washing, steps. MAJOR.
9. A building in V6 (left, middle distance) shows blocks of bright mixed colours. Broken or a misplaced cloth display.
10. Streets seen from above are dark blue slots (V6, lower middle).
11. Gardens inside the walls: a hard, pale line grid and flat ground (V5, V6). Dawn fields show regular dark stripes.
12. Wall towers are all alike and evenly spaced (V5). The gates should stand out in height and shape.
13. The streets and squares are empty: no visible people, carts, smoke or washing from the air.
