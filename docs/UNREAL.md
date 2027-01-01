# Unreal version: brief for a session on the Windows PC

Goal: a downloadable app in which you fly Leonardo da Vinci's machine over Florence on 14 April 1505, as real as a photograph. The machine for it: Windows, NVIDIA RTX card with 16 GB (12 GB should still work for others). This file is all a new session needs to begin. The browser version and the Blender films go on in their own folders; do not change those.

## Decision, 1 January 2027: Unreal is the main version
The owner has seen the proof and chosen Unreal as the main version, for the recorded films and for the app. The browser version stays as the lighter one for the web, Blender for a few hero frames. The proof section below is done; this is the order now:

1. **Life that moves.** People walk, carry, bargain and turn their heads; animals and carts move; faces and dress vary. The owner's words for the streets: "Make it vibrant and busy", "Carts, markets etc". Aim on a working Monday: 25 to 40 people in view per 50 m of trade street, 250 to 400 in the Mercato Vecchio, back lanes calm. Plant-dye colours, worn, no neon.
2. **A newer city, brought in by one command.** House fronts (hardly any outside shutters, oiled linen, brick arches), narrower streets of 1505, corrected cathedral, carts, market stalls and people are still changing here. Make the import repeatable from a given commit, so that a new copy replaces the old one without hand work. `docs/HANDOVER.md` will say which commit is ready and what is in it; until it exists, go on with the copy you have.
3. **The flight.** The machine, its two views and the tested physics (see The flight, below). This is what the whole thing is for, so do not leave it to the end: a first glide over the roofs early, in plain materials if need be.
4. **Film output.** Movie Render Queue, 24 fps, 2560 and 3840 wide, highest light quality, warm-up frames, fine grain added last. Time one 6 second shot and report seconds per frame; compare one frame with the Path Tracer.
5. **The whole city** inside the walls, streamed, then river, banks and countryside.

Known faults of the proof: shade at midday too dark (target at midday 0.10 to 0.15 of a sunlit wall, see Light and camera; warm bounce), default clouds, older walls beyond about 115 m, 15 different people only, smoke a little too solid near by.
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
- Measured from photographs, linear: sunlit roof R:G:B 2.2:1:0.6 at noon and 1.8:1:0.47 at golden hour, roof 0.30 to 0.35 as bright as a sunlit white wall, shade of a sunlit wall: 0.04 to 0.07 at golden hour, 0.10 to 0.15 at midday (the midday value comes from our path traced light).
- People: adults of 1505, clothed. No cars, no modern things.

## What we learned elsewhere, 31 December
- The same geo.bin path traced in Blender Cycles (sun disc 0.53 degrees, elevation 9, azimuth 277 for golden hour, sun about 80 times the sky fill, colour 1 / 0.66 / 0.36, haze length about 19 km) already gives believable light with crude materials. If Lumen looks flatter than that, look for the fault in exposure and sky strength before touching materials. The Path Tracer in Unreal is the fair check.
- Pietraforte paving: too dark reads as asphalt, joints along the street read as floorboards. Albedo about 0.24 to 0.32, warm grey-brown.
- Even ridge lines, even orange and rows of equal tiles betray a roof first. Tone must change from tile to tile and from house to house.
- `src/world/worker-geo.js` `buildBatch(records, detail, ...)` holds far more than the flat export: per-house seed, style, age, facades, rafters. `src/world/materials/roofchain.js` and `rooftiles.js` hold real tile shapes to use as Nanite instances.
- The city plan changed in commit 082f530 (gardens, woods, new roofs): export from there or later.
- Full detail landmark models (`data/florence/landmarks/cine`) are still being rebuilt; the Duomo with its true flat tiles comes last.

## Light and camera
Numbers from the browser renderer and its path traced light, turned into physical units. Where they come from:
- [C] computed from `src/render/sky.js` (its sun above the air taken as 133 klx) for 24 April 1505 Gregorian, 43.773 N;
- [B] read from the path traced light bake in the street at x 82, z -361, walls and paving as on 31 December (wider street than now planned, paving albedo 0.15);
- [P] from photographs, as listed under What must look right;
- [E] estimate by eye.

**Names of settings.** Epic's site is blocked for the session that wrote this. Names were checked only through a search of dev.epicgames.com, which gave pages for the current version or for 5.0 to 5.4, hardly any marked 5.8. Names marked (?) come from memory. Look each one up in the editor before you rely on it.

### Sun, sky and air
One Directional Light with Atmosphere Sun Light on, one Sky Atmosphere, one Sky Light with Real Time Capture on, intensity 1. Set the light to **133,000 lux, sun above the air**, source angle 0.53 degrees, colour white (1, 0.965, 0.92 if it looks cold) and leave it alone all day: with a Sky Atmosphere the intensity counts above the air, and the air dims and reddens it. Epic's page names 120,000 lux for a sun at the zenith; either is fine, but then scale every lux below by 0.9. The height of the sun makes the time of day, never the intensity.

| time | sun height | azimuth from north | sun on a card facing it | its colour R:G:B | whole sky on flat ground | its colour | both on flat ground |
|---|---|---|---|---|---|---|---|
| dawn | 2.0° | 74° | 4.2 klx | 3.3 : 1 : 0.08 | 2.1 klx | 1.03 : 1 : 1.22 | 2.2 klx |
| morning | 26° | 98° | 88 klx | 1.18 : 1 : 0.73 | 12 klx | 0.85 : 1 : 1.36 | 51 klx |
| midday | 59° | 187° | 110 klx | 1.11 : 1 : 0.84 | 17 klx | 0.87 : 1 : 1.34 | 111 klx |
| golden | 7.0° | 281° | 42 klx | 1.58 : 1 : 0.40 | 5.8 klx | 0.95 : 1 : 1.19 | 11 klx |
| dusk | -3.4° | 291° | 0 | | 0.12 klx | 1.05 : 1 : 1.81 | 0.12 klx |

All [C], with few clouds. Night: our browser night is brightened about a thousand times. In real units use a second Directional Light as the moon (Atmosphere Sun Light Index 1), about 0.2 lux on a card facing it, height 34°, azimuth 158° [E], and the exposure below. Flames: oil lamp 1 to 2 candela, pine basket 50 to 200 candela, 1800 to 2000 K [E].
The older note above, sun 80 times the sky, is a Blender setting and not this ratio. In lux a facing card gets about 7 times more from the sun than flat ground gets from the sky, at midday and at golden hour alike.

**Haze.** Sky Atmosphere, Mie values per kilometre (the default in Epic's Fortnite reference is 0.003996 scattering and 0.000444 absorption, clearer than an Italian spring day). Mie Exponential Distribution 1.2, Mie Anisotropy 0.8, Rayleigh and ozone at their defaults.

| | Mie scattering | Mie absorption | light left from 300 m | 1 km | 5 km | 20 km |
|---|---|---|---|---|---|---|
| dawn, dusk | 0.0465 | 0.0035 | 0.97 | 0.87 | 0.40 | 0.02 |
| morning | 0.0437 | 0.0033 | 0.98 | 0.91 | 0.58 | 0.10 |
| midday | 0.0298 | 0.0022 | 0.98 | 0.94 | 0.71 | 0.24 |
| golden | 0.0242 | 0.0018 | 0.98 | 0.93 | 0.65 | 0.16 |

The last four columns are the target for everything together, green light, looking level from 50 m. They contain a thin valley haze: extinction at the river 0.027 per km at midday, 0.054 in the morning and at golden hour, 0.135 at dawn and dusk, falling to a third 115 m higher up. Make that with Exponential Height Fog, its own colours black, so that the sky colours it (project setting Support Sky Atmosphere Affecting Height Fog). Do not trust a formula for Fog Density: put a black board at 1 km and at 5 km and turn density until the board matches the table. At dawn add ground mist 13 m thick, 3.4 per km, over the river only. **Within a street there must be no visible haze:** 2 % at 300 m. If the end of a lane looks washed out, the fault is fog, bloom or exposure, not weather.
Clouds: cover 0.15 to 0.3, spring cumulus with flat bases. Take the default clouds out for every light measurement: a cloud in front of the sun costs more than any setting here.

### Exposure
Manual for films and for comparing (Metering Mode: Manual, or Min EV100 = Max EV100). EV100 such that a luminance of 2^EV100 cd/m² becomes 1.0 in linear scene colour; that is how I remember Unreal 5 (r.EyeAdaptation.LensAttenuation 0.78 (?)). If a card of known luminance says otherwise, shift all values together by 0.26.

| | dawn | morning | midday | golden | dusk | night, real units |
|---|---|---|---|---|---|---|
| EV100 | 9.8 | 13.4 | 13.3 | 12.1 | 5.5 | about -3.3 |
| white balance: Temp | 5000 | 5600 | 6100 | 5200 | 5700 | 4800 |
| extra gain on blue / green | 1.10 / 1 | 1 / 1 | 1.07 / 1 | 1.10 / 1 | 0.90 / 1.10 | 1 / 0.965 |

Midday at 13.3 is about a stop and a half more open than the sunny-16 rule: exposed for the street, not for the sunlit wall. For the app: auto exposure between these limits, at most 1.9 stops more open inside a shaded lane with a low sun, nothing at midday; 1.1 s to open, 0.9 s to close.

### Film curve
Unreal's own film curve is close enough to start with: its default, shifted for the best fit, differs from ours by 0.024 rms of the display range. So **the curve is not why the shade is dark**. Closer, if wanted (fitted here to Unreal's formula as I remember it, not tried in Unreal):

| | Slope | Toe | Shoulder | Black clip | White clip | EV100 |
|---|---|---|---|---|---|---|
| midday | 1.00 | 0.45 | 0.49 | 0 | 0.04 | +0.18 |
| golden | 1.00 | 0.40 | 0.49 | 0 | 0.00 | +0.16 |

Our curve as points, for grey: stops from 0.18 in exposed linear, then linear display value.

| stops | -6 | -5 | -4 | -3 | -2 | -1 | 0 | +1 | +2 | +3 | +4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| midday | .0026 | .0029 | .0039 | .0072 | .0177 | .0512 | .147 | .363 | .658 | .875 | .958 |
| golden | .0027 | .0031 | .0045 | .0086 | .0210 | .0574 | .154 | .359 | .637 | .853 | .943 |

Dark parts keep 90 to 95 % of their colour. Saturation stays at 1: if the street looks grey, look for missing bounce first.

### Lens, focus, film
Cine Camera, sensor 36 mm wide, 24 fps, shutter 180 degrees (motion blur 0.5). Changing the f-stop there does not change the exposure.
- **Outside shots:** 27 to 50 mm, f/8 over roofs, f/5.6 in streets, f/4 on the machine itself, f/13 for the view from behind. Focus by distance in metres, set by hand in the shot; changes take half a second or more.
- **Pilot's eyes:** 118 degrees across, with bent edges like an action camera, not stretched ones. Panini projection (r.LensDistortion.Panini.D) or a lens distortion map; compare the edges with the browser view.
- **Focus of the pilot's eyes follows the look.** Opening 4 mm wide (that is focal length divided by f-stop). Looking out: focus 60 m and beyond, wood and hands soft. Looking at hands, bar or wing: focus there, city soft. Time to refocus 0.13 s constant. Largest blur disc radius: 5.6 % of the picture height. Near clip 1 cm or less, so that nothing of the machine is cut.
- **Bloom:** Convolution for films. Only what is clearly brighter than a sunlit white wall may glow; the amount is about 7 % of that excess. A sunlit wall against dark must have no halo.
- **Glare:** only with the sun in the picture or just outside it and not hidden. Veil in cd/m² = lux of the sun at the lens x 1.25 / (angle² + 38), angle in degrees. At golden hour that is 1400 at the sun, 410 at 10 degrees off, 150 at 20. [E]
- **Grain:** last, after the resize to the final size. Spread about 1.1 % of the display range in the middle tones (3 steps of 255), a third of that in the deepest shade, almost none in the light; grain size 1 and 2 pixels at 1000 rows, growing with the picture. New every frame.
- **Vignette** 0.18 for films, 0.32 for the pilot's eyes: loss of light in the corner, and nothing in the middle. Colour fringe: barely visible, corners only. The owner's word for all of these is "a little".

### What the light must measure
Measure in **lux on a white card or luminance of a plain grey cube**, clouds off, before looking at materials. Street at x 82, z -361, indirect light only, no direct sun:

| | midday | golden | morning |
|---|---|---|---|
| shaded wall, 1 m up | 9 to 14 klx | 0.7 to 1.1 klx | 2.6 to 4.8 klx |
| shaded wall, 8 m up | 8 to 12 klx | 1.2 to 2.0 klx | 4.3 to 9.9 klx |
| shaded paving | 10 to 12 klx | 2.0 to 2.2 klx | 6 to 8 klx |
| colour in the shade at 1 m, wall | 1.2 : 1 : 0.75 | 1.1 : 1 : 1.05 | 1.2 : 1 : 0.9 |

All [B]. The shade at midday is *warm*, because most of it comes off sunlit paving and walls. A neutral or blue wall foot at midday means that bounce is missing. Narrower streets and another paving change these numbers; a path traced frame then takes their place.

What that gives after exposure and curve, for plain surfaces:

| | luminance | display, 0 to 255 |
|---|---|---|
| midday, sunlit white plaster (albedo 0.52) | 11,000 cd/m² | 231 |
| midday, the same plaster in the shade | 1,500 | 92 |
| midday, sunlit paving (0.24) | 8,000 | 216 |
| midday, shaded paving | 840 | 59 |
| golden, sunlit white plaster | 6,300 | 238 |
| golden, the same plaster in the shade, 8 m up and at the foot | 310 and 170 | 58 and 35 |

**The target "shade 0.04 to 0.07 of a sunlit wall" needs care.** For the same plaster in both, this light gives 0.13 at midday and 0.02 to 0.05 at golden hour, in display values. So 0.04 to 0.07 fits low sun, or darker stone in the shade. For midday use 0.10 to 0.15 on equal plaster.

### Midday shade too dark: causes, likeliest first
None of this was seen in Unreal. The order is a judgement from how the city was exported and how Lumen works.

**First, one test that halves the list.** Render the same frame in the Path Tracer, same exposure, clouds off.
- Shade is right there: Lumen or doubled occlusion is at fault, causes 1, 5, 6 and 7.
- Shade is dark there too: causes 2, 3 and 4.

1. **House blocks merged into big meshes.** Lumen stores the light of each mesh on flat cards, 12 a mesh by default and, by a tutorial on Epic's site, 32 at most. A surface without a card bounces nothing. A city block as one mesh has thousands of walls and a handful of cards, so the sunlit walls and paving opposite give no light back. Check: view mode Lumen Surface Cache; pink marks what has no cards. Cure: one mesh per house, walls apart from roof, paving in tiles of 10 to 20 m; Max Lumen Mesh Cards up where pink remains. For films, hit lighting instead of the surface cache.
2. **Ground and walls too dark in the material.** At midday nearly all shade light comes off the paving: half the albedo, half the light. Check view mode Base Colour: paving 0.24 to 0.32 linear (sRGB 134 to 153), white plaster 0.50 to 0.56, ochre 0.32, pietraforte 0.24. Usual faults: a colour map read as sRGB and then multiplied by vertex colour or dirt, or a data map read as colour.
3. **Sky Light missing, stale or blocked.** Real Time Capture on, intensity 1, Affects World on. Take the sun out: flat open ground must show 17 klx. Lower Hemisphere Is Solid Color with black is right for a city with real ground.
4. **Exposure set by the sunlit paving.** Auto exposure closes down by 1 to 2 stops in a lane half in sun. Check with manual EV100 13.3. Local Exposure: 0.8 for highlights and shadows is the engine's default by Epic's list of variables; set both to 1 while comparing.
5. **Shade counted twice.** Occlusion in the texture, plus occlusion in the material, plus Lumen's own. Set Ambient Occlusion of all materials to 1 and compare; keep only what is finer than about 5 cm.
6. **Rays that hit the wrong thing.** Triangles facing inwards after the change of axes, single-sided walls without thickness, or the coarse Nanite fallback mesh that hardware rays hit instead of the real one. Check view modes Geometry Normals and Nanite fallback, set the fallback error lower for house walls.
7. **Lumen cut short.** Raise Lumen Scene Detail, Final Gather Quality to 2 to 4 and Max Trace Distance to 200 m or more; films only if the app cannot pay for it.

Do not cure it with Diffuse Color Boost, Skylight Leaking, a second light or lifted blacks. They make the shade grey instead of warm, and hide the cause.

### Order of work
Grey cubes and a white card in the open: the lux table. Then the card in the street: the shade table. Then the Path Tracer frame beside the Lumen frame. Only then materials, curve, bloom and grain. Give the measured number beside each target.

### Left open in the browser version, 1 January 2027
Stopped so that everything goes to Unreal. Open, in case the browser gets its turn again:
- `src/render` holds changes that are not published. They pass the syntax check, but **nobody has seen them in a picture**: more colour in the shade at midday and golden hour and a greener, harder dusk (`look.js`); less bounce in reveals and more in shut lanes where no bake exists (`common.glsl.js`); a wider first shadow map in low flight, so that shadows of walkers keep up (`shadows.js`). The picture run for them crashed, probably for lack of memory. The brick buffer (`light.js`), the lamps and the night sky did run and were seen, in software rendering only. First step later: one street at midday and golden hour, dusk from the bell tower.
- Stops at first sight of a new part of town: 84 to 131 MB of mesh data goes to the card in a single picture (seen with `engine.probe`). Loading has to be portioned there. The new buffer for the light bricks has not been timed on a graphics card.
- Some shaders are still built late: grass and wood_grey at first sight of the river (a first fix did not help), litter-dung and its shadow, glass_dark, tile_flat_field, cloth_awning, wood_shutter_brown.
- Not checked after the last changes: quality levels low, medium, ultra and max; films giving the same pixels twice; log depth; the grown crowd against its budget.
- The light bake in use has the old walls. The houses changed on 1 January in practically every square inside the walls, and wall colours outside, so all 39 squares must be baked again, once the north side of the cathedral square is done too (`tools/light/run.mjs florence --fresh`; the outer 33 took 29 minutes with one thread).

## The flight
Do not write new physics by feel. `docs/PHYSICS.md` and `src/flight/` hold the tested model: wing sections, bending spars, cloth, gusts, the gust that turns you at the city's edge, the last-moment lift in streets, the knock against walls. Port it as C++ with the same numbers and check it against `tools/flight/*.mjs`: trimmed glide 12 m/s, sink 1.42 m/s, 118 kg, span 6.56 m. Two views: the pilot's own eyes (wide, arms visible, look all round) and straight behind and above. Calm air with occasional gusts, a slow heavy wing beat.

## Rules
- Only our own work and CC0 material in anything that ships. Bought or editorial models of the machine are never opened, copied, traced or measured. Assets from a store need their licence checked for this use, and written down, first.
- Reference photographs are for looking only.
- No personal names, no secrets, no machine paths in this repository.
- Never report an improvement that was not seen in a frame. Say what was measured and what is assumed.
