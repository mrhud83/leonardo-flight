# Ultra real (owner, 31 Dec)
> "ultra real is the goal. textures and people especially. no rigid forms, no patterns, use every 3d trick you can."

This is the test for every recorded frame. A reviewer pauses any frame at 3840 px and looks for the three things below. One clear find fails the shot.

## 1. No rigid forms
Nothing made by hand in 1505 is straight, flat, square or repeated.
- Buildings: ridges sag 5 to 20 cm between trusses, eaves wave, walls lean and bulge 1 to 6 cm, corners are worn round and chipped, openings are out of square by 1 to 3 degrees, sills dip where they are used. Real vertices, not only normal maps, wherever the lens can see an outline.
- Roof tiles: each tile has its own shift, turn, tilt, colour and height near the camera; slipped, broken and patched tiles; mortar at ridges; moss on the north side.
- Stone: each block has its own outline, depth, tooling and colour; courses vary in height; joints open and close.
- Wood warps, twists, splits and wears where hands touch it. Rope and cloth hang by weight, never as arcs of a circle.
- Streets and squares: slabs settle, ruts, puddle hollows, dirt built up along walls.
- Plants: no two alike in view, leaves in clumps with gaps, bent by one wind.

## 2. No patterns
- No visible repeat at any distance. Combine: by-example blending of random patches (histogram-preserving, or hex grid), two scans at unrelated scales, random turn and offset for each element, and large painted variation (2 to 30 m) driven by cause: rain, sun side, soot, damp, feet, repairs.
- Dirt has a reason: streaks start at a sill, hook or gutter; damp climbs from the ground; soot sits above chimneys; walls are paler where sun and rain reach.
- Copies (houses, trees, people, boats, stalls) differ in shape, not only in colour. No two equal copies in one frame.
- Spacing is never even: windows, chimneys, stalls, people and trees stand in groups with gaps.
- No noise that looks like computer noise: no even speckle, no blobs of one size.

## 3. Tricks to use in `cine`
- Real displacement: fine meshes baked from height scans, or relief ray-marching with self-shadow and corrected silhouettes, for stone, tiles, plaster edges, brick and paving near the lens.
- Baked from Blender (`import bpy`, 5.3.1, works in this container): cloth simulation, sculpted wear, ambient occlusion, bent normals, curvature and thickness maps, bounce light. Cook it offline, show it in the shot.
- Light: soft sun shadow that widens with distance, contact shadows, bounce colour from sunlit walls into shaded streets, light passing through cloth, leaves, ears and fingers.
- Materials: subsurface light for skin, wax and marble; sheen for wool and velvet; two-layer gloss for wet stone, varnish and glazed tiles; specular anti-aliasing so that highlights never sparkle.
- Lens: depth of field, true shutter blur, slight halation and falloff. Never use it to hide a weak model.
- Fill the frame at every size: big shape, medium parts, small damage, fine grain.

## How to check your own work
Render the element at the largest size it has in a shot, put it next to a reference photo at the same size, and look for what gives it away. Fix that first. Then look at a 3 x 3 field of copies for repeats, and at its outline against the sky for straight lines.

## Nothing may look like plastic (owner, latest word)
"It cannot look plastic, you need to have real landscape, real textures on the walls, real lighting. You can bake, compress later. I'd rather the resolution in the browser is a little fuzzy than crystal clear and the textures look completely fake."

What follows from it, in this order of weight:
1. **Real beats sharp.** When the graphics budget runs out, lower the picture resolution first. Never replace a photographed surface or baked light with a cheap formula to keep pixels.
2. **Photographs first.** Every surface seen from the machine starts from scanned or photographed material at true size. Noise formulas may only choose between, tint and wear photographed layers; they never draw the surface.
3. **Bake what stands still.** Light that bounced off roofs, streets and hills, and the shade of the sky between houses, are computed offline with a path tracer for each time of day and stored. Only the sun's own shadow, the machine, water, people and cloth are lit live.
4. **Size later.** While we work, files may be as large as they need. Compressing for the browser is a separate last step, checked side by side against the full version.
5. **Signs of plastic, each one a fault:** the same shine everywhere; no dust on ledges and sills; edges without wear; colour too clean and too strong; dark gaps that are black instead of filled with bounced light; plants and hills of one green; light with one colour in sun and shade.
6. **Proof.** A frame passes only beside a photograph of the same kind of place in the same light, at the same size.

## What it feels like up there (owner's words: "the subtle movement of wind", "mostly smooth with occasional gusts", "we don't need specks. birds perhaps")
1. **Smooth is the rule.** Between gusts the machine is almost still: load within 5 % of normal, bank wandering a fraction of a degree. Nothing trembles by itself.
2. **A gust is an event.** About every 25 to 40 seconds one front crosses the city: it swells for a second, lifts and tilts the machine, lets it sink a little and is gone. Air in the ears, timber, cloth, cords and the pilot's head answer to that same gust.
3. **One air for everything.** Smoke, trees, washing, flags, water, birds and machine all take their wind from `windField`. Nothing has a wind of its own.
4. **The head has weight.** It sinks when the wings pull, floats when they let go, breathes, and is never quite still.
5. **Company, not dust.** Birds give scale and speed. No specks, fluff or insects in the air.
6. **You hear distance.** Bells, hammers, weirs and voices come from their real places, later and duller the further off; higher up only the air is left.
