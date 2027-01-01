# People of Florence, 14 April 1505

**State, 1 January 2027 (paused, films first):** the folds (`fine.py`), `<name>_c.webp` and the section "Colour of worn wool, and the soil of the day" describe an older, heavier way that will not be used. The newer one (heavy cloth, light budget) is in `tools/people/next`, see `STATE.md` there. The films use the people in `data/florence/people` as they are; do not build from that section.

33 different grown-ups and 15 animals (`data/florence/people/ready.json` is the list). How many stand and walk where is in `crowd.json.gz`. Bodies, clothes and movements are worked out by the scripts in `tools/people/`; `src/world/florence/people.js` places them and `src/world/materials/people.js` lights them.

## How a person is made
1. `body.py`: a body from the MakeHuman base mesh and its shape targets (CC0), with age, weight, height, bones of the face and a left-right difference of its own.
2. `anim.py`: movements. Feet and hands are placed first, knees and elbows follow. Walk, talk, listen, look, bend, sit, carry, and nine one-time movements (below).
3. `cut.py`, `wear.py`: clothes as flat pattern pieces, sewn on the body.
4. `core.c`, `drape.py`, `person.py`: our own cloth solver moves the clothes through every movement of that person. Results are kept in `/home/user/data/people/cache`.
5. `skin.py`: face and hand pictures: blood, sun, freckles, moles, creases by age, pores, stubble, brows.
6. `dress.py`: hair in strands, caps, veils, belts, basket, sack, stool.
7. `pack.py`, `lod.mjs`: five weights of mesh and one file. All movements of a person share one middle shape and up to 14 cloth corrections, so any movement can flow into any other.
8. `crowd.py`: who stands or walks where.

Build: `cd tools/people && python3 cast.py [names]`, then `python3 cast.py --list`, then `python3 crowd.py`. `python3 cast.py NAME --quick --look` draws a preview only.

Look at one person: `dev-people.html?who=tommaso&clip=talk&view=body|half|face|hands|feet&yaw=20&time=golden|dawn&lod=0..4&t=1.5`. The crowd alone: `dev-people.html?crowd=x,z,height,turn,tilt`.

## Small folds, seams and weave (1 January)
- `tools/people/fine.py` with `fine.c`: when a garment's movements are solved, its cloth is divided once (edges of about 6 mm) and once more (about 3 mm). Every thread gets a little more length than it has room for: along the sleeve most at elbow and wrist, round the waist under and over the belt, in the armpit, over the seat and at the hem. So the cloth folds by itself, near the solved cloth and never through the body. This is done once a person; the folds ride on the cloth through all movements, nothing is solved again.
- The first division is in the mesh of level 0 (now 74,000 triangles of body and clothes and up to 20,000 of hair; before 52,000 and 14,000). The second is in a picture of its own for every person, **`<name>_c.webp`** (2048², `_c_l.webp` 512²): red and green = normal along and across the cloth (128 = flat, green up), blue = brightness times two (128 = unchanged): rubbed ridges, dust in the folds, seams, turned hems with their stitches, creases.
- It is read with the new block **`uv2`** of each level in the `.bin` (uint16, two a point, / 65535, v upwards as in the head pictures). `"folds": 2048` in the head of the file says that it is there. Who does not know the block can go on reading the file as before.
- Surface of cloth = the weave from `unreal/fab_*` (uv in metres / 0.256; colour times 1.6) + the normal of `_c` on top, colour times dye times blue times two. `tools/people/near.py` has this as a ready material for Blender, `material(kind, who, fab)`, also for skin (pores and gloss from `_hn`, light under the skin), the wet eye and the hair strips; and it draws checking pictures: `python3 near.py out.png vanni:0:25 view=head`.
- The weave pictures `unreal/fab_*` come from photographs of real cloth now (`weave.py`, see SOURCES).
- Woven hose and sleeves have slack at knee, ankle, elbow and wrist. Hair hangs in locks of unequal length with single hairs flying off.

## Colour of worn wool, and the soil of the day (1 January)
No garment is one dye any more. The colour is built in three layers, `tools/people/colour.py` (`apply()` is the formula), `lived.py`, `weave.py`. **Everything below is in linear light; only the pictures marked sRGB are decoded first.**

Pictures, for each person (layout of `uv2`, 2048², small ones `_l` 512²):
| Picture | Channels | Colour space |
|---|---|---|
| `<name>_v.webp`, the vat and the years | R = age: 0 deep and protected, .5 as in the table of dyes, 1 faded. G = small turn towards yellow-green (above .5) or red (below). B = towards grey-blue (above .5) or warm and strong (below) | data |
| `<name>_d.webp`, soil | RGB = colour of the soil or of a patch from another cloth, A = how much of the cloth it covers | RGB sRGB, A data |
| `<name>_c.webp`, folds | RG = normal, B = brightness x 2 | data |
| `unreal/fab_*_color.jpg`, threads | now in colour: warp, weft and fibres of a blend, mean 1; value = decoded x 1.6; tile .256 m on `uv` | sRGB |

Formula (c = dye x colour of the point, as before; `lum(x) = .3 r + .5 g + .2 b`):
```
L    = lum(c);  sat = 1 - min(c)/max(c)
old  = (.52 c + .48 L (1.10, 1, .82)) * 1.45         // faded: yellowish, or grey-pink on red
deep = c (.6 + .4 c / max(c)) * (.80, .70, .68)      // never saw the sun: redder, darker
a    = 2 v.r - 1
D    = a > 0 ? mix(c, old, a) : mix(c, deep, -a)
g    = (0, (.06 + .50 sat) (v.g - .5), .75 (v.b - .5));  D = D * exp(g - mean(g))
t    = threads * 1.6;  k = clamp(1.15 - 1.05 sat, .35, 1)   // an undyed blend shows its fibres, a cloth dyed in the piece less
thr  = mix(lum(t), t, k)
col  = D * thr * (folds.b * 2);   col = mix(col, soil.rgb * thr, soil.a)
```
Roughness and weave normal stay as they were; sheen .35 (wool), .5 (felt), .12 (linen), tinted 3/4 with the cloth. In Unreal: one material function with these four pictures; mask pictures without sRGB, no compression that joins the channels of `_v` (BC7 is right).

What `_v` holds: every piece cut from another bolt (sleeve, gore, front, back: another tone each), streaks along the loom 4 to 12 cm wide, bars of single yarns across, clouds of the vat; faded on shoulders, upper chest, outer sleeve, rubbed ridges, elbow and knee; deep in folds, under belt and arm, along seams. What `_d` holds: mud and damp at the hem with single splashes, dust to the knee, grease at cuffs, belly, neck, sweat under the arms and on the back with a faint salt rim, and what the trade leaves (flour, soot, blood, lime, woad, ink, wood dust, earth), and mends from another cloth. Table of habits per person: `LOOK` in `lived.py`.

**Known:** the dyestuffs and their order of fading (weld before madder before woad; iron blacks turn rusty), undyed wool in natural shades for working clothes, cloth cut from narrow widths, mending and second-hand clothes as the rule. **Guessed:** every strength, the place of each stain, which trade shows which, the values of the colours (judged by eye, no measured dye samples were open to us).

## Levels, for the memory of the graphics card
| Level | Triangles | Points about | Joints | Cloth shapes | File |
| --- | --- | --- | --- | --- | --- |
| 0 | 75,000 to 105,000 | 45,000 to 64,000 | 22 | 14 | `<name>.bin` |
| 1 | 18,000 | 13,000 | 22 | 12 (5 in `_l.bin`) | both |
| 2 | 4,500 | 4,000 | 22 | 8 (4) | both |
| 3 | 1,000 | 1,050 | 22 | 4 (3) | both |
| 4 | 225 | 270 | 22 | 2 (2) | both |
| far1 | 1,000 | 1,050 | 14 and the root | none | `far/<name>_far.glb` |
| far2 | 225 | 270 | 14 and the root | none | `far/<name>_far.glb` |

`far/` is made by `tools/people/far.py`: one glb a person, 0.3 to 0.4 MB with all movements, no picture at all. Colour is in the points (linear, not dyed), TEXCOORD_0.x says which of the three dyes colours the point, `far/far.json` has the dye sets. Every level has the same clips, speeds and frames, so a person can change level in the middle of a step.

## People who notice the machine
`createPeople(ctx)` gives back an object `people`:

- `people.folk[i]`: `id, x, z, a` (turn), `who`, `p` (set for walkers), `go` (free way for a run, or null), `mate` (number of the partner, or null).
- `people.can(id, move)`: whether this person has this movement here.
- `people.react(id, move, t0, to)`: the movement begins at second `t0`. `to` is `{x, y, z}`, the way from the person to the machine. Gives back `false` if the person cannot do it or is busy. `hold` also makes the partner look up.
- `people.forget()`: clears all of it, for a new run of the film.

The picture depends only on the time and on this list, so a film repeats exactly if the list is the same. Every person takes 7 % more or less time than another. A walker stops, looks, and goes on.

| move | seconds | who |
|---|---|---|
| `look_up` | 3.4 | tommaso ginevra piero bono lorenzo matteo bartolo gio lucrezia caterina sandra monna |
| `shade` | 3.6 | antonio gio vanni nello nannina sandra |
| `point` | 3.8 | tommaso nanni matteo cecco mea |
| `cross` | 3.8 | ginevra bono bartolo tessa nannina, the friars domenico and antonio with the head bowed |
| `kneel` | 4.0 | tessa (67) |
| `run` | 3.6 | piero (23), mea (25), caterina (22); only where seven metres are free |
| `stumble` | 3.8 | vanni (27) |
| `hold` | 3.4 | tommaso, vanni, lucrezia; 70 pairs in the town |
| `duck` | 2.6 | ginevra lucrezia monna grip the veil; lorenzo nanni cecco nello grip the cap |

People who sit, the porter and the basket carrier have no such movement; their heads and eyes still follow the machine.

## Trades and animals
Besides the people of the street there are: butcher (`berto`), dyer (`bindo`), smith (`maso`), cloth seller with the measuring rod (`neri`), barber and player (`gio`), two old players (`duccio`, `bartolo`), bird seller (`tano`), water carrier (`agnola`), old beggar with a stick (`meo`), sweeper (`nello`), porter (`beppe`). The list of each one's movements is `cast.json`.

Animals (`beast.py`): `dog dog2 hen horse horse2 mule mule2 mule3 donkey donkey2 ox sow lion lioness`. Same file form as the people (`.bin` version 2), marked `beast: true` in `cast.json`, no face pictures. `speed` is the walking speed in m/s at size 1.

## For Unreal: the first man in full detail
Folder `data/florence/people/unreal/`. One man, `tommaso` (35 files, 137 MB, the largest 35 MB). People near the camera get head, skin and hair from MetaHuman, so no further glb people are planned until he is proven. Build: `cd tools/people && python3 unreal_tex.py OUT && python3 unreal.py OUT tommaso --apart`. `python3 unreal_look.py file.glb out.png walk:.4:35` reads a file back from outside and draws it.

- **`tommaso.glb`**: one skeleton and two skinned meshes, `body` and `head`, and all clips. glTF units: metres, Y up, he looks along +Z, origin on the ground between the feet.
- **Skeleton**: bone names of the Unreal mannequin (`root, pelvis, spine_01 ... upperarm_l ... thumb_01_l ... ball_l`) with `eye_l, eye_r` added. The x axis of every bone runs along the limb. Towards the next joint: spine, neck, head, left arm, right leg. Away from it: right arm, left leg, as in the mannequin. The turn round that axis is our own choice (y as near to the front as it can be), so bind clips by retargeting, not by copying bone rotations.
- **Skin weights**: up to 8 per point (`JOINTS_0/1`). Set the project to allow 8, or the shoulders get worse.
- **Cloth**: simulated, then written as morph targets `sim_00 ...` on `body`, with a weight curve in every clip. Do not drop or compress the morph curves: without them the clothes are stiff. No cloth simulation is needed at run time.
- **Face**: morph targets on `head` with common capture names (`eyeBlinkLeft`, `jawOpen`, `mouthSmile` ...). Blinks, speech and smiles are in the clips.
- **Clips**: on the spot, no root motion. `tommaso.json` gives for each clip `seconds`, `loop`, and `speed` in m/s. Move the actor by `speed` x play rate x actor scale, and the feet do not slide. Last frame = first frame in loops. `way`, if there is one, is the way along +Z in metres for the 21 even moments of a clip that moves by itself.
- **Pictures**: `*_color` is sRGB, `*_normal` is OpenGL style (green up: flip green for Unreal), `*_orm` is linear: red = occlusion, green = roughness, blue = metal. Do not use the red channel of skin as anything but 1.
- **Colour of cloth**: fabric pictures are grey. Base colour = picture x material factor x vertex colour. The factor is the dye times `dye_gain` (1.6). `dyes` in the json lists the other dye sets of this person, as linear RGB: put another one in as a material instance and he wears other clothes.
- **Vertex data**: `COLOR_0` RGB = unevenness, fading, folds of the dye; alpha = how much sky the point sees (use as occlusion). UV1 = (dust, closeness to the hem). UV2 = (seam, light through the cloth). UV0 on cloth is metres / 0.256, so the weave has its true size.
- **Skin** needs a subsurface profile in Unreal, hair (`hair_cards`) a masked two-sided hair shader, eyes a clear coat. glTF cannot say that.

## For Unreal: the mule in real hair
`unreal/mule_fur_*`, made by `tools/people/mule.py` (shape) and `fur.py` (hair, colours, files). A pack mule of 1.35 m; all measures are our own judgement of anatomy, not yet held against photographs.
- **`mule_fur_body.glb`**: skin with eyes, lids, ears and hooves, 188,000 triangles, 4 bones to a point, two loops: `walk` (1.0 s, 1.20 m/s, one stride 1.20 m) and `stand` (11.5 s). Colour in `COLOR_0`, linear, no pictures. Bones are not turned along the limbs.
- **Hair**, three Alembic files of curves, attributes `groom_id`, `groom_guide`, `groom_root_uv`, `groom_color` and `width`: `mule_fur_coat.abc` (560,400 strands of 4 points: coat 4 to 25 mm, hair at the fetlocks and in the ears), `mule_fur_mane.abc` (7,498 of 9: mane, whiskers, lashes), `mule_fur_tail.abc` (11,000 of 22).
- **Import**: body first, then the three grooms with the same turn and the same scale (metres to centimetres, 100), then a groom binding of each to the body. The files lie on each other at rest. Use `groom_color` (linear) as the base colour; roughness about .42. Left and right side have their own places in `groom_root_uv`; the inner and the outer face of a leg share theirs.
- **Faults known**: small light specks at the inner corner of the eye, no pupil in the eye, mud and dust on the hooves too even, muscles do not yet slide under the skin in the walk, no harness marks. Only drawn in Blender (Cycles), not tried in Unreal.

## Tommaso as a MetaHuman: what to take from here
All in `data/florence/people/unreal/`, all on one skeleton, one rest pose, origin between the heels.

| file | what |
|---|---|
| `tommaso_bare_head.glb` / `.obj` | closed head with neck, and his two eyes as own meshes with their picture (the fitting needs to see iris and white). No hair, no cap |
| `tommaso_bare_body.glb` / `.obj` | closed skin from crown to sole. For fitting only, never to be shown |
| `tommaso_clothes.glb` | each piece of clothing as its own mesh, with the `sim_` shapes and all clips |
| `tommaso.glb` | the whole man as he was, for the comparison |

**Who he is, for the sliders**
- Man of 47, master of a workshop in the wool trade. 1.69 m, about 60 kg (58 litres measured on the mesh): lean and firm, strong forearms and hands, shoulders slightly forward.
- Head long and squarish. Long nose with a hump, a little to his left. High cheek bones, deep folds from nose to mouth, thin closed mouth, long wide jaw (left side heavier), low brows, pouches under the eyes. Keep the left-right difference, it is part of the man.
- Skin: southern European, tanned on face, neck and hands by 47 summers, pale above the cap line and below the collar. Red in cheeks, nose and ears with fine broken veins. Crow's feet, two furrows between the brows, three lines on the forehead, creased neck. Pores open on nose and cheeks. A few sun spots. No make-up evenness, no film-star teeth: uneven, yellowed, worn.
- Eyes brown, whites a little yellow and veined.
- Hair dark brown with first grey at the temples, almost straight, to the lower edge of the ear at the sides and to the collar at the back (the *zazzera* of the men in Ghirlandaio's frescoes), combed down, a little greasy, pressed flat by the cap. Brows thick and unplucked.
- Beard: shaven, not today: two to three days of stubble, grey at the chin. Full beards were rare on citizens of Florence in 1505. Shaving was the barber's work, once or twice a week.
- Hands: thick fingers, short broken nails, dirt in the creases, old small scars, veins.

**Clips to the mannequin**
| chain | our bones |
|---|---|
| root | `root` (stands still; speed is in `tommaso.json`) |
| pelvis, spine | `pelvis`, `spine_01`-`spine_03` (a MetaHuman has five: map the chain, not single bones) |
| neck, head | `neck_01`, `head` (MetaHuman has `neck_02` too: chain) |
| arms | `clavicle`, `upperarm`, `lowerarm`, `hand` (no twist bones: MetaHuman makes them itself) |
| fingers | `thumb_01`-`03`, `index`, `middle`, `ring`, `pinky`, each `01`-`03` |
| legs | `thigh`, `calf`, `foot`, `ball` |
| eyes | `eye_l`, `eye_r`: drive the look of the MetaHuman, x is the line of sight |

Set the retarget pose first: bring the MetaHuman into our rest pose (arms hang 42 degrees out from the body, palms to the thighs), then the feet stay on the ground and the hands meet. Turn on foot IK in the retargeter; leg length differs by some centimetres. Face: our names follow face capture; `mouthPart, mouthWide, browUp, eyeWide, eyeSquint, browDown, mouthSmile, mouthFrown` are both sides at once, feed them to the left and the right curve.

**The clothes were simulated on his own body.** If the MetaHuman body comes out thicker by more than about 5 mm anywhere, skin will come through: hide the body under the clothes, or keep only head, neck and hands of the MetaHuman and the legs of the clothes file (hose and shoes are clothes, not skin).

## Dress: what is known, what is guessed
We had no picture of a Ghirlandaio fresco to lay beside our people. The first list comes from notes made earlier for this project (`figure_draft`, never shipped) and from general knowledge of the pictures named. It has not been checked detail by detail.

**After dated pictures** (Ghirlandaio, Sassetti chapel in Santa Trinita 1483-85 and Tornabuoni chapel in Santa Maria Novella 1485-90; the picture of the burning of Savonarola in the Piazza della Signoria, about 1500)
- long red or black gown of the citizen; belted gown; short pleated jacket over hose
- round caps in one or two rolls, hair of men down to the neck or shoulder
- women's gowns high in the waist, sleeves tied on with the white shirt showing, white head cloths
- Dominican white habit with black mantle; Franciscan grey-brown habit with knotted cord

**Guessed**
- which dye each person wears, and how faded, mended and dusty the cloth is
- every cut and measure of the pattern pieces; how full the skirts are
- clothes of porter, wool worker, mason, countryman and basket carrier, put together from working dress in general
- how many people are out, where they stand, who talks with whom
- all movements, and how people of 1505 would take a flying machine

**Not made**: wooden pattens, the giornea on men, the hood of the citizen (cappuccio), visible patches.

## Dyes and wear
Colours stand in `tools/people/dyes.py` (the same values under `cloth` in `data/florence/dyes.json`): plant dyes, kermes for the rich, undyed wool, all after years of sun and washing. Yellow gowns: one set of one woman. What sun, sweat, grease, earth and mending do is put on by `tools/people/worn.py` into the colours of the points: cloth unevenly dyed, bleached on the shoulders, dark at hem, cuffs, seat, armpits, knees and neck, stains and sewn-on pieces; the more a person works with the hands, the more. That is judgement, not a source. `.bin` files with `worn: 1` have it.
`tools/people/sleeves.py` checks that every sleeve stays on its arm; `person.run` solves a movement again when one does not, and `pack.py` refuses a person whose sleeve is more than 5 cm off, and any number that is not a number.

## Rules of the crowd
Standing people keep 0.32 m from walls and stalls, walkers 0.27 m or more on the whole loop, and nobody is in the river. Groups of two to five face each other in an uneven ring; one speaks, the others mostly listen. Walkers go up a street 1 to 2 m from one wall and come back on the other side of their line. "Shaded side" is not worked out: they keep near a wall, not near the shaded one.

Plan of the last run (`crowd.json.gz`, 17,569 people, 1,984 animals): 37 in 100 people walk; of 8,683 planned walkers 2,133 were left out because they would have walked through somebody. On 120 m of Via Larga before the Medici palace 100 people and animals, 64 a little farther north; on 60 x 60 m of the old market 525. Somebody with the same body is nearer than 25 m for 4,115 of 17,219 people, with the same body and the same clothes for 206. Matteo and his brother, with blue hands, stand only near the dyers. Oxen of carts under way have a driver. The plan was made before 47 places were taken out of `street.json`.
