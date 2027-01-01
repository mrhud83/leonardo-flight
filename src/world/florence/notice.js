// Who in the streets notices the flying machine, when, and what they do about it. The movements themselves are the crowd's (people.js: react).
// Looked at on a fixed beat of the passed time, so the same flight always gives the same crowd.
const h = (n) => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
const BEAT = 30, SHARE = 10, REACH = 70, REST = 45;      // looks a second; each person is asked once in SHARE looks; metres; seconds before the same person is struck again
export function createNotice({ people, heightAt, sunDir }) {
  let beat = null, last = null; const sd = () => (typeof sunDir === 'function' ? sunDir() : sunDir), until = new Map();
  function strike(f, i, t, p, ground, why) {
    const s = f.seed + Math.floor(t / REST) * 3.7, r = h(s * 5.1 + 2), d = Math.hypot(p.x - f.x, p.y - ground - 1.5, p.z - f.z), t0 = t + (why === 'shadow' ? 0.15 + 0.6 * h(s + 9) : 0.3 + 1.5 * h(s + 9)), to = { x: p.x - f.x, y: p.y - ground - 1.5, z: p.z - f.z }; until.set(i, t + REST * (0.7 + 0.6 * h(s + 4)));
    if (people.beast?.(i)) { if (d < 45 && people.can(i, 'chase') && h(s + 3) < 0.8) { people.react(i, 'chase', t0, to); return 'chase'; } return null; }          // a dog that is under way runs along
    const order = d < 16 && r < 0.75 ? ['duck', 'cross', 'look_up'] : r < 0.45 ? ['look_up'] : r < 0.60 ? ['shade', 'look_up'] : r < 0.72 ? ['point', 'look_up'] : r < 0.76 ? ['kneel', 'cross', 'look_up'] : r < 0.80 ? ['cross', 'look_up'] : r < 0.84 ? ['hold', 'look_up'] : r < 0.88 ? [h(s + 6) < 0.25 ? 'stumble' : 'run', 'look_up'] : [];      // the rest go on with their work
    if (d < 15 && order.length) order.splice(order.indexOf('look_up'), 0, 'aside');          // so near, who is not at a wall yet steps to it
    for (const m of order) if (people.can(i, m) && people.react(i, m, t0, to)) { if (d < 40 && !/cross|kneel/.test(m) && h(s + 17) < 0.22) people.react(i, 'laugh', t0 + 4.4 + 0.9 * h(s + 19), to); return m; } return null;          // now and then somebody laughs when it has gone by
  }
  return {
    reset() { beat = null; until.clear(); people.forget(); },
    step(t, p) {
      if (last !== null && (t < last - 1e-6 || t > last + 2)) this.reset(); last = t; const b = Math.floor(t * BEAT); if (beat === null) beat = b; if (b <= beat) return; const g0 = heightAt(p.x, p.z), S = sd(), k = S && S.y > 0.03 ? (p.y - g0) / S.y : 0, sx = p.x - (S?.x ?? 0) * k, sz = p.z - (S?.z ?? 0) * k;
      for (let q = Math.max(beat + 1, b - 4); q <= b; q++) for (let i = ((q % SHARE) + SHARE) % SHARE; i < people.folk.length; i += SHARE) {
        const f = people.folk[i]; if (f.drawn === false || (until.get(i) ?? -1) > t) continue; const dx = f.x - p.x, dz = f.z - p.z, a = Math.hypot(dx, dz), c = k ? Math.hypot(f.x - sx, f.z - sz) : 1e9; if (a > REACH && c > 6) continue; const g = f.y ?? heightAt(f.x, f.z), d = Math.hypot(a, p.y - g);
        if (c < 6) strike(f, i, q / BEAT, p, g, 'shadow'); else if (d < REACH * (0.45 + 0.55 * h(f.seed + 21))) strike(f, i, q / BEAT, p, g, 'sight');
      }
      beat = b;
    },
  };
}
