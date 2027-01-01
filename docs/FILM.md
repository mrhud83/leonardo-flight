# Films and other engines: one export, metres, plain files

For Unreal use the package of `tools/film/handover.mjs`, described in `docs/HANDOVER.md`. This page is about views for the path tracer.

`tools/film/export.mjs` turns the city into standard files. Blender Cycles (`scene.py`) and Unreal read the same ones. It runs the live city's own code (houses, openings, roof tiles, ageing, stones), so all versions show the same houses.

    node --max-old-space-size=24000 tools/film/export.mjs tools/film/views.json bell <out dir>
    blender -b --factory-startup -P tools/film/scene.py -- <out dir> frame.exr --hour golden --width 3840 --spp 128
    blender -b --factory-startup -P tools/film/grade.py -- frame.exr frame.png --hour golden

About 30 s and 1.5 to 2 GB for one view. `--root <repo>` if the script is not in the repository it should read. Works the same on Windows, macOS and Linux: `scene.py` takes OPTIX, CUDA, HIP, ONEAPI or METAL, whichever is there. `--tex 2048` halves the pictures when video memory is short.

A view in `views.json` is a list of cameras `[x, y, z, aim x, aim y, aim z, focal length in mm]` (36 mm wide sensor); several cameras along a path make one export for a moving shot. `"ground": true` counts y from the street. Reaches in metres, all optional: `kit` 150 (full joinery), `mid` 480 (reveals, stone frames, shutters), `far` 2600 (dark recesses; beyond that closed walls), `light` 430 (single tiles), `slabs` 380 (single paving slabs). `people` 260: how far people are posed; `more`: that many passers-by and small groups by rule, where the crowd file has nobody near the lens; `time`: seconds of the crowd's clock. Only what the cameras can see gets the fine level, so a free flight needs many cameras round about or larger reaches.

## Coordinates
Metres, x east, y up, z south, origin at the Duomo: right-handed, as glTF wants. Faces run anticlockwise seen from outside.
- Blender: (x, -z, y), a turn, winding stays.
- Unreal: 100 (x, z, y) in centimetres if you place things by hand; that swaps two axes, so winding turns. A glTF importer does its own conversion: import one file, look where the Duomo's lantern and the Arno (south) end up, and use that same conversion for the lists below.

## The .glb files
Plain glTF 2.0, no extensions. One mesh, one node at the origin and one material *name* per surface kind; materials carry no pictures.

| file | materials | corners carry |
|---|---|---|
| ground | `ground` | position; colour it from the class maps |
| water | `water` | position |
| paving | `paving_slab` | normal, uv, COLOR_0 = four random numbers of the slab; the ground lies up to 30 cm lower under it |
| litter | `straw` | normal, COLOR_0 = colour (square it) |
| people | `person_cloth`, `person_leather`, `person_flesh`, `person_eye`, `person_hair`, `person_lash`, and `person_head_<name>`, `person_hand_<name>` with the pictures `data/florence/people/<name>_h.webp` and `_f.webp` | normal, uv, COLOR_0 = linear colour (heads and hands: use the picture) |
| walls | `wall_00`..`wall_07` old plaster, `wall_09` small courses, `wall_10` rough blocks, `wall_11` rubble, `wall_12` brick, `wall_13` ashlar | house values, see below |
| roofs | `roof` (bed under single tiles near, then 10 cm lower; seen itself far off) | house values; here COLOR_0 a = 1 for a flat terrace |
| openings | `trim` stone frames, sills and reveals, `boards` doors and shutters, `cloth_window` oiled cloth, `glass` leaded panes, `dark` the room behind | house values |
| joinery | names of `src/world/materials/stone.js`: wood_grey, iron, trim_pietraforte, cloth_oiled ... | normal, uv, COLOR_0 |
| landmarks, shore | the same names: marble_white, marble_green, stone_pietraforte, roof_embrice ... | normal, uv, COLOR_0 |
| tile_shapes | `tile_a`, `tile_b`, `tile_chip`, `tile_chip2`, `tile_pan`, `tile_ridge`, `tile_bed` | normal, uv, TEXCOORD_1.x x 65535 / 32767: 0 outside, 1 broken edge, 2 inside |

TEXCOORD_0 is in **metres** everywhere except on tile shapes. On walls u runs along the wall (to the right seen from outside), v up from the ground, so v is the height above the street. The scans `tex/city/t2048/wall_*.webp` are 8 x 8 m with the damp foot at the bottom: u / 8, v / 8, above 8 m mirror between 4 and 8. Sizes and mean colours of the other scans: `table` in scene.json.

**House values** (walls, roofs, openings). Stored as 16 bit shares; keep UVs at full precision in Unreal.
- COLOR_0: r g b = tint of plaster or stone (linear albedo), a = wear
- TEXCOORD_1: two random numbers of the house, or of the opening on doors and windows
- TEXCOORD_2.x x 64: height of the wall in metres (roof: 32 if single tiles lie on it, else 0)
- TEXCOORD_3 x 64: middle and foot of the opening in this piece of wall; TEXCOORD_4 x 64: its width and height (width 0: no window). For dirt that runs from sills.

**COLOR_0** on landmarks, joinery and shore: r g b x 2 = tint on the material's own colour (`named` in scene.json: colour `c`, scan `l`, second scan, joints), a = how open the place is to the sky. A path tracer or Lumen needs no baked shade: use a for dirt only.

Holes are real: walls are cut open, reveals 9 to 27 cm deep (doors 24 cm, shops 1.6 m).

## Lists (little-endian 32 bit floats; names of the columns in scene.json)
- `tiles.f32`, 24 numbers a tile, about 2.6 million for a view over the roofs: shape (order in `tiles.shapes`), near flag, cell of the photographed tiles `tex/city/cine/coppi.webp` (8 across, 6 down, row 0 on top; shape 6 is mortar), picture turned over, place, the three axes X Y Z of the instance (place + x X + y Y + z Z, with a little scale in them), cutting plane (keep where x a + y b + z c + d < 0; hips and verges), colour factor, age.
- `trees.f32`, 8 numbers a tree: place, scale, turn, species (order in `trees.species`), random number. Meshes: `data/plants`.
- `maps.u8`: surface classes of the ground, one byte a cell, row 0 in the north; sizes and boxes in `maps`.
- `scene.json`: cameras, columns, colours of the named materials, sizes of the scans.

## The look
`grade.py` develops the linear frame with the numbers of `src/render/look.js` (exposure, white balance and curve of each hour), then adds bloom, glare, vignette and grain. `--look own` takes its own older numbers, `--ev` moves the exposure, `--shade 0..1` turns the white balance from sun towards open shade (a street at evening).

## The flying machine
    node tools/film/machine.mjs dome <shot dir> --from 2 --seconds 4 --fps 24
    node --max-old-space-size=24000 tools/film/export.mjs <shot dir>/views.json dome <city dir>
    blender -b --factory-startup -P tools/film/scene.py -- <city dir> <frames dir> --shot <shot dir> --frames 0:96 --hour golden

The shots are those of `src/cine/shots.js`; pose, cloth and pilot come from the recorded take through the live machine's own code. Each `f_0000.bin` holds, for all corners in turn, positions from the machine's place (`craft` in shot.json), normals, grain directions and speeds in m/s (float32, y up), so the motion blur follows the beating wing. `scene.py` skips frames that are there already, so a long shot can be stopped and taken up again.

## More options of a view
`frames`, `fps`: people walk through a moving shot (`people_frames.bin`). `deck`: people on a bridge, { line, half, n }. `more`, `around`: passers-by by rule where the crowd list has nobody near. `crew`, `nets`, `life`, `smoke`, `birds`: 0 or false leaves them out. `reach`: how far single tiles, slabs and people go; every tile costs time in every frame. `area`, `ring`: the package, see HANDOVER.

**Two traps.** Haze that glows must not be sampled as a lamp (`emission_sampling NONE`), or every triangle of the city is sorted as one in each frame. The relief pictures `*_d.webp` hold four pictures in one; they have no alpha.

**Times, measured** on a 10 core laptop with Metal, river scene at golden hour, 128 samples and denoising, one frame each: 1920 wide 60 s, 2560 wide 91 s, 3840 wide 183 s, and 33 s of loading once. Use a new seed each frame.

## Known limits
- Only scans from CC0 sources and our own shapes are used. Reference photographs are never in here.
- Paving slabs lie at 45 to 60 degrees to the street, after today's lanes: how it was in 1505 is not documented as far as we found.
- Tile lists hold what stands within `light` of a camera and in its view.
