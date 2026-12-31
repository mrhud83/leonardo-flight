// The shot list. keys: [t, x, y, z, focalMm, rollDeg, screenX, screenY(, aimX, aimY, aimZ)]  (see path.js)
// follow/craft: x right, y up, z behind. Places are a first pass until the city is standing; then each one is framed by eye.
const HERO = { duomo: [0, 0, 190], signoria: [-10, 420, 150], vecchio: [-240, 560, 190], croce: [560, 520, 170] };
export default {
  // from the south, keeping pace: the machine crosses low in the frame and the whole dome slides behind it
  dome: { take: 'duomo', from: 8, seconds: 8, place: 'florence', time: 'golden', mount: 'world', fstop: 8, hand: .8, hero: [HERO.duomo],
    keys: [[0, 69, 95, 96, 27, 0, .06, -.4], [4, 27, 89, 95, 28, 0, 0, -.42], [8, -19, 88, 92, 29, 0, -.06, -.44]],
    tall: { keys: [[0, 70, 95, 98, 36, 0, 0, -.34], [4, 28, 89, 97, 37, 0, 0, -.36], [8, -18, 88, 94, 38, 0, 0, -.38]] } },
  // clamped to the left spar, looking back along the cloth at the pilot
  spar: { take: 'arno', from: 4, seconds: 6, place: 'florence', time: 'golden', mount: 'craft', aim: [0, .1, .2], fstop: 4, hand: .5, hero: [HERO.vecchio],
    keys: [[0, -3.9, .9, -2.2, 18, 0, .1, 0], [6, -3.7, .8, -2, 20, 0, .06, 0]],
    tall: { keys: [[0, -3, 1, -2.4, 16, 0, 0, 0], [6, -2.8, .9, -2.2, 17, 0, 0, 0]] } },
  // camera plane over the roofs, falling in behind as it dives
  dive: { take: 'dive', from: 3, seconds: 9, birds: [[5, 'swift', -1, 10]], place: 'florence', time: 'morning', fstop: 8, ev: .7, hand: 1.4, hero: [HERO.duomo, HERO.signoria],
    keys: [[0, 16, 3, 10, 32, 3, -.2, 0], [4, 7, 4, 17, 28, -4, -.05, .1], [9, -3, 2.2, 13, 24, -6, .1, .1]],
    tall: { keys: [[0, 11, 3, 13, 22, 3, 0, 0], [4, 5, 4, 18, 20, -4, 0, .15], [9, -2, 2.2, 14, 18, -6, 0, .15]] } },
  // the slow heavy climb over Santa Croce at first light: past the beating wings to the dome half a mile away
  climb: { take: 'climb', from: 2, seconds: 8, birds: [[4.5, 'jackdaw', 1, 14]], place: 'florence', time: 'dawn', fstop: 8, hand: 1.4, hero: [HERO.croce, HERO.duomo],
    keys: [[0, 17, .6, 21, 62, 0, .12, .1], [8, 15, -1.4, 18, 58, 1, .04, .16]],
    tall: { keys: [[0, 15, .6, 19, 60, 0, 0, .12], [8, 13.5, -1.6, 16.5, 56, 1, 0, .18]] } },
  // the owner's terrace picture: Giotto's tower, dome and Palazzo Vecchio in one long-lens frame, the machine crossing in front
  terrace: { take: 'duomo', from: 4, seconds: 10, place: 'florence', time: 'golden', mount: 'world', aim: 'world', focus: 900, fstop: 5.6, hand: .6, hero: [HERO.duomo, HERO.signoria, [-240, 1030, 90]],
    keys: [[0, -246, 112.6, 1032, 70, 0, 0, 0, 60, 78, 0], [10, -237, 112.9, 1028, 76, 0, 0, 0, 66, 80, 0]],
    tall: { keys: [[0, -246, 112.6, 1032, 90, 0, 0, 0, 70, 74, 0], [10, -237, 112.9, 1028, 96, 0, 0, 0, 74, 76, 0]] } },
  // the owner's street picture: over the south end of Ponte Vecchio, the dome closing the street (phone frame first; the wide one is cropped tighter)
  street: { take: 'duomo', from: 0, seconds: 8, place: 'florence', time: 'midday', mount: 'world', aim: 'world', focus: 160, fstop: 5.6, hand: .7, hero: [HERO.vecchio, [-263, 634, 60]],
    keys: [[0, -263.6, 56.2, 636, 48, 0, 0, 0, -196, 61, 500], [8, -262.8, 56.9, 633, 52, 0, 0, 0, -194, 63, 500]],
    tall: { keys: [[0, -263.6, 56.2, 636, 44, 0, 0, 0, -196, 61, 500], [8, -262.8, 56.9, 633, 48, 0, 0, 0, -194, 63, 500]] } },
  // the two views of the flight itself. First: the wooden pilot's own eyes, his hands on the bar, looking ahead, down at his hands (they come into focus, the city goes soft), left, right along the wing, and ahead again
  eyes: { take: 'climb', from: 2, seconds: 24, place: 'florence', time: 'golden', view: 'gopro', hero: [HERO.croce, HERO.duomo],
    birds: [[3.4, 'swift', 1, 7], [4.6, 'swallow', -1, 7], [12, 'dove', -1, 10], [15.6, 'swift', 1, 7], [22, 'swift', 1, 7]],      // [second, kind, side, metres]: who comes past
    look: [[0, 0, 0], [3, 0, 0], [6, 0, -62], [8, 0, -62], [12, 58, -6], [13, 58, -6], [20, -66, -12], [21, -66, -12], [24, -20, -4]] },
  // second: straight behind and overhead, the whole machine under the camera
  // out over the fields, and the gust that turns you back to the city
  edge: { take: 'edge', from: 7, seconds: 17, place: 'florence', time: 'golden', view: 'chase', fstop: 13, birds: [[12.5, 'swift', 1, 8]], hero: [] },
  edgeeyes: { take: 'edge', from: 7, seconds: 17, place: 'florence', time: 'golden', view: 'gopro', birds: [[12.5, 'swift', 1, 8]], hero: [] },
  overhead: { take: 'arno', from: 4, seconds: 12, place: 'florence', time: 'golden', view: 'chase', fstop: 13, birds: [[4, 'dove', 1, 9], [8.5, 'swift', -1, 7]], hero: [HERO.vecchio] },
};
