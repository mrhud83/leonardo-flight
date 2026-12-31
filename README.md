# Leonardo's flying machine

Ride Leonardo da Vinci's ornithopter over Florence as it stood in April 1505, in the browser. The wings beat, the long wooden
spars bend, the cloth fills with air, and a jointed wooden dummy shifts its weight as you steer. Rome of about 1513 and Venice of
1500 follow once Florence is finished.

**Status: being built.** The parts exist or are close; the assembled flight does not run yet.

## Run it
```
node tools/serve.mjs 4173
```
Then open http://localhost:4173. No build step. It needs a browser with WebGL 2.

## Where things are
| Folder | Holds |
|---|---|
| `src/render` | Sky, sun, shadows, haze, clouds, camera look |
| `src/craft` | The machine and the wooden dummy |
| `src/flight` | Aerodynamics, bending wood, cloth, wind, cameras, recorded flights |
| `src/world` | Terrain, town, materials, water, trees, landmarks |
| `src/cine`, `tools/cine` | Film shots, rendered frame by frame |
| `src/ui`, `src/audio` | Page, controls, quality levels, sound. `tools/cine/sound.mjs` writes the same sound as a track for a film shot |
| `tools` | Scripts that rebuild the data, models and textures |
| `docs` | Team contract, history and light brief, physics, sources and licences |

What is documented history and what is plausible fill is recorded in `docs/HISTORY.md` and `docs/FLORENCE.md`.
Credits and licences for data and textures are in `docs/SOURCES.md`.
