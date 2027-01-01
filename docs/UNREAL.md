# Unreal version: brief for a session on the Windows PC

Goal: a downloadable app in which you fly Leonardo da Vinci's machine over Florence on 14 April 1505, as real as a photograph. The machine for it: Windows, NVIDIA RTX card with 16 GB (12 GB should still work for others). This file is all a new session needs to begin. The browser version and the Blender films go on in their own folders; do not change those.

## Decision, 1 January 2027: Unreal is the main version
The owner has seen the proof and chosen Unreal as the main version, for the recorded films and for the app. The browser version stays as the lighter one for the web, Blender for a few hero frames. The proof section below is done; this is the order now:

1. **Life that moves.** People walk, carry, bargain and turn their heads; animals and carts move; faces and dress vary. The owner's words for the streets: "Make it vibrant and busy", "Carts, markets etc". Aim on a working Monday: 25 to 40 people in view per 50 m of trade street, 250 to 400 in the Mercato Vecchio, back lanes calm. Plant-dye colours, worn, no neon.
2. **A newer city, brought in by one command.** House fronts (hardly any outside shutters, oiled linen, brick arches), narrower streets of 1505, corrected cathedral, carts, market stalls and people are still changing here. Make the import repeatable from a given commit, so that a new copy replaces the old one without hand work. `docs/HANDOVER.md` will say which commit is ready and what is in it; until it exists, go on with the copy you have.
3. **The flight.** The machine, its two views and the tested physics (see The flight, below). This is what the whole thing is for, so do not leave it to the end: a first glide over the roofs early, in plain materials if need be.
4. **Film output.** Movie Render Queue, 24 fps, 2560 and 3840 wide, highest light quality, warm-up frames, fine grain added last. Time one 6 second shot and report seconds per frame; compare one frame with the Path Tracer.
5. **The whole city** inside the walls, streamed, then river, banks and countryside.

Known faults of the proof: shade at midday too dark (target 0.04 to 0.07 of a sunlit wall, but still readable, warm bounce), default clouds, older walls beyond about 115 m, 15 different people only, smoke a little too solid near by.
Memory: under 13 GB for the main setting on the 16 GB card, a lower setting for 10 GB, unless the owner has set another limit on that PC.
Nothing striped, painted or hung needs a guess there: `docs/STREET_LIFE.md` and `docs/HISTORY.md` mark what has a source [S] and what is an estimate [E].

## Who does what, so that nothing is made twice
`docs/SYNC.md` is the one work list for both sides. Pull and read it before each new step and before each report.

- **This repository makes the content:** city plan, terrain, house fronts, landmarks, street things, carts, stalls, people, animals and all their movements, the machine with its moving parts, physics numbers, light and camera numbers, history.
- **The Unreal project on the PC makes the version you fly and film:** import, materials set up from our maps and rules, Lumen and Nanite settings, crowd placement and playback, wind on cloth, the C++ flight, cameras, streaming, film output, the app.
- **Found a fault in the content?** Do not rebuild it there. Note it in the closing report of the session: what, where, a picture. It is fixed here and comes with the next handover. A quick stand-in is fine when it unblocks work, if it is named as one.
- **Movements of people exist already:** every `data/florence/people/*.bin` holds the walk, talk, look up, point and more with simulated clothes (`docs/PEOPLE.md`; reader in `src/world/florence/people.js`). Play these. Animals and carts: a simple moving stand-in is enough, the made ones are on their way.
- **Flight:** ported there, from `src/flight/`. Nobody here writes a second one.

## The proof (done)
One view, one street, one roofscape. Only when its frames clearly beat the present engine side by side does the rest move over.

1. Look at what is installed: Unreal Engine version, graphics driver, free disk (150 GB wanted), Git, Node 20 or newer, Blender 5.x, Visual Studio with the C++ game workload. Report what is missing before installing anything; the owner decides on installs.
2. Clone this repository next to the Unreal project, not inside it. Keep the Unreal project out of this repository at first (size).
3. Bring over the block round the Duomo, about 700 x 900 m: `node tools/light/export.mjs florence <out dir> -250 -650 450 250 900` writes the city as plain triangles (layout in the last lines of that file). `tools/film/` is getting a better export with UVs, openings and materials: use it as soon as it is in.
4. Set up: Nanite on all solid meshes, Lumen with hardware ray tracing (hit lighting for finals), virtual shadow maps, sky atmosphere with the sun of the real date and place (43.773 N, 11.256 E, 14 April 1505 Julian = 24 April Gregorian), TSR, 24 fps target at 2560 x 1440. Watch video memory: stay under 13 GB on a 16 GB card, and keep a setting for 10 GB.
5. Shoot the same views as the present engine and compare:
   - the dome: camera x -17.5, y 131.5, z 34.5, 25 mm lens on 36 mm, looking at 90, 96, 78, golden hour and midday
   - the street: x 82, z -361, 5 m above the paving, heading 213 degrees

## Coordinates
Here: metres, x east, y up, z south, origin at the Duomo, heading 0 north and clockwise. Unreal: centimetres, z up, left-handed. With Unreal x = east and y = south: (x, y, z) here becomes (100 x, 100 z, 100 y). That swaps two axes and so mirrors nothing in the world but turns triangle winding: check that faces point outwards and that the Arno lies south of the Duomo.

## What must look right
- Roofs: real separate tiles near (instances, each a little turned, broken, slipped, its own clay tone), Nanite all the way out. No stripes, no even orange.
- Walls: plaster and stone from the CC0 scans in `tex/`, damage with depth, windows with real recess, shutters, sills.
- Paving: large irregular slabs laid diagonally to the street, tight joints, a border course along the walls, dust and straw. The diagonal is taken from today's lanes; how it was in 1505 is not documented as far as we found.
- Light: deep shade that can still be read, warm bounce in the streets, haze as real air. Glare, a little bloom, fine grain: a little.
- Measured from photographs, linear: sunlit roof R:G:B 2.2:1:0.6 at noon and 1.8:1:0.47 at golden hour, roof 0.30 to 0.35 as bright as a sunlit white wall, shade 0.04 to 0.07 of a sunlit wall.
- People: adults of 1505, clothed. No cars, no modern things.

## What we learned elsewhere, 31 December
- The same geo.bin path traced in Blender Cycles (sun disc 0.53 degrees, elevation 9, azimuth 277 for golden hour, sun about 80 times the sky fill, colour 1 / 0.66 / 0.36, haze length about 19 km) already gives believable light with crude materials. If Lumen looks flatter than that, look for the fault in exposure and sky strength before touching materials. The Path Tracer in Unreal is the fair check.
- Pietraforte paving: too dark reads as asphalt, joints along the street read as floorboards. Albedo about 0.24 to 0.32, warm grey-brown.
- Even ridge lines, even orange and rows of equal tiles betray a roof first. Tone must change from tile to tile and from house to house.
- `src/world/worker-geo.js` `buildBatch(records, detail, ...)` holds far more than the flat export: per-house seed, style, age, facades, rafters. `src/world/materials/roofchain.js` and `rooftiles.js` hold real tile shapes to use as Nanite instances.
- The city plan changed in commit 082f530 (gardens, woods, new roofs): export from there or later.
- Full detail landmark models (`data/florence/landmarks/cine`) are still being rebuilt; the Duomo with its true flat tiles comes last.

## The flight
Do not write new physics by feel. `docs/PHYSICS.md` and `src/flight/` hold the tested model: wing sections, bending spars, cloth, gusts, the gust that turns you at the city's edge, the last-moment lift in streets, the knock against walls. Port it as C++ with the same numbers and check it against `tools/flight/*.mjs`: trimmed glide 12 m/s, sink 1.42 m/s, 118 kg, span 6.56 m. Two views: the pilot's own eyes (wide, arms visible, look all round) and straight behind and above. Calm air with occasional gusts, a slow heavy wing beat.

## Rules
- Only our own work and CC0 material in anything that ships. Bought or editorial models of the machine are never opened, copied, traced or measured. Assets from a store need their licence checked for this use, and written down, first.
- Reference photographs are for looking only.
- No personal names, no secrets, no machine paths in this repository.
- Never report an improvement that was not seen in a frame. Say what was measured and what is assumed.
