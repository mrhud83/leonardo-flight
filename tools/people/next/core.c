// The heavy loops of the people tools: triangle tree (nearest point, rays), a cloth solver, sky visibility, a small ray traced preview.
// Built by core.py: gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC core.c -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef struct { float x, y, z; } V;
static inline V v3(float a, float b, float c) { V r = { a, b, c }; return r; }
static inline V add(V a, V b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, float s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline V mad(V a, V b, float s) { return v3(a.x + b.x * s, a.y + b.y * s, a.z + b.z * s); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float len(V a) { return sqrtf(dot(a, a)); }
static inline V norm(V a) { float l = len(a); return l > 1e-12f ? mul(a, 1.f / l) : v3(0, 1, 0); }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }

// ------------------------------------------------------------------ tree
typedef struct { float lo[3], hi[3]; int a, n; } Node;            // n > 0: leaf of triangles order[a .. a+n); else children a, a+1
typedef struct { int nt, nn; const int *t; const V *p; Node *N; int *o; } Tree;
static void bounds(Tree *T, Node *n) { for (int k = 0; k < 3; k++) { n->lo[k] = 1e9f; n->hi[k] = -1e9f; } for (int i = n->a; i < n->a + n->n; i++) for (int c = 0; c < 3; c++) { const float *q = (const float *)&T->p[T->t[T->o[i] * 3 + c]]; for (int k = 0; k < 3; k++) { if (q[k] < n->lo[k]) n->lo[k] = q[k]; if (q[k] > n->hi[k]) n->hi[k] = q[k]; } } }
static float cen(Tree *T, int t, int k) { return ((const float *)&T->p[T->t[t * 3]])[k] + ((const float *)&T->p[T->t[t * 3 + 1]])[k] + ((const float *)&T->p[T->t[t * 3 + 2]])[k]; }
static void split(Tree *T, int id) {
  Node *n = &T->N[id]; bounds(T, n); if (n->n <= 4) return; int k = 0; float e = -1, lo[3], hi[3];
  for (int q = 0; q < 3; q++) { lo[q] = 1e9f; hi[q] = -1e9f; } for (int i = n->a; i < n->a + n->n; i++) for (int q = 0; q < 3; q++) { float c = cen(T, T->o[i], q); if (c < lo[q]) lo[q] = c; if (c > hi[q]) hi[q] = c; }
  for (int q = 0; q < 3; q++) if (hi[q] - lo[q] > e) { e = hi[q] - lo[q]; k = q; }
  float m = 0.5f * (lo[k] + hi[k]); int i = n->a, j = n->a + n->n - 1; while (i <= j) { if (cen(T, T->o[i], k) < m) i++; else { int s = T->o[i]; T->o[i] = T->o[j]; T->o[j--] = s; } }
  int nl = i - n->a; if (nl == 0 || nl == n->n) nl = n->n / 2; int c = T->nn; T->nn += 2; T->N[c].a = n->a; T->N[c].n = nl; T->N[c + 1].a = n->a + nl; T->N[c + 1].n = n->n - nl; n->a = c; n->n = 0; split(T, c); split(T, c + 1);
}
void *tree_new(int nt, const int *t, const float *p) { Tree *T = malloc(sizeof(Tree)); T->nt = nt; T->t = t; T->p = (const V *)p; T->N = malloc(sizeof(Node) * (2 * nt + 2)); T->o = malloc(4 * nt); for (int i = 0; i < nt; i++) T->o[i] = i; T->nn = 1; T->N[0].a = 0; T->N[0].n = nt; if (nt) split(T, 0); return T; }
void tree_refit(void *h, const float *p) { Tree *T = h; T->p = (const V *)p; for (int i = T->nn - 1; i >= 0; i--) { Node *n = &T->N[i]; if (n->n > 0) bounds(T, n); else { Node *a = &T->N[n->a], *b = a + 1; for (int k = 0; k < 3; k++) { n->lo[k] = fminf(a->lo[k], b->lo[k]); n->hi[k] = fmaxf(a->hi[k], b->hi[k]); } } } }
void tree_free(void *h) { Tree *T = h; free(T->N); free(T->o); free(T); }
// nearest point on triangle, Ericson
static V near_tri(V p, V a, V b, V c, float *u, float *v) {
  V ab = sub(b, a), ac = sub(c, a), ap = sub(p, a); float d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) { *u = *v = 0; return a; }
  V bp = sub(p, b); float d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) { *u = 1; *v = 0; return b; }
  float vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) { float s = d1 / (d1 - d3); *u = s; *v = 0; return mad(a, ab, s); }
  V cp = sub(p, c); float d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) { *u = 0; *v = 1; return c; }
  float vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) { float s = d2 / (d2 - d6); *u = 0; *v = s; return mad(a, ac, s); }
  float va = d3 * d6 - d5 * d4; if (va <= 0 && (d4 - d3) >= 0 && (d5 - d6) >= 0) { float s = (d4 - d3) / ((d4 - d3) + (d5 - d6)); *u = 1 - s; *v = s; return mad(b, sub(c, b), s); }
  float q = 1.f / (va + vb + vc); *u = vb * q; *v = vc * q; return add(a, add(mul(ab, *u), mul(ac, *v)));
}
static inline float boxd(const Node *n, V p) { float x = fmaxf(fmaxf(n->lo[0] - p.x, 0), p.x - n->hi[0]), y = fmaxf(fmaxf(n->lo[1] - p.y, 0), p.y - n->hi[1]), z = fmaxf(fmaxf(n->lo[2] - p.z, 0), p.z - n->hi[2]); return x * x + y * y + z * z; }
static int nearest(const Tree *T, V p, float r, float *u, float *v, float *dist, int hint) {
  int st[64], sp = 0, best = -1; float bd = r * r; if (hint >= 0) { const int *t = T->t + hint * 3; float a, b; V q = near_tri(p, T->p[t[0]], T->p[t[1]], T->p[t[2]], &a, &b); V d = sub(p, q); float l = dot(d, d); if (l < bd) { bd = l; best = hint; *u = a; *v = b; } }
  if (!T->nt) return -1; st[sp++] = 0;
  while (sp) { const Node *n = &T->N[st[--sp]]; if (boxd(n, p) >= bd) continue;
    if (n->n > 0) { for (int i = n->a; i < n->a + n->n; i++) { const int *t = T->t + T->o[i] * 3; float a, b; V q = near_tri(p, T->p[t[0]], T->p[t[1]], T->p[t[2]], &a, &b), d = sub(p, q); float l = dot(d, d); if (l < bd) { bd = l; best = T->o[i]; *u = a; *v = b; } } }
    else { float da = boxd(&T->N[n->a], p), db = boxd(&T->N[n->a + 1], p); if (da < db) { st[sp++] = n->a + 1; st[sp++] = n->a; } else { st[sp++] = n->a; st[sp++] = n->a + 1; } } }
  *dist = sqrtf(bd); return best;
}
void tree_nearest(void *h, int n, const float *q, float r, int *tri, float *uv, float *d) {
#pragma omp parallel for schedule(dynamic, 512) num_threads(2)
  for (int i = 0; i < n; i++) { uv[i * 2] = uv[i * 2 + 1] = 0; d[i] = r; tri[i] = nearest(h, ((const V *)q)[i], r, uv + i * 2, uv + i * 2 + 1, d + i, -1); } }
// ray: returns triangle or -1; any = stop at the first
static int ray(const Tree *T, V o, V d, float tmax, int any, float *ht, float *hu, float *hv) {
  int st[64], sp = 0, best = -1; V inv = v3(1.f / (fabsf(d.x) > 1e-9f ? d.x : 1e-9f), 1.f / (fabsf(d.y) > 1e-9f ? d.y : 1e-9f), 1.f / (fabsf(d.z) > 1e-9f ? d.z : 1e-9f)); if (!T->nt) return -1; st[sp++] = 0;
  while (sp) { const Node *n = &T->N[st[--sp]];
    float a = (n->lo[0] - o.x) * inv.x, b = (n->hi[0] - o.x) * inv.x, t0 = fminf(a, b), t1 = fmaxf(a, b); a = (n->lo[1] - o.y) * inv.y; b = (n->hi[1] - o.y) * inv.y; t0 = fmaxf(t0, fminf(a, b)); t1 = fminf(t1, fmaxf(a, b)); a = (n->lo[2] - o.z) * inv.z; b = (n->hi[2] - o.z) * inv.z; t0 = fmaxf(t0, fminf(a, b)); t1 = fminf(t1, fmaxf(a, b));
    if (t1 < fmaxf(t0, 0) || t0 > tmax) continue;
    if (n->n > 0) { for (int i = n->a; i < n->a + n->n; i++) { const int *t = T->t + T->o[i] * 3; V A = T->p[t[0]], e1 = sub(T->p[t[1]], A), e2 = sub(T->p[t[2]], A), P = cross(d, e2); float det = dot(e1, P); if (fabsf(det) < 1e-14f) continue; float iv = 1.f / det; V s = sub(o, A); float u = dot(s, P) * iv; if (u < 0 || u > 1) continue; V Q = cross(s, e1); float v = dot(d, Q) * iv; if (v < 0 || u + v > 1) continue; float tt = dot(e2, Q) * iv; if (tt > 0 && tt < tmax) { tmax = tt; best = T->o[i]; if (ht) { *ht = tt; *hu = u; *hv = v; } if (any) return best; } } }
    else { st[sp++] = n->a; st[sp++] = n->a + 1; } }
  return best;
}
void rays_hit(void *h, int n, const float *p, const float *d, float far, int *out) {
#pragma omp parallel for schedule(dynamic, 256) num_threads(2)
  for (int i = 0; i < n; i++) { float t, u, v; out[i] = ray(h, ((const V *)p)[i], ((const V *)d)[i], far, 1, &t, &u, &v) >= 0; } }
static inline float rnd(uint32_t *s) { *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return (*s & 0xffffff) / 16777216.f; }
static V hemi(V n, float a, float b) { float r = sqrtf(a), f = 6.2831853f * b; V t = fabsf(n.x) > .7f ? v3(0, 1, 0) : v3(1, 0, 0), x = norm(cross(t, n)), y = cross(n, x); return norm(add(add(mul(x, r * cosf(f)), mul(y, r * sinf(f))), mul(n, sqrtf(fmaxf(0, 1 - a))))); }
// sky visibility, cosine weighted; ground closes the lower half beyond reach. two sided cloth: n points out
void sky_vis(void *h, int n, const float *p, const float *nn, int rays, float reach, float ground, float *out) {
#pragma omp parallel for schedule(dynamic, 128) num_threads(2)
  for (int i = 0; i < n; i++) { V N = ((const V *)nn)[i], P = mad(((const V *)p)[i], N, .0025f); uint32_t s = 2463534242u ^ (uint32_t)(i * 2654435761u); if (!s) s = 1; float a = 0; for (int k = 0; k < 4; k++) rnd(&s); float j = rnd(&s), g = rnd(&s); (void)ground;
    for (int k = 0; k < rays; k++) { V d = hemi(N, (k + rnd(&s)) / rays, fmodf(k * .61803399f + g + j * 0, 1.f)); if (ray(h, P, d, reach, 1, 0, 0, 0) < 0) a += 1; } out[i] = a / rays; } }
// preview: col rgb per point (linear), flags per triangle unused. cam: eye, right, up, forward scaled so that pixel (0..1) maps to eye + ...; sun dir. out: W*H*4 linear with alpha
void look(void *h, const float *nrm, const float *col, int W, int H, const float *cam, const float *sun, const float *sunc, const float *sky, int ss, int ao, float *out) {
  const Tree *T = h; const V *C = (const V *)cam, *NN = (const V *)nrm, *CC = (const V *)col; V L = *(V *)sun;
#pragma omp parallel for schedule(dynamic, 4) num_threads(2)
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { V acc = v3(0, 0, 0); float al = 0; uint32_t s = (y * 73856093u) ^ (x * 19349663u) ^ 88172645u; for (int k = 0; k < 6; k++) rnd(&s);
    for (int q = 0; q < ss; q++) { float u = (x + rnd(&s)) / W * 2 - 1, v = 1 - (y + rnd(&s)) / H * 2; V o = add(C[0], add(mul(C[1], u), mul(C[2], v))), d = C[3]; if (C[4].x > 0) { V t = add(C[3], add(mul(C[1], u), mul(C[2], v))); o = C[0]; d = norm(t); }
      float t, a, b; int k = ray(T, o, d, 1e9f, 0, &t, &a, &b); if (k < 0) continue; const int *I = T->t + k * 3; V g = norm(cross(sub(T->p[I[1]], T->p[I[0]]), sub(T->p[I[2]], T->p[I[0]]))), n = norm(add(add(mul(NN[I[0]], 1 - a - b), mul(NN[I[1]], a)), mul(NN[I[2]], b))), c = add(add(mul(CC[I[0]], 1 - a - b), mul(CC[I[1]], a)), mul(CC[I[2]], b));
      if (dot(g, d) > 0) g = mul(g, -1); if (dot(n, g) < 0) n = mul(n, -1); V P = mad(mad(o, d, t), g, .0012f); float nl = dot(n, L), sh = nl > 0 && dot(g, L) > 0 ? (ray(T, P, L, 10, 1, 0, 0, 0) < 0) : 0, vis = 0, up = 0; for (int r = 0; r < ao; r++) { V e = hemi(n, rnd(&s), rnd(&s)); if (dot(e, g) > 0 && ray(T, P, e, 3, 1, 0, 0, 0) < 0) { vis += 1; up += .5f + .5f * e.y; } } if (ao) { vis /= ao; up /= ao; }
      float *S = (float *)sky; V li = v3(sunc[0] * nl * sh + S[0] * (.35f * vis + up * .65f), sunc[1] * nl * sh + S[1] * (.35f * vis + up * .65f), sunc[2] * nl * sh + S[2] * (.35f * vis + up * .65f)); acc = add(acc, v3(c.x * li.x, c.y * li.y, c.z * li.z)); al += 1; }
    float *O = out + (y * W + x) * 4; O[0] = acc.x / ss; O[1] = acc.y / ss; O[2] = acc.z / ss; O[3] = al / ss; } }

// ------------------------------------------------------------------ cloth
// One call moves the cloth from body pose p0 to p1 in `sub` small steps (XPBD, one pass each).
typedef struct {
  int n, ne, nb, nt; const int *e, *b, *t; const float *el, *bl, *ec, *bc;      // edges (rest length, compliance), bends (pairs across an edge)
  const float *w, *thick, *belt, *mu;                                             // inverse mass; gap to the body; belt: greatest gap allowed (0 = none); friction
  float self, dt, damp, drag, grav, floor_y, squash; int nself; const int *skip;  // squash: how much weaker a thread resists being pushed together
  float wind[3], floorv[3];
} Cloth;
#define HS (1 << 17)
void cloth_step(const Cloth *C, void *body, const float *bp0, const float *bp1, const float *bn0, const float *bn1, int steps, float *xx, float *vv, int *hint, const float *rest, const int *lay) {
  int n = C->n; V *x = (V *)xx, *v = (V *)vv; Tree *T = body; float dt = C->dt / steps, idt = 1.f / dt, adt = idt * idt; const V *B0 = (const V *)bp0, *B1 = (const V *)bp1, *M0 = (const V *)bn0, *M1 = (const V *)bn1;
  V *q = malloc(sizeof(V) * n), *nr = calloc(n, sizeof(V)); int *ct = malloc(4 * n); tree_refit(T, bp1);
#pragma omp parallel for schedule(dynamic, 256) num_threads(2)
  for (int i = 0; i < n; i++) { float u, w, d; ct[i] = nearest(T, x[i], .06f, &u, &w, &d, hint[i]); hint[i] = ct[i]; }
  // pairs of points that may touch
  int cap = n * 24, np = 0, *pr = malloc(8 * (size_t)cap); float R = C->self * 1.45f;
  if (C->self > 0) { int *head = malloc(4 * HS), *next = malloc(4 * n); memset(head, -1, 4 * HS); float inv = 1.f / R;
#define K3(a, b, c) (((unsigned)((a) * 73856093) ^ (unsigned)((b) * 19349663) ^ (unsigned)((c) * 83492791)) & (HS - 1))
    for (int i = 0; i < n; i++) { int a = (int)floorf(x[i].x * inv), b = (int)floorf(x[i].y * inv), c = (int)floorf(x[i].z * inv); unsigned k = K3(a, b, c); next[i] = head[k]; head[k] = i; }
    const V *r0 = (const V *)rest;
    for (int i = 0; i < n; i++) { int a = (int)floorf(x[i].x * inv), b = (int)floorf(x[i].y * inv), c = (int)floorf(x[i].z * inv); unsigned seen[27]; int ns = 0;
      for (int A = -1; A < 2; A++) for (int B = -1; B < 2; B++) for (int D = -1; D < 2; D++) { unsigned k = K3(a + A, b + B, c + D); int dup = 0; for (int s = 0; s < ns; s++) dup |= seen[s] == k; if (dup) continue; seen[ns++] = k;
        for (int j = head[k]; j >= 0; j = next[j]) { if (j <= i || np >= cap) continue; V d = sub(x[i], x[j]); if (dot(d, d) > R * R) continue; if (lay[i] == lay[j]) { V r = sub(r0[i], r0[j]); if (dot(r, r) < C->self * C->self * 1.35f) continue; } pr[np * 2] = i; pr[np++ * 2 + 1] = j; } } }
    free(head); free(next); }
  for (int t = 0; t < C->nt; t++) { const int *I = C->t + t * 3; V g = cross(sub(x[I[1]], x[I[0]]), sub(x[I[2]], x[I[0]])); for (int c = 0; c < 3; c++) nr[I[c]] = add(nr[I[c]], g); } for (int i = 0; i < n; i++) nr[i] = norm(nr[i]);
  V W = *(V *)C->wind, FV = *(V *)C->floorv; float dm = powf(C->damp, dt * 60);
  for (int s = 0; s < steps; s++) { float f1 = (s + 1.f) / steps, f0 = (float)s / steps;
    for (int i = 0; i < n; i++) { q[i] = x[i]; if (C->w[i] <= 0) continue; V r = sub(W, v[i]); float k = clampf(C->drag * dt * C->w[i], 0, .5f); v[i] = mad(v[i], nr[i], dot(r, nr[i]) * k); v[i] = mad(v[i], r, k * .12f); v[i].y -= C->grav * dt; v[i] = mul(v[i], dm); float l = len(v[i]); if (l > 6) v[i] = mul(v[i], 6 / l); x[i] = mad(x[i], v[i], dt); }
#define PASS(E, L, CC, N, SQ) for (int c = 0; c < N; c++) { int i = E[c * 2], j = E[c * 2 + 1]; float wi = C->w[i], wj = C->w[j], sw = wi + wj; if (sw <= 0) continue; V d = sub(x[i], x[j]); float l = len(d); if (l < 1e-8f) continue; float r = l - L[c], a = CC[c] * adt; if (r < 0) a = a * SQ + (SQ > 1 ? sw * (SQ - 1) * .02f : 0); float g = -r / ((sw + a) * l); x[i] = mad(x[i], d, g * wi); x[j] = mad(x[j], d, -g * wj); }
    PASS(C->b, C->bl, C->bc, C->nb, 1.f)
    PASS(C->e, C->el, C->ec, C->ne, C->squash)
    for (int c = 0; c < np; c++) { int i = pr[c * 2], j = pr[c * 2 + 1]; float sw = C->w[i] + C->w[j]; if (sw <= 0) continue; V d = sub(x[i], x[j]); float l2 = dot(d, d); if (l2 >= C->self * C->self || l2 < 1e-14f) continue; float l = sqrtf(l2), g = (C->self - l) * .5f / (l * sw); x[i] = mad(x[i], d, g * C->w[i]); x[j] = mad(x[j], d, -g * C->w[j]);
      V rv = sub(sub(x[i], q[i]), sub(x[j], q[j])); float fr = .18f / sw; x[i] = mad(x[i], rv, -fr * C->w[i]); x[j] = mad(x[j], rv, fr * C->w[j]); }
    for (int i = 0; i < n; i++) { if (C->w[i] <= 0) continue;
      if (ct[i] >= 0) { const int *I = T->t + ct[i] * 3; V A = add(mul(B0[I[0]], 1 - f1), mul(B1[I[0]], f1)), B = add(mul(B0[I[1]], 1 - f1), mul(B1[I[1]], f1)), D = add(mul(B0[I[2]], 1 - f1), mul(B1[I[2]], f1)); float u, w; V c = near_tri(x[i], A, B, D, &u, &w); float s0 = 1 - u - w; V N = norm(add(add(mul(M0[I[0]], s0 * (1 - f1)), mul(M1[I[0]], s0 * f1)), add(add(mul(M0[I[1]], u * (1 - f1)), mul(M1[I[1]], u * f1)), add(mul(M0[I[2]], w * (1 - f1)), mul(M1[I[2]], w * f1))))); V d = sub(x[i], c); float g = dot(d, N), th = C->thick[i], bt = C->belt[i]; float push = 0;
        if (g < th) push = fminf(th - g, .012f); else if (bt > 0 && g > bt) push = -fminf(g - bt, .004f);
        if (push != 0) { x[i] = mad(x[i], N, push); V c0 = add(add(mul(add(mul(B0[I[0]], 1 - f0), mul(B1[I[0]], f0)), s0), mul(add(mul(B0[I[1]], 1 - f0), mul(B1[I[1]], f0)), u)), mul(add(mul(B0[I[2]], 1 - f0), mul(B1[I[2]], f0)), w)), bv = sub(c, c0), rv = sub(sub(x[i], q[i]), bv); rv = mad(rv, N, -dot(rv, N)); float l = len(rv), m = C->mu[i] * fmaxf(fabsf(push), bt > 0 ? .004f : 0); x[i] = mad(x[i], rv, -(l > 1e-9f ? fminf(1, m / l) : 0)); } }
      if (x[i].y < C->floor_y) { x[i].y = C->floor_y; V rv = sub(sub(x[i], q[i]), mul(FV, dt)); rv.y = 0; x[i] = mad(x[i], rv, -.6f); } }
    for (int i = 0; i < n; i++) if (C->w[i] > 0) v[i] = mul(sub(x[i], q[i]), idt); }
  free(q); free(nr); free(ct); free(pr);
}
// smooth normals
void normals(int n, int nt, const int *t, const float *p, float *o) { const V *P = (const V *)p; V *O = (V *)o; memset(o, 0, 12 * (size_t)n); for (int i = 0; i < nt; i++) { const int *I = t + i * 3; V a = P[I[0]], b = P[I[1]], c = P[I[2]], g = cross(sub(b, a), sub(c, a)); float l = len(g); if (l < 1e-14f) continue; V e[3] = { norm(sub(b, a)), norm(sub(c, b)), norm(sub(a, c)) }; g = mul(g, 1 / l); float A = acosf(clampf(-dot(e[2], e[0]), -1, 1)), B = acosf(clampf(-dot(e[0], e[1]), -1, 1)), D = 3.14159265f - A - B; O[I[0]] = add(O[I[0]], mul(g, A)); O[I[1]] = add(O[I[1]], mul(g, B)); O[I[2]] = add(O[I[2]], mul(g, D)); } for (int i = 0; i < n; i++) O[i] = norm(O[i]); }
// texels of a map: which triangle covers each, and where in it. uv in pixels.
void uvmap(int nt, const int *t, const float *uv, int W, int H, int *tri, float *b) { for (int i = 0; i < W * H; i++) tri[i] = -1; for (int i = 0; i < nt; i++) { const float *A = uv + t[i * 3] * 2, *B = uv + t[i * 3 + 1] * 2, *D = uv + t[i * 3 + 2] * 2; float ar = (B[0] - A[0]) * (D[1] - A[1]) - (B[1] - A[1]) * (D[0] - A[0]); if (fabsf(ar) < 1e-9f) continue; int x0 = (int)fmaxf(0, floorf(fminf(A[0], fminf(B[0], D[0])) - 1)), x1 = (int)fminf(W - 1, ceilf(fmaxf(A[0], fmaxf(B[0], D[0])) + 1)), y0 = (int)fmaxf(0, floorf(fminf(A[1], fminf(B[1], D[1])) - 1)), y1 = (int)fminf(H - 1, ceilf(fmaxf(A[1], fmaxf(B[1], D[1])) + 1)); for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float px = x + .5f, py = y + .5f, u = ((px - A[0]) * (D[1] - A[1]) - (py - A[1]) * (D[0] - A[0])) / ar, v = ((B[0] - A[0]) * (py - A[1]) - (B[1] - A[1]) * (px - A[0])) / ar; if (u < -1e-3f || v < -1e-3f || u + v > 1.001f) continue; int k = y * W + x; tri[k] = i; b[k * 2] = u; b[k * 2 + 1] = v; } } }
static inline uint32_t hs(int x, int y, int z, uint32_t s) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u + s * 3266489917u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2654435761u; return h ^ (h >> 15); }
static inline float gr(uint32_t h, float x, float y, float z) { static const float G[12][3] = { {1,1,0},{-1,1,0},{1,-1,0},{-1,-1,0},{1,0,1},{-1,0,1},{1,0,-1},{-1,0,-1},{0,1,1},{0,-1,1},{0,1,-1},{0,-1,-1} }; const float *g = G[h % 12]; return g[0] * x + g[1] * y + g[2] * z; }
// smooth noise about -1..1, sum of octaves
void noise(int n, const float *p, float f, int oct, float gain, uint32_t seed, float *out) {
#pragma omp parallel for num_threads(2)
  for (int i = 0; i < n; i++) { float a = 1, fr = f, s = 0, tot = 0; for (int o = 0; o < oct; o++) { float x = p[i * 3] * fr + o * 17.3f, y = p[i * 3 + 1] * fr - o * 9.1f, z = p[i * 3 + 2] * fr + o * 4.7f; int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z); x -= X; y -= Y; z -= Z; float u = x * x * x * (x * (x * 6 - 15) + 10), v = y * y * y * (y * (y * 6 - 15) + 10), w = z * z * z * (z * (z * 6 - 15) + 10), r = 0; for (int c = 0; c < 8; c++) { int A = c & 1, B = (c >> 1) & 1, D = c >> 2; r += (A ? u : 1 - u) * (B ? v : 1 - v) * (D ? w : 1 - w) * gr(hs(X + A, Y + B, Z + D, seed + o), x - A, y - B, z - D); } s += r * a; tot += a; a *= gain; fr *= 2.03f; } out[i] = s / tot * 1.5f; } }
// cells: nearest and second nearest scattered point (in cells), and a number for the cell
void cells(int n, const float *p, float f, float jit, uint32_t seed, float *out) {
#pragma omp parallel for num_threads(2)
  for (int i = 0; i < n; i++) { float x = p[i * 3] * f, y = p[i * 3 + 1] * f, z = p[i * 3 + 2] * f; int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z); float a = 9, b = 9, id = 0; for (int c = 0; c < 27; c++) { int A = X + c % 3 - 1, B = Y + (c / 3) % 3 - 1, D = Z + c / 9 - 1; uint32_t h = hs(A, B, D, seed); float dx = A + .5f + jit * ((h & 1023) / 1023.f - .5f) - x, dy = B + .5f + jit * (((h >> 10) & 1023) / 1023.f - .5f) - y, dz = D + .5f + jit * (((h >> 20) & 1023) / 1023.f - .5f) - z, d = dx * dx + dy * dy + dz * dz; if (d < a) { b = a; a = d; id = (h % 9973) / 9973.f; } else if (d < b) b = d; } out[i * 3] = sqrtf(a); out[i * 3 + 1] = sqrtf(b); out[i * 3 + 2] = id; } }
