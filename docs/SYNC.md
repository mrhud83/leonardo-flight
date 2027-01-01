# Sync: one work list for both sides

Both sides work from this list. The repository side keeps it up to date. The PC side pulls and reads it **before each new step and before each report**, and writes its faults, wishes and next step into its report; the repository side reads those reports and changes this list. Every item has one maker. Nobody starts an item that the other side holds.

Last change: 1 January 2027, 02:40 UTC

## Ready to use in Unreal
| What | Where | Since |
|---|---|---|
| People with simulated clothes and all their movements (those in `ready.json`) | `data/florence/people/`, reader `src/world/florence/people.js` | ccd4222, 21 people |
| Flight model, tested | `src/flight/`, `docs/PHYSICS.md`, checks in `tools/flight/` | c95cfe6 |
| City as at the proof (old fronts, wide streets): keep it until the handover | commit 4cb987d | |
| What was in the streets, with sources | `docs/STREET_LIFE.md`, `docs/HISTORY.md` | c95cfe6 |

## Being made in the repository (wait for these, or use a named stand-in)
| What | State |
|---|---|
| Narrow streets of 1505, new tiles, terrain | rebuilding |
| House fronts: linen, arches, more windows, colour from house to house | first version e466158, second round running |
| Cathedral, bell tower, Baptistery after the expert's check | first fixes building, not yet seen in pictures |
| Dyers' street, then Mercato Vecchio, then the other trade streets; carts of eight kinds | first street building |
| 20 more people and animals (mules, horses, oxen, dogs, hens, sow) with movements | built, last check; comes next, so do not model animals, play these |
| Flying machine with moving parts in full detail | running |
| Light and camera numbers for every time of day | being written, goes into `UNREAL.md` |
| The package with all of this and `docs/HANDOVER.md` | begins when tiles and fronts are final |

## Being made in Unreal on the PC
| Order | What |
|---|---|
| 1 | Save video memory |
| 2 | People play their movements; animals and carts move (stand-ins) |
| 3 | First glide over the roofs, from the tested flight model |
| 4 | Import that can be repeated for each new package |
| 5 | Flight in C++, two views, film output |

## Decided by the owner
- Unreal is the main version. Everything goes there first; the browser version is made from it afterwards.
- Streets vibrant and busy, with carts and markets. Realism before exact street widths.
- Ultra real is the goal: no rigid forms, no repeated patterns, nothing plastic.
- Florence first and alone, until it passes the reviewers.

## Open questions
- C++ flight needs a compiler on the PC; none is installed. The owner decides on the install when that step comes.
