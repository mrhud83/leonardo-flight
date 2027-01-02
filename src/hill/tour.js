// Points on the glider that can be touched: the drone goes to the best place to see each one, the lens closes in and holds it sharp, and a few lines tell what it is.
// Places are in the machine's own axes (x its right wing, y up, -z its nose, metres from its middle). Every text says what Leonardo wrote and what is our guess.
import { Vector3, Matrix4 } from 'three';
import { REST } from './stand.js';
// p the point · n the side it shows · cam where the lens stands, from the point · fov · open how shallow the focus is
export const SPOTS = [
  { id: 'cloth', name: 'The cloth', p: [1.72, 0.19, -0.50], n: [0, 1, -0.2], cam: [0.42, 0.66, -0.92], fov: 27, open: 1.5,
    text: 'Linen, stretched over the ribs and sewn down by hand. For his parachute Leonardo wanted cloth stiffened with starch, so that no air slips through. That he would have treated a wing the same way is our guess.' },
  { id: 'joint', name: 'The wing joint', p: [0.74, 0.20, -0.42], n: [0, 1, -0.4], cam: [0.34, 0.40, -0.70], fov: 25, open: 1.5,
    text: 'Tied, not nailed. In his notes on the flight of birds Leonardo warns against metal, which wears or breaks under strain, and asks for leather and raw silk. The few iron straps on our machine break his rule.', from: 'Codex on the Flight of Birds, folio 7' },
  { id: 'tip', name: 'The outer wing', p: [2.95, 0.17, -0.55], n: [0.5, 0.8, -0.3], cam: [1.05, 0.34, -1.15], fov: 33, open: 1.3,
    text: 'Near the body the wing is stiff; out here it bends and twists. Leonardo had seen that the inner part of a bird’s wing moves more slowly than the outer part, and drew gliders with fixed roots and moving ends.' },
  { id: 'bed', name: 'Where the flyer lies', p: [0, 0.10, -0.05], n: [0, 1, -0.3], cam: [-0.72, 0.60, -1.30], fov: 27, open: 1.2,
    text: 'The flyer lies face down on the board; the wooden figure shows how. Leonardo wanted him free from the waist up, so that he could balance the machine with his body, as one does in a small boat.', from: 'Codex on the Flight of Birds, folio 5' },
  { id: 'bar', name: 'The hand bar', p: [0.47, -0.20, -0.345], n: [0.5, 0.3, -0.8], cam: [0.46, 0.24, -0.72], fov: 24, open: 1.5,
    text: 'Both hands hold this bar, just below the wings. A turned drum sits at each end, with pegs that stop the rope from slipping. This part is our own design in Leonardo’s manner, not copied from one of his sheets.' },
  { id: 'wheels', name: 'Wheels and ropes', p: [0.205, 0.33, -0.25], n: [0.5, 0.4, 0.7], cam: [0.50, 0.34, 0.72], fov: 24, open: 1.5,
    text: 'When the wing beats down, its rope runs over two grooved wheels and lifts a hanging peg. Modern models of his beating-wing machines work in a similar way, with the feet pulling the ropes through pulleys.' },
  { id: 'tail', name: 'The tail', p: [0, -0.15, 1.46], n: [0, 1, 0.3], cam: [-1.02, 0.74, 1.30], fov: 31, open: 1.2,
    text: 'The tail keeps the machine from tumbling. If it falls backwards, Leonardo notes, a tail swung one way brings it level again; swung the other way, it turns the machine over.', from: 'Codex on the Flight of Birds, folio 7' },
  { id: 'city', name: 'The first flight', p: [0.55, 0.80, -2.2], far: true, n: [0, 0, 1], cam: [0, 0.16, 5.4], fov: 20, open: 0.5,
    text: 'In April 1505 Leonardo wrote that the great bird would take its first flight from Monte Ceceri, the hill by Fiesole. There is no firm proof that it ever flew. We chose a nearer hill, a kilometre from the dome, so that the whole city lies in front of you.', from: 'Codex on the Flight of Birds, folio 18 and cover' },
];
export function createTour({ engine, drone, machine, spot, yaw, canvas, box, resume, air }) {
  const $ = (id) => document.getElementById(id), cam = engine.camera, root = $('spots'), card = $('card'), v = new Vector3(), w = new Vector3(), d = new Vector3(), m = new Matrix4(), T = { open: null, at: new Vector3(), focus: 0, stop: 1 }; let seen = 0;
  const C = Math.cos(yaw), N = Math.sin(yaw), still = (p, o) => o.set(spot.x + p[0] * C + p[2] * N, spot.y + REST + p[1], spot.z - p[0] * N + p[2] * C);
  const bent = (x) => { const W = air.wing[0], u = x / 3.4; return W.flap * x + W.bend * u * u * (1.25 - 0.25 * u); };      // the right wing gives in the wind, and its points go with it
  const place = (s, o) => s.fixed || s.far ? still(s.p, o) : (machine.group.updateMatrixWorld(), o.fromArray(s.p), s.p[0] > 0.7 && (o.y += bent(s.p[0])), o.applyMatrix4(machine.group.matrixWorld));
  const list = SPOTS.map((s, i) => { const b = document.createElement('button'); b.className = 'spot'; b.innerHTML = `<i></i><span>${s.name}</span>`; b.setAttribute('aria-label', s.name); b.onclick = (e) => { e.stopPropagation(); show(i); }; root.append(b); return { s, b, at: new Vector3(), vis: 0 }; });
  function show(i) {
    const s = SPOTS[i]; T.open = s; T.i = i; T.t = 0; document.body.classList.add('reading'); $('cardName').textContent = s.name; $('cardText').textContent = s.text; $('cardFrom').textContent = s.from ?? ''; $('cardFrom').hidden = !s.from; card.hidden = false; requestAnimationFrame(() => card.classList.add('on')); $('hint').classList.add('off'); drone.visit(s, () => place(s, T.at)); }
  function close(back = true) { if (!T.open) return; T.open = null; document.body.classList.remove('reading'); card.classList.remove('on'); setTimeout(() => { if (!T.open) card.hidden = true; }, 400); if (back) resume(); canvas.focus({ preventScroll: true }); }
  let down = null; canvas.addEventListener('pointerdown', (p) => { down = [p.clientX, p.clientY]; }); canvas.addEventListener('click', (p) => { if (T.open && down && Math.hypot(p.clientX - down[0], p.clientY - down[1]) < 5) close(); });
  $('cardClose').onclick = () => close(); $('cardNext').onclick = () => show((T.i + 1) % SPOTS.length); addEventListener('keydown', (e) => { if (!T.open) return; if (e.code === 'Escape') close(); if (e.code === 'Enter' && e.target === canvas) show((T.i + 1) % SPOTS.length); });
  // once a picture: rings where the points are, faint or gone when the machine is in front of them
  let awake = 1, moved = performance.now() + 4000; const stir = () => { moved = Math.max(moved, performance.now()); }; for (const e of ['pointermove', 'pointerdown', 'wheel', 'touchmove', 'keydown']) addEventListener(e, stir, { passive: true, capture: true });      // the points come with the hand and go when it rests
  T.update = (dt) => { const W = canvas.clientWidth, H = canvas.clientHeight; seen++; { const on = performance.now() - moved < 2200 || root.contains(document.activeElement) && document.activeElement.matches(':focus-visible'); awake += ((on ? 1 : 0) - awake) * (1 - Math.exp(-dt / (on ? 0.16 : 0.55))); }
    for (const [i, o] of list.entries()) { place(o.s, o.at); v.copy(o.at).project(cam); d.copy(cam.position).sub(o.at); const far = d.length(); d.divideScalar(far); const x = (v.x * 0.5 + 0.5) * W, y = (-v.y * 0.5 + 0.5) * H, n = o.s.n, l = Math.hypot(...n); w.set(n[0] * C + n[2] * N, n[1], -n[0] * N + n[2] * C).divideScalar(l);
      let ok = !T.open && v.z < 1 && x > 24 && x < W - 24 && y > 60 && y < H - 40 && w.dot(d) > -0.12; if (ok && (seen + i) % 6 === 0 && box) { let k = 0.10, hit = false; for (; k < far; ) { const q = box(w.copy(o.at).addScaledVector(d, k)); if (q < 0.004 && k > 1.25) { hit = true; break; } k += Math.max(0.06, q); } o.hid = hit; } ok &&= !o.hid;
      o.vis += ((ok ? 1 : 0) - o.vis) * (1 - Math.exp(-dt / 0.18)); o.x = x; o.y = y; o.b.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; o.b.style.opacity = (o.vis * awake).toFixed(2); o.b.style.pointerEvents = ok && awake > 0.25 ? 'auto' : 'none'; o.b.tabIndex = ok ? 0 : -1; }
    if (T.open) { T.t += dt; place(T.open, T.at); T.focus = T.open.far ? 60 : cam.position.distanceTo(T.at); T.stop = T.open.open; } };
  T.show = show; T.close = close; return T;
}
