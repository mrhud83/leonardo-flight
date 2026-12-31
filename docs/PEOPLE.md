# People of Florence, 14 April 1505

25 different grown-ups, about 3,800 places in the town. Bodies, clothes and movements are worked out by the scripts in `tools/people/`; `src/world/florence/people.js` places them and `src/world/materials/people.js` lights them.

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

## Rules of the crowd
Standing people keep 0.32 m from walls and stalls, walkers 0.27 m or more on the whole loop, and nobody is in the river. Groups of two to five face each other in an uneven ring; one speaks, the others mostly listen. Walkers go up a street 1 to 2 m from one wall and come back on the other side of their line. "Shaded side" is not worked out: they keep near a wall, not near the shaded one.
