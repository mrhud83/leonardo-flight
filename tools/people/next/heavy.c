/* Heavy cloth: real weight, threads that give more across than along, and true bending (Bergou's quadratic energy for cloth that is flat at rest), so that folds become round and as wide as the stuff wants them. Springs are solved group by group, a group shares no point, so several threads can work. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef struct { float x, y, z; } V;
static inline V v3(float a, float b, float c) { V r = { a, b, c }; return r; }
static inline V add(V a, V b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, float s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline V mad(V a, V b, float s) { return v3(a.x + b.x * s, a.y + b.y * s, a.z + b.z * s); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float len(V a) { return sqrtf(dot(a, a)); }
static inline V norm(V a) { float l = len(a); return l > 1e-12f ? mul(a, 1.f / l) : v3(0, 1, 0); }
static V near_tri(V p, V a, V b, V c, float *u, float *v) {
  V ab = sub(b, a), ac = sub(c, a), ap = sub(p, a); float d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) { *u = *v = 0; return a; }
  V bp = sub(p, b); float d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) { *u = 1; *v = 0; return b; }
  float vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) { *u = d1 / (d1 - d3); *v = 0; return mad(a, ab, *u); }
  V cp = sub(p, c); float d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) { *u = 0; *v = 1; return c; }
  float vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) { *u = 0; *v = d2 / (d2 - d6); return mad(a, ac, *v); }
  float va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { float w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); *u = 1 - w; *v = w; return mad(b, sub(c, b), w); }
  float q = 1.f / (va + vb + vc); *u = vb * q; *v = vc * q; return add(a, add(mul(ab, *u), mul(ac, *v))); }
/* groups: k points each, returns number of groups (at most 64), order in o, starts in st */
int groups(int n, int m, int k, const int *e, int *o, int *st) { unsigned long long *u = calloc(n, 8); int *c = malloc(4 * m), G = 0; for (int i = 0; i < m; i++) { unsigned long long b = 0; for (int j = 0; j < k; j++) b |= u[e[i * k + j]]; int g = b == ~0ull ? 63 : __builtin_ctzll(~b); c[i] = g; if (g + 1 > G) G = g + 1; for (int j = 0; j < k; j++) u[e[i * k + j]] |= 1ull << g; }
  memset(st, 0, 4 * 65); for (int i = 0; i < m; i++) st[c[i] + 1]++; for (int g = 0; g < 64; g++) st[g + 1] += st[g]; int p[64]; memcpy(p, st, 256); for (int i = 0; i < m; i++) o[p[c[i]]++] = i; free(u); free(c); return G; }
typedef struct { int n, ne, nh, nt, ge, gh, nbt, threads; const int *e, *h, *t, *es, *hs, *bt, *lay, *tri; const float *el, *ea, *hk, *ha, *w, *thick, *belt, *mu, *rest; float self, dt, damp, drag, grav, floor_y, wind[3], floorv[3]; } H;
#define HS (1 << 18)
void heavy_step(const H *C, const float *bp0, const float *bp1, const float *bn0, const float *bn1, int steps, float *xx, float *vv) {
  int n = C->n; V *x = (V *)xx, *v = (V *)vv; const V *B0 = (const V *)bp0, *B1 = (const V *)bp1, *M0 = (const V *)bn0, *M1 = (const V *)bn1; float dt = C->dt / steps, idt = 1.f / dt, adt = idt * idt; V *q = malloc(sizeof(V) * n), *nr = calloc(n, sizeof(V)); omp_set_num_threads(C->threads);
  /* pairs of points that may touch, as a list per point both ways (Jacobi, half each) */
  float R = C->self * 1.35f, inv = 1.f / R; int *head = malloc(4 * HS), *next = malloc(4 * n); memset(head, -1, 4 * HS);
#define K3(a, b, c) (((unsigned)((a) * 73856093) ^ (unsigned)((b) * 19349663) ^ (unsigned)((c) * 83492791)) & (HS - 1))
  for (int i = 0; i < n; i++) { unsigned k = K3((int)floorf(x[i].x * inv), (int)floorf(x[i].y * inv), (int)floorf(x[i].z * inv)); next[i] = head[k]; head[k] = i; }
  enum { MP = 28 }; int *pr = malloc(4 * (size_t)n * MP), *pn = calloc(n, 4); const V *r0 = (const V *)C->rest;
  #pragma omp parallel for schedule(dynamic, 1024)
  for (int i = 0; i < n; i++) { int a = (int)floorf(x[i].x * inv), b = (int)floorf(x[i].y * inv), c = (int)floorf(x[i].z * inv); unsigned seen[27]; int ns = 0;
    for (int A = -1; A < 2; A++) for (int B = -1; B < 2; B++) for (int D = -1; D < 2; D++) { unsigned k = K3(a + A, b + B, c + D); int dup = 0; for (int s = 0; s < ns; s++) dup |= seen[s] == k; if (dup) continue; seen[ns++] = k;
      for (int j = head[k]; j >= 0; j = next[j]) { if (j == i || pn[i] >= MP) continue; if (C->lay[i] != C->lay[j] && (C->lay[i] >= 50 || C->lay[j] >= 50)) continue; V d = sub(x[i], x[j]); if (dot(d, d) > R * R) continue; if (C->lay[i] == C->lay[j]) { V r = sub(r0[i], r0[j]); if (dot(r, r) < C->self * C->self * 2.9f) continue; } pr[i * MP + pn[i]++] = j; } } }
  free(head); free(next);
  for (int t = 0; t < C->nt; t++) { const int *I = C->t + t * 3; V a = sub(x[I[1]], x[I[0]]), b = sub(x[I[2]], x[I[0]]); V g = v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); for (int c = 0; c < 3; c++) nr[I[c]] = add(nr[I[c]], g); }
  #pragma omp parallel for
  for (int i = 0; i < n; i++) nr[i] = norm(nr[i]);
  V W = *(V *)C->wind, FV = *(V *)C->floorv; float dm = powf(C->damp, dt * 60); V *dx = malloc(sizeof(V) * n);
  for (int s = 0; s < steps; s++) { float f1 = (s + 1.f) / steps, f0 = (float)s / steps;
    #pragma omp parallel
    {
    #pragma omp for
    for (int i = 0; i < n; i++) { q[i] = x[i]; if (C->w[i] <= 0) { x[i] = mad(x[i], v[i], dt); continue; } V r = sub(W, v[i]); float k = C->drag * dt; k = k > .5f ? .5f : k; v[i] = mad(v[i], nr[i], dot(r, nr[i]) * k); v[i] = mad(v[i], r, k * .10f); v[i].y -= C->grav * dt; v[i] = mul(v[i], dm); float l = len(v[i]); if (l > 7) v[i] = mul(v[i], 7 / l); x[i] = mad(x[i], v[i], dt); }
    for (int g = 0; g < C->gh; g++) {
      #pragma omp for
      for (int c = C->hs[g]; c < C->hs[g + 1]; c++) { const int *I = C->h + c * 4; const float *k = C->hk + c * 4; V S = add(add(mul(x[I[0]], k[0]), mul(x[I[1]], k[1])), add(mul(x[I[2]], k[2]), mul(x[I[3]], k[3]))); float d = C->ha[c] * adt; for (int j = 0; j < 4; j++) d += C->w[I[j]] * k[j] * k[j]; if (d <= 0) continue; S = mul(S, -1.f / d); for (int j = 0; j < 4; j++) x[I[j]] = mad(x[I[j]], S, k[j] * C->w[I[j]]); } }
    for (int it = 0; it < 2; it++) for (int g_ = 0; g_ < C->ge; g_++) { int g = (s + it) & 1 ? C->ge - 1 - g_ : g_;
      #pragma omp for
      for (int c = C->es[g]; c < C->es[g + 1]; c++) { int i = C->e[c * 2], j = C->e[c * 2 + 1]; float wi = C->w[i], wj = C->w[j], sw = wi + wj; if (sw <= 0) continue; V d = sub(x[i], x[j]); float l = len(d); if (l < 1e-8f) continue; float r = l - C->el[c], a = C->ea[c] * adt; if (r < 0) { if (a < 0) continue; a *= 4; } if (a < 0) a = 0; float G = -r / ((sw + a) * l); x[i] = mad(x[i], d, G * wi); x[j] = mad(x[j], d, -G * wj); } }
    #pragma omp for schedule(dynamic, 2048)
    for (int i = 0; i < n; i++) { V a = v3(0, 0, 0); int m = 0; if (C->w[i] > 0) for (int c = 0; c < pn[i]; c++) { int j = pr[i * MP + c]; V d = sub(x[i], x[j]); float l2 = dot(d, d); if (l2 >= C->self * C->self || l2 < 1e-14f) continue; float l = sqrtf(l2), sh = C->w[i] / (C->w[i] + C->w[j]); V u = mul(d, (C->self - l) * sh / l); V rv = sub(sub(x[i], q[i]), sub(x[j], q[j])); rv = mad(rv, d, -dot(rv, d) / l2); a = add(a, mad(u, rv, -.35f * sh)); m++; } dx[i] = m ? mul(a, 1.f / (m > 2 ? m * .6f : m > 1 ? 1.3f : 1.f)) : a; }
    #pragma omp for schedule(dynamic, 2048)
    for (int i = 0; i < n; i++) { if (C->w[i] <= 0) continue; x[i] = add(x[i], dx[i]);
      if (C->tri[i] >= 0) { const int *I = C->bt + C->tri[i] * 3; V A = add(mul(B0[I[0]], 1 - f1), mul(B1[I[0]], f1)), B = add(mul(B0[I[1]], 1 - f1), mul(B1[I[1]], f1)), D = add(mul(B0[I[2]], 1 - f1), mul(B1[I[2]], f1)); float u, w; V c = near_tri(x[i], A, B, D, &u, &w); float s0 = 1 - u - w; V N = norm(add(add(mul(M0[I[0]], s0 * (1 - f1)), mul(M1[I[0]], s0 * f1)), add(add(mul(M0[I[1]], u * (1 - f1)), mul(M1[I[1]], u * f1)), add(mul(M0[I[2]], w * (1 - f1)), mul(M1[I[2]], w * f1))))); V d = sub(x[i], c); float g = dot(d, N), th = C->thick[i], bt = C->belt[i], push = 0;
        if (g < th) push = fminf(th - g, .012f); else if (bt > 0 && g > bt) push = -fminf(g - bt, .004f);
        if (push != 0) { x[i] = mad(x[i], N, push); V c0 = add(add(mul(add(mul(B0[I[0]], 1 - f0), mul(B1[I[0]], f0)), s0), mul(add(mul(B0[I[1]], 1 - f0), mul(B1[I[1]], f0)), u)), mul(add(mul(B0[I[2]], 1 - f0), mul(B1[I[2]], f0)), w)), bv = sub(c, c0), rv = sub(sub(x[i], q[i]), bv); rv = mad(rv, N, -dot(rv, N)); float l = len(rv), m = C->mu[i] * fmaxf(fabsf(push), bt > 0 ? .004f : 0); x[i] = mad(x[i], rv, -(l > 1e-9f ? fminf(1, m / l) : 0)); } }
      if (x[i].y < C->floor_y) { x[i].y = C->floor_y; V rv = sub(sub(x[i], q[i]), mul(FV, dt)); rv.y = 0; x[i] = mad(x[i], rv, -.6f); } }
    #pragma omp for
    for (int i = 0; i < n; i++) if (C->w[i] > 0) v[i] = mul(sub(x[i], q[i]), idt);
    } }
  free(q); free(nr); free(pr); free(pn); free(dx); }
