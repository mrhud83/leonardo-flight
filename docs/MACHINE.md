# The flying machine ("Nibbio"): parts and proportions

All geometry is original (`src/craft/parts.js`, pilot: `tools/craft/sculpt.py`). All dimensions live in `src/craft/rig.js`.

## Rule for the references
- **Shape, structure, parts and counts come from the owner's renders.** Where the renders differ, the majority wins. The tail has the rear fan.
- **The barn picture is a guide for surfaces only**: cracks, grime, weave, stains, creases. It decides no part and no size.
- So there are no toothed wheels, no straps under the wings, no wrapped front spar and no rectangular cloth patches: the renders do not show them.
- `docs/REALISM.md` sets how it must look: no rigid forms, no patterns.

## How it was measured
- Seven renders (side, desert, low sun, field with tree, field with grass, hand, front) were solved together as photographs of one mirror-symmetric object: 28 marked points, 7 cameras (`tools/craft/measure_refs.py`).
- Scale: the wooden pilot is taken as a 1.75 m person (chin to crown 0.24 m).
- Mean distance between marked and solved points, in pixels of a 1600 px picture: front 8, field with tree 9, field with grass 10, low sun 11, side 13, desert 29, hand 33. Read the sizes below as good to about 2 cm near the pilot and 5 to 8 cm at the wing tips. The renders do not all show the wings in exactly the same position.

## Frame of reference
+x right wing, +y up, -z forward, origin at the design centre of mass. The renders show the wings swung 0.22 rad forward of the cruise position (`sweep = -0.22`).

| Part | Count | Size in the model |
|---|---|---|
| Span | | 6.56 m at rest |
| Length, front block to tail end | | about 2.5 m |
| Root poles, crossing side by side over the shoulders | 2 | 80 mm thick, 95 mm apart, cut end 0.62 m past the centre |
| Leading spar, running on from the root pole | 2 | 76 to 32 mm, nearly bare, small stitches along its back edge |
| Mid spar, under the ribs | 2 | 68 to 40 mm |
| Ribs, laced, with bare points behind the hem | 7 and a tip pole per wing | 26 to 14 mm |
| Guide cords from spar peg to rib point, with toggles | 7 per wing | 6.4 mm |
| Great lashing at the wing joint | 1 per wing | two groups of 5 turns of 9 mm rope; the last turn of each group runs slantwise over the others |
| Posts from pole to hand bar | 2 | 43 mm thick |
| Head hoop, a flat hammered strap | 1 | 0.36 m wide |
| Breast board: hewn front block with staples, side rails, planks | 1 | 0.33 m wide, 0.66 m long, 90 mm deep |
| Hand bar with a turned drum and pegs at each end | 1 | 1.09 m long, 52 mm thick |
| Side straps from board to hand bar, iron | 2 | 58 mm wide |
| Hanging pegs with rollers | 2 | at x 0.205, down to y -0.415 |
| Grooved wheels for the drive ropes, behind the pilot's back | 2 per side | 92 and 100 mm |
| Saddle block with one thick round pin, two bent wooden stirrups round the poles | 1 | |
| Tail: twin ridge poles, two rails, rear centre pole, bent bar, open front arch, fan at the rear | 1 | 1.80 m long, 0.81 m wide at the end |

## Pilot
Sculpted offline as solids (signed distances), meshed, fitted and written to `tex/craft/pilot/pilot-<level>.bin`. Head with brow, shallow hollows, planed nose ridge and a saw cut behind the face; collar cut into five points; chest with a pegged lid; hands in worn leather gloves with a cuff (a real human hand, MakeHuman CC0, closed round the bar, see `tools/craft/hand/README.md`); stirrups with a wound shank. Leather presses into the wood beside it. The left limbs are not copies of the right ones: each side has its own wobble, knocks and dirt.

Grain is projected in the space of each part, so it runs straight through a limb; cut ends show growth rings.

Arms and legs are solved from the grips and stirrups backwards, so hands and feet stay in place in every position. `setHead(false)` hides head and neck for the view through his own eyes; a wooden stump closes the chest.

## Nothing straight, nothing repeated
- Poles: drawknife flats, splits, knots and slow bends (up to about 1 cm on wings and tail, different left and right). `bendWood()` in `parts.js` applies the same bend to wood, rope, cords and cloth, so all stays joined. Dark, pressed-in places under rope, leather and hands.
- Lashings: every turn has its own place and slack; loose fibres and frayed ends.
- Iron: black forge scale, rust from a photograph sitting in the pits, shallow hammer marks, dull bare metal only along rubbed edges.
- Cloth: turned and sewn hem with thickness; uneven stitches (`stitchShift()`, the same rule in the geometry and in the cloth picture); puckers and pull folds as real relief (alpha of `cloth*_n.webp`); a few small tears closed with thread; three different sheets.
- In `cine` the weave is laid as shuffled patches and each stretch of a pole takes its grain from another place in the photograph.

## What moves
Wing beat, sweep, bending and twist along nine stations per wing; ribs and stitching ride on the simulated cloth. The laced sheet stays nearly flat between the ribs: `taut()` in `machine.js` lets small ripples pass and holds back a deep belly. Cords re-aim and sag when slack. The drive ropes turn the grooved wheels and lift the hanging pegs with the beat. The pilot shifts his weight, pedals, rocks the hand bar and turns his head.

## Wind on small things
Loose rope ends and their frays, the two strap ends and the spare peg by the hand bar, a few long hem threads, the free edge of the cloth and the taut cords answer to the air (`AIR` in `shader.js`). In steady air they lie almost still, leaning back with the airspeed; they come alive in a gust (`state.gust`) or a stall. Nothing uses a clock or chance of its own: the same state gives the same frame. No dust or specks.

## Added by us (not visible in the pictures, needed for a working machine)
The two strap ends and the spare peg on a cord at the hand bar.

The course of each drive rope: from the butt of the opposite root pole, over the upper wheel, round the lower wheel, to the hanging peg.

## Detail levels
| Quality | Triangles | Textures |
|---|---|---|
| low | 107,000 | 512 |
| medium | 171,000 | 1024 |
| high | 316,000 | 1024, second finer look at each photograph |
| ultra | 359,000 | 2048, second finer look |
| cine | 4.3 million | timber, pilot and linen 4096, cloth sheets 3072, rope, iron and leather 2048 |

One rig and one set of poses serves all levels. If a file of one level is missing, the nearest one is used, so the page always starts. `cine` is the level for recorded film.

## Rebuilding
```
node tools/craft/export_lines.mjs > lines.json                                   # rib, spar and hem lines for the cloth picture
python3 -I tools/craft/author_textures.py <photos> lines.json tex/craft 2048     # 2048, 1024 and 512
python3 -I tools/craft/author_textures.py <photos> lines.json <out> 3072 cloth   # cine sheets, copied to tex/craft/cine
node tools/craft/export_pilot.mjs && python3 tools/craft/sculpt.py <joints.json> tex/craft/pilot
```
`sculpt.py ... part=hand high` rebuilds one part inside the files that are there. `sculpt.py` needs numpy, numba and `fast_simplification` (MIT).

## Colour of the wood

Old ash and poplar: warm grey brown. The shader turns the photograph's hue to red about 14 % above green and blue near 0.89 of green (sRGB, average) so that golden light does not make it olive; amber stays only where ropes, leather and hands have polished it. The pole builder marks those places with less blue in the vertex tint. Sawn plank ends show ring arcs round a heart that lies off to one side.
