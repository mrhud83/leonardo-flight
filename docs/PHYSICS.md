# Flight physics

Code: `src/flight/`. Checks: `node tools/flight/test.mjs`, or parts of it, such as `test.mjs glide takes` or `test.mjs soak 24` (`list` names them; all numbers below come from it, on the shared build container). Body axes: x right, y up, z back. SI units.

## What is solved
A rigid frame of 118.1 kg (pilot 66 kg on a sliding cradle), two elastic wings and a movable tail, at 240 steps a second (`tuning.hz`, 120 for phones). Wings 2 x 2.68 m2, span 6.56 m, tail 1.0 m2. Frame times do not change the step; what is drawn is interpolated between steps, so the page's 24 pictures a second show the same flight as 240 would.

| Part | Equation or method |
|---|---|
| Frame | m a = F + m g, dL/dt = T - w x L, semi-implicit. Mass, centre and inertia recomputed each step from pilot position and wing pose. Quaternion attitude |
| Air on the wing | 9 strips a wing. Each sees translation + rotation + flapping + bending + twisting + wind + induced flow. Lift square to the local wind (that tilt is the induced drag), drag along it |
| Section | attached: Cl = 5.78 (a + camber), camber billows with load. Separated: flat plate, Cn from Hoerner. Blend by a separation variable x with its own lag (Goman-Khrabrov) |
| Unsteady lift | Wagner's function, R. T. Jones' two exponentials (0.165, 0.0455; 0.335, 0.3). Added mass pi/4 rho c^2 per metre. Pitch-rate moment pi/8 rho U c^3 (Theodorsen) |
| Induced flow | lifting line: 18 horseshoe vortices, part of the inner circulation carried over the open middle |
| Ground effect | induced flow times r/(1+r), r = (16 h/b)^2 (McCormick) |
| Air density | standard atmosphere with height |
| Bending, twist | poles as tapered cantilevers from `rig.js`; 3 bending and 2 twist modes a wing, solved implicitly in symmetric and antisymmetric pairs, frame recoil included |
| Tail | low aspect ratio plate (Polhamus: potential + vortex lift) in the wing's delayed downwash; its raised ridge as a low fin. On the ground the pilot hauls it up clear of the grass |
| Beating | cranks drive the hinges through a stiff rope, limited in torque and power. One smooth curve, no sudden stops: downstroke 46 % of the beat, feathered recovery. A wound spring carries the mean lift. Thrust is only what the strips produce |
| Cloth | position-based dynamics (XPBD) with small steps: 24 x 14 nodes a wing, 9 x 16 on the tail, laced to the ribs. Pressure from the strip loads, plus travelling ripples that grow when the load goes slack, in dives and in the stall |
| Wind | `wind.js`: log profile, slope lift from the terrain gradient, sun-fed thermals leaning with the wind, 16-wave divergence-free turbulence, tower wakes. Florence flies in smooth air (turbulence 0.8) with single gust fronts (`gustAt`, up to 2.2 m/s, one in about 25 to 40 s); the gusts are tuned by feel, not measured, and fade out below 90 m above the ground. A pure function of place and time |

Dihedral effect, adverse yaw, sideslip, stall and spiral are results, not rules.

## Measured
| | |
|---|---|
| Trimmed glide, still air | 12.0 m/s, sink 1.42 m/s, ratio 8.4 (target 11-14, 1.2-1.8, 7-9) |
| Other speeds, L/D | 10.5: 6.2, 13: 8.6, 15: 8.1, 18: 4.8 |
| 45 degree turn | 46.2 deg, 15.0 m/s, 1.41 g, slip 3.9 deg, radius 22.7 m; V^2/(g tan bank) gives 21.9 m |
| Stall, assist off | slows to 7.4 m/s, 20 % separated, recovers by itself in 27 m |
| Stick held back, assist on | never below 9.9 m/s |
| Dive | 24.3 m/s after 6 s, pull-up 1.8 g, cloth load up to 439 N per metre of span |
| Tips | droop 4.7 cm at rest, 16.1 cm up at 1 g, 29.6 cm at 2 g, about 30 cm while beating. First bending 3.1 Hz, twist 8.1 Hz |
| Landing with a flare | touches at 1.5 m/s down, 2.5 g, stops level. Skids 0.57 m below the frame, sunk 2 cm; tail edge 19 cm clear |
| Beating, normal | one beat in 2 s (0.50 beats/s), 0.81 to 1.21 g. Climbs 0.36 m/s, of which 1.7 m/s is rising air added by hand (see 8); the beat alone only slows the sink from 1.42 to 1.34 m/s. 0.3 kW mean, 1 kW peak, about what a fit adult gives |
| Beating, hard | 0.75 beats/s, 0.44 to 1.60 g. Climbs 0.91 m/s; without the added air it sinks 0.54 m/s. 2.3 kW mean, 6.4 kW peak |
| Ground effect at 1.2 m | ratio 8.37 to 8.73, lift +3.1 % |
| Energy | glide closes to 0.0 %, turning dive 2.9 %, beating 4.5 % (measured without the added rising air) of the energy passed through. The gap is loss in the implicit drive; it halves when the step halves (measured on the machine before its last change) |
| Monte Ceceri to the dome | midday. Straight glide: arrives in 8.1 min, only 13 m above the ground (below the roofs of a real street). Circling in lift: 13.4 min, 151 m up. Beating when low: 8.1 min, 79 s of work |
| Avoidance, hands off | 48 runs of 50 to 60 s round Monte Ceceri: none touches the ground, lowest 1.2 m. 28 flights over and in the city, nobody steering or wild stick: lowest 0.5 m, no rescue, bounces leave a wall at 15 to 19 degrees with 11 m/s |
| 24 pictures a second | bank within 0.16 deg of the same flight at 240. The machine leans 2 deg 0.33 s after the stick (0.30 s at 240). Its path on screen in hard turns is as even as at 240 (0.04 px of 1920) |
| Soak | 10 min of random stick at 24, 60 and 144 fps: no blow-ups, no rescues, fastest 34 m/s. Ground bumps peak at 10 to 18 g |
| An hour of wild stick, assist on | out of control once (18 times before the assist learned to ease off when the cloth loses its lift in a push) |
| Cost at 60 fps | whole step 0.80 to 1.40 ms a frame, cloth 0.65 to 1.12 ms (best of 8 batches, several runs on the shared container) |
| Replay | two replays identical to the bit, forwards, backwards and at 1/768 s; replay against the live flight within 0.01 mm |

## Tuned, not physical
1. **`gain` 2.6.** Cloth surfaces work as if the air were 2.6 times denser. With real air this weight and wing area must fly at 18 to 20 m/s and sinks about 2.8 m/s at a ratio of 6.5 to 7.2. This is the one large liberty; everything else then follows from equations.
2. **Balance.** The machine as drawn is tail heavy. The model moves the balance point 0.20 m forward.
3. **Tail.** Lift as drawn: the larger tail steadies the machine at its true strength (the earlier, smaller one needed 5.5 times). Fin area still x 2.6; at x 1 it flies, but a 45 degree turn slips 7 degrees and widens to 32 m.
4. **Legs.** A fit adult gives about 0.3 kW for minutes and 1 kW for seconds. The gentle beat asks 0.3 kW, the hard one 2.3 kW.
5. **Wood.** Bending 2.4 times softer than solid poles (lashed joints, and so the bow can be seen), twist 1.1 times.
6. **Section.** 20 % of the camber moment kept; ropes that hold the hem up when the cloth luffs (`luff`) end a dive. 70 % of the inner circulation carried over the open middle.
7. **Kind air.** Thermals are stronger than April usually gives, the sink around them is halved, and lift does not die at sunset. Places of the thermals are plausible, not recorded.
8. **Low flight** (`low.js`, `flight.assist.avoid`). One may skim roofs and glide down the streets. Where the way ahead closes, the air begins to rise softly and in time, and lets go over the roofs; where a street is wide enough nothing happens. Method, numbers and checks: **Low flight, step by step** below. Under wide eaves only the wall counts as solid (`surfaceAt(x, z, y)`). Air piled up below about 4 m carries the glide along a street, houses shelter it from the wind. **Walls** (`solids`, `bounce`): the machine knocks, swings round along the wall with its speed and flies on, losing up to a fifth of it; tips touch at their true place. Not physics: a real one would break. After 3.5 s on the ground, tangled or upside down, `state.fade` rises and the machine is back in the air. The takes were flown without any of this. **Rising air with the beat** (`beatLift`): the owner wants a slow, gentle beat, and that cannot lift this machine. So while the wings beat, the air rises up to 1.7 m/s, fading out between 13 and 17 m/s. This one is in the takes too.
9. **Assist** (`flight.setAssist`). Holds attitude and limits bank to 48 degrees and slow flight, using only cradle, ropes and tail; above 13 m/s it also eases a push that would tuck the nose under. Off = stick straight to the cradle. Without it a full dive can tuck the machine onto its back, as with early hang gliders.

## Low flight, step by step
For the port: all of it is `src/flight/low.js` (plain numbers, no browser parts; every number that can be tuned is in `LOW_TUNING`) and the lines in `pilot.js` that use it. `createLow({ heightAt, half })`, then each frame `update(dt, state, stick, pitch)`. `heightAt(x, z, y)` is the top of what is solid at that height, so there is open air under eaves. The fourth value, the pilot's pitch stick, is new (January 2027); without it the forecast takes it as 0.

Twenty times a second (`think`):
1. **Middle line of the street** (`trace`, `sides`): from the machine 24 legs of 4 m, round the bends. Free metres to both sides in half metres, each time over a stretch from 1.5 m behind to 6.5 m ahead (`NEAR`), so that the line stays out of pockets that end at a corner. Where a side street opens it keeps its distance to the wall that goes on. At least 3 of the first 7 legs with a wall on both sides: that is a street; once in it, one wall at hand is enough, so a square that opens on one side does not lose it.
2. **Glide flown ahead** (`fly`, start 99): 7.5 s in steps of 0.2 s, along that line steered as the pilot steers (towards a point of the line 12 m ahead of where he will be in 0.9 s; 17 m cut the bends by up to 2 m), or straight on where there is no street. It carries the machine's measured answers: bank 0.35 s, turn 0.8 s, vertical air 0.42 s, sink 1.4 m/s, the nose out of a dive 0.55 s late and then 0.38 rad/s. At each step five points across the span must lie below the machine. A stick held over is taken once as let go soon (0.7 s) and once as held (3.5 s), unless it goes with the bend of the street.
3. **Clear?** Then nothing happens. Along a street 0.4 m of air beyond each tip is enough; straight on or aside it is 0.62 m (7.8 m in all).
4. **Not clear:** the same path with a swell that starts 1, 1.6, 2.4 or 3.4 s later. If one of them still clears everything by 1.1 m, there is time and the pilot is left alone. Otherwise, after three looks in a row (at once if the wall is nearer than 1.2 s), the swell starts: along the street, else straight on, else swinging aside by 5 to 95 degrees.
5. **While it blows** the weakest of 0, 1.4, 2.6, 4.2, 6 and 7.6 m/s that clears is taken, so it fades by itself once the machine is above the eaves. It ends when gliding on is clear for 4 s, or at once if it has hardly begun and the way turns out to be clear.

Every frame (`update`): the air rises by 4.5 m/s each second (7 when it is late) and fades by 3, so it is never a blow. There is no sideways push. A swell under 0.5 m/s leaves the steering to the pilot, above 3 m/s it takes it (`hold`, `lean`); he then raises the nose by 0.35 of the stick. Between walls `keep` replaces a loose stick by gentle steering along the line; below 0.2 of the stick the line counts, above 0.7 the stick alone.

**First measurement**, before the last changes to the steering, on the narrow streets (tiles md5 08f763ee), on a 1 m grid of all roofs, at 24 pictures a second. Hard: the wall stops more than 3 m/s. Old: the gust at the last moment.

| Flights | Old: knocks, hard | New: knocks, hard | Most g, old and new |
|---|---|---|---|
| 17 along named streets, pilot steers (`narrow.mjs`) | 10, 7 | 3, 0 | 2.6, 1.9 |
| the same, hands off (`FREE=1`) | 7, 3 | 6, 0 | 2.1, 1.6 |
| 30 over roofs, into streets, dives, dome, wild stick (`low.mjs`) | 25, 7 | 3, 0 | 2.6, 2.6 |
| Not used for tuning: the 17 with the nose 3 degrees off to each side, steered and hands off, 68 flights | 32, 16 | 25, 7 | 2.5, 1.8 |

- The row of 30 is not quite like for like: its three street starts were moved for the new figures only (see below); none of the 7 old hard ones came from a street start.
- Of the 7 hard ones in the last row, 4 come from a start that points at a wall within 3 s. The others: Via del Proconsolo (7.1, hands off), Via de' Ginori and Por Santa Maria (4.4 each).
- Swells stay at 1.4 to 1.9 g in street flights. The 2.6 g is the pull-out of a dive with the stick held fully down.
- Hands off the listed wide streets stay free from start to end of the street: Via Larga (no swell in 26 s), Via de' Ginori (first at 14.6 s), Borgo Ognissanti (14.7 s), Piazza Santa Croce (13.1 s). Via de' Ginori leaves only 8.0 to 10 m at wing height; a pilot who holds the stick towards a wall gets a swell there too.
- Fair starts: a start with a wing in a wall, or with a wall nearer than 36 m and less than 7.8 m clear, is moved up to 8 m aside, 80 m along or 16 m up. Both old and new flew the 17 and the 68 from the same places.
- Cost of a whole flight step at 24 a second: 1.7 ms in the mean (1.0 before), 21 ms at the 99th percentile as before, on a busy machine.
- Checks: `node tools/flight/narrow.mjs [part of a name] [-v]`, `FREE=1` for hands off; `node tools/flight/low.mjs [street|enter|roofs|dive|dome|wild|many|wall]`. `way back` flies the widened streets.

**The six widened streets** (tiles md5 f6c9c468, final steering). Both ways, along `data/florence/streets/flightways.json`, 5 to 6 m above the paving:

| 12 flights | Knocks | Hard | Most g |
|---|---|---|---|
| Pilot steers, before the change of the steering | 8 | 4 | 2.0 |
| Pilot steers, final | 3 | 2 | 1.9 |
| Hands off, final | 2 | 2 | 1.9 |

- Hands off, Old Market to Por Santa Maria is free of any swell both ways (504 m), Corso degli Adimari southward to its end, Via Larga southward for 35 s. Via de' Tornabuoni and Via del Proconsolo lift the machine where they narrow to 8.2 to 9 m.
- Not quite like for like: in the first row Via de' Tornabuoni northward still began in the river bed, facing the quay wall (its 10.6 m/s touch); now it begins on the street.
- What is left: Via Larga northward starts beside a house (touch after half a second); at the north end of Corso degli Adimari the cathedral front stands across the way, 40 m high, and the climb begins too late to clear it or swing round it (6 to 9 m/s at about 30 m up).
- Proconsolo northward and Borgo de' Greci eastward begin in an open square: the swell lifts the machine over the roofs at once. No touch, but to fly the street one has to come down into it again.
- The other groups with the final steering: 17 street flights steered 6 knocks, 1 hard; hands off 5 knocks, 2 hard; 32 flights of `low.mjs` 1 knock, none hard.

## Found by the tests
Without the pitch-rate moment the wings fluttered and the machine broke away in 19 of 24 gusty dives above 25 m/s. With it: none.

## Takes
`node tools/flight/takes.mjs` flies and saves `data/florence/takes/{duomo,arno,dive,climb}.json` (24-28 s, about 0.6 MB each) with the same stick inputs a visitor has. Loads and wing shape are stored at 60 and 30 Hz; cloth is recomputed on its own 240 Hz clock, so any moment can be asked for in any order. The stick inputs of these flights are kept in `tools/flight/inputs/` (`takes.mjs -k` writes them, `-i` flies them). After a change to the machine, run `takes.mjs` without `-i`: the autopilot then holds the same route. The last flight was against terrain of 16:29, `tiles/buildings.bin` md5 af4674e0 and `landmarks/index.json` md5 effe1359. Clearances, from landmark boxes and from the roofs of 18,457 ordinary buildings:

| Take | Nearest landmark | Least height over a roof |
|---|---|---|
| duomo | dome, 21 m | 13 m, at the very end |
| arno | Ponte Vecchio, 17 m | over the river throughout |
| dive | dome, 29 m | 67 m; lowest 98 m above the ground |
| climb | Santa Croce, 35 m | 25 m, at the start |

Trees are not checked.

## At 24 pictures a second
Cameras follow exact or time-based smoothing, so they lag no more than at a higher rate. Camera shake faster than the picture can show (above 6 Hz it fades, at 12 Hz it is gone) is left out, or it would strobe; the small steps of a motion-blurred film frame bring it back. The assist takes up a new bank faster than before (4 rad/s, was 1.5), which wins back two pictures of delay.

## Using it
`createFlight({ rig, heightAt, windField, hit, sunDir })`, `step(dt, input)`, `reset(spawn)`, `setAssist(bool)`, `record()`, `stop()`, `play(take, t)`. Leave `windField` out and one is made from `heightAt`. `windField.core(windField.thermals[i], y)` gives the middle of a thermal, a good place for circling birds.

## The end of the city

`src/flight/edge.js`. Free flight covers the city with its walls and first fields (an ellipse of 2.35 by 2.15 km round the centre) and a broad corridor, 850 m to each side, from Monte Ceceri. Within 340 m of the edge the air grows uneven when you fly outwards. At the edge a front comes: up to 2.3 m/s of headwind-like push towards the city, rising air, and a difference of a few metres a second between the two wing tips. The outer wing lifts, the wood bends, and the pilot leans with it instead of against it until the machine looks at the city again. These numbers are tuned for feel, not measured from weather.
Whoever keeps flying at the edge meets longer, softer pushes. The live flight switches it on (`edge: true`); recorded takes never need it.
Test: `node tools/flight/edge.mjs` flies 32 times at the edge with four kinds of pilot (hands off, stubborn, steering against the gust, following the edge). Farthest beyond the edge 192 m; hands off, the turn takes 7 to 8 s, at most 39 degrees of bank, 26 degrees of roll a second, 1.5 g.
