# Florence landmarks, 14 April 1505

Built by script in `tools/florence/` into `data/florence/landmarks/`. No bought or downloaded model is used. Moment and light: `docs/HISTORY.md`.

Marks: **[S]** stated in a source read or quoted in a search result for this project (list at the end). **[G]** general knowledge, not confirmed. **[E]** our estimate.
Nothing here has been compared with a photograph or a period picture yet, unless the comparison table says so.

## Position
Footprints from Overture (OpenStreetMap) fix place and direction. City frame: x east, y up, z south, origin 43.7731 N 11.2560 E. Heights sit on the terrain of the geo role. Exact values and the replaced Overture ids are in `tools/florence/registry.py`.

## Dimensions and state

| Landmark | Dimensions wanted | Model | State in 1505 |
|---|---|---|---|
| Santa Maria del Fiore | total 114.5 m, springing about 54 m, outer base about 54 m, lantern about 22 m, nave about 153 x 38 m [S] | top 115.9 m | Outer gallery not begun on any side: competition 1507, one side built 1512 to 1515 [S]. Arnolfo's lower front with statues, bare masonry above; old front pulled down 1587/88 [S]. Lantern and gilded ball in place [G] |
| Campanile | 84.70 m, side 14.45 m [S] | 85.4 m to the tip of the parapet detail | Complete. Hexagon subjects follow the known programme [G]; five on the east side because of the door [G] |
| Baptistery | footprint measured; height [E] | 38.3 m with lantern cross | Complete. Gilded east doors in ten squares, the other doors in 28 quatrefoils [G]. Scenes are invented in their manner, not copies |
| Palazzo della Signoria | tower 94 to 95 m; council hall about 53 x 22 m [S] | 93.4 m | Ringhiera; David at the door since 1504 [S]; Judith in the courtyard after David took her place, moved to the Loggia in 1506 [S], so not seen from the square; old Marzocco [G]; no Neptune, no Uffizi |
| Loggia della Signoria | footprint; height [E] | 21.4 m | Empty of sculpture; no roof garden |
| San Pier Scheraggio and houses | [E] | 22.8 m | Stand on the later Uffizi site; plan estimated |
| Ponte Vecchio | way 16 braccia, shops 8 each side, 32 in all; 43 to 46 shops; three low arches [S] | same widths | Mixed trades in 1495, goldsmiths only from 1593, back rooms over the river 17th century [S], so only small closets hang out [E]. Mannelli tower free, no corridor |
| Santa Trinita, alla Carraia | [E] | | Medieval bridges; Santa Trinita rebuilt after 1557 [S] |
| Ponte alle Grazie | nine arches, two closed in 1347 [S] | | Small houses and chapels on the piers [S] |
| Santa Croce | about 115 x 39 m [S] | tower 60.4 m | Bare front. The old tower over the choir end still stands: it fell in 1512 [S] |
| Santa Maria Novella | tower about 68 m [G] | 68.3 m | Alberti's front finished 1470 [S] |
| San Miniato | [E] | 22.2 m | No tower: fell 1499, new one begun 1523 [S]. Stump and a bell frame [E]. Leonardo was consulted about 1500 [S, one tourism page] |
| San Salvatore al Monte | [E] | | Newly finished [G] |
| Bargello | tower 57 m [S, one tourism page] | see size table | Prison and court |
| Badia | tower 70 m [S, one tourism page] | 71.0 m | Spire complete |
| Orsanmichele | about 40 m [G] | 42.4 m | Statues in the niches |
| San Lorenzo, Santo Spirito | [E] | 37.4 m, 46.1 m | Bare fronts; tower of Santo Spirito under scaffold [G] |
| Palazzo Strozzi | [E] | 32.8 m | Cronaca in charge to 1504; cornice never finished, work stopped 1538 [S] |
| Palazzo Medici, Innocenti | [E] | 27.5 m, 20.1 m | Corner loggia open; della Robbia roundels [G] |
| Palazzo Pitti | seven windows on each upper floor, three doors [S] | 40.7 m | Work stopped about 1464; no wings (after 1549) [S] |
| Third wall circuit | walls 20 braccia, towers 40 every 200, gates 60 [G, said to be in Villani; two sites that may confirm it were blocked] | same figures | Gates not lowered yet; San Niccolo keeps its height today, 1324 [S]. Water in the ditch [E] |
| Mercato Vecchio | column height [E] | | Donatello's Dovizia, about 1430/31, on its column [S] |

## How it is built and shown
Each landmark has four levels: far (one file for the whole city), mid, near, and `cine` for films. Film models carry their stones as records (`*.stones`) and their roofs as planes (`*.roofs.json`); the page cuts every stone, lays every tile, and leans, sags and wears the building when it loads (`stones.js`, `age.js`). Church and palace glass is made of single tilted panes (`glass.js`). Statues are cut from one block, so they carry no joints. Crowd, stalls, boats and smoke are in `life.js`, flags in `flags.js`, and who notices the flying machine in `notice.js`; all of it follows the passed time only.

## The cathedral against the owner's photographs
The four aerial photographs are private references and are not in the project. The camera of the picture taken on the bell tower at noon was fitted to the plan (corners of the south tribune from Overture, position of the tower, foot of the drum set to about 42 m). Remaining error 5 to 14 pixels in 1400, so heights below are good to about 1 m [M = measured this way].

| Part | Built | Source |
|---|---|---|
| Tiles of the great dome | flat, 0.37 m wide, 0.43 m showing, straight columns, level courses | counted in the dusk picture [M, 10 %] |
| Tiles of the tribune domes | flat, 0.40 x 0.40 m showing, bare hips, no marble ribs, clay knob | view down from the lantern [M, 10 %] |
| Round lights | three rows of three on each face, at 0.12, 0.39 and 0.73 of the slope | dusk picture [M] |
| Ledge of the tribune chapels | 21 m | [M] |
| Gallery round aisles, corner blocks and tribunes | rail at 33.3 m | [M]; it was 26 m on the aisles before |
| Tribune domes | 10.4 m high, top at 43 m | [M]; they were 5.5 m high before |
| Exedrae | foot 33.2 m, eave 39 m, 13.4 m wide | [M] |
| Foot of the drum | 41.9 m | [E] |
| Inner drawing of the marble panels | rhythm and bands after the pictures, single motifs simplified | [E] |

Left out because later than 1505: railings, lamps, lightning wires, scaffolding, the finished side of the drum gallery (1512 to 1515), the west front of the 1880s, and the fresh cleaning: marble here is grey and streaked. Of the little doors at the foot of the dome only the one in the picture is known; the second, opposite, is a guess.

## Statues
| Work | Place in April 1505 | State |
|---|---|---|
| David | left of the palace door, in Judith's place since June 1504; sling and stump gilded, a garland of gilded leaves [S]. The garland is shown round the hips; one museum page calls it a crown [uncertain] | pose from the known statue, size 4.7 m with base [E] |
| Marzocco (the old lion) | on the ringhiera | form estimated: the medieval lion is lost [E] |
| Guild saints | niches of Orsanmichele | order of the niches from general knowledge [G]; tabernacles varied by hand, not copies [E] |
| Prophets and sibyl | bell tower; Solomon and a sibyl moved from west to north in 1464 [S] | [E] |
| Seated evangelists | old cathedral front | [E] |
| Dovizia | column in the Mercato Vecchio [S] | after descriptions; the original is lost [E] |

## Invented, in the manner of the time
The hillside lane, its houses, garden walls, terrace, pergola and banner at Costa San Giorgio; the two corner houses at the south head of Ponte Vecchio (no footprint there); the sites of the wool sheds and tenter grounds; every stall, cart, boat, shrine, scaffold and person.

## The owner's two views
- **terrace:** camera about (-240, 112.5, 1030). Bearings from the real positions: campanile 12.1, dome 17.0, palace tower 21.4 degrees east of north. The order matches the picture, seen in a full-world frame. Built parts on the slope are held under the sight lines by `top_allowed()` in `terrace.py`.
- **street:** camera (-263, 56.5, 634) towards (-196, 62, 500). Dome 28.1 degrees, Mannelli tower from 33.8 degrees.

## Comparison with pictures
| Landmark | Period picture | Photograph | Result |
|---|---|---|---|
| all | not yet available | not yet available | open |

## Not built here
Carmine, San Marco, the church of the Annunziata, Rucellai, the Mercanzia, tower houses, Fiesole and the villas are left to the ordinary buildings of the geo role.

## Sources
- Dome gallery: archiv.ub.uni-heidelberg.de/artdok/5474
- Old cathedral front: duomo.firenze.it, oajournals.fupress.net
- Judith and David, San Miniato, Pitti, Dovizia: English Wikipedia; aviewoncities.com; uffizi.it/en/pitti-palace/history; brunelleschi.imss.fi.it; latoscanadileonardo.it (Leonardo and San Miniato)
- Strozzi: metmuseum.org, palazzostrozzi.org
- Ponte Vecchio: smarthistory.org and Villani as quoted there and in search results
- San Niccolo gate: visittuscany.com
- Santa Croce tower: visitflorence.com/chiese-di-firenze/santa-croce.html; ICCD catalogue record (sigecweb.beniculturali.it)
- Badia and Bargello heights: visit-florence-italy.com
Several of these were read only as search results, because the sites were blocked here.
