// (all GL state goes through renderer.state: resetState() would drop the reversed depth range)
// Nibbio craft: photographs as WebGL2 texture arrays. Alpha carries data (height, cavity, thickness), so the files never pass through a canvas.
import * as THREE from 'three';
const NAMES = ['timber', 'pilot', 'iron', 'leather', 'rope', 'linen'];
export const TEX_SIZE = { low: 512, medium: 1024, high: 1024, ultra: 2048, cine: 4096 };
// a missing or broken picture is replaced by the next smaller size, at worst by a plain grey one, so the page always starts
const FLAT = { timber: [84, 76, 60], pilot: [151, 129, 104], iron: [92, 78, 70], leather: [70, 52, 42], rope: [190, 164, 122], linen: [176, 159, 126] };
function flat(n, k) { const d = new Uint8ClampedArray(16 * 16 * 4), c = k === 'n' ? [128, 128, 200, 255] : n.startsWith('cloth') ? [188, 188, 188, 64] : [...(FLAT[n] || [128, 128, 128]), 128]; for (let i = 0; i < d.length; i++) d[i] = c[i & 3]; return createImageBitmap(new ImageData(d, 16, 16), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); }
async function picture(urls, n, k) { for (const u of urls) try { return await bitmap(u); } catch (e) { console.warn('machine: ' + e.message); } return flat(n, k); }
async function bitmap(url) { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); return createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: 'none' }); }
function array(renderer, images, srgb, repeat) {
  const gl = renderer.getContext(), st = renderer.state, t = gl.createTexture(), w = images[0].width, h = images[0].height, n = images.length, T = gl.TEXTURE_2D_ARRAY, ext = gl.getExtension('EXT_texture_filter_anisotropic');
  st.activeTexture(gl.TEXTURE0); st.bindTexture(T, t); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null);
  for (const [k, v] of [[gl.UNPACK_FLIP_Y_WEBGL, false], [gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false], [gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE], [gl.UNPACK_ALIGNMENT, 4], [gl.UNPACK_ROW_LENGTH, 0], [gl.UNPACK_IMAGE_HEIGHT, 0], [gl.UNPACK_SKIP_PIXELS, 0], [gl.UNPACK_SKIP_ROWS, 0], [gl.UNPACK_SKIP_IMAGES, 0]]) st.pixelStorei(k, v);
  gl.texStorage3D(T, Math.floor(Math.log2(Math.max(w, h))) + 1, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, w, h, n);
  images.forEach((im, i) => { gl.texSubImage3D(T, 0, 0, 0, i, w, h, 1, gl.RGBA, gl.UNSIGNED_BYTE, im); im.close(); }); gl.generateMipmap(T);
  gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, gl.LINEAR); const wr = repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(T, gl.TEXTURE_WRAP_S, wr); gl.texParameteri(T, gl.TEXTURE_WRAP_T, wr);
  if (ext) gl.texParameterf(T, ext.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  st.unbindTexture(); st.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.BROWSER_DEFAULT_WEBGL); const x = new THREE.ExternalTexture(t); x.userData.free = () => gl.deleteTexture(t); return x;
}
// cine: 4K timber, pilot and linen plus 3K cloth sheets in cine/; rope, iron and leather tiles are small enough at 2K and are enlarged to fit the array
const CINE = new Set(['timber', 'pilot', 'linen', 'clothR', 'clothL', 'clothT']);
export async function loadTextures(renderer, quality, base = new URL('../../tex/craft/', import.meta.url).href, hero = false) {
  const s = TEX_SIZE[quality] || 1024, dir = n => base + (hero && n.startsWith('cloth') && s > 512 ? (quality === 'cine' ? 'hero/' : quality === 'high' || quality === 'ultra' ? 'hero/2048/' : 'hero/1024/') : quality === 'cine' && CINE.has(n) ? 'cine/' : Math.min(s, 2048) + '/');
  const fit = async list => { const w = Math.max(...list.map(b => b.width)), h = Math.max(...list.map(b => b.height)); return Promise.all(list.map(b => b.width === w && b.height === h ? b : createImageBitmap(b, { resizeWidth: w, resizeHeight: h, resizeQuality: 'high', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))); };
  const set = async (names, k, srgb, rep) => array(renderer, await fit(await Promise.all(names.map(n => picture([...new Set([dir(n), ...[2048, 1024, 512].filter(x => x <= s).map(x => base + x + '/')])].map(d => `${d}${n}_${k}.webp`), n, k)))), srgb, rep), C = ['clothR', 'clothL', 'clothT'];
  const uCloN = await set(C, 'n', false, false);
  return { uTexA: await set(NAMES, 'a', true, true), uTexN: await set(NAMES, 'n', false, true), uCloA: await set(C, 'a', true, false), uCloN, uCloH: new THREE.ExternalTexture(uCloN.sourceTexture) };          // uCloH: the relief in the alpha of the same picture, read by the vertex program
}
