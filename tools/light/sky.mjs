// The sky's brightness in every direction, the sun and the low air for each time of day, read from the running renderer, so that baked and live light agree.
// usage: PLAYWRIGHT=... node tools/light/sky.mjs <out dir> [url of dev-render.html]
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const [out = '/tmp/light', url = 'http://localhost:8101/dev-render.html'] = process.argv.slice(2), pw = createRequire(import.meta.url)(process.env.PLAYWRIGHT ?? 'playwright');
const mac = process.platform === 'darwin', b = await pw.chromium.launch(mac ? { channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] } : { headless: true, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const p = await b.newPage({ viewport: { width: 320, height: 180 } }); p.setDefaultTimeout(0); p.on('pageerror', (e) => console.log('page error', e.message)); await p.goto(url + '?view=chase&q=high'); await p.waitForFunction(() => window.__ready);
  const r = await p.evaluate(async () => {
    const T = window.THREE, { UTIL, PARS } = await import('./src/render/common.glsl.js'), { TIMES } = await import('./src/render/sky.js'), { makePass, runPass } = await import('./src/render/pass.js'), W = 128, H = 64, R = engine.renderer, out = {};
    const m = makePass('env-map', UTIL + 'uniform samplerCube uSkyEnv; void main(){ float a=(vUv.x-0.5)*6.2831853, e=(vUv.y-0.5)*3.1415927; outColor=vec4(textureLod(uSkyEnv, vec3(cos(e)*cos(a), sin(e), cos(e)*sin(a)), 1.0).rgb, 1.0); }', engine.uniforms), t = new T.WebGLRenderTarget(W, H, { type: T.FloatType, depthBuffer: false });
    for (const n of Object.keys(TIMES)) { sky.setTime(n); for (let i = 0; i < 4; i++) engine.render(1 / 24); runPass(R, m, t); const d = new Float32Array(W * H * 4); R.readRenderTargetPixels(t, 0, 0, W, H, d); const u = engine.uniforms, v = (x) => [x.x, x.y, x.z]; const rgb = []; for (let i = 0; i < W * H; i++) rgb.push(d[i * 4], d[i * 4 + 1], d[i * 4 + 2]); out[n] = { dir: v(sky.keyDir), key: v(sky.keyColor), basin: v(u.uBasin.value), mist: v(u.uMist.value), sh0: v(sky.skySH[0]), up: (() => { const s = sky.skySH; return v(s[0]).map((x, k) => x + v(s[1])[k] - v(s[6])[k] - v(s[8])[k]); })(), rgb }; }
    return { W, H, out };
  });
  const L = Object.entries(r.out), head = Buffer.alloc(16); head.writeUInt32LE(L.length, 0); head.writeUInt32LE(r.W, 4); head.writeUInt32LE(r.H, 8); const parts = [head];
  for (const [n, s] of L) { const a = Buffer.alloc(68); a.write(n, 0, 'latin1'); [...s.dir, ...s.key, ...s.basin, ...s.mist, 0].forEach((v, i) => a.writeFloatLE(v, 16 + i * 4)); parts.push(a, Buffer.from(Float32Array.from(s.rgb).buffer));
    let e = [0, 0, 0]; for (let j = r.H / 2; j < r.H; j++) for (let i = 0; i < r.W; i++) { const el = ((j + .5) / r.H - .5) * Math.PI, w = Math.cos(el) * Math.sin(el) * (Math.PI / r.H) * (2 * Math.PI / r.W); for (let k = 0; k < 3; k++) e[k] += s.rgb[(j * r.W + i) * 3 + k] * w; } console.log(n, 'sun', s.dir.map((v) => v.toFixed(2)).join(' '), 'power', s.key.map((v) => v.toFixed(2)).join(' '), 'sky on flat ground', e.map((v) => v.toFixed(3)).join(' '), 'live formula', s.up.map((v) => v.toFixed(3)).join(' ')); }
  fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(path.join(out, 'sky.bin'), Buffer.concat(parts));
} finally { await b.close(); }
