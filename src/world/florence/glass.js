// Old church and palace glass seen from outside: dark, dulled by a century of rain and soot, each piece throwing back its own bit of sky. For the film models, whose panes are single pieces.
import * as THREE from 'three';
const made = new WeakMap();
export function glassSurface(mats) {
  if (made.has(mats)) return made.get(mats);
  const m = mats.make({ name: 'old-glass', vertexColors: true, uniforms: {}, side: THREE.DoubleSide,
    vertexShader: `#include <common>\n#include <logdepthbuf_pars_vertex>\nout vec3 vP; out vec3 vN; out vec2 vU; out vec4 vC;
void main(){ vC = vec4(color.rgb * 2.0, color.a); vU = uv; vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w;\n#include <logdepthbuf_vertex>\n}`,
    fragmentShader: `#include <common>\n#include <logdepthbuf_pars_fragment>\n#include <nib_pars>\nin vec3 vP; in vec3 vN; in vec2 vU; in vec4 vC; out vec4 outColor;
void main(){\n#include <logdepthbuf_fragment>
  vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N; float px = max(fwidth(vU.x) + fwidth(vU.y), 1e-5), l = nibLum(vC.rgb);
  // soot and lime run down in streaks and gather above every bar; the pits of old glass are pale
  float run = nibVN(vU * vec2(9.0, 0.9) + vP.xz) * 0.6 + nibVN(vU * vec2(31.0, 3.7) + 5.0) * 0.4, big = nibVN(vU * 1.9 + vP.zx * 0.31), pit = nibVN(vU * 170.0) * (1.0 - smoothstep(0.003, 0.012, px));
  float dirt = clamp(0.25 + 0.75 * smoothstep(0.35, 0.8, run * 0.65 + big * 0.35) + 0.25 * (pit - 0.5), 0.0, 1.0);
  vec3 body = mix(vec3(l), vC.rgb, 0.55) * vec3(0.017, 0.018, 0.018), film = vec3(0.066, 0.063, 0.056) * (0.75 + 0.5 * big);
  // slow swell of blown glass inside one piece
  vec2 g = vec2(nibVN(vU * 13.0 + l * 40.0) - nibVN(vU * 13.0 + vec2(0.35, 0.0) + l * 40.0), nibVN(vU * 13.0 + l * 40.0) - nibVN(vU * 13.0 + vec2(0.0, 0.35) + l * 40.0)) * (1.0 - smoothstep(0.02, 0.08, px));
  vec3 T = normalize(cross(vec3(0.0, 1.0, 0.0), N) + vec3(1e-5, 0.0, 0.0)), B = cross(N, T); vec3 n = normalize(N + (T * g.x + B * g.y) * 0.09);
  Surface s = nibSurface(vP, n, cameraPosition); s.albedo = mix(body, film, dirt * 0.62); s.rough = clamp(0.10 + 0.34 * dirt + 0.10 * fract(l * 37.0), 0.08, 0.7); s.spec = mix(0.048, 0.03, dirt); s.ao = vC.a; outColor = litSurface(s, cameraPosition);
}` });
  made.set(mats, m); return m;
}
