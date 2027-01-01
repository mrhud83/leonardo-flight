// Nibbio craft: every part of the machine, built once at start-up from the rig. All shapes are original.
import { Builder, V, LAYER, MODE, rng, noise, resample, spline, table, smoothTable, smooth, mix, clamp } from './geo.js';
import * as RIG from './rig.js';
const { FRAME, SPARS, RIBS, CLOTH_WING, TAIL, PILOT, CORDS, HINGE, leadingCurve, midCurve, tipCurve, tailTopCurve, tailLowCurve, tailCentreCurve, tailBowCurve, wingSurface } = RIG;

export const BONE = { body: 0, pelvis: 1, waist: 2, chest: 3, neck: 4, head: 5, upperArm: [6, 7], foreArm: [8, 9], hand: [10, 11], thigh: [12, 13], shin: [14, 15], foot: [16, 17], upright: [18, 19], drum: [20, 21], wheel: [22, 23], lower: [24, 25], roller: [26, 27], count: 28 };
export const ROPE = { cord: [[0, 1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12, 13]], butt: [14, 15], hang: [16, 17], count: 18 };
export const rowOfV = (v, hem = CLOTH_WING.clothEnd) => (-.85 + Math.sqrt(.7225 + .6 * v / hem)) / .3 * (CLOTH_WING.nv - 1);
/** Nothing on the machine is ruler-straight: slow bends of a few millimetres, different on each wing. Everything that rides on the wing or the tail (wood, rope, cloth, cords) takes the same bend, so all stays joined. p in the rest frame. */
export function bendWood(p, tail, side, out = [0, 0, 0]) {
  if (tail) { const A = .0065 * smooth(.92, 1.55, p[2]), a = p[2] * 1.7, b = p[0] * 1.3; out[0] = p[0] + A * noise(a, b, 41) + A * .4 * noise(a * 2.9, b, 43); out[1] = p[1] + A * noise(a, b, 47) + A * .4 * noise(a * 2.7, b, 49); out[2] = p[2]; return out; }
  const x = Math.abs(p[0]), A = .0095 * smooth(.92, 1.5, x), q = side ? 60 : 20, a = x * 1.9, b = p[2] * .9; out[0] = p[0]; out[1] = p[1] + A * (noise(a, b, q) + .45 * noise(a * 2.6, b, q + 3)); out[2] = p[2] + A * (.8 * noise(a, b, q + 7) + .45 * noise(a * 2.3, b, q + 9)); return out;
}
/** Hand stitches are never evenly spaced: shift of stitch i on rib q, in pitches. The cloth picture (author_textures.py) uses the same rule for its holes and puckers. */
export const stitchShift = (i, q, side) => .17 * Math.sin(i * 2.399 + q * 1.7 + side * 3.1) + .11 * Math.sin(i * 5.13 + q * .9 + side * 1.3);
export const stitchSpan = (i, q) => .0175 + .0028 * Math.sin(i * 3.7 + q * 2.1), stitchSkew = (i, q) => .0095 + .0042 * Math.sin(i * 1.93 + q * .8 + 1);          // half width and slant; the thread dips into the cloth at (+-span, +-skew)
export const tailStitch = (i, q) => [i - .4 + .13 * Math.sin(i * 2.399 + q * 1.7) + .07 * Math.sin(i * 5.13 + q * .9), .019 + .004 * Math.sin(i * 1.93 + q * .8 + 1)];          // tail: place in pitches, slant
const tone = (r, k = .2) => { const a = 1 + (r() - .5) * k, w = 1 + (r() - .5) * k * .35; return [a * w, a, a / w]; }, tint = (t, k) => t.map(x => x * k);
const RUST = [.98, .80, .74], DARK = [.52, .50, .50], PALE = [.92, .92, .92], CUT = [2.0, 1.95, 1.95], OLD = [.78, .76, .72], DRIVE = [.60, .53, .44], DRIVE_R = .0043;          // DRIVE: the ropes that the feet pull, brown with grease and handling
/** Where the drive rope is tied to the butt of a root pole, from the axis of the pole: on its back. */
export const TIE = [.010, SPARS.root.radius + .005];

/* ------------------------------------------------------------------ frame */
function frame(b, lite) {
  const R = b.rnd, B = FRAME.board, cb = FRAME.crossbar; b.tag = 'frame'; b.set({ mode: 0, index: 0, layer: LAYER.timber, tint: [.80, .77, .74], ao: 1 });
  const top = B.topY, th = B.thickness, mid = top - th / 2;
  b.plank([-B.halfWidth, mid, B.frontZ + B.frontBlock / 2], [B.halfWidth, mid, B.frontZ + B.frontBlock / 2], [0, 0, 1], B.frontBlock, th, { edge: .0038, loft: { uo: .1, vo: .05 } });
  for (const s of [1, -1]) {
    b.tint = tone(R); b.plank([s * .138, mid - .004, B.frontZ + B.frontBlock - .02], [s * .138, mid - .004, B.backZ + .03], [1, 0, 0], .052, th * .86, { edge: .004 });
  }
  for (const [x, w] of [[-.071, .062], [.003, .070], [.073, .060]]) { b.tint = tone(R, .4); b.plank([x, top - .022, B.frontZ + B.frontBlock - .004], [x + (R() - .5) * .006, top - .024, B.backZ - R() * .02], [1, 0, 0], w, .020, { edge: .004, bow: -.003 }); }
  b.tint = OLD; for (const z of [-.18, .02, .17]) b.plank([-.165 - (z === .02 ? .062 : 0), top - th - .011, z], [.165 + (z === .02 ? .062 : 0), top - th - .012, z + .004], [0, 0, 1], .042, .024, { edge: .004 });
  // short iron staples driven in along the front edge, sunk and dull, leaning like "/"
  b.layer = LAYER.iron; b.tint = [.62, .60, .55];
  if (!lite) for (let i = 0; i < 12; i++) { const x = -.142 + i * .0258 + (R() - .5) * .004, y = top - .018, z = B.frontZ, q = R() * .003; b.pole([[x + .011, y - .010, z + .004], [x + .0095, y - .009, z + .0002], [x - .0095 - q, y + .008, z + .0002], [x - .011 - q, y + .009, z + .004]], .0008, { rough: .5, knots: 0, m: 5, step: .006 }); }
  // the hand bar
  b.layer = LAYER.timber; b.tint = [1.18, 1.12, 1.02];
  b.pole([[-cb.halfLength, cb.y, cb.z], [-.2, cb.y - .002, cb.z], [.2, cb.y + .001, cb.z], [cb.halfLength, cb.y, cb.z]], cb.radius, { m: 18, knots: 3, rough: .7, endTint: CUT, marks: [1, -1].flatMap(s => [[[s * PILOT.joints.wrist[0], cb.y, cb.z], .062, .0006, .48], [[s * .5085, cb.y, cb.z], .02, .001, .5]]) });
  for (const s of [1, -1]) {
    b.set({ index: 0, layer: LAYER.timber, tint: [1.3, 1.25, 1.15] });
    b.dowel([s * .530, cb.y, cb.z], [.08, 1, .05 * s], .105, .0085); b.dowel([s * .436, cb.y, cb.z], [-.05, 1, .1], .10, .0085);
    // forged side straps from the rear of the board out to the bar
    const p = [[s * .168, top - .050, B.backZ + .026], [s * .174, top - .050, B.backZ - .02], [s * .264, top - .051, .050], [s * .390, top - .054, -.140], [s * .492, top - .055, -.284], [s * .507, top - .055, -.312], [s * .5085, top - .055, cb.z], [s * .5085, top - .055, cb.z - .034]];
    b.layer = LAYER.iron; b.tint = [1.05, 1.0, .98]; b.band(spline(p, 40), [0, 1, 0], .058, .0065, { rough: .7 });
    b.band([[s * .165, top - .05, B.backZ + .034], [s * .05, top - .05, B.backZ + .037], [s * .0, top - .05, B.backZ + .037]], [0, 1, 0], .050, .0055, { rough: 1.6 });
    for (const [x, z] of [[.1745, .19], [.1745, .16], [.19, .125]]) for (const dy of [-.014, .013]) b.nail([s * x, top - .05 + dy, z], [s, 0, 0], .0052);
  }
  hoop(b, lite); saddle(b, lite); hangers(b, lite); bow(b, lite); wheels(b, lite);
}
function hoop(b) {
  const H = FRAME.hoop, w = H.halfWidth; b.set({ mode: 0, index: 0, layer: LAYER.iron, tint: [1.05, 1.0, .98], ao: 1 });
  const p = [[-.158, H.footY - .055, H.z + .006], [-.166, H.footY, H.z], [-w * 1.005, -.06, H.z - .002], [-w, .03, H.z - .003], [-w * .88, .105, H.z - .003], [-w * .56, .163, H.z - .002], [0, H.topY, H.z], [w * .56, .163, H.z - .002], [w * .88, .105, H.z - .003], [w, .03, H.z - .003], [w * 1.005, -.06, H.z - .002], [.166, H.footY, H.z], [.158, H.footY - .055, H.z + .006]];
  b.band(spline(p, 90), [0, 0, 1], H.band * .9, H.thick * .86, { rough: .75, step: b.D < .5 ? .02 : .009 });
  for (const s of [1, -1]) {
    b.tint = [1, .9, .85]; for (const y of [-.170, -.192]) b.nail([s * .1665, y, H.z + .008], [s, 0, 0], .0055); b.nail([s * .06, H.topY - .006, H.z + .012], [s * .25, 1, 0], .0045); b.nail([s * .06, H.topY - .006, H.z - .012], [s * .25, 1, 0], .0045);
    b.eye([s * .172, .072, H.z], [s, .5, 0], [0, 0, 1], .0068, .0019);
    // turned cleats on the shoulders of the hoop
    b.layer = LAYER.timber; b.tint = [.85, .82, .76]; const c = [s * .118, .150, H.z + .004], ax = V.norm([s * .55, .62, .38]);
    b.lathe(V.mad(c, ax, -.030), ax, [[0, .015], [.008, .017], [.014, .012], [.026, .0105], [.034, .017], [.046, .019], [.052, .013], [.060, .013], [.066, .0175], [.074, .0165]], { m: 18, bevel: .003, ring: {}, loft: { cap: [true, true], endTint: CUT } });
    b.dowel(V.mad(c, ax, .020), [-ax[1], ax[0], .2], .052, .006); b.layer = LAYER.iron;
  }
}
function saddle(b) {
  // chunky block that rides on both root poles, with one thick round pin through its head and the axle of the upper rope wheels behind
  const S = FRAME.centreStirrup, zf = SPARS.root.z.L, zr = SPARS.root.z.R, y = SPARS.root.y, Wh = FRAME.wheels, U = Wh.upper; b.set({ mode: 0, index: 0, layer: LAYER.timber, tint: [.84, .82, .74], ao: 1 });
  b.plank([0, y + .086, zf - .062], [.001, y + .088, zr + .055], [1, 0, 0], .086, .094, { edge: .010, rough: 1.4 });
  b.plank([.001, y + .148, zf - .050], [.001, y + .147, zf + .050], [1, 0, 0], .078, .046, { edge: .012, rough: 1.5 });
  b.tint = [.76, .73, .66]; b.plank([0, y - .068, S.z[0] + .035], [0, y - .068, S.z[1] + .03], [1, 0, 0], .058, .044, { edge: .008 });              // under block, carries the hoop
  b.plank([0, y - .092, FRAME.hoop.z - .016], [0, y - .038, FRAME.hoop.z - .016], [1, 0, 0], .050, .032, { edge: .005 });
  for (const [z, w] of [[zf, .062], [zr, .056]]) { const r = .0475, p = [[0, y + .070, z - r * .98], [0, y + .01, z - r], [0, y - .024, z - r * .82], [0, y - r * .93, z - r * .3], [0, y - r * .93, z + r * .3], [0, y - .024, z + r * .82], [0, y + .01, z + r], [0, y + .070, z + r * .98]]; b.tint = [.80, .77, .68]; b.band(spline(p, 40), [1, 0, 0], w, .013, { rough: 2.2, step: .012 }); }   // bent wooden stirrups
  b.layer = LAYER.timber; b.tint = [.95, .92, .82]; b.dowel([.002, y + .147, zf - .034], [0, .02, 1], .135, .0225, { m: 18, knots: 0, endTint: CUT }); b.dowel([.002, y + .150, zf - .078], [.10, 1, 0], .088, .0068);
  b.tint = [.72, .69, .62]; for (const q of [1, -1]) b.plank([q * .052, y + .060, U.z], [q * .050, U.y + .032, U.z], [0, 0, 1], .046, .020, { edge: .005 }); b.dowel([0, U.y, U.z], [1, .006, 0], .500, .0115, { m: 14, knots: 1, rough: .7 });
  b.layer = LAYER.iron; b.tint = [.8, .72, .66]; b.eye([.045, y - .088, FRAME.hoop.z + .02], [1, -.4, 0], [0, 0, 1], .008, .0022);
}
function hangers(b) {
  // the two hanging pegs: they slide in lugs beside the board and rise and fall with the beat
  const H = FRAME.hangers; for (const s of [1, -1]) {
    b.set({ mode: 0, index: BONE.roller[s > 0 ? 0 : 1], layer: LAYER.timber, tint: [.86, .83, .74], ao: 1 }); b.pole([[s * H.x, H.topY + .070, H.z], [s * (H.x - .001), -.33, H.z + .001], [s * H.x, H.bottomY - .016, H.z]], .0115, { m: 12, rough: .8, knots: 1 });
    b.tint = [1.12, 1.08, 1.0]; const c = [s * H.x, H.bottomY, H.z]; for (const k of [1, -1]) b.lathe(V.mad(c, [1, 0, 0], k * .012), [k, 0, 0], [[0, .0095], [.003, .0105], [.008, .0085], [.013, .0105], [.0165, .0165], [.0185, .0168]], { m: 18, loft: { cap: [true, true], endTint: [1.9, 1.8, 1.75], bevel: .0015 } });
    b.layer = LAYER.iron; b.tint = [.7, .68, .64]; b.pole([[s * H.x - .033, H.bottomY, H.z], [s * H.x + .033, H.bottomY, H.z]], .0038, { m: 8, rough: .4, knots: 0 });
    b.eye([s * H.x, H.topY + .068, H.z], [0, 1, 0], [1, 0, 0], .0075, .0022);
  }
}
function bow(b) {
  // front of the tail: a clean open hoop, a square block with a round pin on each shoulder, two short posts down to the board
  const T = TAIL, W = T.bow, w = W.halfWidth, z = T.bowZ; b.set({ mode: 0, index: 0, layer: LAYER.timber, tint: [.80, .78, .70], ao: 1 });
  const p = [[-w * .985, -.115, z], [-w, -.050, z], [-w * .985, .015, z], [-w * .87, .075, z], [-w * .62, .122, z], [-w * .32, .145, z], [0, W.topY, z]], q = [...p, ...p.slice(0, -1).reverse().map(a => [-a[0], a[1], a[2]])];
  b.band(spline(q, 90), [0, 0, 1], .054, .010, { rough: 1.0, step: .02 });
  for (const s of [1, -1]) {
    b.set({ layer: LAYER.timber, tint: [.70, .68, .61] }); const c = [s * T.top[0][0], T.top[0][1] + .016, z + .012]; b.plank([c[0], c[1], c[2] - .040], [c[0], c[1] - .008, c[2] + .044], [1, .35 * -s, 0], .050, .048, { edge: .006, rough: 1.2 });
    b.tint = [.92, .90, .80]; b.dowel([c[0], c[1] + .002, c[2] - .052], [0, .02, 1], .074, .0155, { m: 16, endTint: CUT }); b.dowel([c[0] + s * .004, c[1] + .002, c[2] + .010], [s * .5, 1, 0], .068, .0055);
    b.tint = [.72, .70, .62]; b.plank([s * .176, -.052, z + .016], [s * .160, -.196, z + .014], [0, 0, 1], .046, .034, { edge: .005, rough: 1.2 });
    b.tint = [.92, .90, .80]; b.dowel([s * .180, -.084, z + .016], [1, 0, 0], .066, .0085); b.dowel([s * .164, -.166, z + .014], [1, 0, 0], .056, .0065); }
}
/** The drive rope of one wing: where it leaves and meets the grooved wheels. s = side of the wheels; the rope belongs to the opposite wing, whose root pole crosses over. */
export function drivePath(s) {
  const W = FRAME.wheels, x = s * W.x, U = W.upper, Lw = W.lower, ru = U.radius - .004, rl = Lw.radius - .004, arc = (c, r, a0, a1, n) => Array.from({ length: n }, (_, i) => { const a = mix(a0, a1, i / (n - 1)); return [x, c.y + Math.sin(a) * r, c.z + Math.cos(a) * r]; });
  // angle 0 = aft, 90 deg = up. In at the front of the upper wheel, over the top, down to the aft side of the lower wheel, round below it and off towards the hanging peg
  const d = [Lw.y - U.y, Lw.z - U.z], a = Math.atan2(d[0], d[1]) + Math.acos((ru - rl) / Math.hypot(...d)), h = [FRAME.hangers.topY + .082 - Lw.y, FRAME.hangers.z - Lw.z], off = Math.atan2(h[0], h[1]) + Math.acos(rl / Math.hypot(...h));
  return { x, upperArc: arc(U, ru, Math.PI * .97, a, 20), lowerArc: arc(Lw, rl, a, off > a ? off - 2 * Math.PI : off, 24) };
}
function wheels(b, lite) {
  const Wh = FRAME.wheels, U = Wh.upper, Lw = Wh.lower, w = Wh.width, g = Wh.groove; for (const s of [1, -1]) { const k = s > 0 ? 0 : 1, x = s * Wh.x, P = drivePath(s);
    const sheave = (id, c, r) => { b.set({ mode: 0, index: id, layer: LAYER.timber, tint: [.98, .92, .80], ao: 1 }); b.lathe([x - w / 2, c.y, c.z], [1, 0, 0], [[0, r * .30], [.0004, r * .36], [.002, r * .40], [.0045, r * .72], [.0025, r * .80], [.0025, r * .97], [.004, r], [w / 2 - .0055, r * .995], [w / 2 - .003, r - g * .8], [w / 2, r - g], [w / 2 + .003, r - g * .8], [w / 2 + .0055, r * .995], [w - .004, r], [w - .0025, r * .97], [w - .0025, r * .80], [w - .0045, r * .72], [w - .002, r * .40], [w - .0004, r * .36], [w, r * .30]], { m: 34, bevel: .001, sec: (i, a) => 1 + .010 * noise(a * 2.2, x * 40 + r * 99) });
      for (const q of [0, 2.1, 4.2]) b.dowel([x, c.y + Math.cos(q) * r * .56, c.z + Math.sin(q) * r * .56], [1, 0, 0], w * 1.02, .0042); };
    sheave(BONE.wheel[k], U, U.radius); sheave(BONE.lower[k], Lw, Lw.radius);
    // cheeks of the lower wheel stand on the edge of the board
    b.set({ index: 0, layer: LAYER.timber, tint: [.78, .75, .67] }); for (const q of [1, -1]) b.plank([x + q * .024 - s * .004 * q, -.212, Lw.z + .004], [x + q * .022, Lw.y + .030, Lw.z], [0, 0, 1], .040, .012, { edge: .004 }); b.plank([s * .150, -.222, Lw.z], [s * .240, -.223, Lw.z + .002], [0, 0, 1], .050, .026, { edge: .005 });
    b.tint = [.95, .9, .8]; b.dowel([x, Lw.y, Lw.z], [1, 0, 0], .082, .0085); b.dowel([s * .250, U.y, U.z], [.05, 1, .1], .040, .0045);
    // the rope where it lies in the grooves, and the straight run between the wheels
    b.set({ layer: LAYER.rope, tint: DRIVE }); b.rope([...P.upperArc, ...P.lowerArc], DRIVE_R, { cap: [false, false], hairs: 200, ...(b.D > .5 && b.D < 4 ? { m: 14, step: .0055 } : {}) });
    // hand drum: two plain turned flanges and a waist, pegged through
    b.set({ index: BONE.drum[k], layer: LAYER.timber, tint: [.88, .85, .74] }); const c = [s * FRAME.drums.x, FRAME.crossbar.y, FRAME.crossbar.z]; b.lathe(V.mad(c, [1, 0, 0], -.032), [1, 0, 0], [[0, .036], [.0015, .0395], [.0050, .0410], [.0125, .0405], [.0155, .0375], [.0185, .0325], [.030, .0305], [.044, .0325], [.0480, .0380], [.0510, .0408], [.0580, .0412], [.0625, .0395], [.064, .036]], { m: 34, loft: { heart: [.011, -.007 * s] }, sec: (i, a) => 1 + .012 * noise(a * 2.4, s * 3 + i * .3) });
  }
}

/* ------------------------------------------------------------------ uprights */
function uprights(b) {
  b.tag = 'uprights'; for (const s of [1, -1]) { const k = s > 0 ? 0 : 1, zp = SPARS.root.z[s > 0 ? 'R' : 'L'], y = SPARS.root.y, U = upright(s); b.set({ mode: 0, index: BONE.upright[k], layer: LAYER.timber, tint: tone(b.rnd, .3).map((v, i) => v * [1.06, 1, .9][i]), ao: 1 });
    b.pole([U.top, V.lerp(U.top, U.end, .3).map((v, i) => v + [.003, 0, -.002][i]), V.lerp(U.top, U.end, .7).map((v, i) => v + [-.003, 0, .003][i]), U.end], [.0215, .0225, .021, .020], { m: 16, knots: 3, marks: [[U.guide, .035, .0012, .5]] });
    // iron fork that takes the pole
    b.layer = LAYER.iron; b.tint = [1.0, .95, .92]; const r = .0465, arc = []; for (let i = 0; i <= 24; i++) { const a = -Math.PI / 2 + (i / 24 - .5) * 2 * 2.25; arc.push([s * .305, y + Math.sin(a) * r, zp + Math.cos(a) * r]); } b.band(arc, [1, 0, 0], .030, .0052, { rough: 1.8 });
    { // its foot crosses the hand bar: an X of cord holds the two together, a peg through the foot keeps it from riding up
      const cb = FRAME.crossbar, D = V.norm(V.sub(U.guide, U.top)), dz = U.guide[2] - cb.z, c = [U.guide[0], cb.y, cb.z], tn = tone(b.rnd, .2).map((x, i) => x * [.60, .53, .44][i]); for (const q of [1, -1]) { const X = V.norm([q, 1, 0]), T = [X[1], -X[0], 0]; b.set({ index: 0, layer: LAYER.rope, tint: tn }); b.lash(u => ({ c: V.mad(c, T, u), X, Y: [0, 0, 1], T }), () => [[.0075, 0, cb.radius + .0004 + (q > 0 ? 0 : .0032)], [-.0075, 0, cb.radius + .0004 + (q > 0 ? 0 : .0032)], [.0060, dz, .0182 + (q > 0 ? 0 : .0032)], [-.0060, dz, .0182 + (q > 0 ? 0 : .0032)]], -.0055, .0055, .0018, { turns: 3, tail: q > 0 ? 0 : .018 }); }
      b.set({ index: BONE.upright[k], layer: LAYER.timber, tint: [1.15, 1.06, .92] }); b.dowel(V.mad(U.end, D, -.0105), [.2, 0, 1], .066, .0062, { m: 12 }); }
    const D = V.norm(V.sub(U.end, U.top)); b.pole([V.mad(U.top, D, -.012), V.mad(U.top, D, .052)], .0262, { rough: .25, knots: 0, m: 16, bevel: .002 }); for (const a of [0, 2.1, 4.2]) b.nail(V.add(V.mad(U.top, D, .030), [0, 0, 0].map((_, i) => [Math.cos(a), 0, Math.sin(a)][i] * .0262)), [Math.cos(a), 0, Math.sin(a)], .0048); }
}
export function upright(s) { const zp = SPARS.root.z[s > 0 ? 'R' : 'L'], g = [s * .245, FRAME.crossbar.y, FRAME.crossbar.z + (s > 0 ? .050 : -.050)], top = [s * .305, SPARS.root.y - .048, zp], d = V.norm(V.sub(g, top)); return { top, guide: g, end: V.mad(g, d, .036) }; }

/* ------------------------------------------------------------------ wings */
function wing(b, s, lite) {
  const k = s > 0 ? 0 : 1, M = p => [p[0] * s, p[1], p[2]], R = b.rnd, zr = SPARS.root.z[k ? 'L' : 'R'], y = SPARS.root.y; b.tag = 'wing poles';
  const W = o => b.set({ mode: MODE.wing, index: k, layer: LAYER.timber, tint: [1, 1, 1], ao: 1, ...o });
  // --- root pole running on as the leading spar, with its kink at the lashing
  W({ tint: [.92, .90, .80] }); const away = k ? -1 : 1, root = [[-.585, y + .006, zr + .042 * away], [-.45, y + .002, zr + .019 * away], [-.3, y + .001, zr + .001 * away], [-.15, y, zr], [0, y, zr], [.32, y, zr], [.50, y - .001, mix(zr, -.41, .35)], [.62, y - .010, -.408]], le = SPARS.leading.pts.slice(0), path = spline([...root, ...le], 240).map(M);
  const LP = resample(path, .02), Lr = LP.L, rr = t => { const p = LP[Math.round(t * (LP.length - 1))], x = p[0] * s; return x < .6 ? SPARS.root.radius : table(SPARS.leading.radius, clamp(leadingCurve.solve(0, Math.max(x, le[0][0])), 0, 1)); };
  const onX = x => LP.reduce((a, q) => Math.abs(q[0] * s - x) < Math.abs(a[0] * s - x) ? q : a), tn = tone(R, .22);
  W({ tint: [.92, .90, .80].map((v, i) => v * tn[i]) }); b.pole(LP, t => rr(t) * (t > .985 ? .8 : 1), { m: 22, knots: 9, endTint: [1.02, .96, .88], rough: 1.15, bevel: .004, marks: [[onX(.714), .034, .0022, .62], [onX(.775), .034, .0022, .62], [onX(.335), .024, .0012, .45], [onX(.560), .022, .0012, .45], [onX(-FRAME.wheels.x), .016, .0024, .6], [onX(0), .05, .001, .45], ...CORDS.map(c => [onX(c.from.p[0]), .016, .0012, .5])] });
  W({ tint: tone(R, .22).map((v, i) => v * [1.14, 1.08, .97][i]) }); const mp = Array.from({ length: 60 }, (_, i) => M(midCurve.at(i / 59))), mrad = t => table(SPARS.mid.radius, t); b.pole(mp, mrad, { m: 20, knots: 7, endTint: [1.6, 1.5, 1.4], rough: 1.2, bevel: .004, marks: [[mp[0], .10, .0015, .5], ...RIBS.slice(1).map((_, i) => [M(SPARS.mid.pts[i + 2]), .012, .0016, .62])] });
  const leT = x => leadingCurve.solve(0, x), LE = t => { const a = leadingCurve.at(clamp(t - .004, 0, 1)), c = leadingCurve.at(clamp(t + .004, 0, 1)), p = leadingCurve.at(t), T = V.norm(M(V.sub(c, a))); return { c: M(p), T }; };
  const about = (P, T, up = [0, 1, 0]) => { const Y = V.norm(V.mad(up, T, -V.dot(up, T))); return { c: P, X: V.cross(Y, T), Y, T }; };
  // --- leather bands round the root pole, pinned
  b.tag = 'wing iron'; for (const [x, w] of [[.335, .034], [.560, .030]]) { W({ layer: LAYER.leather, tint: [.72, .60, .52] }); const p = LP.reduce((a, q) => Math.abs(q[0] * s - x) < Math.abs(a[0] * s - x) ? q : a), c = Array.from({ length: 33 }, (_, i) => { const a = i / 32 * 6.283185; return [p[0], p[1] + Math.cos(a) * .0432, p[2] + Math.sin(a) * .0432]; }); b.band(c, [1, .05, 0], w, .0042, { closed: true, raw: true, rough: 1.5 }); b.layer = LAYER.iron; b.tint = [.75, .7, .66]; for (const a of [.6, 2.4, 4.4]) b.nail([p[0], p[1] + Math.cos(a) * .0445, p[2] + Math.sin(a) * .0445], [0, Math.cos(a), Math.sin(a)], .0042); }
  b.set({ layer: LAYER.iron, tint: [.85, .78, .72] }); b.eye([s * .50, y - .0375, mix(zr, -.41, .35)], [0, -1, 0], [1, 0, 0], .0075, .0022); b.eye([s * .19, y - .0375, zr], [0, -1, 0], [1, 0, 0], .0065, .0020); b.eye([s * -.5, y - .0355, zr + .027 * away], [0, -1, 0], [1, 0, 0], .0070, .0020);
  // --- rope of the drive tied round the inner butt
  W({ layer: LAYER.rope, tint: DRIVE }); b.lash(u => ({ c: [-s * FRAME.wheels.x + u, y, zr], X: [0, 1, 0], Y: [0, 0, 1], T: [1, 0, 0] }), () => [[0, 0, SPARS.root.radius + .0006]], -.0066, .0066, DRIVE_R * .9, { turns: 3, tail: 0 }); b.knot([-s * FRAME.wheels.x, y + TIE[0] - .004, zr + TIE[1] + .002], [0, 1, .15], DRIVE_R * .9); b.fray([-s * (FRAME.wheels.x - .010), y - .004, zr + TIE[1] + .005], [s * .3, -1, .2], DRIVE_R * .9, { len: .020, n: 7 });
  // --- the great lashing where root pole, leading spar and mid spar meet; wedges and pale pegs
  b.tag = 'lashings'; W({ tint: [1.0, .92, .82] }); const jy = (q, x) => { const P = q === 'l' ? leadingCurve.at(leT(clamp(x, .745, 2))) : midCurve.at(midCurve.solve(0, clamp(x, midCurve.pts[0][0] + .001, 2))); if (q === 'l' && x < .745) return [x, mix(.195, .185, (x - .62) / .12), -.41]; return P; };
  b.plank(M([.668, .2325, -.4235]), M([.818, .2275, -.4765]), [0, .1, 1], .046, .024, { edge: .008, shape: null });
  b.tint = [1.2, 1.15, 1.05]; b.dowel(M([.905, .178, -.52]), [.4 * s, .7, 1], .125, .013, { m: 14 });
  const jf = x => ({ c: M([x, jy('l', x)[1], jy('l', x)[2]]), X: [0, 1, 0], Y: [0, 0, s], T: [s, 0, 0] }), jc = x => { const l = jy('l', x), m = jy('m', x); const t = (x - .668) / .150, by = mix(.2325, .2275, t) - l[1], bz = mix(-.4235, -.4765, t) - l[2]; return [[0, 0, .041], [m[1] - l[1], (m[2] - l[2]) * s, .036], [by, (bz + .0125) * s, .0135], [by, (bz - .0125) * s, .0135]]; };          // the cord goes over the block as well
  W({ layer: LAYER.rope, tint: tone(R, .22) }); b.lash(jf, jc, .690 + R() * .006, .735, .0044, { turns: 5, cross: true, tail: .030 + R() * .02 }); b.tint = tone(R, .3).map(x => x * .92); b.lash(jf, jc, .750, .793 + R() * .007, .0047, { turns: 5, cross: true, reverse: true, tail: .026 + R() * .03 });
  // --- two flat straps, red-brown with grease: round the front spar, across the bay, under the diagonal; riveted at both ends (after the barn picture)
  b.tag = 'wing iron'; for (const [x0, x1, w] of [[1.13, 1.235, .027], [1.72, 1.865, .024]]) {
    const t0 = leT(x0), t1 = midCurve.solve(0, x1), A = M(leadingCurve.at(t0)), B = M(midCurve.at(t1)), r0 = table(SPARS.leading.radius, t0) + .0032, r1 = table(SPARS.mid.radius, t1) + .0032, d = V.sub(B, A), F = V.norm([d[0], 0, d[2]]), X = V.norm(V.cross([0, 1, 0], F)), U = [0, 1, 0], pts = [], turn = (c, r, a0, a1) => { for (let i = 0; i <= 12; i++) { const a = mix(a0, a1, i / 12); pts.push(V.mad(V.mad(c, U, Math.cos(a) * r), F, Math.sin(a) * r)); } };
    turn(A, r0, -.35, -Math.PI * .97); turn(B, r1, -Math.PI * 1.02, -Math.PI * 1.42); W({ layer: LAYER.leather, tint: [1.62, 1.12, .98].map((v, i) => v * tone(R, .2)[i]) }); b.band(pts, X, w, .0034, { rough: 1.1, step: .010 });
    for (const [c, r, a] of [[A, r0, -1.25], [A, r0, -2.05], [A, r0, -2.9], [B, r1, -3.35], [B, r1, -4.05]]) { const n = V.add(V.mul(U, Math.cos(a)), V.mul(F, Math.sin(a))); b.nail(V.mad(c, n, r + .0018), n, .0048); } }
  // --- rib crossings: a few turns of thin dark cord at the mid spar only, the front spar stays bare wood
  for (let i = 1; i < RIBS.length; i++) {
    const m = SPARS.mid.pts[i + 1], q = midCurve.solve(0, m[0]), a = midCurve.at(q - .01), c = midCurve.at(q + .01), T = V.norm(M(V.sub(c, a))), r = table(SPARS.mid.radius, q), f = about(M(m), T);
    W({ layer: LAYER.rope, tint: tone(R, .3).map(x => x * .55) }); b.lash(u => ({ ...f, c: V.mad(f.c, T, u) }), () => [[0, 0, r + .0005], [0, r + .006, .0075]], -.006, .006, .0020, { turns: 3, tail: lite ? 0 : .03 });
  }
  { const t = .985, L = LE(t), g = about(L.c, L.T); W({ layer: LAYER.rope, tint: [.95, .9, .84] }); b.lash(u => ({ ...g, c: V.mad(L.c, L.T, u) }), () => [[0, 0, .0185]], -.020, .012, .0026, { turns: 5, tail: .05 }); }
  ribs(b, s, k, lite); lacing(b, s, k, lite, LE);
}
const V2 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
function nailSkin(b, col, row, p) { b.lathe([p[0], p[1] + .001, p[2]], [0, -1, 0], [[0, .0048], [.0016, .0050], [.0032, .0034], [.0038, .0010]], { m: 9, ring: { a: col, b: row }, loft: { cap: [false, true], bevel: .0002 } }); }
function ribs(b, s, k, lite) {
  const R = b.rnd; b.tag = 'ribs';
  for (const r of RIBS) {
    const n = Math.round(30 * Math.sqrt(b.D)) + 2, sd = R() * 99, [r0, r1] = r.radius, v0 = r.isTipPole ? 0 : .012, rings = [], cut = 1 - R() * .02; b.set({ mode: MODE.skin, index: k, layer: LAYER.timber, tint: tone(R, .25).map((x, i) => x * [1.05, .96, .86][i]), ao: 1 });
    const rad = v => mix(r0, r1, v) * (1 + .5 * smooth(.86, .90, v) * 0) * (v > .985 ? mix(1, .72, (v - .985) / .015) : 1);
    for (let i = 0; i < n; i++) { const v = mix(v0, cut, i / (n - 1)), z = v * r.length; rings.push({ c: [.0025 * noise(v * 7, sd), -(rad(v) + .0042) + .0015 * noise(v * 6, sd + 9), z], X: [1, 0, 0], Y: [0, 1, 0], T: [0, 0, 1], sub: [0, 0, z], s: z, a: r.col, b: rowOfV(v), v, ao: mix(.72, 1, smooth(.80, .92, v)) }); }
    b.loft(rings, (i, th) => { const v = rings[i].v, q = rad(v) * (1 + .10 * noise(v * 16, Math.cos(th) * 1.4 + sd, Math.sin(th) * 1.4) + .04 * Math.cos(5 * th + sd)); return [Math.cos(th) * q, Math.sin(th) * q]; }, { m: b.sides(10), cap: [true, true], bevel: r1 * .35, endTint: [2.6, 2.6, 2.6] });
    // whip stitching along the whole laced length
    b.tag = 'stitches'; const pitch = r.isTipPole ? .040 : .036, len = r.length * CLOTH_WING.clothEnd, N = Math.floor(len / pitch), edge = r.isTipPole ? 1 : r === RIBS[0] ? -1 : 0, step = lite || r.isTipPole ? 2 : 1;          // edge: the cloth ends at this pole, on its outer (1) or inner (-1) side
   
    for (let i = 1; i < N; i += step) { const v = (i + stitchShift(i, RIBS.indexOf(r), k)) * pitch / r.length; if (R() < .02) continue; stitch(b, r.col, rowOfV(v), rad(v), s, tone(R, .3).map((x, a) => x * [1.16, 1.02, .82][a]), lite, false, edge, [stitchSpan(i, RIBS.indexOf(r)), stitchSkew(i, RIBS.indexOf(r))]); }
    b.tag = 'ribs';
    // toggle and cord end near the bare point
    { const v = .975, q = rad(v); b.set({ layer: LAYER.rope, tint: [.95, .92, .88] }); const ring = () => ({ a: r.col, b: rowOfV(v) }); if (!r.isTipPole) { b.lash(u => ({ c: [0, -(q + .0012), u], X: [1, 0, 0], Y: [0, 1, 0], T: [0, 0, 1] }), () => [[0, 0, q]], -.009, .008, .0026, { turns: 4, tail: .035, rope: { ring }, down: [0, -1, .4] });
        b.set({ layer: LAYER.timber, tint: [1.5, 1.4, 1.25] }); b.lathe([-.015, -(2 * q + .010), 0], [1, 0, .1], [[0, .0040], [.003, .0058], [.013, .0046], [.017, .0046], [.027, .0058], [.030, .0040]], { m: 12, ring: ring(), loft: { cap: [true, true], endTint: CUT } }); } }
  }
  // raw cut edge: no hem, only loose threads that have come out of the weave
  b.tag = 'hem'; const n = Math.round((lite ? 40 : 230) * Math.sqrt(b.D)); b.set({ mode: MODE.skin, index: k, layer: LAYER.linen, ao: 1 });
  for (let i = 0; i < n; i++) { const g = R() * 23, L = .004 + .014 * R() * R() + (R() < .06 ? .02 : 0), dx = (R() - .5) * 1.4, w = R() * 6, q = .00042 + R() * .0003; b.tint = tone(R, .2).map((x, a) => x * [1.0, .92, .78][a]); const long = i < (lite ? 1 : 3), LL = long ? .035 + .045 * R() : L; const p = (long ? Array.from({ length: 15 }, (_, j) => j / 14) : [0, .35, .7, 1]).map(t => [LL * dx * t * t * (long ? .35 : 1) + (long ? .0045 * t * Math.sin(w * 1.7 + t * 9) + .003 * t : .0016) * Math.sin(w + t * (long ? 6 : 4)), -(long ? .35 * LL : .004) * t * t * (long ? 1 : R()), -.003 + LL * t]); b.loft(b.frames(p).map(f => ({ ...f, a: g, b: 12.98 })), (j, th) => { const e = q * (1 - .5 * j / (p.length - 1)); return [Math.cos(th) * e, Math.sin(th) * e]; }, { m: 3, cap: [false, false] }); }
}
function stitch(b, col, row, r, s, tn, lite, loose, tip, [w, d]) {
  const R = b.rnd, y = tip ? .0012 : .0034, up = tip ? .0008 : .0030, cr = tip ? .0014 : .0021; b.set({ layer: LAYER.rope, tint: tn, ao: 1 }); const h = 2 * r + .0065, ring = () => ({ a: col, b: row });
  const p = [[-w, y, -d], [-r * 1.55, -r * .45, -d * .75], [-r * .95, -h * .86, -d * .4], [0, -h - .001, 0], [r * .95, -h * .86, d * .4], [r * 1.55, -r * .45, d * .75], [w, y, d], [w * .45, y + up, d * .55], [-w * .45, y + up, -d * .5], [-w, y, -d]];
  if (tip) for (const q of p) if (q[0] * s * tip > r * .9) { q[0] = s * tip * (r + .0030 + .0006 * R()); q[1] = Math.min(q[1], -r * .25); }          // the thread hugs the pole where there is no cloth beyond it
  if (loose) { p.length = 7; p.push([w + .004, y + .006, d + .004], [w + .012, y + .007, d + .013]); }
  if (lite) { b.pole(spline(p, 9), cr, { raw: true, rough: 0, knots: 0, m: 4, cap: [false, false], ring }); return; } b.rope(spline(p, Math.round(12 * Math.sqrt(b.D))), cr, { raw: true, m: b.D > 4 ? 16 : b.sides(4.4), cap: [false, false], ring, noHair: true });
}
function lacing(b, s, k, lite, LE) {
  // small stitches along the back edge of the front spar; they catch the edge of the cloth and a groove in the wood
  const R = b.rnd; b.tag = 'stitches'; const pitch = lite ? .10 : .034, L = leadingCurve.length, N = Math.floor(L * .97 / pitch);
  for (let i = 2; i < N; i++) { if (R() < .03) continue; const t = (i + (R() - .5) * .5) * pitch / L, f = LE(t), r = table(SPARS.leading.radius, t) + .0010, T = f.T, U = V.norm(V.mad([0, 1, 0], T, -T[1])), F = V.norm(V.mad([0, 0, 1], T, -T[2])), Z = V.norm(V.sub(F, V.mul(U, V.dot(F, U)))); b.set({ mode: MODE.wing, index: k, layer: LAYER.rope, tint: tone(R, .35).map((x, a) => x * [.60, .52, .44][a]), ao: 1 });
    const n = lite ? 4 : 8, sk = .0055 + R() * .004, pts = []; for (let j = 0; j <= n; j++) { const a = mix(.10, 1.62 + R() * .06, j / n), q = j === 0 ? .93 : j === n ? 1.0 : 1 + .05 * Math.sin(Math.PI * j / n); pts.push(V.mad(V.mad(V.mad(f.c, U, Math.cos(a) * r * q), Z, Math.sin(a) * r * q + (j === n ? .010 : 0)), T, mix(-sk, sk, j / n))); }
    if (lite) b.pole(pts, .0016, { raw: true, rough: 0, knots: 0, m: 4, cap: [false, false] }); else b.rope(spline(pts, Math.round(9 * Math.sqrt(b.D))), .0016, { raw: true, m: b.D > 4 ? 16 : b.sides(4.4), cap: [false, false], noHair: true }); }
  // guide cord pegs on the spar
  for (const c of CORDS) { const p = c.from.p, q = [p[0] * s, p[1], p[2]], t = clamp(leadingCurve.solve(0, p[0]), .01, .99), r = table(SPARS.leading.radius, t); b.set({ mode: MODE.wing, index: k, layer: LAYER.timber, tint: [1.3, 1.2, 1.05] }); b.dowel([q[0], q[1] - r - .004, q[2]], [.25 * s, 1, .35], .034, .0068, { m: 11 }); b.set({ layer: LAYER.rope, tint: PALE }); b.lash(u => ({ c: [q[0], q[1] - r - .010 + u, q[2]], X: [1, 0, 0], Y: [0, 0, -1], T: [0, 1, 0] }), () => [[0, 0, .0068]], -.004, .004, .0030, { turns: 3, tail: lite ? 0 : .03 }); }
}

/* ------------------------------------------------------------------ tail */
function tail(b, lite) {
  const R = b.rnd; b.tag = 'tail'; const S = o => b.set({ mode: MODE.tail, index: 0, layer: LAYER.timber, tint: [.62, .60, .54], ao: 1, ...o }), poles = [], nP = 80;
  // ridge poles and rails lie outside the cloth, dark and bare, so the pale stitches read
  for (const s of [1, -1]) for (const [c, rr] of [[tailTopCurve, 0], [tailLowCurve, 1]]) { const off = rr ? [.010, -.003] : [.004, .012], p = Array.from({ length: nP }, (_, i) => { const q = c.at(i / (nP - 1)); return [(q[0] + off[0]) * s, q[1] + off[1], q[2]]; }); S({ tint: tone(R, .15).map(x => x * .68) }); b.pole(p, t => mix(TAIL.radius[0], TAIL.radius[1], t), { m: 14, knots: 5, endTint: CUT, rough: 1.2 }); poles.push({ c, s, rr, off, R: TAIL.radius, t1: rr ? .955 : .97 }); }
  { const c = tailCentreCurve, p = Array.from({ length: 40 }, (_, i) => { const q = c.at(i / 39); return [0, q[1] - .0125, q[2]]; }); p[0][2] -= .02; S({ tint: [.58, .55, .49] }); b.pole(p, t => mix(.0115, .0085, t), { m: 12, knots: 2, endTint: CUT }); }
  // bent bar under the cloth, strapped to both rails
  S({ tint: [.52, .50, .45] }); b.pole(Array.from({ length: 50 }, (_, i) => { const q = tailBowCurve.at(i / 49); return [q[0], q[1] - .016, q[2]]; }), t => .0125 + .003 * Math.sin(Math.PI * t), { m: 13, knots: 2, endTint: CUT });
  for (const s of [1, -1]) { const t = tailLowCurve.solve(2, 1.20), q = tailLowCurve.at(t), T = V.norm(V.sub(tailLowCurve.at(t + .02), tailLowCurve.at(t - .02))), Tm = [T[0] * s, T[1], T[2]], c = [(q[0] + .004) * s, q[1] - .010, q[2]], Y = V.norm(V.mad([0, 1, 0], Tm, -Tm[1])), X = V.cross(Y, Tm); S({ layer: LAYER.leather, tint: [1.15, .92, .66] }); b.band(Array.from({ length: 33 }, (_, i) => { const a = i / 32 * 6.283185; return V.mad(V.mad(c, X, Math.cos(a) * .0260), Y, Math.sin(a) * .0290); }), Tm, .024, .0032, { closed: true, raw: true, rough: 1.4 }); }
  { const q = tailTopCurve.at(.965); S({ layer: LAYER.leather, tint: [.80, .66, .52] }); b.band(Array.from({ length: 33 }, (_, i) => { const a = i / 32 * 6.283185; return [Math.cos(a) * .048, q[1] + .004 + Math.sin(a) * .029, q[2]]; }), [0, -.2, 1], .034, .0034, { closed: true, raw: true, rough: 1.5 }); }
  // long pale slanting stitches, evenly spaced: out of the cloth, over the pole, back into the cloth
  b.tag = 'stitches'; const st = (C, U, X, T, r, sk, a0, a1, th) => { const n = lite ? 6 : 12, pts = []; for (let j = 0; j <= n; j++) { const an = mix(a0, a1, j / n), e = j === 0 || j === n ? .96 : 1.02; pts.push(V.mad(V.mad(V.mad(C, U, Math.cos(an) * r * e), X, Math.sin(an) * r * e), T, mix(-sk, sk, j / n))); } S({ layer: LAYER.rope, tint: tone(R, .16).map((x, a) => x * [1.36, 1.22, 1.0][a]) }); if (lite) b.pole(pts, .0026, { raw: true, rough: 0, knots: 0, m: 4, cap: [false, false] }); else b.rope(spline(pts, Math.round(15 * Math.sqrt(b.D))), .0025, { raw: true, m: b.D > 4 ? 16 : b.sides(5), cap: [false, false], noHair: true }); };
  for (const { c, s, rr, off, R: rad, t1 } of poles) { const L = c.length, pitch = lite ? .13 : .067, N = Math.floor(L * t1 / pitch); for (let i = 1; i <= N; i++) { const [place, slant] = tailStitch(i, rr ? (s > 0 ? 3 : 0) : s > 0 ? 2 : 1), t = place * pitch / L, p = c.at(t), a = c.at(Math.max(t - .01, 0)), d = c.at(Math.min(t + .01, 1)), T = V.norm([(d[0] - a[0]) * s, d[1] - a[1], d[2] - a[2]]), r = mix(rad[0], rad[1], t) + .0024, C = [(p[0] + off[0]) * s, p[1] + off[1], p[2]], U = V.norm(V.mad([0, 1, 0], T, -T[1])), X = V.mul(V.norm(V.cross(U, T)), V.cross(U, T)[0] * s > 0 ? 1 : -1); st(C, U, X, T, r, slant, rr ? -1.0 : -2.1, rr ? 3.9 : 2.5); } }
  { const c = tailCentreCurve, pitch = lite ? .11 : .062, N = Math.floor((c.length - .05) / pitch); for (let i = 1; i <= N; i++) { const t = (i + (R() - .5) * .34) * pitch / c.length, p = c.at(t), T = V.norm(V.sub(c.at(t + .01), c.at(t - .01))), U = V.norm(V.mad([0, 1, 0], T, -T[1])); st([0, p[1] - .010, p[2]], U, [1, 0, 0], T, .0150, .012, 0, 6.283); } }
}

/* ------------------------------------------------------------------ moving ropes: position comes from the two ends */
function ropes(b, lite) {
  b.tag = 'ropes'; const line = (id, L, r, tn, pitch, n, m) => { b.set({ mode: MODE.rope, index: id, layer: LAYER.rope, tint: tn, ao: 1 }); const pts = Array.from({ length: n }, (_, i) => { const z = L * i / (n - 1), e = Math.sin(Math.PI * i / (n - 1)) ** .5; return [e * (.0022 * noise(z * 6, id * 3.7) + .0009 * noise(z * 23, id)), e * (.0022 * noise(z * 6, id * 3.7, 9) + .0009 * noise(z * 23, id, 9)), z]; }); pts.L = L; const fr = pts.map((c, i) => ({ c, X: [1, 0, 0], Y: [0, 1, 0], T: [0, 0, 1], sub: [0, 0, c[2]], s: c[2], a: i / (n - 1) })); const lob = b.D > 4 ? .24 : 0; b.loft(fr, (i, th) => { const phi = th - 2 * Math.PI * pts[i][2] / pitch, k = (1 - lob) + lob * Math.pow(Math.abs(Math.cos(1.5 * phi)), .62), rr = r * 1.06 * k * (1 + .05 * noise(i * .4, id)); return [Math.cos(th) * rr, Math.sin(th) * rr]; }, { m, twist: pitch, r, cap: [true, true], bevel: r * .3, tint: (i) => { const z = pts[i][2], k = .86 + .22 * noise(z * 12, id * 5) + .10 * noise(z * 60, id) - .25 * Math.max(0, noise(z * 5, id * 9)); return tn.map((v, a) => v * k * [1, .985, .94][a]); }, shade: b.D < 4 ? null : (i, th) => { const phi = th - 2 * Math.PI * pts[i][2] / pitch; return .55 + .45 * Math.pow(Math.abs(Math.cos(1.5 * phi)), .5); } }); };
  for (const k of [0, 1]) {
    CORDS.forEach((c, i) => { const p = c.from.p, e = RIBS[i].pts[12], L = V.len(V.sub(p, e)); line(ROPE.cord[k][i], L, lite ? .0034 : c.radius, [1.38, 1.24, 1.08], .024, b.D > 4 ? Math.round(L / .024 * 12) : lite ? 10 : Math.round(26 * Math.sqrt(b.D)), lite ? 4 : b.D > 4 ? 18 : b.sides(5)); });
line(ROPE.butt[k], .17, DRIVE_R, DRIVE, .031, b.D > 4 ? 70 : b.D > .5 ? 30 : 8, b.D > 4 ? 24 : b.D > .5 ? 14 : b.sides(8)); line(ROPE.hang[k], .16, DRIVE_R, DRIVE, .031, b.D > 4 ? 70 : b.D > .5 ? 30 : 8, b.D > 4 ? 24 : b.D > .5 ? 14 : b.sides(8));
  }
}

/* ------------------------------------------------------------------ pilot: the figure itself is sculpted offline (tools/craft/sculpt.py, loaded by pilot.js); here only his iron back loop and the stirrups */
const TACKS = [[0.091, 0.042, -0.237, 0.132, 0.241, -0.962], [0.042, 0.069, -0.236, 0.349, 0.73, -0.587], [-0.042, 0.069, -0.236, -0.343, 0.728, -0.594], [-0.091, 0.042, -0.236, -0.068, 0.28, -0.958], [-0.068, -0.005, -0.239, -0.021, 0.203, -0.979], [-0.056, -0.057, -0.241, 0.02, -0.227, -0.974], [0, -0.051, -0.245, 0.038, -0.577, -0.816], [0.056, -0.057, -0.239, 0.022, -0.042, -0.999], [0.068, -0.005, -0.24, 0.031, -0.183, -0.983], [0.173, 0.055, -0.147, 0.349, 0.456, -0.819], [0.183, 0.058, -0.085, 0.808, 0.565, -0.168], [0.159, 0.011, -0.103, 0.635, 0.286, -0.718]];          // place and normal, read off the sculpted chest
function pilot(b, lite) {
  const J = PILOT.joints; b.tag = 'pilot gear'; b.set({ mode: 0, index: BONE.chest, layer: LAYER.iron, tint: [.80, .70, .68], ao: 1 });
  const loop = spline([[-.186, -.052, -.030], [-.196, -.010, -.024], [-.193, .045, -.018], [-.165, .100, -.010], [-.100, .140, -.006], [0, .153, -.005], [.100, .140, -.006], [.165, .100, -.010], [.193, .045, -.018], [.196, -.010, -.024], [.186, -.052, -.030]], 120); b.band(loop, [0, 0, 1], .040, .0050, { rough: 1.4, step: lite ? .02 : .007 });
  const on = (x, h) => { const i = loop.reduce((a, q, j) => Math.abs(q[0] - x) < Math.abs(loop[a][0] - x) ? j : a, 1), T = V.norm(V.sub(loop[Math.min(i + 1, 119)], loop[i - 1])), N = [-T[1] * Math.sign(T[0]), Math.abs(T[0]), 0]; return V.mad(loop[i], N, h); };          // a point on the loop, h above its middle
  b.tint = [.88, .78, .72]; b.band([-.054, -.036, -.018, 0, .018, .036, .054].map(x => on(x, .0043)), [0, 0, 1], .050, .0040); for (const s of [1, -1]) { { const a = on(s * .040, .0082), e = on(s * .048, .0082), X = V.norm(V.sub(e, a)); b.band([[a[0], a[1] - .0008, a[2] - .026], [a[0], a[1], a[2] - .010], [a[0], a[1], a[2] + .010], [a[0], a[1] - .0008, a[2] + .026]], X, .016, .0038); for (const q of [1, -1]) b.nail([a[0], a[1] + .0016, a[2] + q * .017], [0, 1, 0], .0036); } for (const [x, y, z] of [[.1935, -.038, -.029], [.1985, -.012, -.024]]) b.nail([s * x, y, z], [s, 0, 0], .0050); }
  // tacks along the cut edge of the collar and on the shoulder patches
  b.set({ layer: LAYER.iron, tint: [1.25, 1.15, 1.05] }); for (const [x, y, z, nx, ny, nz] of TACKS) for (const s of x > .12 ? [1, -1] : [1]) b.nail([x * s + nx * s * .0006, y + ny * .0006, z + nz * .0006], [nx * s, ny, nz], .0042);
  // wooden stump in the collar: closes the chest when the view is through his own eyes and head and neck are not drawn
  { const c = J.neck, T = V.norm(V.sub(J.head, J.neck)); b.set({ layer: LAYER.pilot, tint: [.72, .70, .66] }); b.lathe(V.mad(c, T, -.050), T, [[0, .030], [.012, .047], [.030, .0580], [.050, .0605], [.066, .0575], [.074, .0520], [.0765, .0440]], { m: 40, bevel: .0015, sec: (i, a) => 1 + .012 * noise(a * 2.2, i * .4, 5), loft: { cap: [false, true], endTint: [.95, .93, .90] } }); }
  for (const s of [1, -1]) stirrup(b, s, s > 0 ? 0 : 1, [J.ankle[0] * s, J.ankle[1], J.ankle[2]]);
}
/** Stirrup, from the side render: a stout round bar crosswise in front of the instep, a cord-wound shank, two cords that go round the ball of the foot and join behind the sole. */
function stirrup(b, s, k, an) {
  const at = p => [an[0] + p[0] * s, an[1] + p[1], an[2] + p[2]]; b.set({ mode: 0, index: BONE.foot[k], layer: LAYER.timber, tint: [.62, .60, .54], ao: 1 });
  b.pole([at([-.066, -.036, -.060]), at([0, -.034, -.062]), at([.066, -.037, -.059])], .0125, { m: 14, knots: 1, rough: .9, endTint: CUT }); const A = at([0, -.040, -.052]), B = at([0, -.078, -.012]), T = V.norm(V.sub(B, A)); b.tint = [.70, .67, .58]; b.pole([V.mad(A, T, -.012), B], .0100, { m: 11, knots: 0 });
  b.set({ layer: LAYER.rope, tint: [1.22, 1.14, 1.0] }); const X = [1, 0, 0], Y = V.cross(T, X); b.lash(u => ({ c: V.mad(A, T, u), X, Y, T }), () => [[0, 0, .0106]], .000, V.len(V.sub(B, A)) * .92, .0034, { turns: 8, tail: 0 });
  for (const q of [1, -1]) b.rope(spline([at([q * .004, -.074, -.014]), at([q * .024, -.088, -.004]), at([q * .0445, -.100, .018]), at([q * .042, -.112, .044]), at([q * .022, -.120, .0555]), at([0, -.122, .0575])], 36), .0036); b.knot(at([0, -.122, .0595]), [0, .3, 1], .0034); b.fray(at([.004, -.128, .061]), [0, -1, .2], .0034, { len: .022 });
}
function solveLimb(a, c, l1, l2, pole) { const d = V.sub(c, a), D = clamp(V.len(d), Math.abs(l1 - l2) + .001, l1 + l2 - .0005), u = V.norm(d), x = (l1 * l1 - l2 * l2 + D * D) / (2 * D), h = Math.sqrt(Math.max(l1 * l1 - x * x, 0)), p = V.norm(V.mad(pole, u, -V.dot(pole, u))); return V.mad(V.mad(a, u, x), p, h); }
export const POLES = { elbow: [.75, -.15, 1], knee: [.10, -1, .10] }; export { solveLimb };
const LIMB = { elbow: solveLimb(PILOT.joints.shoulder, PILOT.joints.wrist, PILOT.lengths.upperArm, PILOT.lengths.foreArm, POLES.elbow), knee: solveLimb(PILOT.joints.hip, PILOT.joints.ankle, PILOT.lengths.thigh, PILOT.lengths.shin, POLES.knee) };
export const REST_LIMB = LIMB;
/* ------------------------------------------------------------------ cloth sheets */
export function clothGeometry(THREE, which, div) {                                // which 0 right, 1 left, 2 tail
  const isT = which === 2, s = which === 1 ? -1 : 1, nu = isT ? 9 : 24, nv = isT ? 16 : 14, U = (nu - 1) * div, W = (nv - 1) * div, P = [], C = [], A = [], I = [];
  for (let j = 0; j <= W + 2; j++) for (let i = 0; i <= U; i++) {               // the two last rows turn the edge under: a sewn hem with real thickness
    const g = i / div; let r = j / div, lift = 0, uv, wv; const edge = isT ? .035 * Math.max(0, .35 + noise(g * 9, 31)) : .055 * Math.max(0, .35 + noise(g * 5.3, which * 9) + .5 * noise(g * 17, which * 9 + 4)), fold = isT ? .085 : .115, gone = j - W; if (gone >= 0) r = nv - 1 - edge - (gone === 2 ? fold * (.8 + .35 * noise(g * 11, which * 5 + 2)) : 0);
    if (!isT) { const v = RIG.clothRowV(g, r), p = wingSurface(g, v, 1), t = clamp(leadingCurve.solve(0, clamp(p[0], .745, 2.767)), 0, 1), q = wingSurface(g, 0, 1), dist = Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); lift = (table(SPARS.leading.radius, t) + .0025) * (1 - smooth(0, .085, dist)); const x = (p[0] - .55) / 2.85, y = (p[2] + .80) / 1.78125; uv = [x, y]; wv = [p[0] / .27, p[2] / .27 + which * .37]; }
    else { const t = r / (nv - 1), p = RIG.tailSurface(g, t); let q = RIG.tailSurface(4, t), a = 0; const m = Math.max(1, Math.round(Math.abs(g - 4) * 3)), d = g - 4; for (let k = 1; k <= m; k++) { const e = RIG.tailSurface(4 + d * k / m, t); a += Math.hypot(e[0] - q[0], e[1] - q[1], e[2] - q[2]); q = e; } a *= Math.sign(d); uv = [(p[2] - .15) / 2.25, .5 + a / 1.40625]; wv = [a / .27, p[2] / .27]; lift = .004 + .012 * (Math.exp(-(((g - 3) / .5) ** 2)) + Math.exp(-(((g - 5) / .5) ** 2))) * 0; }
    P.push(g, r, gone > 0 ? -(gone === 1 ? .0021 : .0013) * (1 + .5 * noise(g * 21, which + 60)) : 0); C.push(uv[0], uv[1]); A.push(wv[0], wv[1], which, lift);
  }
  for (let j = 0; j < W + 2; j++) for (let i = 0; i < U; i++) { const a = j * (U + 1) + i, b = a + 1, c = a + U + 1, d = c + 1; const f = which === 0 ? [a, c, b, b, c, d] : which === 1 ? [a, b, c, b, d, c] : [a, c, b, b, c, d]; I.push(...f); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(P.length), 3, true)); g.setAttribute('uv', new THREE.Float32BufferAttribute(C, 2)); g.setAttribute('aW', new THREE.Float32BufferAttribute(A, 4)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(I), 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, .3), 5); g.boundingBox = new THREE.Box3(new THREE.Vector3(-4, -1, -2), new THREE.Vector3(4, 2, 3)); return g;
}

export const DETAIL = { low: .22, medium: .40, high: .65, ultra: .88, cine: 9 };
export function buildSolids(quality = 'high') { const b = new Builder(DETAIL[quality] ?? 1, 1505); b.warp = (p, mode, id) => mode === MODE.wing ? bendWood(p, false, id) : mode === MODE.tail ? bendWood(p, true, 0) : p; const lite = quality === 'low'; frame(b, lite); uprights(b); wing(b, 1, lite); wing(b, -1, lite); tail(b, lite); pilot(b, lite); b.solidEnd = b.ni; ropes(b, lite); return b; }
