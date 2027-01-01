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
| Root poles, crossing side by side over the shoulders | 2 | 80 mm thick, 95 mm apart, cut end 0.59 m past the centre, bent 42 mm clear of the other pole |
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
| Flat riveted leather straps from front spar to mid spar | 2 per wing | 27 and 24 mm wide |
| Hanging pegs with rollers | 2 | at x 0.205, down to y -0.415 |
| Grooved wheels for the drive ropes, behind the pilot's back | 2 per side | 92 and 100 mm |
| Saddle block with one thick round pin, two bent wooden stirrups round the poles | 1 | |
| Tail: twin ridge poles, two rails, rear centre pole, bent bar, open front arch, fan at the rear | 1 | 1.80 m long, 0.81 m wide at the end |

## Pilot
Sculpted offline as solids (signed distances), meshed, fitted and written to `tex/craft/pilot/pilot-<level>.bin`. Head a narrow egg (about 15 cm wide) with one shallow hollow for each eye, one planed nose ridge and a saw cut behind the face; creased brown collar cut into five points and shoulder patches, both held with iron tacks; chest with a pegged lid; bare wooden hands with free fingers, dark hide in the finger joints and a dark band at the wrist (a real human hand, MakeHuman CC0, closed round the bar, whittled by `tools/craft/hand/wood.py`); stirrups with a wound shank. Leather presses into the wood beside it. The left limbs are not copies of the right ones: each side has its own wobble, knocks and dirt.

Grain is projected in the space of each part, so it runs straight through a limb; cut ends show growth rings.

Arms and legs are solved from the grips and stirrups backwards, so hands and feet stay in place in every position. `setHead(false)` hides head and neck for the view through his own eyes; a wooden stump closes the chest. When the mesh `nibbio-pilot` is made invisible, the next `setPose` also puts away his back loop, tacks and stirrups.

## Nothing straight, nothing repeated
- Poles: drawknife flats, splits, knots and slow bends (up to about 1 cm on wings and tail, different left and right). `bendWood()` in `parts.js` applies the same bend to wood, rope, cords and cloth, so all stays joined. Dark, pressed-in places under rope, leather and hands.
- Lashings: every turn has its own place and slack; loose fibres and frayed ends.
- Iron: black forge scale, rust from a photograph sitting in the pits, shallow hammer marks, dull bare metal only along rubbed edges.
- Cloth: turned and sewn hem with thickness; uneven stitches (`stitchShift()`, the same rule in the geometry and in the cloth picture); puckers and pull folds as real relief (alpha of `cloth*_n.webp`); a few small tears closed with thread; three different sheets.
- In `cine` the weave is laid as shuffled patches and each stretch of a pole takes its grain from another place in the photograph.

## What moves
Wing beat, sweep, bending and twist along nine stations per wing; ribs and stitching ride on the simulated cloth. The laced sheet stays nearly flat between the ribs: `taut()` in `machine.js` lets small ripples pass and holds back a deep belly. Cords re-aim and sag when slack. The drive ropes turn the grooved wheels and lift the hanging pegs with the beat. The pilot shifts his weight, pedals, rocks the hand bar and turns his head.

## Wind on small things
Loose rope ends and their frays, a few long hem threads, the free edge of the cloth and the taut cords answer to the air (`AIR` in `shader.js`). In steady air they lie almost still, leaning back with the airspeed; they come alive in a gust (`state.gust`) or a stall. Nothing uses a clock or chance of its own: the same state gives the same frame. No dust or specks.

## Added by us (not visible in the pictures, needed for a working machine)
The cord and peg that hold the foot of each post to the hand bar. Two flat riveted straps per wing from the front spar across to the mid spar (after the barn picture).

The course of each drive rope: from the butt of the opposite root pole, over the upper wheel, round the lower wheel, to the hanging peg.

## Detail levels
| Quality | Triangles | Textures |
|---|---|---|
| low | 119,000 | 512 |
| medium | 187,000 | 1024 |
| high | 355,000 | 1024, second finer look at each photograph |
| ultra | 426,000 | 2048, second finer look |
| cine | 5.46 million | timber, pilot and linen 4096, cloth sheets 3072, rope, iron and leather 2048 |

One rig and one set of poses serves all levels. If a file of one level is missing, the nearest one is used, so the page always starts. `cine` is the level for recorded film.

## Rebuilding
```
node tools/craft/export_lines.mjs > lines.json                                   # rib, spar and hem lines for the cloth picture
python3 -I tools/craft/author_textures.py <photos> lines.json tex/craft 2048     # 2048, 1024 and 512
python3 -I tools/craft/author_textures.py <photos> lines.json <out> 3072 cloth   # cine sheets, copied to tex/craft/cine
node tools/craft/export_pilot.mjs && python3 tools/craft/sculpt.py <joints.json> tex/craft/pilot
```
`sculpt.py ... part=hand high` rebuilds one part inside the files that are there. `sculpt.py` needs numpy, numba and `fast_simplification` (MIT).

## Colour of wood, rope and linen
Old ash and poplar: warm grey brown, never olive. The pictures alone are not the final colour; `SOLID_SURFACE` and `CLOTH_SURFACE` in `shader.js` finish it, and any other renderer has to do the same (all values linear):
In the lines below `lum(x)` is the Rec. 709 luminance, `l` the plain weight (.30, .55, .15) of the picture, `tint` the vertex colour x 2, and `smoothstep` as in GLSL.
- Timber: A = picture x (1.12, 1.08, 1.25) x tint. Then 86 % of the way from A to lum(A) x (1.335, .935, .640). Then x 1.42, then x k with k = 1.55 for dark wood falling to 1.12 for pale wood (smoothstep .07 to .30 of lum(A) x 1.42). Where ropes, leather and hands have polished it the target is (1.480, .905, .500); the pole builder marks those places with less blue in the vertex tint.
- Sawn board ends and the turned hand drums carry `aA.w` = 1 + distance from the heart of the tree in metres (mode 0, `aA.z` = 0): rings about 2.9 mm apart, early wood x 1.22, late wood x .52, relief at 35 %.
- Iron (hoop, side straps, pole collars, nails): dull red-brown. 80 % of the way from picture x 2.3 to (.200, .100, .068) x (.15 + .85 x l / .050, l / .050 held between .25 and 2.4), then x tint. Rubbed edges go at most 55 % towards (.172, .128, .104), metalness .20, roughness .50; elsewhere roughness .62 or more.
- Straps on the machine (leather): half way to grey (55 % of the colour kept), x .92, x tint; the riveted wing straps have tint (1.62, 1.12, .98).
- The pilot's leather: 40 % of the colour kept (52 % where rubbed), then x (1.95, 1.62, 1.22), rubbed places x (2.90, 2.35, 1.74), x tint. Roughness .36 to .90, lower where rubbed, for broad worn highlights.
- Rope: picture x (1.00, 1.01, 1.25) x tint. Drive ropes: 8.6 mm thick, tint (.60, .53, .44).
- The pilot's wood: picture x (1.16, 1.06, .97) x tint, paler and warmer than the frame so that he stands out from it in the shade.
- Linen, both faces, wings and tail alike: weave x stain picture, then saturation 84 %, then x (.690, .618, .565).
- Light through the linen: (.475, .398, .270) x weave x stain, divided by thickness, x .60. On its shaded side the sheet also gives off a little of the sunlight that spreads in it: linen colour x (1, .80, .56) x sun x .15 / pi. The edge of a shadow on cloth is widened by 3 cm.
- A sail in the sun lights its own poles, ribs and stitches from above. The browser adds this by hand; a path tracer gets it by itself.

The cloth pictures show sized linen: grime along ribs, front edge, seams, hem and wing root, drawn out unevenly and strong enough to be seen from a distance, brush strokes of size in three directions, a stitch hole under each end of every thread (`stitchSpan`, `stitchSkew`, `tailStitch` in `parts.js`), a few small sharp stains, two patches with a raised, fraying edge on each wing and one on the tail. No large clouds: against the sun they looked like mould. The alpha of `cloth*_a` x 4 is the thickness (1 = one layer, patches, seams and hem more).

## Moving parts, for other programmes
Names and storage below are fixed; Unreal loads them. Space: metres, x right wing, y up, -z forward, origin at `state.pos`. `s` is +1 on the right, -1 on the left; the left wing is the mirror image, its angles have the same sign as the right one.

Meshes: `nibbio-solids`, `nibbio-ropes`, `nibbio-pilot`, `cloth-R`, `cloth-L`, `cloth-T`. Each corner of the first three carries `aA` = (mode, id, z, w):

| mode | moves with | id | z, w |
|---|---|---|---|
| 0 | one rigid part (`BONE` in `parts.js`), 0 = the frame | part | free length of a loose end in metres, its seed |
| 1 | the wing, `deformWing()` in `rig.js` | 0 right, 1 left | as above |
| 2 | the cloth it is sewn to | 0 right, 1 left | column and row on the sheet |
| 3 | the tail, `deformTail()` | | |
| 4, 5 | a rope between two ends | rope (`ROPE`) | place along the rope 0 to 1 |

On the pilot z and w hold the depth and the side normal for his three-way picture projection, and mode holds only a sign.

| Part | Axis and point | Range | Driven by |
|---|---|---|---|
| Wing beat | z through (0, .205, 0) | -.52 to .70 rad, + = up | `wing.R/L.flapAngle` |
| Wing sweep | y through (.72 s, .19, -.40), fading in from x .60 to .72 | -.30 to .45 rad | `wing.R/L.sweep` |
| Spar bend | lift along y at nine stations `STATION_X`, smooth curve between; the spar shortens by .6 b^2 / max(x, .5) | metres, from the flight model | `wing.*.stations[i].bend` |
| Wing twist | x, about the spar axis `AXIS_Y`, `AXIS_Z` | radians, from the flight model | `wing.*.stations[i].twist` |
| Tail up and down | x through (0, -.10, .20), growing smoothly from z .22 to .72 | +-.35 rad, + = tip up | `tail.pitch` |
| Tail sideways | y, same point and growth | +-.30 rad, + = tip right | `tail.yaw` |
| Hand bar drums | x through (.485 s, -.205, -.345) | .48 x beat, beat held to -.60 to .70 | `flapAngle` of the same side |
| Hands | x through the bar (y -.205, z -.345) | +-.35 rad: .192 s x beat + .16 sin(2 pi phase), left half a turn later | `flapAngle`, `pilot.legPhase` |
| Posts | foot fixed in the bar, head follows the root pole, length changes a little | from the wing | `flapAngle`, bend |
| Upper, lower wheel | x through (.205 s, .370, -.262) and (.205 s, -.010, .110) | -rise / .046 and rise / .050; rise = lift of the tied pole butt of the other wing, held to +-.11 m | `flapAngle` of the other side |
| Hanging pegs | slide along y | -.8 x rise | the same |
| Drive ropes, guide cords | two ends and a sag of 3 to 36 mm | sag grows as the rope goes slack | `ropes.R/L`, `ropes.tension` |
| Pelvis, chest | slide x and z, small turns | .10 m sideways and .09 m fore at 1; pelvis 30 % sideways and 55 % fore, chest 92 and 100 % | `pilot.lateral`, `pilot.fore` |
| Arms | shoulder on the chest, wrist on the bar, elbow solved (`solveLimb`) | follows | the above |
| Legs | ankle treads .156 m up and down and .07 m along z, knee solved; when the tail is pressed down both legs swing down with it, so that no shoe touches the cloth | left and right opposed | `pilot.legPhase` 0 to 1, `tail.pitch` |
| Feet | x through the ankle | .14 cos + .10 sin of the tread | `pilot.legPhase` |
| Head | y, then x, through the head joint | yaw +-1, pitch +-.60 rad | `pilot.headYaw`, `pilot.headPitch` |

Order inside a wing: twist, bend, sweep, beat. `setPose()` in `machine.js` holds every formula in full and writes the result into one table of 32 x 53 points (`ROW` in `shader.js`); a programme that fills the same table and copies `cMove()` moves exactly as the browser does.

Cloth: `cloth-*` corners are (column, row, height) on a grid of 24 x 14 points per wing and 9 x 16 on the tail. Rest places come from `wingClothRest(side)` and `tailClothRest()`, fixed points from `wingClothPins()` and `tailClothPins()` (1 = held): the front edge and every rib on the wings, the rails, the front row, the two ridge poles and the centre rib of the fan on the tail. Simulated points arrive in `state.cloth`; without them the sheet follows the frame with a small belly between the ribs.

`tools/craft/unreal.mjs` can also write the machine as glTF with an ordinary skeleton, recorded takes and a joint list (`machine.json`), `unreal_textures.py` its pictures. This is a reserve: it is not part of the handover, and no viewer has opened the files yet.
