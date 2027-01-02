// Phones: what the graphics chip has received is not kept a second time in the page's own memory.
import * as THREE from 'three';
const gone = function () { this.array = new this.array.constructor(0); };
// geometry whose numbers nobody reads again: its arrays go as soon as they are on the chip. Needs a bounding sphere beforehand
export function lean(g) { for (const a of [...Object.values(g.attributes), g.index]) if (a && !a.isInterleavedBufferAttribute && a.usage === THREE.StaticDrawUsage) a.onUpload(gone); return g; }
export function leanTexture(t) { t.onUpdate = () => { t.onUpdate = null; t.image = { data: null, width: t.image.width, height: t.image.height }; }; return t; }
// hands geometry to the chip now, not at its first picture, so that its arrays can go before the next square is built
let room = null;
export function handOver(renderer, list) {
  room ??= { scene: new THREE.Scene(), cam: new THREE.OrthographicCamera(), rt: new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }), mat: new THREE.MeshBasicMaterial() }; const back = renderer.getRenderTarget(), auto = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(room.rt);
  for (const g of list) { const { start, count } = g.drawRange, m = new THREE.Mesh(g, room.mat); m.frustumCulled = false; g.setDrawRange(0, 3); room.scene.add(m); renderer.render(room.scene, room.cam); room.scene.remove(m); g.setDrawRange(start, count); }
  renderer.setRenderTarget(back); renderer.shadowMap.autoUpdate = auto;
}
