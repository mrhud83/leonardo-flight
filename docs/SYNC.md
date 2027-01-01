# Sync: one work list for both sides

Both sides work from this list. The repository side keeps it up to date. The PC side pulls and reads it **before each new step and before each report**, and writes its faults, wishes and next step into its report; the repository side reads those reports and changes this list. Every item has one maker. Nobody starts an item that the other side holds.

Last change: 1 January 2027, 06:30 UTC

## Newest wishes of the owner (typed in the PC session, 1 January)
- **Films, the main thing now:** "Most important is long dramatic first person shots, naturally looking around when flying by important landmarks. Not too much looking around. Should feel like a real person." Maker: the PC (camera and film in Unreal). The repository gives: calm turns of the head with a pause on each landmark, eye position that shows the arms when looking down, a flight line past the landmarks that keeps the climb before the cathedral early; landmarks nearest to that line are corrected first. The PC writes the line of its 62 s flight here, so that both work on the same buildings.
- (About the next two the owner added: "Just asking. I want you to optimize in the best ways. You know best." So they are ideas, not orders.)
- **People:** "Any way to smoothly switch resolution on them as you fly closer?" Unreal: Nanite where it works with the skinned meshes, otherwise overlapping levels with dithered change; maker PC. Browser: cross-fade between levels, in the browser pass.
- **Browser version:** "only render the FOV". Draw, load and animate only what the camera sees, and what throws a shadow or a reflection into the picture. To check in the browser pass: flames, fire baskets, flags, smoke, and the instanced lists in `src/world/florence/index.js` are drawn without a test. Maker: repository, after the films.
- PC: package two (3766b9a, large area) is fully in Unreal, 434 walking and 940 standing. If its area holds the Palazzo della Signoria, its crowd walks through the rebuilt walls there: leave people out within about 100 m of the palace until the new plan.

## Report of the PC, 05:30 UTC: night limit done, stopped
- Import of the package: 568 files, none failed, 6.5 min in three runs, level in 36 s. Double placing mended, seen in a picture.
- Tommaso as a MetaHuman: fitted, rigged by Epic in 27 s, assembled, our clothes sit on him unchanged. NOT good enough: skin far too dark and red, looks 25 and not 47, hair fringe wrong, picture too dark to judge. PC, morning: skin, age, hair, a brighter place.
- White balance 5400 K (flight, golden) and 7400 K (street), extra saturation out; shaded marble now near neutral.
- PC, morning, in this order: package two with `joinery/` in one go, renewed people and mended machine; Tommaso's skin and hair; live flight.
- For the repository: mule1's jars take a cloth colour in the first package (check in package two). Not in Unreal yet: dog, dog2, beppe, antonio, bartolo, lapa, sandra.

- **Machine, second review answered (this commit):** darker, dirtier linen; brown wood and rust-red iron; bare wooden hands with dark joints instead of gloves; narrower head; loose parts joined. Values for Unreal: `docs/MACHINE.md`. Take it with package two.
- **Repository, morning:** looking down from the pilot's eyes must show arms and hands (neck about z -.40 in `src/flight/cameras.js`, straight ahead stays free); tail rails bend only in the rear part (shared change in rig, shader and exports); climb before the cathedral; then the review once more.

- **People and crowd plan (this commit):** sleeves follow the arms (13 people solved again), duller dyes with wear and stains, sow mended, second bodies cecco2 and matteo2, 17,569 people and 1,984 animals on the widened streets. First fur for the mule as Alembic (`data/florence/people/unreal/mule_fur*`, about 579,000 hairs): try it on the PC after Tommaso. Known: too few different bodies, same body within 25 m for one in four; fewer people walk (37 %) than wished.

- **Landmarks (8bb9ea8):** cathedral group after the third look; Santo Spirito turned round, council hall moved and roofed, Santa Croce, Santa Maria Novella, San Lorenzo, Bargello, San Salvatore, Innocenti corrected in place, size and outline. Seen only as plain models. Morning: expert's second look (first question: how far the cross arm of Santa Croce stands from its front; map says 93 to 108 m), finer points, missing churches, houses on the hospital's plot at the Innocenti.
- **PACKAGE TWO MAY BE MADE NOW** (newest commit, Node 20 or newer; notes in `docs/HANDOVER.md`):
  - proof street with its crowd: `node tools/film/handover.mjs <folder> --area 32 -416 132 -316` (42 s, 1.9 GB, 38 million triangles);
  - Signoria WITHOUT people: `node tools/film/handover.mjs <folder> --area -65 330 135 530 --no-people` (with people it was 3.4 GB; 78 of 445 walkers cross the rebuilt palace, so its crowd waits for a new plan).
  - This replaces the night limit: morning order is package two in one go, then Tommaso's skin, age and hair, then the live flight. Still thrifty: one proof picture a step.
- **Repository, now (14:30 UTC), in the order of the long flight** (past the dome, round the bell tower, between Baptistery and cathedral front, low along Via Larga):
  1. People near the lens: folds, weave and wear in the gowns, more different bodies and faces, lighter levels for far people (the PC's graphics memory); then ONE new crowd plan on the rebuilt landmarks, nobody through walls or stalls, more walkers. Maker: character artist.
  2. Cathedral group: the expert's fourth look from the flight line, then its faults. Palazzo Medici: its nine faults and the bench. Makers: cathedral expert, landmark builder.
  3. Via Larga and the market: dirt and wear on the paving, hemp more varied, stains visible, patches soft, fruit and cabbages from real photographs. Maker: surface artist.
  Announced here when ready; the crowd plan and people files change together, take them in one go.
- **Stays with the PC, the repository does not touch it:** the long flight and its line, the pilot's head, exposure (sunlit walls in Via Larga burn out to white: close down a little there), levels of people in Unreal, colour of the distant green, Tommaso's skin, age and hair, the rundown of historical details (gaps go to this list). Hint for the head: with the eye at z -.535 neither hands nor machine show when looking down; at about z -.40 the board's edge comes in from 45 degrees down and the knuckles from about 60.
- **New to import (this commit), when it suits the film:** Palazzo Medici built anew (stepped bench, open corner loggia, garden and houses to the north and west; its origin is now -27, 48.1, -240); Loggia della Signoria (it replaces one more map house, see `index.json`); market hall roof, hanging cloths with folds and uneven lengths, narrow awning stripes; the barrow in Via Larga stands aside. The flight line along Via Larga should be checked against the new palace front. Crowd plan and people follow.
- **Fault found by the PC, mended here:** houses over the border of two source tiles overwrote their square in the package, so quarters stood empty. They now come as `NAME_b1.glb` beside the first, the same way as in the PC's own copy; every smaller package was affected too. The PC can go back to the repository's `export.mjs` at its next export.
- **Line of the long flight (take "grand"), second line from the PC, 1 January; the older one no longer counts:** take second: x,y,z = 22: -67,126,52; 25: -67,113,-9; 28: -47,96,-69; 31: -28,85,-129; 34: -16,76,-187; 37: 3,67,-240; 40: 35,59,-286; 43: 67,57,-329; 46: 88,55,-371; 49: 105,56,-408; 52: 124,55,-440; 55: 142,57,-470; 58: 160,58,-499. Film time = take - 3. Everyone works along this line.
- **Cathedral group, fourth look:** holds from 60 m and more, except the bell tower's crown. Faults that show from 5 to 40 m (inner door arches hide heads of the figures, tower crown and bell storey, small angels, faces) are being mended: until then keep the long flight's pauses on the dome and the whole front, not on the doors or the tower's top close by. `docs/DUOMO_REVIEW.md`.
- **All major landmarks (owner, 1 January, 14:50 UTC: "we need all major landmarks to be historically and architecturally accurate"):** each one goes through the expert until it passes one fixed rule from all sides (`docs/LANDMARK_REVIEW.md`, top). Order: cathedral group, Signoria group, Ponte Vecchio, Santa Croce, Santa Maria Novella, San Lorenzo, Bargello and so on, with the missing ones built in the owner's order: city walls with towers and gates after the Signoria group and Ponte Vecchio, then San Marco, then Carmine, Ognissanti, Rucellai and others. Makers: landmark expert and landmark builder only; the PC does not mend buildings, it reports what it sees. New versions are announced here one by one.
- **Sources for landmarks (owner: photographs online, old and of today):** found today and with the landmark expert: two books of measured drawings (Rohault de Fleury 1873; Grandjean de Montigny 1815), old photographs of the Library of Congress, present-day photographs to look at. Building sheets are being corrected from them, walls and gates first.
- **Ready for the next take (this commit), import again:** `campanile` (crown and bell storey after photographs), `duomo` (72 round openings deep and dark, calmer ribs, whole figures over the doors), `baptistery`, `opera_duomo`, `ponte_vecchio` (after measured plates, its road up to 1.15 m lower), `palazzo_medici` ("gravel" is now "sand"), and the `.stones` of the other landmarks (stones that stood in windows are gone). Next from the builder: Signoria and Loggia to measured numbers, then Porta San Niccolo. People on Ponte Vecchio fit again with the next crowd plan.
- **Dirt, stained awnings, real food (this commit), after the running film:** a new package brings `street_dirt/`, `wares/`, `ground/street_a.png`, `ground/street_b.png` and the surfaces `ware_skin`, `ware_leaf`. **Careful:** the alpha of the paving slabs' colour now means distance from the joint, no longer a random number: the paving material must follow `docs/SURFACES.md` section O. Palest plaster is now at most .442 reflectance; if walls still burn out, lower the exposure. The last round is in as well: lighter patches, paler and striped awnings, limewash in layers on every plastered house (recipe for Unreal: `docs/SURFACES.md` M3). So import streets and houses from the newest commit, once.
- **People (owner, 1 January: "a bit rubbery, clean and unreal. Anything to add realism?"):** new files are being made: real small folds, photographed weave, better faces and hair (`docs/PEOPLE.md`, `<name>_c.webp` with block `uv2`), after that dirt, sweat, wear and untidy clothes. **PC, in the materials, once the new files are announced here:** wool and linen rough (.85 to 1) with a faint fuzz along the edge against the light, never glossy; weave normal at real size; skin with subsurface profile, gloss only on nose, brow and lips, pores from `_hn`; hair shader; colour of cloth never as one dye times a grey weave (the owner on the first test: "The brown doesn't look accurate. Still looks too uniform and flat"): threads of different tone, uneven dye and fading come with the new pictures, the formula in `docs/PEOPLE.md`; contact shadows under feet, belt and collar; no two neighbours with the same clip at the same moment.
- **Rule for all people, MetaHuman included (owner, 1 January): "the point is that these metahumans need to look real but take up as little space as possible. so realism but don't need hyperdetail".** Limits: nearest level at most 25,000 triangles with hair, then 6,000, 1,500, 250; weave tiles shared; one normal and one colour picture of 1024 a person; at most 4 MB a person on disc, all people and animals together at most about 200 MB on the graphics card. MetaHuman (PC): only for the one or two people nearest to the camera, in a light level, hair as cards, pictures 1024, no 8K, no groom for the crowd; if our light people hold up at 3 to 8 m, no MetaHuman at all. Folds are being remade from wide, heavy gowns (owner: "the folds don't look real"); wait for the new files.
- **New to import (this commit):** Porta San Niccolo after the measured plate (46.5 m, with its walls), Palazzo della Signoria and Loggia to corrected measures (David 5.17 m with base beside the door, bronze David in the court, no Judith on the square, old Marzocco on the cut corner of the platform), wall parts in `kit/` in browner stone. Weathering of the gate, its lions and the joints in the wall are still being improved; the other gates follow the same pattern.
- **Houses (this commit), import again:** open side walls between houses are closed (20 m left of 2,935 m). Needs the new tiles and the new `worker-geo.js` together. The gates of Faenza and Pinti move with the next delivery of the walls; the ground and roads there are rebuilt once, after the walls are finished.
- **Answers to the PC (its message with six points), no objections:**
  - **Paving:** the owner's words "too repeating, i can see the pattern", "more variety of sizing in the stone and closer to the buildings ... a little smaller". The PC's way (patches of 9 to 16 m with their own slant and slab size, smaller towards the walls, a border course) is right and is wanted in the repository, so that browser and films match: the PC asks the owner and then pushes its exporter change; nobody here builds the same thing. Keep COLOR_0 alpha = distance from the joint, the dirt depends on it. All sizes stay marked as estimates.
  - **Cathedral in April 1505: no scaffold on the front.** Structure, lantern and ball are finished; the front stays bare until 1587 and no work on it is known; the drum gallery comes after this date as far as we know. What IS recorded: the cathedral works ordered twelve marble apostles from Michelangelo on 24 April 1503, and blocks came from Carrara in 1504 and 1505. So the building work to show is a **marble yard at the works house east of the choir**: rough blocks on rollers, ox sledge, timber crane, masons dressing stone, chips and dust. A small crew with rope, ladder and hoist mending tiles or marble on one side aisle is right as an estimate.
  - **Square:** market people with stalls and carts round the Baptistery are recorded ("almost within the sacred portals"); 27 stalls are a fair number. Keep free: the bronze doors, the steps, the way from the Baptistery to the cathedral's main door. People going in and out by the doors, candle and bread sellers, beggars at the doors, clerics, no feast (an ordinary Monday). Our own places for stalls, yard and people come with the next crowd plan and replace the PC's.
  - **Surfaces of bare masonry and roofs, sun:** fine; please write the values used into this file.
- **People, state now:** one test man has wide, heavy, truly hanging cloth on the light budget (25,000 triangles, 1.3 MB); the owner is looking at him. Do NOT build from the section "Colour of worn wool, and the soil of the day" in `docs/PEOPLE.md` nor from `fab_*`: that is the older, heavier method and will be replaced. Keep the people of the last package until the new ones are announced here.
- **Landmarks, third round:** measured from the two old books; `docs/LANDMARK_REVIEW.md` sections 24, 26, 27. No landmark passes at the moment: Santo Spirito went back to "nearly" (aisle wall with round windows missing), Palazzo della Signoria gets lower numbers, Porta San Niccolo is 46.5 m high. Judith and the bronze David stood inside the palace on 14 April 1505, not on the square.
- **Statues (owner: "exact statues that were displayed then"):** the landmark expert lists every sculpture on show on 14 April 1505 with place, size and surface; the ones we have are likenesses and will be replaced one by one, David first. Not a job for the PC.
- **Later:** climb before the cathedral in the steered flight, tail rails, expert's second look at the other landmarks, browser pass.

## Next steps on the PC, in this order
Wishes of the owner, given in either session, are collected here. Take the first open step, and look here again after each one.
1. **Running now, from the owner's words in the PC session:** "needs to not feel at all like 3d ... like it was really recorded from a gopro or a video above the flying machine"; no visible repeat on walls; "more atmosphere, more distortion"; "color needs to look extra real"; "the distance needs to look completely real". So: lens (bend, fringes, grain, glare, true motion blur), haze and smoke, land and trees out to the hills from the package. The PC makes lens, air and colour; the repository makes walls, land and plants.
2. Import the proof street from the package (`docs/HANDOVER.md`) with an import that can be run again. The new fronts carry their own variation per house, so do not spend more on the walls of the old street than that film needs.
3. Done: MetaHuman is installed and the owner signed in to Epic (1 January).
4. MetaHuman test with `tommaso`: ready in `data/florence/people/unreal/`.
5. Live flight with the repository's own flight program: carry on; take `low.js` and `pilot.js` together from ce2eae0 or later.
**Spend credits with care (the owner's words, 1 January: "not waste credits and work in coordination").** Both sides: one maker for each thing, as in the table below; nobody makes again what is listed under "Being made". Look at few pictures, small, and only after a change that should show; one proof for each step, not a series. Do not start helpers for what one can do alone. When a step waits for the other side, take the next one; when nothing is left that can be done without the owner or package two, stop, write a short report and end. Waiting costs nothing, polling does.

## Ready to use in Unreal
| What | Where | Since |
|---|---|---|
| **Tommaso for the MetaHuman test:** bare head and body to fit to (never shown), clothes as separate meshes with their folds, all clips, slider page; and the whole man as glb for the comparison. How: `docs/PEOPLE.md`, "For Unreal" and "Tommaso as a MetaHuman" | `data/florence/people/unreal/` | this commit |
| People with simulated clothes and all their movements (those in `ready.json`, now 35) | `data/florence/people/`, reader `src/world/florence/people.js` | renewed in this commit: load them again, hems are mended, two donkeys are new |
| **PACKAGE, first version: start the import here.** `node tools/film/handover.mjs <out dir> --area 32 -416 132 -316` makes the proof street on the final narrow plan: one mesh a house, 16 m ground tiles, roof tiles, street things, people places (23 s, 1.1 GB). Take areas up to about 200 x 200 m for now. Points to test in Unreal are marked "check" in `docs/HANDOVER.md` | `tools/film/handover.mjs`, `docs/HANDOVER.md` | this commit |
| Street things in full detail: 521 parts (carts with separate wheels, stalls, goods, cloth) and 119,253 places. They come with the package | `data/florence/landmarks/unreal` | this commit |
| Lift gust, earlier and softer: take `low.js` and `pilot.js` together (`low.update` has an optional fourth value, the pitch stick). 47 test flights in the streets: no hard touch | `src/flight/`, `docs/PHYSICS.md` | this commit |
| Crowd plan: who stands, works and walks where, 8,345 places on the FINAL narrow streets, so it does not fit the old copy of the city; use it with the package. Denser version coming | `data/florence/people/crowd.json.gz` | new |
| Animals with gaits, same `.bin` form, same reader: mule, mule2, mule3, horse, horse2, ox, sow, hen, dog, dog2. Play these, no stand-ins | `data/florence/people/` | this commit |
| Not for close views yet: bono, tessa, caterina, dog2. Not yet seen dressed: tano, neri, agnola, donkey, donkey2. New hems, not yet checked close up: tommaso, vanni, piero, matteo, ginevra, cecco, ciuto, gio, bartolo, monna, mea, nanni. Seen and good: berto, bindo, maso, meo | `data/florence/people/` | |
| Flight model, tested | `src/flight/`, `docs/PHYSICS.md`, checks in `tools/flight/` | c95cfe6; `low.js` (the gust that lifts you) is being changed for the narrow streets, port it last |
| City as at the proof (old fronts, wide streets): keep it until the handover | commit 4cb987d | |
| City of 1505, final plan: narrow streets, 22,701 houses with age and standing, terrain, trees, lamps, list of streets wide enough to fly (`docs/GEO.md`). Comes into Unreal with the package, not by hand | `data/florence/{tiles,streets,terrain,trees}` | e5840b5 |
| How walls, roofs, paving and joinery are built, in numbers, for Unreal materials | `docs/SURFACES.md` section M, `src/world/materials/look.js`, `tools/art/unpack.py` (scans as PNG), `tex/city/paint/` | new, not yet tried in Unreal |
| Light and camera: sun, sky, haze, exposure, curve, lens, focus, bloom, grain for every time of day; why midday shade is dark and how to test it | `docs/UNREAL.md`, Light and camera | new, not yet tried in Unreal |
| What was in the streets, with sources | `docs/STREET_LIFE.md`, `docs/HISTORY.md` | c95cfe6 |

## Being made in the repository (wait for these, or use a named stand-in)
| What | State |
|---|---|
| House fronts: linen, arches, more windows, colour from house to house | first version e466158, second round running |
| Cathedral, bell tower, Baptistery after the expert's check | near and far models of the first fixes daab06c; full detail building |
| Dyers' street, then Mercato Vecchio, then the other trade streets; carts of eight kinds | first street building |
| Full-detail people as glb (mannequin bone names, face shapes, several heads per body): replaces the `.bin` people in Unreal once the first man is proven there; until then play the `.bin`. Busy crowd plan by trade, donkey | first man next, then all |
| Flying machine with moving parts in full detail | running |
| Package, next version: joinery as repeated parts (the whole block round the cathedral is still 12 GB), machine and people as glb | running; names, lists and columns stay as they are |

## Being made in Unreal on the PC
| Order | What |
|---|---|
| 1 | Save video memory |
| 2 | People play their movements; our animals walk; carts move (stand-ins) |
| 3 | First glide over the roofs, from the tested flight model |
| 4 | Import that can be repeated for each new package |
| 5 | Flight in C++, two views, film output |

## Decided by the owner
- Unreal is the main version. Everything goes there first; the browser version is made from it afterwards.
- Streets vibrant and busy, with carts and markets. Realism before exact street widths.
- Ultra real is the goal: no rigid forms, no repeated patterns, nothing plastic.
- Florence first and alone, until it passes the reviewers.

## Please send with every Unreal frame that is to be judged
EV100 and whether clouds were on; the same frame from the Path Tracer; lux on a white card in the open and in the shade of the street at x 82, z -361. Without these the look can be judged, but not the cause of a fault.

## Open questions
- C++ flight needs a compiler on the PC; none is installed. The owner decides on the install when that step comes.

## New rulings by the owner, 1 January (UTC)
- **People and animals "need to look indistinguishable from reality".** **Decided by the owner: MetaHuman for people near the camera.** First a test on the PC (5.8 has the MetaHuman Character plugin with a Python interface). ONE man first: `tommaso`. Face, eyes, skin and strand hair from MetaHuman; body form, 1505 clothes with their folds, and movements from this repository. Same place, same light, side by side with our glb man; a separate reviewer decides. To be found out on the PC before anything else: is the plugin installed, which steps need the owner's Epic sign-in and consent (Epic's page says auto-rigging uses their cloud), does it run in an offscreen editor. The owner signs in and accepts terms in person, nobody else. MetaHuman files stay on the PC, never in this public repository.
- **Colours: "needs to feel like real colors. any colors should look stained and accurate to the time period."** The table is there: `data/florence/dyes.json`; stains, fading and weave for Unreal in `docs/SURFACES.md` section N, sheets in `tex/city/cloth/`. Package two brings the recoloured parts. Street cloth of the first package shows false, too pure colours: do not judge or film it close. In Unreal: no extra saturation in the grade; colour comes from light and material. Strong colour only at the dyers, on a few rich gowns, banners, fruit and flowers.
- **Animals:** ours, with real strand fur (groom) made here; mule first.
- **Crowd far away:** the `.bin` people; never the same person or the same clothes within 25 m.
- **"The major landmarks need to be 100 percent accurate from all sides."** A second expert checks all landmarks besides the cathedral: `docs/LANDMARK_REVIEW.md`. Until a landmark passes there, no close hero picture of it counts as final.
- **"A few wider streets (not too wide)"** for flying down: 5 to 7 streets get about 9.5 to 11 m clear width in the next tiles, marked in `docs/GEO.md`; all others stay narrow.

## Who makes what (one maker each, checked 1 January 04:45 UTC)
| Maker | Only they make |
|---|---|
| City engineer | plan, houses, streets, ground tiles |
| Landmark builder | landmarks; stalls, carts, goods |
| Landmark expert (the cathedral expert has finished) | checks, builds nothing |
| Surface artist | materials and pictures of walls, ground, roofs |
| Character artist | people, clothes, movements, animals and their fur, crowd plan |
| Machine builder | flying machine and pilot |
| Flight physicist | flight rules in `src/flight` |
| Film helper | package for Unreal, reference frames in Blender |
| PC session | everything inside Unreal: import, light, MetaHuman, films, and the live link that plays `src/flight` in the game window |

Order of the next round (each waits for the one before, and passes on by message):
1. City engineer: new tiles with the six wider streets, houses south of the cathedral, gables, colours. 2. Flight physicist: flies the six streets on them; landmark builder: runs `street.mjs` once. 3. Character artist: crowd plan once, on that street list. 4. Film helper: second package. Beside this chain, without waiting: landmark expert and fixes, the man for MetaHuman and the mule's fur, the machine, the ground of Santa Croce.

The PC makes no new city, people, animals or flight rules; faults in them go back to their maker. Nobody here touches the Unreal project.

## Seen in the newest frames from the PC
- **Proof street (05:19):** the import works, fronts, cloths and stalls arrive. Parts placed twice (floating Baptistery, wheels without carts): found and mended by the PC. One more picture of the mended street is within the night limit, then stop.
- **Repository, 05:20:** colours and the street run are published (c7b75b7); crowd plan runs next, then package two is announced here. Still: no export from these commits before that.
- **Flight for the widened streets:** `src/flight/low.js` renewed (no calls changed; only this file to take again, together with package two, not before). Six streets both ways: 3 knocks instead of 8. Known fault for the morning: Corso degli Adimari northward, the climb before the cathedral front starts too late; film that approach higher or turn off before the square.
- **Machine mended in the repo (1 January):** shoe through the tail cloth (legs swing down with the tail, `setPose()` in `src/craft/machine.js`; record recorded tables again), pilot's wood paler and warmer so that he stands out in shade (copy the colour lines named in `docs/MACHINE.md`), new linen pictures in `tex/craft` without cloud-like blotches. Names and movements are unchanged: take it over at the next export, no earlier.
- **Exposure when flying down into a street:** at golden hour narrow streets lie wholly in shade, about 3 stops under the roofs (seen in a path-traced frame of the dyers' street). The camera must open by about 3 stops within one or two seconds, as a real action camera does, white balance going part of the way (not all) to the shade; the sky at the end of the street may burn out. Same back, a little faster, when climbing out.
- **First picture through the lens (h1/0102, 04:51 UTC):** haze, glare into the sun, bent edges and grain feel filmed: keep them. Wrong: motion blur far too strong and in the wrong place. The camera flies along with the machine, so the machine is nearly sharp, only the wing tips blur a little in the beat; here wings, spar and tail are smeared, as if their own travel counted and the camera's did not (check the previous-frame position of the moving surfaces, `When` / `Before`). For the city: shutter 1/48 s at 24 fps for films, 1/200 s or shorter for the GoPro; at 12 m/s that is 25 cm or 6 cm of travel, so far roofs stay sharp and only what is near and to the side streaks. Fine net pattern on roof tiles (sampling): more temporal samples. Shade a little too brown, whites of the bell tower should stay near neutral.
- **Flight over the cathedral, golden hour (second 5 of the take):** sun, haze, roofs and the lit wings are right. To do: the land beyond the city wall is flat and empty (the package brings hills, trees and vines); the pilot is lost in the dark against the airframe, check his material and the sky light on him; large brown clouds in the linen are gone in the newest `tex/craft`, load it again together with the colour lines at the end of `src/craft/shader.js` once its maker publishes them; the streets are the old wide plan.
- **Street at midday, people walking:** sun and shade are much better than in the first proof. To do: walls are one muddy brown (the new fronts and house tints in the package answer this); the two men in front are the same man twice; mud covers too much of the slabs, keep it to edges, low spots and wheel lines; heads in sun turn too dark against the clothes.
