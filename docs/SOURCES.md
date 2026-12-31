# Sources and licences
three.js r188 (MIT), `vendor/`.

## machine
- Geometry of the machine and pilot: original, generated in `src/craft/`. No model from Sketchfab, TurboSquid or any other library was used. The owner's renders in `/home/user/data/refs/machine/` were looked at and measured only.
- Photographs, all CC0 from Poly Haven (polyhaven.com), 4K sets: `rough_wood` (timber, rope yarn), `oak_veneer_01` and `teak_veneer` (pilot), `rust_coarse_01` and `metal_plate_02` (iron, cloth stains), `fabric_leather_02` (leather, cloth grime), `hessian_380` (linen weave).
- They were recoloured to the average colours measured in the owner's pictures and rebuilt into `tex/craft/` by `tools/craft/author_textures.py`. Stains, seams, patches, stitch holes and folds on the three cloth sheets are drawn by that script on the true rib lines.

## flight
- All code in `src/flight/` is original. No data or models were taken from elsewhere. The methods are textbook ones, named in `docs/PHYSICS.md` and written from general knowledge, not checked against the original papers for this project.
- The takes in `data/florence/takes/` were flown by our own autopilot in our own physics. The ground they were flown over is the city terrain in `data/florence/terrain/`.

## render
- All code in `src/render/`, `tools/shoot.mjs` and `dev-render.html` is original. No textures, models or sky pictures are used: sky, clouds, stars and the test scene are computed. The methods are published ones, written from general knowledge and not checked against the papers for this project: Hillaire's sky tables, Schneider's cloud noise, GGX shading, cascaded shadows, temporal anti-aliasing.
- The moon's place in the night preset is chosen for the picture, not taken from an almanac.

## geo
- **Terrain:** TINITALY 1.1, Tarquini et al., INGV, CC BY 4.0, doi 10.13127/tinitaly/1.1. Changed by us (see `docs/GEO.md`). Copernicus GLO-30 (ESA, free use with credit: "produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA") for checking only.
- **Buildings, streets, water, land use:** Overture Maps release 2026-12-16.0, mostly (c) OpenStreetMap contributors, ODbL 1.0; some footprints outside the centre from Microsoft (ODbL). `data/florence/tiles`, `streets` and `trees` are derived from it: **the derived data stays under ODbL and the credit must be shown to visitors.**
- **Known heights for the check:** Comune di Firenze (Monte Morello panels, tree register), OpenStreetMap (Monte Ceceri), Wikipedia (Fiesole).
- **LiDAR index:** Ministero dell'Ambiente (MASE), Piano Straordinario di Telerilevamento, CC BY 4.0; coverage looked up only, no point data used.
- **Plants** (`data/common/trees`): baked by `tools/geo/trees_bake.py` from eight CC0 scans of Poly Haven: searsia_lucida, searsia_burchellii, island_tree_02, tree_small_02, shrub_04, shrub_02, jacaranda_tree, fir_sapling. They stand in for Tuscan species in shape and leaf colour; none is a scan of the real species.
- Code and placement: original.
