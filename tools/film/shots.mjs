// Camera moves for the path traced films, in the terms of src/cine/path.js; they come on top of the list of src/cine/shots.js.
// reach: how far the export goes with single tiles and joinery (docs/FILM.md): every tile costs time in every frame of a moving shot
// follow: x to the machine's right, y up, z behind it (so a negative z flies ahead of it and looks back)
export default {
  // behind and to the left of the machine, into the low sun: the tower and the dome ahead on the right, the roofs below
  sunward: { take: 'duomo', from: 5.6, seconds: 6, place: 'florence', time: 'golden', reach: { light: 190, slabs: 200, people: 200, cine: ['duomo', 'campanile', 'baptistery'] }, mount: 'follow', aim: [0, .2, 0], fstop: 8, hand: .9,
    turn: [[0, -6, 8, 6], [2.25, -15, 17, 17], [6, -10, 11, 9]],      // it climbs and banks a little more than in the take, so that the sun comes through the linen
    keys: [[0, -3.4, 2.2, 7.9, 21, 0, -.25, .02], [4, -3.0, 2.0, 7.3, 21, -1, -.30, .0], [6, -2.8, 1.9, 7.0, 21, 0, -.31, .0]] },
  // ahead of it and at its height, looking back: the machine on the horizon, the tower and the dome behind it
  meet: { take: 'duomo', from: 17.3, seconds: 4, place: 'florence', time: 'golden', reach: { light: 190, slabs: 200, people: 200, cine: ['duomo', 'campanile', 'baptistery'] }, mount: 'follow', aim: [0, .2, 0], fstop: 8, hand: .9,
    keys: [[0, -4.6, .75, -6.4, 24, 0, .13, .05], [4, -3.6, .55, -6.8, 24, 1, .14, .06]] },
  // over the river into the low sun: Ponte Vecchio passes under the machine, the water glitters down to the next bridges
  river: { take: 'arno', from: 0, seconds: 6, place: 'florence', time: 'golden', reach: { light: 230, slabs: 160, people: 240, more: 90, around: [[-240, 505, 45], [-300, 470, 40], [-230, 567, 60]], smoke: 14, birds: 18, deck: { line: [[-212, 50.19, 522], [-220, 50.66, 544], [-228, 51.04, 560], [-234, 51.24, 572], [-241, 51.28, 586], [-249, 51.08, 603], [-254, 51.06, 612]], half: 3.0, n: 46 }, nets: [[-300, 566, .4, 9], [-345, 545, .5, 9], [-330, 476, .5, 9]], life: { raft: [[-352, 519, .52, 1, 1, 1, 1, 0], [-366, 524, .47, 1, 1, 1, 1, 0]], boat1: [[-303, 553, .42, 1, 1, 1, 1, 0]], boat_sand1: [[-287, 511, .58, 1, 1, 1, 1, 0]], boat4: [[-258, 528, .50, 1, 1, 1, 1, 0]] }, cine: ['ponte_vecchio', 'bridgehead', 'ponte_santa_trinita', 'torri_apostoli'] }, mount: 'follow', aim: [0, .2, 0], fstop: 8, hand: .9,
    turn: [[0, 0, 9, 7], [2.8, -5, 13, 11], [6, 0, 9, 5]],
    keys: [[0, -2.4, 2.5, 7.0, 18, 0, .12, .04], [6, -1.5, 1.6, 6.5, 20, 1, .10, -.10]] },
  // from the nose of the machine back and down: the wooden figure, its hands on the bar, the river and the roofs far below and out of focus
  hands: { take: 'arno', from: 1.2, seconds: 4, place: 'florence', time: 'golden', reach: { light: 150, slabs: 160, people: 200, more: 40, around: [[-230, 567, 75]], cine: ['ponte_vecchio', 'bridgehead', 'ponte_santa_trinita', 'torri_apostoli'] }, mount: 'craft', aim: [.02, -.17, -.40], focus: .92, fstop: 4, hand: .5,
    keys: [[0, -.64, .30, -1.06, 24, 0, .16, .02], [4, -.50, .36, -1.12, 26, 0, .10, .02]] },
};
