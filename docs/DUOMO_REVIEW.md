# Florence cathedral group, review for 14 April 1505

First look: 119 items, 40 right, 62 wrong, 17 unknown.

**Fourth look, 1 January 2027 (models of git 8bb9ea8): much better, does not pass yet.** Of the 10 jobs of the third look 4 are done, 5 partly, 1 I cannot check. The layout of the west front now follows Poggi. What fails along the film line: heads hidden behind the door arches, the crown and bell storey of the tower, the figures on the Baptistery, and the north side doors, which are built mirror-wise. Details and the new list are at the end.

**Third look, 1 January 2027 (build run31): does not pass yet.** Of the 15 jobs of the second look 5 are right (one of them only where I could see it), 3 are better, 7 are still open, and there are 4 new faults. One is my own miss: the figures of the west front do not stand where Poggi puts them. The bare north wall is right. Details and the new list of work are at the end.

**Second look, 1 January 2027: does not pass yet.** Of the 62 wrong items 45 are now right, 16 are better but not right, 1 is still wrong. Shape, heights and proportions of the cathedral and the tower are now right within my measuring error. What is left is mostly ornament, sculpture and the row of houses. The list of work is at the end.

**What was judged.** The build run27 on the Mac, with about 45 pictures, most of them mine, and the near .glb files as they stood at 01:40 UTC. The builder was already changing scripts while I looked, so some points may be done.

**How measured.** The near .glb files were decoded and measured ("mesh"). Scripts were read. About 25 pictures were looked at. Photographs were used only for looking and measuring. Not every item has a mesh measure: where the word "mesh" is missing, the figure comes from the script or from a picture.

**Limits.** duomo.firenze.it, Wikipedia, the heritage catalogue and the Heidelberg journal are blocked here; lines marked [search extract only] were not read in full. Photographs show the building today, not in 1505. Heights from photographs are good to about 1 m. "By eye" means no measure was taken. "Seen from" is my estimate of the largest distance at which the fault is easy to see.

**Height method.** Photograph 006107, from the south-east hill: tower to lantern is 483 pixels; the plan gives 102.7 m across that view (the camera place is assumed to be Piazzale Michelangelo). That gives 0.211 m per pixel at the dome and 0.215 at the tower. Heights are counted from the lantern platform at 89.9 m; if it is 91.0 m, add about 1 m. Photograph 003365 was scaled by the lantern. In dome_day the camera was solved from twelve points, with its place held near the tower terrace (largest miss 6.5 pixels in 1024).

**Books** (archive.org): Poggi 1909 ilduomodifirenze02pogg; Guasti 1857 lacupoladisantam00guas; Guasti 1887 santamariadelfio00guas; Follini 1790 firenzeanticaemo02foll; Horner 1884 walksinflorencei01hornuoft; Nardini 1885 ilcampaniledisan00nard.

## A. Plan and overall sizes

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Total length | 255 br inside, 260 br 18 s with the chapel wall = 152.3 m; outer length about 155 to 158 m | Follini II 1790 (Nelli); map outline 158.3 m | x -108.5 to +49.7 = 158.2 m (mesh) | under 1 % | right | all | none | - |
| Width over the cross arms | 160 br with walls = 93.4 m; map outline about 97 m | Follini II 1790; Overture | 97.8 m walls, 99.4 m with plinth | +1 to +5 %, sources disagree | unknown | low | none until a survey is found | - |
| Width of nave and aisles | 65 br 2 s inside = 38 m, about 42 m outside | Follini II 1790 | 42.2 m (mesh) | under 1 % | right | all | none | - |
| Nave bays | four, arches 34 1/2 br = 20.1 m centre to centre | Poggi 1909 p. XVII | 4 x 19.65 m | -2 % | right | low | none | - |
| Octagon width over the faces | inner side 16.96 m; outer "diameter" 54 to 54.8 m, not said whether face or corner [search extract only]; map 52.7 m over the faces | disegnarecon.univaq.it; museoomero.it; Overture | 53.4 m over faces, 57.9 m over corners (mesh) | +1 % by the map; up to +7 % if 54 m is corner to corner | unknown | medium | find the survey width over the faces | - |
| Three tribunes, five chapels each | as built | photograph dome_flank, 006096 | 3 x 5 sides | none | right | all | none | - |
| Four exedrae on the diagonals | five niches visible, paired half columns | photograph dome_day, dome_flank | same | none | right | 100 m | none | - |

## B. Dome

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Lantern platform | 154 br = 89.9 m; extract 91.0 m | Vasari in Follini II 1790; disegnarecon [search extract only] | 89.99 m (mesh) | 0 to -1 m | right | all | none | - |
| Foot of the tiles and ribs | about 57.5 m, +-1.2. 1420 programme: solid part 5 1/4 br = 3.06 m high at the start of the vault; on a springing at 53.85 [search extract only] this gives 56.9 | photograph 006107 (58.5), 003365 (about 57.6), dome_day (55.9 to 57.5); Guasti 1857 doc. 51 pp. 28-30 | 54.6 m (mesh) | about 3 m too low; tiled part 35.4 m high, should be 31.5 to 34 | wrong | all | leave SP=54.6 for the curve; start tiles, ribs, rib feet and doors at y 57.5 (arc length s about 2.9) in cupola.main_dome | **now right**: 57.5 (mesh) |
| Rough band under the tiles | about 7 m high, 50.5 to 57.5 | photograph 006107, 006103, dome_day | 4.7 m, 49.5 to 54.2 (mesh) | -2 m | wrong | all | drum(): band from 50.5 to 57.2 | **now right**: 50.6 to 57.6; departure accepted. Its corners are a new fault, see below |
| Curve of the shell | inner corner arc: pointed fifth of a 45 m diagonal, radius 36, centre 13.5 m past the axis. Outer arc: radius 40.5, same centre | Guasti 1857 doc. 51; disegnarecon [search extract only]; photograph 006107: 49.7 m over the ribs at y 68.8, 41.7 m at y 77 | centre 11.65 m past the axis, radius 39.59; 52.4 m and 44.0 m at these heights (mesh) | about 1.2 m too full on each side. The script takes 22.5 m as half the width over faces; it is half the diagonal | wrong | 200 m and more, outline on the sky | duomo.py line 7: OFF=RI-22.5 (13.5); cupola.main_dome: R=OFF+27.0 instead of OFF+CR*.965. The top stays at 90.0. Close the small step this leaves at the foot with the ledge | **now right**: ribs 50.5 m across at y 68.8 (target 49.7), 42.2 m at y 77.2 (target about 41.5); inside my error |
| Eight white ribs | 1 br high, roof shaped, 2 br = 1.17 m wide at the top, wider below | Guasti 1857 doc. 51 | 2.0 m at foot, 1.12 m at top, 0.66 m high | under 0.1 m | right | all | none | - |
| Blocks at the rib feet | tall plain blocks, 2 to 3 m, broader than the rib | photograph dome_flank, dome_day | about half that height | half (by eye) | wrong | 60 m | raise with the new foot | **now right**: by eye |
| Tile size and laying | flat tiles in level rows, 0.37 x 0.43 m | photograph the project's count; no written source found | 0.37 x 0.43 m | within the 10 % of the count | right | 60 m | none | - |
| Tile colours | even red-brown, dark water streaks under the lights | photograph dome_day, dome_flank | chequered, single very dark tiles, weak streaks | contrast too strong (by eye) | wrong | 50 to 150 m | halve the spread of tint in cupola.tiles; longer streaks | **better, not right**: streaks are good; single near-black tiles still stand out. Bring their tint to within about 15 % of the others |
| Small round lights | three rows of three on each face | photograph dome_day; 16 ordered in 1433, Guasti 1857 | 3 x 3 per face | none | right | 100 m | they move with the new foot | - |
| West door at the foot | one small door with a hood | photograph dome_day, dome_flank | present | none | right | 60 m | none | - |
| East door at the foot | not proved | the project's own guess | present | - | unknown | 60 m | keep marked as a guess | - |
| Marble ledge at the foot | ledge 1/3 br wide for water, on small blocks | Guasti 1857 doc. 51; photograph dome_day | ledge, no blocks | blocks missing | wrong | 40 m | small blocks every 0.9 m | **now right**: small blocks present |

## C. Drum

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Round windows | eight; ring about 7 m, glass about 4 m | photograph dome_flank (share of the face) | 8; ring 6.9 m, glass 4.2 m (mesh) | under 5 % | right | all | none | my first figure was too small: new measure from the photograph gives ring about 8.1 m, glass about 4.5 m. Built 8.3 and 4.7: right |
| Height of window centres | about 47 m, +-1 | photograph 006107, 003365 | 45.75 m | -1 m | wrong | low | move with the marble zone | **now right**: 46.1; departure accepted. New measure from dome_flank: 46.2 to 46.4 |
| Main cornice under the windows | 41.4 (006107), 39 to 41 (dome_day) | photograph as named | 41.9 m | 0 to +2 m | right | all | none | - |
| Panels beside the windows | two full panels in two rows on each side, the third cut by the ring | photograph dome_flank, dome_day, 006096 | three full panels | one too many | wrong | 80 m | two columns 1.9 m wide and a strip behind the ring | **now right**: two full and one cut a side |
| Splay of the rings | inlaid diamonds and roses | photograph dome_flank | plain bands | pattern missing | wrong | 40 m | ring of diamonds in oculus() | **better, not right**: one thin row of small diamonds; the photograph shows a broad inlaid band over about half of the splay, with diamonds about 0.35 m |
| Wall below the cornice | today two rows of green and white panels and an inlaid frieze; state in 1505 not found | photograph dome_flank, 006096 | plain stained marble | differs from today; 1505 open | unknown | all | panel it unless a source shows it bare | - |
| Marble zone faced in 1505 | work on the Servi side in December 1480; one extract says 1512 to 1515 | Guasti 1857 doc. 336; Follini II 1790; [search extract only] | faced all round | sources disagree | unknown | all | keep | - |
| No gallery in 1505 | models 1507, one side shown 1515 | Guasti 1857 docs 341, 342 | none | none | right | all | none | - |
| Older frieze pulled down after May 1508 | some frieze existed | Guasti 1857 doc. 342 | none | place and look unknown | unknown | - | none | - |

## D. Lantern

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Height | 202 br in all; extracts 114.5 to 116 m | Follini II 1790; [search extract only] | 115.9 m (mesh) | inside the spread | right | all | none | - |
| Form | eight buttresses with volutes, eight tall windows, shell niches, pinnacles, cone | photograph dome_day; Guasti 1857 docs 337-339 | all present | none | right | all | none | - |
| Cone surface | ribbed, green runs from the copper | photograph dome_day; green stain in 1505 not proved | smooth, clean white | ribs missing | wrong | 50 m | eight raised edges, grey streaks | **now right**: eight raised edges |
| Shell niches | cut into the wall | photograph dome_day | stand out like half balls on a dark wall | turned outside in | wrong | 40 m | lantern(): turn the shells inwards | **now right**: niches stand in the wall; the shells themselves are too small to judge in my views |
| Ball of 1471 | 4 br less a finger = about 2.3 m, gilt copper | Guasti 1857 docs 332, 334 | 2.34 m (mesh) | none | right | all | none | - |
| Look of the gilding | its state in 1505 is not recorded | Guasti 1857 doc. 332 | hard square dark patches | looks like a picture fault | wrong | 40 m | softer, smaller wear | **better, not right**: dark blotches still cover much of the ball; its state in 1505 is not recorded, so keep them faint |
| Cross | two pieces of 3 br (doc. 335); Vasari says 8 br | Guasti 1857; Follini II 1790 | about 3.3 m | sources disagree | unknown | all | none | - |
| Lightning damage 1492 to 1498 | repairs; a column broken in 1495 | Guasti 1857 pp. 205-206 | sound | state in 1505 not recorded | unknown | - | none | - |

## E. Nave walls, windows, roofs

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Facing of the north aisle wall | "fatta poco piu che mezza": faced little more than half its height until just before 1587 | Poggi 1909 p. LXI (Settimanni) | faced to the top | whole upper part | wrong | all, the strongest fault of date | body(): for sgn=-1 stop inlay, strings and piers at y 17 to 18; rough stone with toothed edge above | **now right**: marble to about 17.5 m, toothed |
| Facing of the south aisle wall | "non erano tirate sino al tetto" | Poggi 1909 p. LXI | faced to the top | upper strip; its depth is not given | wrong | all | leave the top 2 to 4 m rough (depth is a guess) | **now right**: depth remains a guess |
| Gallery on the north aisle | finished only under Uguccioni, 1580s | Poggi 1909 p. XXI n. 2 | complete | western part missing | wrong | all | end it after the eastern bays (which bays is a guess) | **now right**: two eastern bays; which bays is a guess |
| Gable at the north-west corner | with angel and prophet, 1362; seen in the Dante picture | Poggi 1909 pp. XX-XXI, doc. 11 | none | that it still stood in 1505 is an inference | unknown | 150 m | decide first | - |
| Gallery on top of the nave | no projecting gallery: inlaid frieze, cornice with small blocks, flat marble gutter | photograph dome_flank, dome_day, 006107 | full pierced gallery on brackets, 2.3 m | not there at all | wrong | all | duomo.py line 263: delete gallery(...,2.3,.75); frieze .8, cornice .6, gutter 1.2 m wide | **now right**: frieze, blocks, gutter |
| Height of the gallery rail (aisles, tribunes) | about 31.5 m, +-1; 10.3 m below the nave cornice in two pictures | photograph 006107, 003365 | 33.3 m, 8.1 m below the nave cornice | about 2 m too high; likely, not proved: the project's own fit gave 33.3 +-1 | wrong | all | tribune.py: YG=31.5; the clerestory foot follows | **now right**: 31.2 (mesh); departure accepted |
| Nave cornice and ridge | about 41.4 and 46 m | photograph 006107 | 41.4 and 46.2 m (mesh) | under 1 m | right | all | none | - |
| Parapet of the aisle gallery | square panels with star openings, as on the tribunes | photograph dome_flank, 006099 | close row of small pointed arches | wrong pattern | wrong | 80 m | duomo.py line 250: style='star' | **now right**: star openings |
| Arches under the gallery | three-lobed arches on stepped brackets, large carved blocks at the piers | photograph dome_flank, 006099, 006047 | plain pointed arches | simplified | wrong | 60 m | three-lobed arch in corbel_table, large bracket at each pier | **now right**: three-lobed, large blocks at the piers |
| Nave round windows | one in each bay | photograph 006107, dome_flank | four a side | none | right | all | none | - |
| Nave wall panels | two rows of narrow upright panels, three full and a part on each side of a window | photograph dome_flank | two nearly square panels a side | too few, too wide | wrong | 100 m | duomo.py line 259: four columns, about 0.95 m wide | **better, not right**: four full panels 1.46 m apart on each side; the photograph shows three, about 1.9 m apart |
| Aisle windows, number and place | bays 1 and 2 two each, bays 3 and 4 one each: six a side | Poggi 1909 p. LXXVIII | four a side, none in bay 2 (mesh x -99, -93, -57, -45) | two missing a side | wrong | all | portals(): add two in bay 2, one each side of the door | **now right**: six a side |
| Blind windows | the eight of bays 1 and 2 are walled up | Poggi 1909 p. LXXVIII; photograph 006047 | dark glass | should be marble | wrong | 60 m | marble filling with a middle colonnette | **now right**: four a side |
| Window frames | twisted columns, inlaid splay, tall gable with rose, statue on top | photograph 006099, 006047 | plain gable | simplified | wrong | 40 m | add in the near model | **now right**: twisted columns, gable, rose, statue |
| Piers of the aisles | strings break round them, blind pointed niches in each storey | photograph 006047, dome_flank | flat strip with green panels | simplified | wrong | 60 m | pointed panels and wrapped strings in pier() | **now right**: strings wrap round, pointed niches |
| Share of green marble | white panels on a green ground, wide dark bands between storeys | photograph 006096, 006099, 006047 | white wall with thin green lines | far too white (by eye) | wrong | all | hexes(): green ground, white panels; green strings 0.45 m | **now right**: but see the black strings below |
| Row of green strips under the gallery | upright green panels, white bars | photograph dome_flank, 006099 | same | none (south side; see above for north) | right | 100 m | none | - |
| Roofs | red tiles, low pitch | photograph dome_flank, dome_day | same | none | right | all | none | - |

## F. Side doors

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Four different doors | each with its own design | Poggi 1909 pp. XX, LXV-LXXIV | one door used four times | all alike | wrong | 100 m | four sets of values in portals() | **better, not right**: four colourings of one shape and size; the Mandorla should be the richest, with carved frames [general knowledge] |
| Porta della Mandorla | Assumption in an almond in the gable (1414-21), angel busts, prophets on the pinnacles and top | Poggi 1909 pp. LXV-LXXIV | plain gable, three figures | missing | wrong | 100 m | own gable relief | **better, not right**: almond, angels and prophets are there; the angels hang in the air without wings, and the Virgin sits on a plain block |
| Mosaic over the Mandorla | Annunciation by Ghirlandaio, 1489-90 | Poggi 1909 doc. 401 | three white statues | missing | wrong | 60 m | gold and blue lunette, no statues | **better, not right**: gold ground, but the two figures are flat coloured shapes; angel, Virgin and lily are not readable |
| Canonici door | standing Madonna, two kneeling angels with bronze wings, half figure of Christ in the gable, archangel above | Poggi 1909 pp. LXV ff.; Follini II 1790 pp. 169-170 | generic group | wrong group | wrong | 50 m | own group, bronze wings | **better, not right**: Madonna sits, she should stand; bronze wings not visible. Kneeling angels and half figure are right |
| First north door | Madonna between two adoring angels | Poggi 1909 p. XX | three figures | roughly fits | right | 50 m | none | - |
| Steps at the side doors | landing with marble steps, 1456 | Poggi 1909 doc. 945 | grey sandstone | wrong stone | wrong | 40 m | portal(): stone_serena to WM | **now right**: marble |
| Door leaves | doors, not wall | photograph 006099 | wall panels run across the opening (my picture mandorla.jpg) | the door is walled up | wrong | 40 m | cut the opening through the inlay, hang wooden leaves | **now right**: real openings with wooden leaves |

## G. Tribunes

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Outer walls, ledge, sloping buttresses, upper windows | as built | photograph dome_flank, 006096 | all in the right order | none in the main forms | right | all | none | - |
| Chapel windows | one tall window per chapel | photograph dome_flank, 006096 | same | none | right | all | none | - |
| Base of the walls | small white panels on green, pointed niches on the piers | photograph 006096 | large green squares on white | too plain | wrong | 60 m | see share of green | **now right** |
| Height of tribune domes | top about 41 m | photograph 006107 | 43 m | +2 m, goes with the gallery | wrong | all | follows YG | **now right**: 40.7 and the knob (mesh) |
| Roofs of the exedrae | cone about 4.5 m high | photograph 006107, dome_flank | 2.5 m (mesh 39.2 to 41.65) | -2 m, too flat | wrong | 150 m | duomo.py line 241: 2.5 to 4.5 | **now right**: 4.4 m (mesh) |
| Giant on the north tribune | Donatello's white clay Joshua on the first buttress, still there in Poccetti's fresco | Poggi 1909 pp. LXXV-LXXVII | none | missing | wrong | 150 m | white standing figure at the first north buttress; its height is not sourced | **now right**: white, 5.3 m with its base; size is a guess |
| Giant on the south tribune | a figure is shown on the map of 1584, perhaps by Agostino di Duccio, 1463 | Poggi 1909 pp. LXXV-LXXVII | none | identity open | unknown | 150 m | decide first | - |

## H. West front

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Height of the marble | "quasi al mezzo" or "il terzo, o in circa" | Poggi 1909 pp. LXI-LXIV | 18.0 m stepped, about 40 % | inside the range | right | all | none | - |
| Round windows | main one 10 to 10 1/2 br = 5.8 to 6.1 m, two smaller | Guasti 1887 docs 424-427; Follini II 1790 | 5.8 m and 3.8 m | none | right | all | none | my first figure was too small: new measure from the photograph gives ring about 8.1 m, glass about 4.5 m. Built 8.3 and 4.7: right |
| Colour | varied marbles, porphyry, red arch at the main door (1359), twisted and plain columns | Poggi 1909 pp. XXVIII-XLVII | nearly plain white in every picture; the near model has only a few panels | colour and ornament missing | wrong | all | inlay as on the tower, red arch, pink and green columns | **now right**: red arch, pink and green columns |
| Number of figures | about twenty large ones visible in the drawing | Poggi 1909 pp. LXI-LXIV | ten, and nine small ones in the doors | half | wrong | 100 m | four orders as listed by Poggi | **corrected at the third look: the count is right, the places are wrong.** See new fault 1 of the third look |
| Evangelists | four, seated, low, two each side of the main door | Poggi 1909 pp. XXVIII ff. | four, at the right sides; shapes like bottles | unreadable | wrong | 60 m | use carved figures | **now right**: four, seated |
| Main door group | Madonna enthroned, saints Zenobius and Reparata, two angels drawing a curtain | Poggi 1909 pp. XXVIII ff. | three small standing figures | wrong group | wrong | 60 m | own group | **better, not right**: figures project over the door without a ledge; the curtain cannot be made out; faces are blank |
| Side door groups | Nativity at the north door, Dormition at the south door | Poggi 1909 pp. XXVIII ff. | three standing figures | wrong | wrong | 50 m | two lying groups | **better, not right**: the Dormition is a smooth box with two heads on it; make a lying Virgin and apostles behind. I did not get a clear view of the Nativity |
| Boniface VIII and the four Doctors | pope enthroned between two deacons left of the main door; Doctors high in the piers | Poggi 1909 pp. XLVI-XLVII, LXI | none | missing | wrong | 80 m | add in the third order | **now right** |
| Gables of the doors | stand forward | Poggi 1909 pp. LXI-LXIV | buried: only slanting lines show | gable at z -0.1, wall at z 0.85 | wrong | 80 m | facade(): gables to z +0.95 | **now right**: stand forward |
| Rough stone above | bare wall | Poggi 1909 pp. LXI-LXIV | nearly black brown at midday, sand colour at evening | tone jumps with the light | wrong | all | rubble of the drum, lighter base colour | **now right**: near and middle; the smooth far version is already known |
| Steps before the church | marble steps, about 1415; marble edge carried past the tower, 1388 | Guasti 1887 p. CXI, docs 380, 474 | small grey steps at each door | missing | wrong | 100 m | marble steps along the whole front | **now right** |

## I. Bell tower

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Height | 144 br = 84.0 m; extract 84.7 m | Vasari; [search extract only] | 82.4 m parapet, 83.5 m roof | under 2 % | right | all | none | - |
| Side | 25 br = 14.6 m | Nardini, Il Campanile 1885; Vasari | 14.0 m over the corner buttresses | -4 % | right | low | none needed | - |
| First cornice | 11 to 12.5 from photograph 006084; about 14 if the niche storey is 20 br | Nardini, Il Campanile 1885 p. 31 note | 12.4 m | sources disagree | unknown | all | do not move | - |
| Second cornice | about 26.0 m, +-1 | photograph 006107 | 23.6 m | -1.5 to -2.5 m | wrong | 150 m | campanile.py line 6: 23.6 to 25.5 | **now right**: 25.5 |
| Third, fourth cornice, gallery | 39.3, 53.9, 78, +-1 | photograph 006107 | 38.2, 53.0, 77.6 | under 1.1 m | right | all | none | - |
| Windows | two storeys of paired windows, one tall three-light window above | photograph 006084, 006107, 003365 | same | none | right | all | none | - |
| Inlay and colours | white, green, pink; green fields round windows and niches | photograph 006084 | pattern present, green too thin | green share low | wrong | 80 m | green ground round windows and niches | **now right**: green grounds present |
| Six-sided and diamond reliefs | hexagons below, diamonds above | photograph 006084 | right order | none | right | 50 m | none | - |
| Pierced screens between niches | four-leaf holes, two strips a side | photograph 006084 | none | missing | wrong | 40 m | add two strips a side | **now right**: two strips a side seen, one in each storey |
| Statues west | Baptist, Obadiah outside, Jeremiah and Zuccone in the middle | Poggi 1909 pp. LVII-LX | same | none | right | 40 m | none | - |
| Statues east | Donatello, Rosso, Abraham, Donatello | Poggi 1909 pp. LVII-LX | beardless, bearded, Abraham, thinker | none | right | 40 m | none | - |
| Statues north | Solomon, David, two Sibyls | Poggi 1909 p. LX | 'baptist_young' where David should be | one of four | wrong | 40 m | N list: 'baptist_young' to 'king' | **better, not right**: a crowned king and the sibyls are there; the third niche holds a bearded man with a book, it should be a second crowned king (David) |
| Statues south | four 14th-century prophets | Poggi 1909 pp. LVII-LX | Moses, king, bearded, luke | close; names not proved | right | 40 m | none | - |
| Top | gallery on brackets, low tiled roof | photograph 003365, 006107 | same | none | right | all | none | - |
| Pole on the roof | in photographs; 1505 not proved | photograph 003365 | 2.1 m pole | - | unknown | all | mark as a guess | - |
| Ground door | three figures over the door ordered 1431 | Poggi 1909 doc. 307 | plain opening | missing | wrong | 40 m | three small figures | **better, not right**: three figures present, but a six-sided relief shows behind them; leave that relief out. What was there in 1505 is not known |
| Passage from church to tower | an arch with two small doors existed in 1397 | Guasti 1887 p. CVI, doc. 408 | none | date of removal not found | unknown | 150 m | none until known | - |

## J. Baptistery

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Plan, three doors, altar house to the west | octagon, doors S, N, E | Horner I 1884 pp. 20-34 | same | none | right | all | none | - |
| Outer width and height | inner diameter 25.6 m; outer height given as 31, 40 and 45 m | [search extract only] | 31.5 m over faces, 38.3 m with cross (mesh) | sources disagree | unknown | all | none | - |
| Roof | white marble slabs today; Horner speaks of lead | Horner I 1884 p. 22; the covering in 1505 not found | white slabs | sources disagree | unknown | all | keep | - |
| Lantern | Horner prints 1550; I know the tradition as 1150 but found no page for it | Horner I 1884 p. 22 | present | date disputed | unknown | all | keep, mark it | - |
| Attic pilasters | plain pale corners, fluted pilasters, three long panels between | photograph 006063 | striped corners, no pilasters | wrong order | wrong | 150 m | baptistery.py storey 3: end stripes at H2, add 4 fluted pilasters a face | **now right** |
| Attic windows | a tiny slit at most on the face seen | photograph 006063 | three dark windows 0.62 x 1.5 m on every face | too large, too many | wrong | 150 m | one 0.25 x 0.5 m slit | **now right**: one slit a face |
| Arches of the middle storey | white arch with green lines, inlaid corners | photograph 006063 | black and white blocks | wrong pattern | wrong | 80 m | two green lines, triangles in the corners | **better, not right**: triangles right; only the outer green line shows, the inner one is missing |
| Panels under the windows | three small round-headed panels | photograph 006063 | one long field | wrong | wrong | 50 m | three arched panels a bay | **now right** |
| Green frieze between storeys | broad dark band | photograph 006063 | thin line | too thin | wrong | 80 m | band about 0.9 m | **now right** |
| Striped corners, two lower storeys | green and white courses | photograph 006063 | same | none | right | all | none | - |
| Porphyry columns | two, dark red, standing free of the wall beside the east door; broken 1424, set up again | Horner I 1884 p. 31; photograph 006063 | pink marble columns bound to the door frame | wrong stone and place | wrong | 60 m | two porphyry shafts free of the wall | **better, not right**: place right; colour too crimson and the shafts show block joints. One unjointed piece each, dark purple-brown |
| Group over the south door | Tino di Camaino's Baptism of Christ, until 1569-71 | duomo.firenze.it, it.wikipedia [search extract only] | three generic figures | subject not readable | wrong | 40 m | Christ and the Baptist, with an angel | **better, not right**: Christ, Baptist and angel in the right order; the legs look like tight trousers and the wings like sticks |
| Group over the north door | 14th-century Preaching of the Baptist, until about 1506 | it.wikipedia [search extract only] | three old-fashioned figures | fits | right | 40 m | none | - |
| Group over the east door | Tino's three Virtues had been there; Sansovino's group still unfinished 31 January 1505 | heritage catalogue ICCD15019108, duomo.firenze.it [search extract only] | three figures | whether the Virtues were already down is not known | unknown | 40 m | three Virtues, marked as an inference | - |
| Bronze doors | Pisano south, first Ghiberti door north, gilt ten-panel door east | Horner I 1884 pp. 24-31 | same | none | right | 40 m | none | - |

## K. Square and distance models

| Item | Should be | Source | We have | Error | Verdict | Seen from | Fix | Second look, 1 January 2027 |
|---|---|---|---|---|---|---|---|---|
| Column of San Zanobi | marble column with cross just north of the Baptistery, 14th century | en.wikipedia.org [search extract only] | none | missing | wrong | 150 m | add; its height is not sourced | **now right**: size and place are guesses; the shaft should be one piece [general knowledge] |
| Loggia of the Bigallo | oratory at the corner of Via Calzaiuoli, built for the Misericordia | Horner I 1884 ch. V | ordinary house (no name in any script) | missing | wrong | 100 m | small marble loggia | **now right**: form is an estimate; its shade triangles are already known |
| Uniform house fronts | row along the **north and north-east** side: one sill line at 12 br (7.0 m), rusticated piers 1 1/2 br wide with arches, 1389-90 | Guasti 1887 docs 379, 385-390 | mixed ordinary houses | missing | wrong | 100 m | move to the north side, see the correction below | **still wrong** at the second look; **third look: now right** in side and form, the distance to the church stays unknown |
| Opera house | seven windows, carved shields | Guasti 1887 doc. 393 | not in any script | missing | wrong | 60 m | add; place to be checked | **better, not right**: the document puts seven shields over the arches of the windows and one round lamb stone at each end; built are six shields between the windows and no round stones |
| Paving | square paved 1339, lanes 1388 to 1397 | Guasti 1887 docs 54, 391, 408 | stone slabs | none | right | all | none | - |
| Modern things | no railings, lamps, drum gallery or 1880s front | - | none seen | none | right | all | none | - |
| Loss of ornament with distance | pattern still reads from over 1 km | photograph 006107, 003365 | in my pictures the tower is plain white from 77 m and the cathedral flank and drum from 133 m | colour gone. Likely cause: triangle budget in index.js pick() (744,000 + 340,000 against 700,000 at "high") and simplified middle models | wrong | 75 m and more, the worst fault | keep green and pink in middle and far models; show the three buildings at one level. These files were being changed while I worked; I have not tested the new state | **now right**: green and pink read at 130 to 1100 m |
| South-east dome face at evening | shaded tiles still lit by the sky | - | pure black in camp_120 and camp_200 | no light | wrong | 100 m and more | look for a wrong normal or shade in the middle model | **now right**: dark red, no longer black |

## Second look: the builder's departures

- **Window centres at 46.1: accepted.** Setting the corners of that drum face in photograph dome_flank against the map width and the height 41.5 to 50.6 gives 46.2 to 46.4. My first figure, 47, was too high. The same measure shows the larger ring (8.3 m) is right and my "about 7 m" was wrong.
- **Rough band to 57.6: accepted.** Mine was 57.5, +-1.2.
- **Gallery rail at 31.2: accepted.** Mine was 31.5, +-1.

## Second look: correction, the row of equal houses

The city engineer is right and my first table left the side open. I read the documents again in Guasti 1887:
- doc. 379 (26 August 1388): street from the Falconieri door to the corner of Via degli Spadai (today Martelli), 27 br wide, houses to be cut back. Guasti, pp. CVI-CVII, puts this widening on the north side.
- doc. 385 (April 1389): 28 br between church wall and houses at the Rinieri houses, at least 25 br towards Via degli Spadai. Doc. 387 (July 1389): 27 br from pier to church wall = 15.8 m.
- doc. 386: sill line at 12 br, "no more and no less". It speaks only of the houses from the Rinieri to Via degli Spadai.
- doc. 388: at first twelve piers, faces 1 1/2 br wide (0.88 m), rusticated; arch stones 3/4 br deep at the spring, 1 1/4 br at the crown. Doc. 389: piers and wall up to 15 br (8.75 m) high.
- doc. 390 (March 1389 in the Florentine year, so 1390): piers go on across the street to the Servi to the former Falconieri houses, so the arcade also covers the north-east part.

The canons' houses are a different thing and stood on the south side: their door is on that flank, and Follini II (1790) speaks of the wall "on the side of the Canonica". Follini pp. 388-389 gives a decree of 1343 allowing the bishop to build it. The wall of 1754 and the partial demolition of 1826 I could not confirm in my books; a search extract only says that the south side was rebuilt to a design by Baccani about 1825-30.

## Second look: new faults

| Fault | Where | Seen from |
|---|---|---|
| Corners of the rough band are red striped brick; photographs show the same rough brown stone as the wall. From far they read as red pilasters on a plastered wall | drum, all eight corners | 1 km |
| Broken top edge of the marble looks like castle battlements: large square steps of equal size | west front | 150 m |
| Green strings and their mouldings turn pure black between the piers | both aisles, tribunes | 130 m |
| Shade triangles (already known on the Bigallo and canons' row) also on the Opera house, beside the main gable of the west front and beside the east door of the tower | see left | 30 m |
| Shield lozenges straddle the inner corners and cover part of the six-sided reliefs; the upper lozenges hold only a small block instead of a figure | foot of the tower | 40 m |
| Wall around the windows is bare; the photograph shows a grid of green lines. Capitals there are dark green, in the photograph pale | Baptistery, middle storey | 60 m |
| Angels' wings are bundles of sticks | Baptistery south and east | 30 m |
| Bright slits of daylight at the sides of the arch | Canonici door | 20 m |
| Ring of the nave windows (5.9 m) touches the frieze line; the photograph leaves about 0.4 m free. I measure about 5.7 m | nave | 60 m |
| Openings have brown blotched glass; a bell storey should be open [general knowledge] | bell tower | 50 m |
| Leaf ornaments on the gables are smooth turnips; they should be curled leaves [general knowledge] | all doors, west front | 20 m |

## Second look: what to do, most visible first

1. Drum: rough brown stone at the corners of the band, no red brick, in all versions; give the far version holes and courses.
2. Move the row of equal houses to the north and north-east side, with the measures above; ordinary canons' houses on the south.
3. West front: ragged upper edge of the marble, steps of one course (0.3 to 0.5 m) and uneven lengths, no battlements.
4. Aisles and tribunes: find why the strings go black between the piers.
5. Dome: soften the near-black single tiles.
6. Remove the shade triangles on the Opera house, the west front and the tower too.
7. Tower foot: move the shields off the corners and clear of the reliefs; put figures in the upper lozenges.
8. Baptistery, middle storey: green grid round the windows, second green line on the arches, pale capitals.
9. Porphyry shafts: one piece each, dark purple-brown, no joints.
10. Groups over the doors: a ledge under the figures; lying Virgin and apostles in the Dormition; standing Madonna and bronze wings at the Canonici door; readable Annunciation at the Mandorla.
11. Feathered wings for all angels.
12. Nave: three panels a side, 1.9 m apart; ring 5.7 m, clear of the frieze.
13. Drum windows: broad inlaid band of diamonds on the splay.
14. Tower: second crowned king on the north, no relief behind the figures of the east door, open bell storey.
15. Opera house: seven shields over the window arches, a round lamb stone at each end. Close the slits of light at the Canonici door.

**Verdict: does not pass.** From the hills it is close: shape, heights and colours hold, and items 1 and 5 are what I would still notice. In the square, items 2 to 11 are plain to an informed eye. "Completely accurate" cannot be claimed in any case: the old west front, its figures, the Bigallo, the column and the Opera house rest partly on estimates, and the unknown items above stay unknown.

## Third look, 1 January 2027, build run31

**What was judged.** The pictures in duomo/v31d and v31, the near .glb files (the Baptistery, tower and row files have the same checksum as in run31), and the scripts. Form, place and material only, not browser shading. I made no pictures of my own this time: the permission check on the Mac refused the run. The cameras 2_west, 4_trib, 5_doors, 10_square_w, t2_porta and t3_tower stand wholly or partly inside or behind something. So nobody has shown me from close by the Opera house, the east door of the tower, the Canonici door or the Mandorla. "Script" means I read it in the code and did not see it.

### The 15 jobs of the second look

| Job | Verdict | What I see |
|---|---|---|
| 1 Rough band of the drum | **right** | brown stone at the corners too, holes and courses; also reads as rough stone from far |
| 2 Row of equal houses | **right** in side and form | north and north-east; sill 7.0 m, piers 0.88 m, stone to 8.75 m, arches deeper at the crown. Distance unknown, see below. Ordinary houses behind a wall on the south |
| 3 Edge of the marble, west front | **better** | uneven lengths and heights, no battlements from 100 m. From the square the top blocks are still clean, white and square; they need broken corners and dirt |
| 4 Black strings on aisles and tribunes | **right** | green at noon |
| 5 Single black tiles | **right** | soft streaks, no black tiles |
| 6 Shade triangles | **right where seen** | gone on the west front and the Bigallo; Opera house and east door of the tower not shown |
| 7 Foot of the tower | **still wrong** | script unchanged. Shields still cover the six-sided reliefs at the inner corners. The upper lozenges show a small white block on white; they should have a blue glazed ground with a white figure [general knowledge] |
| 8 Baptistery, middle storey | **still wrong** | green grid and inner arch line are in the script (line 114 and the pair r+.04) but not in the model. Cause: put() drops every inlay whose filled outline touches an opening, and the grid goes round the window. Cut the grid into single bars that stop before the window, and start the inner line at r+.07. Capitals are still dark green |
| 9 Porphyry shafts | **better** | one piece each now; the colour is pink-violet, it should be dark purple-brown |
| 10 Groups over the doors | **better** | ledges, lying Virgin with four men behind her. Standing Madonna and bronze wings at the Canonici door and the new faces in the mosaic: script only |
| 11 Wings | **still wrong** | still seven thin sticks a side (sculpt.py, line 64) |
| 12 Nave panels | **still wrong** | step is still 1.46 m, ring still 5.9 m. Should be three a side, about 1.9 m apart, ring about 5.7 m |
| 13 Splay of the drum windows | **open, unchanged** | still one thin green ring with small diamonds; should fill about half of the splay, diamonds about 0.35 m |
| 14 Tower: David, east door, open bell storey | **still wrong** | script unchanged; the bell openings still hold dark glass |
| 15 Opera house | **still wrong** | script still has six shields between the windows and no round stones |

Counted: five right (1, 2, 4, 5 and, where seen, 6), three better (3, 9, 10), seven open (7, 8, 11, 12, 13, 14, 15).

Other open points: the gilded ball is **now right**. The leaves on the gables are still smooth turnips.

### The bare wall on the north side

Yes, it was bare in April 1505. Poggi 1909 (appendix to part I, pp. LXI ff.) prints Settimanni's diary for 22 January 1586 in the Florentine year, that is 1587. It says that Uguccioni, head of the works, had just had the marble finished on both flanks, "which had not been carried up to the roof, and most of all the flank towards the north, where the facing was done to little more than half". Poggi p. XXI, note 2, adds that the gallery on the north was finished under the same Uguccioni.

- **Height:** the wall ends at the gallery, about 29 to 31 m. Little more than half is about 16 to 18 m. We have rough stone from 15.4 to 17.1 m upwards: this fits.
- **Only there:** the bare field belongs to the aisle wall. The nave wall above it and the chapels keep their marble, as built.
- **Not known:** the exact line, whether it was level, and the look of the stone. Rough brown stone with holes is an estimate after the bare band of the drum. No text I have speaks of plaster, so do not plaster it.
- **Advice:** keep it. If it looks empty, give it what belongs to an unfinished wall: bands of slightly different stone from year to year, stones left sticking out for the marble, rain marks. No windows and no invented patterns.

A web search brought only an extract of a state catalogue entry that links Uguccioni with a band of plain panels on the cathedral; I could not read the entry itself.

### Distance of the north row: unknown

Doc. 387 asks for 27 br = 15.8 m from the piers to the church wall. Built are 20 to 21 m along the nave (mesh), because the row stands on the house fronts of today. Guasti wrote in 1887 that the piers could still be seen there, which speaks for today's line. The two do not agree and I found nothing that settles it. Leave it, and mark it as an estimate.

### New faults

| No. | Fault | Should be | Seen from |
|---|---|---|---|
| 1 | West front: places of the figures. I passed this at the second look by counting only; that was my mistake | Poggi 1909, pp. LV-LVI, after the drawing. **Lowest order:** only the four evangelists; on the four piers and beside the side doors false windows without figures. We have a figure at x -18.8 and one at +18.8. **Second order:** beside the main door Stephen, Lawrence, Victor and Barnabas in four large niches under a straight entablature, each with two angels. We have four single figures under pointed gables, no angels. Each side door stands between two double niches with triangular gables: four figures at the north door, none at the door towards the tower. We have one niche a side at both doors. Four standing figures on the piers: missing. **Third order:** only the four Doctors and Boniface with his deacons; our two figures right of the main door at 13 m are not in the text. **Fourth order, just begun:** two large statues on the piers beside the small round window on the right: missing | 80 m |
| 2 | Tower: open square holes under the parapet at the corners | the projecting top runs round the corner without a gap | 60 m |
| 3 | Column of San Zanobi: the iron ring is made of straight bars that stick out past the shaft | a round ring close to the shaft | 20 m |
| 4 | Houses south of the cathedral, seen from the south and above (3_south, cs): roofs and strips of wall hang in the air, lower walls are missing. In 7_canons the sky shows through upper windows | closed houses on all sides. This may belong to the city model, not to the cathedral | 150 m |

### What to do now, most visible first

1. Close the houses south of the cathedral.
2. West front: put the figures where Poggi has them (new fault 1).
3. Baptistery: grid and inner arch line (fix put()), pale capitals, darker porphyry.
4. Foot of the tower: shields, blue lozenges with figures.
5. Nave: three panels a side, 1.9 m apart, ring 5.7 m. Drum windows: broad diamond band.
6. Tower: open bell storey, closed corners under the parapet, David, no relief behind the east door figures.
7. Feathered wings, curled leaves on the gables.
8. Opera house: seven shields over the arches, a round lamb stone at each end.
9. Dirt and broken corners on the top edge of the front; round ring on the column of San Zanobi.
10. Send pictures from open places of the Canonici door, the Mandorla, the Opera house and the east door of the tower. Cameras that should stand in the open (x, height, z; calculated, not tried): Canonici door from 37.7, 51, 32 to 37.7, 56, 17; Mandorla from 40, 51, -40 to 40, 56, -25; Opera house from 131, 52, 14 to 141, 56, -1; tower door from -10, 50.5, 28 to -18.7, 52.5, 28; north row from -5, 50, -30 to 30, 54, -46.

**Verdict of the third look: does not pass yet.** The outline, the dome, the drum, the north wall and the north row now hold from the air. What fails is the sculpture and inlay seen from the square, and the open houses on the south. "Completely accurate" still cannot be claimed: the old front, the row, the column, the Bigallo and the Opera house rest partly on estimates.

## Fourth look, 1 January 2027, models of git 8bb9ea8

**What was judged.** The fine (cine) models of cathedral, tower, Baptistery, Opera house, north row and square, with their marble plates, drawn in the container with a simple ray caster of my own: 23 useful pictures. My colours are plain test colours and the roof tiles of nave and tower are left out, so I say nothing about tone, wall texture or nave tiles. The film itself and the Unreal scene were not seen. "Script" means read in the code. "By eye" means no measure was taken. Heights marked h are counted from the door lintel.

### The ten jobs of the third look

| Job | State | What I see |
|---|---|---|
| 1 Houses south of the cathedral hang in the air | **open, not checked** | not part of these models; I found no note that it is solved |
| 2 West front after Poggi pp. LV-LVI | **partly** | the layout is now right: evangelists alone in the lowest order, four saints with eight angels under a straight entablature, double niches at the side doors filled only on the north, four figures on the piers, two large statues on the southern piers. Faults 1, 5, 6 and 9 below remain |
| 3 Baptistery: grid, inner arch line, capitals, porphyry | **done** | grid, arch line and pale capitals seen; porphyry: dark red is set, tone not judged |
| 4 Foot of the tower | **done** | shields on the faces of the corner buttresses, white figures on blue in the upper lozenges |
| 5 Nave panels and ring, drum windows | **done** | three panels a side, smaller ring, broad band of green and pink diamonds |
| 6 Tower: bell storey, corners, David, east door | **partly** | bell storey open, no relief behind the east door figures, two crowned kings on the north (script). The holes at the corners are closed, but the crown has the wrong form, fault 2 |
| 7 Feathered wings, curled leaves | **partly** | wings good on the front and the Mandorla; on the Baptistery they fall into loose lumps, fault 3. The gable leaves are open loops of ribbon, fault 10 |
| 8 Opera house: seven shields, two round stones | **partly** | number and place right; only two patterns take turns (lamb, green form). Guasti 1887 doc. 393 asks for seven different arms |
| 9 Top edge of the front, ring on the column of San Zanobi | **partly** | ring now round and close to the shaft; the edge is fault 9 |
| 10 Open views of Canonici door, Mandorla, Opera house, tower door | **done** | I made them myself |

### Faults, ranked by what the film shows

| No. | Fault | Should be, with measure | Source | Seen from |
|---|---|---|---|---|
| 1 | **Heads hidden behind the door arches.** The inner arch orders stand in front of the lunettes and cut the groups. Main door: the saints beside the Madonna are headless. Their heads reach h +1.69 m, the innermost order opens only to h +0.49 m there, the next to h +0.97. The Madonna reaches h +2.19, the opening h +1.33. Curtain angels h +1.39, opening below h. South door: outer apostles h +1.64, opening h +0.09. Canonici door: Madonna h +1.82, opening h +1.33; angels about h +1.27, opening h +0.61. Mandorla: heads of the mosaic h +1.55, opening h +0.75 | every figure whole inside the opening. Let the inner orders stop beside the lunette, or make the lunette as wide as the outer order and scale the groups to the opening | script, calculated with the arch function; pictures. That the groups filled the lunettes: Poggi 1909 pp. XXVIII ff. | 40 m, main door on the film line |
| 2 | **Crown and bell storey of the tower.** Ours: straight chamfer, round arches, two arches with ragged ends at each corner, a blank white wall above them, one plain white panel with a thin green line on each buttress, square window posts, a plate with a single four-leaf hole | (a) the crown follows the corner buttress: it stands forward round it and steps back to the side; (b) tall stepped brackets with pointed little arches, close and even round the corner, 3 to 4 on the front of a corner; (c) above them a pink course and a band of white squares with dark stars, then the pierced parapet; (d) under the brackets a patterned band that also runs round the buttresses; (e) in the bell storey several strings round each buttress, and in every field two upright pink strips to a face; (f) round slender posts with capitals and open tracery of linked arches with several small holes. I had not raised this before; my miss | photograph 006099 (top), 006084 (windows below); by eye | 80 m |
| 3 | **Baptistery, groups over the east and south doors.** Wing tips hang as separate lumps beside the wing; faces are blank, hands are stumps; Christ on the south wears what looks like tight trousers | closed wings and carved faces, as the builder's own figures on the west front have. Use those instead of sculpt.carved() with wings=True | pictures; subjects as in section on the Baptistery | 15 m, on the film line |
| 4 | **North side doors are mirror-wise.** portal() is given flip=sgn and never uses it, so what is meant for the left stands on the right. Mandorla gable: Thomas kneels at the viewer's right, the bear at the left | Thomas at the bottom left, the bear at the oak at the bottom right. The mosaic turns with it: the script means the angel to be at the left and it stands at the right; for the mosaic itself I found no text that names the sides | web search, extracts only (the pages were not read): Bluffton University page on the cathedral, and others; script duomo.py lines 340, 393, 472 | 40 m |
| 5 | **Four of the eight small angels are headless**: those left of the main door run into the shelf of Boniface VIII | angel heads end at 12.75 m, the underside of the shelf is at 12.65 m and stands 0.65 m further out. Angels 0.70 m high instead of 0.92, or lower the niches | script; picture | 30 m, on the film line |
| 6 | **Boniface VIII, his two deacons and the four Doctors** are smooth dolls with knob heads, next to well carved evangelists. **The shelves of the double niches** run as white beams across the gables of both side doors | carved figures as elsewhere. End the shelf at the gable: it begins 1.1 m from the middle of the door, the gable is still 2.0 m wide to each side at that height, so 0.9 m too long on each side | pictures, script | 25 m, on the film line |
| 7 | **Dome, the 72 round openings are shut.** The mortar bed runs through behind them at 8 cm, so they look like pale dishes. The same bed shows pale in the small holes of lost tiles | dark holes: cut the bed where the opening is, so that the reveal of 0.75 m shows; make the small holes dark too | rays shot into the mesh; photograph dome_day | 60 m |
| 8 | **Dome ribs too broken.** Bites up to 11 cm along nearly every block, they look like crumpled cloth from close by | straight clean edges with a joint now and then, damage rare | photograph dome_day; by eye; depth from cupola.py rib() | 30 m |
| 9 | **Top edge of the front reads as battlements**: square steps 0.7 to 1 m high, 2 to 3 m wide | the true edge is unknown; take steps of one course, 0.2 to 0.4 m, of uneven length | measured in the picture; estimate | 80 m |
| 10 | **Mandorla, the rest.** On the side pinnacles stand an angel and a crowned saint with a cross. Two trumpet angels at the top. The bear is a lump beside a stick. Gable leaves are open loops, also on the other doors | two prophets (Donatello, 1406 to 1408); three angels making music at the top; a bear one can recognise; the Virgin reaches out to Thomas with the girdle, of copper since 1435; filled flower-like leaves | Poggi 1909 pp. LXX-LXXII, docs 362, 366, 392, 398; three angels: search extract only; leaves: photograph 006084 | 40 m |
| 11 | Opera house: two patterns take turns on the seven shields | Church, King, People, Commune, Guelf party, the halved arms, Liberty | Guasti 1887 doc. 393 (21 November 1390) | 25 m, away from the film line |

Faults 1, 3, 5 and 6 lie between the Baptistery and the front, 2 on the turn round the tower, 7 and 8 on the pass of the dome. They come first. 4 and 10 show only if the camera looks at the north side.

### What now holds

Outline and proportions, the bare north wall with two bays of gallery, the drum with its raw band, the nave, the foot of the tower, the grid of the Baptistery, the order of the figures on the front, the column of San Zanobi as far as it is known.

### What can never be known

Unless a new drawing or document turns up:

- **Old west front:** exact places, sizes and faces of most figures. There is the drawing made before the front was pulled down in 1587, a fresco, Poggi's documents and scattered statues. Our heights are estimates.
- **Edge of the unfinished marble** on the front and the north side: where it ran and how it looked.
- **North row:** what filled its arches, its upper floors, and its distance from the church (15.8 m in doc. 387 against 20 to 21 m built).
- **Column of San Zanobi** in detail, and the iron tree on it.
- **The giant on the north tribune:** his height; 5 m is a guess.
- **Tower:** what stood over the east door, when the arch to the church went, which bells hung there on that day and how.
- **Baptistery, east door:** whether Tino's Virtues were still up in April 1505.
- **Bigallo:** first form of the upper storey. **Canons' wall:** its height.
- **Colour and gilding** left on the sculpture in 1505, and how dirty each wall was.

**Verdict of the fourth look: does not pass yet, and it is close.** From 60 m and more the group now holds, except for the crown of the tower. From 5 to 40 m faults 1 to 8 still catch the eye. "Completely accurate" can never be claimed; the fair words are: true to the sources where there are sources, and a marked estimate elsewhere.
