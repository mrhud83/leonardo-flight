# Handover: one package for Unreal

    node tools/film/handover.mjs <out dir> --area x0 z0 x1 z1 [--ring 2600] [--root <repo>] [--no-people] [--no-plants]

Node 20 or newer, nothing else; Windows, macOS and Linux. Metres counted from the cathedral, x east, z south. Inside the area everything has full detail; round it, as far as `--ring`, houses are plain closed boxes with roofs. Run it again after every pull: it clears its own old package first and refuses a folder that holds anything else. Names stay the same from one package to the next as long as area and plan stay the same; compare `commit` in `package.json`.

| use | area | measured |
|---|---|---|
| proof street, x 82 z -361 | `32 -416 132 -316` | 42 s on a 4 core machine, 1.9 GB, 38 million triangles, 1681 glb: landmarks 510 MB, people 370 (214 of it the mule in hair), land 357, street parts 302, plain houses round about 118, tiles 80, plants 71, houses 34, joinery 27 |
| Signoria, 200 x 200 m | `-65 330 135 530` | 86 s, 3.4 GB, 77 million triangles, 3084 glb: landmarks 1343 MB, land 486, street parts 473, people 372, tiles 273, plain houses round about 118, houses 84, plants 71, joinery 71. The crowd plan of commit 9737e22 is older than the rebuilt palace: 78 of its 445 walkers cross the new walls. Use this block without people (`--no-people`) until the plan is made again |
| block round the cathedral | `-250 -650 450 250` | not run in this version; the first one passed 12 GB, 5.6 of it houses with loose joinery. Start with blocks of 200 x 200 |

**State.** Format 1, first version. Use the newest commit. Seen: the proof street read back into Blender from the package alone (`tools/film/check.py`): walls, holes, arches, tiles, awnings and paving stand where they should and face outwards. Not seen: anything in Unreal. Assumptions are marked "check".

**Will change soon** (the format stays, files are added): the flying machine; people as glb; finished landmark models one after the other. What is being rebuilt at the moment: `docs/SYNC.md`.

## Axes
Every file: metres, x east, y up, z south, right-handed, triangles anticlockwise seen from outside. A turn is about +y: 0 looks along +z, pi/2 along +x. River level y = 41.8. Only the importer converts:
- place (x, y, z) becomes (100 x, 100 z, 100 y)
- quaternion (qx, qy, qz, qw) becomes (-qx, -qz, -qy, qw); scale (sx, sy, sz) becomes (sx, sz, sy)
- Unreal's own glTF import should do exactly this to meshes (check once: the Arno must lie at larger Unreal Y than the cathedral, and house walls must be seen from outside).

Cities are wide: place meshes of `city/`, `around/` and `ground/` at 0, 0, 0; their corners already carry world places. Landmarks and all `parts/` have their own origin.

## package.json
`format`, `commit`, `area`, `ring`, `axes`, `toUnreal`; `files` (each glb with triangles, bytes, surfaces, box `lo` `hi`); `lists` (each list with its parts and the meaning of its numbers); `openings`; `landmarks`; `maps`; `people`; `machine`; `copied` (files taken over unchanged). Read this file first and loop over it; do not search folders.

## Meshes: plain glTF 2.0, no extensions
A node is one thing for Unreal, a primitive is one surface. Surfaces are only names; `materials.json` says what each is made of and `docs/SURFACES.md` section M how to build it. Make one master material per kind and bind by name. Pictures as PNG: `python3 tools/art/unpack.py <dir>`.

| file | nodes | corners carry |
|---|---|---|
| `city/<i>_<j>.glb`, squares of 64 m, i = floor(x / 64), j = floor(z / 64) | `house_<n>` walls with real holes, and the bed under the tiles; `joinery_<n>` what is single about the house: stone frames, sills, beams, rafters. n = line in `city/houses.json`, from 0 | house: house values; joinery: normal, uv, colour, TEXCOORD_1.x = how far a cloth may swing |
| `.._b1.glb`, `.._b2.glb` beside a square of `city` or `around` | further houses of the same square (houses over the border of two source tiles): always load them too; `files` lists them all | as the square |
| `around/<i>_<j>.glb`, 256 m | `house_<a>_<b>`, all houses of 64 m together | house values |
| `ground/land_<i>_<j>_<level>.glb`, `land_far_<level>.glb` | `land_16m_..` near, `land_64m_..`, `land_512m_..` | position, normal. Colour by world place from the class pictures. Under paving the land lies 6 to 30 cm lower |
| `ground/paving_<i>_<j>.glb` | `paving_<a>_<b>`, 16 m, each slab modelled | normal, uv in metres along the slab, colour = r g b = three random numbers of the slab, a = metres from the joint / .40; dirt: docs/SURFACES.md section O |
| `ground/straw_<i>_<j>.glb` | 16 m | colour. Nanite off or masks as you like: it is fine litter |
| `ground/shore.glb`, `ground/water.glb` | quays and banks; river | normal, uv, colour; position |
| `landmarks/<name>.glb` | blocks of 16 m (finished) or 32 m (`near` level) | normal, uv, colour. Node place = where the building stands |
| `tiles/<i>_<j>_cut.glb` | tiles cut by a hip, a valley or a wall | as the tile parts |
| `*/parts/*.glb` | things that stand more than once | see lists |

- **uv** TEXCOORD_0 is in metres on the surface everywhere, V up the wall, along the grain of wood and the warp of cloth. Only tiles and plants have a uv into their own picture. Keep full precision UVs.
- **colour** COLOR_0, linear: rgb x 2 multiplies the colour of the surface (0.5 = unchanged); a = how open the place is to the sky. Lumen makes its own shade: use a for dirt only. Turn off sRGB for it on import (check).
- **house values** on `wall_..`, `roof`, `trim`, `boards`, `cloth_window`, `dark`: COLOR_0 rgb = tint of the wall itself (not x 2), a = wear. TEXCOORD_1 = two random numbers of the house. TEXCOORD_2.x x 64 = height of the wall. TEXCOORD_3 x 64 = middle and foot of the nearest opening, TEXCOORD_4 x 64 its width and height, 0 if there is none: for dirt that runs from sills.
- Sheets of cloth, leaves and straw are marked double-sided.
- Nodes are kept small because Lumen stores the light of one mesh on a limited number of cards.

## Lists: `.rows`
Little-endian 32 bit floats, 16 a thing: `part, x, y, z, qx, qy, qz, qw, scale x, scale y, scale z, red, green, blue, a, b`. `part` counts into `parts` of that list in `package.json`. Colour 1, 1, 1 = unchanged; it multiplies the vertex colour. Give colour, a and b to Unreal as custom data of the instance (5 floats).

| list | what | a | b |
|---|---|---|---|
| `tiles/<i>_<j>.rows`, `tiles/<landmark>.rows` | whole roof tiles; about 20,000 a house block | cell of the picture `coppi`, 0..47, 8 across and 6 down, row 0 on top; + 100 if the picture is turned over left to right | age 0..1 |
| `joinery/<i>_<j>.rows` | oiled linen in its frame, door and window leaves, pots, jugs, baskets, hams, washing, rings, studs, torch irons | random number 0..1 | house: line in `city/houses.json` |
| `street/street.rows` | shop tables, goods, signs, carts, stalls, washing, boats, litter | random number 0..1 | group, names in `groups` |
| `walls/walls.rows` | city wall, towers, gates | 0 | 0 |
| `plants/near.rows`, `plants/far.rows` | trees, vines, hedges, bushes inside the ring, and beyond to the hills (about a million: take it for the horizon only) | random number 0..1, a small change of hue | 0 |

- **Tiles.** The parts cover one cell: u = 0.5 + .. across, v from the head down. Shift it: u = (column + u) / 8 (1 - u if turned over), v = (row + v) / 6. COLOR_0 a of a tile: 0 outside, 0.5 broken edge, 1 inside. `tile_mortar` has no cell. Cut tiles already carry the final uv and, in their corners, the colour that whole tiles have in the list.
- **Joinery.** The parts are made in rounded sizes and a few variants; the scale brings each to its true size (round things up to 15 to 20 % as a whole, windows and doors a few per cent) and the place leans with its wall. Names come from size and variant, so the same part keeps its name in every package. Colour multiplies every surface of the part: it is the dye of washing and goods.
- **Street.** Node names inside a part: `body`, `wheel_<n>` (origin on the axle, axle along x), `pole` (origin on the axle), `cloth_<n>` (TEXCOORD_1.x = 1 where the cloth is held, 0 where it hangs free; .y = a random number). Dye colours multiply only the surfaces `cloth_awning` and `cloth_dyed`. The list also gives `puddles` and `steam` with their columns. It is made by `tools/florence/street.mjs`; before commit 95bed09 there was an older, poorer set, which the command then takes by itself.
- **Cloth.** `cloth/weave.webp` and `cloth/stain.webp` are data, sRGB off; `cloth/dyes.json` holds the colours of the time. Street parts already carry age, dirt and sun in their corner colours, and the rows their dye: multiply, do not stain again. The material: `docs/SURFACES.md` section N.
- **Plants.** Surfaces `leaf` (picture `data/plants/twigs_c.webp`, cut by its alpha) and `bark`.

## City tables
- `city/houses.json`: for each house square, place, foot, height, floors, `standing` 0 poor to 3 palace, `age` 0 old to 3 new, box. `node` numbers are its line numbers.
- `city/fronts.json`: for each front the house, its left foot `at` (seen from outside), direction `along`, direction `out`, length, height, jetty, and `look` and `panels` straight from `src/world/materials/look.js`: plaster or stone, height of the stone ground floor, tint, runs, paint, which scan lies where. Put this into a table and read it in the wall material by house number, or use the corner values alone for a first try.
- `city/openings.f32`: 16 numbers an opening, columns in `package.json`. kind, `fill` and `shutter` as in `docs/SURFACES.md` section E. For lamps behind windows, birds, people at sills.
- `city/chimneys.json`: mouths of chimneys, for smoke.

## Ground classes
`ground/class_core.png`, `class_mid.png`, `class_far.png`: 8 bit, one class a cell, no colour space. `maps` gives box x, z, width, depth; row 0 lies in the north. Take the finest that covers a place. Numbers: 0 grass, 1 earth, 2 paving slabs, 3 cobbles, 4 brick paving, 5 gravel, 6 ploughed, 7 green corn, 8 vineyard, 9 olive ground, 10 sand, 11 quarry rock, 12 river bank, 13 litter of woods, 14 stubble, 15 kitchen garden (`src/world/materials/ground.js`).

## People and animals
`people/` is a copy of `data/florence/people`, unchanged. Play them with the reader `src/world/florence/people.js` as now. `ready.json` lists who may be shown. `people/places.json` saves you the sums: `stand` and `walk` inside the area, with `row` (line in `crowd.json.gz`), who, movement, size, seed and the true height y, bridges included. Walkers: `path` is a closed loop of points, `phase` the share of it at second 0. When people come as glb, they lie in the same folder and the list names both forms.

## The flying machine
`machine/` is a copy of `data/machine/unreal` as soon as its maker commits it; until then `machine.ready` is false.

## Looking at a package without Unreal
    blender -b --factory-startup -P tools/film/check.py -- <package> out.png 82 53 -361 77 54.5 -353 22

Plain colours, every list laid out. If something is wrong there, the package is wrong: report it in `docs/SYNC.md` terms. If it is right there and wrong in Unreal, look at the import first.

## Open points
- Roofs of landmarks that are not yet `finished` have no single tiles.
- Carts stand upright on slopes.
- Flat ground is stored in steps of 5 cm; normals are smoothed over 2.5 m, the heights are not.
- All small goods, colours of houses, people and their places are our own estimate: `docs/HISTORY.md` marks what has a source.
