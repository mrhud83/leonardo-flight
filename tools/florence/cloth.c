// Small cloth solver, distance-field contact and a plain rasteriser for looking at the result. Built by figlib.py: gcc -O3 -march=native -shared -fPIC -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { const float *d; int nx, ny, nz; float x0, y0, z0, h; } Grid;
static float at(const Grid *g, float x, float y, float z, float *n) {
  float u = (x - g->x0) / g->h, v = (y - g->y0) / g->h, w = (z - g->z0) / g->h; int i = (int)floorf(u), j = (int)floorf(v), k = (int)floorf(w);
  if (i < 0 || j < 0 || k < 0 || i >= g->nx - 1 || j >= g->ny - 1 || k >= g->nz - 1) return 1.f;
  float a = u - i, b = v - j, c = w - k; const float *p = g->d + ((size_t)i * g->ny + j) * g->nz + k; size_t X = (size_t)g->ny * g->nz, Y = g->nz;
#define L(a, b, t) ((a) + ((b) - (a)) * (t))
  float c00 = L(p[0], p[X], a), c01 = L(p[1], p[X + 1], a), c10 = L(p[Y], p[X + Y], a), c11 = L(p[Y + 1], p[X + Y + 1], a), c0 = L(c00, c10, b), c1 = L(c01, c11, b);
  if (n) { n[0] = L(L(p[X] - p[0], p[X + Y] - p[Y], b), L(p[X + 1] - p[1], p[X + Y + 1] - p[Y + 1], b), c); n[1] = L(c10 - c00, c11 - c01, c); n[2] = c1 - c0; float l = sqrtf(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) + 1e-9f; n[0] /= l; n[1] /= l; n[2] /= l; }
  return L(c0, c1, c);
}
// x, v: n*3. w: inverse mass (0 = held). e: ne*2, l: rest lengths, ks: stiffness 0..1. seams with rest length 0 are allowed. wind: steady push along the normal is left out: the air of the morning is still
void sim(int n, float *x, float *v, const float *w, int ne, const int *e, const float *l, const float *ks, const float *grid, const int *dim, const float *org, float h, float gap, float mu, float dt, int steps, int iters, float damp, float self, float floor_y, const float *grav) {
  Grid G = { grid, dim[0], dim[1], dim[2], org[0], org[1], org[2], h }; float *p = malloc(n * 12), *q = malloc(n * 12); int *head = NULL, *next = NULL; const int HS = 1 << 18; if (self > 0) { head = malloc(HS * 4); next = malloc(n * 4); }
  for (int s = 0; s < steps; s++) {
    for (int i = 0; i < n; i++) for (int k = 0; k < 3; k++) { int a = i * 3 + k; q[a] = x[a]; if (w[i] > 0) { v[a] = (v[a] + grav[k] * dt) * damp; float d = v[a] * dt; if (d > .02f) d = .02f; if (d < -.02f) d = -.02f; p[a] = x[a] + d; } else p[a] = x[a]; }
    for (int it = 0; it < iters; it++) {
      for (int c = 0; c < ne; c++) { int i = e[c * 2] * 3, j = e[c * 2 + 1] * 3; float wi = w[e[c * 2]], wj = w[e[c * 2 + 1]], sw = wi + wj; if (sw <= 0) continue; float dx = p[j] - p[i], dy = p[j + 1] - p[i + 1], dz = p[j + 2] - p[i + 2], d = sqrtf(dx * dx + dy * dy + dz * dz) + 1e-9f, f = (d - l[c]) / d * ks[c] / sw; if (d < l[c] && ks[c] > .6f) f *= .7f; dx *= f; dy *= f; dz *= f; p[i] += dx * wi; p[i + 1] += dy * wi; p[i + 2] += dz * wi; p[j] -= dx * wj; p[j + 1] -= dy * wj; p[j + 2] -= dz * wj; }
      if (it % 2 == 1 || it == iters - 1) for (int i = 0; i < n; i++) { if (w[i] <= 0) continue; float *P = p + i * 3, N[3]; float d = at(&G, P[0], P[1], P[2], N); if (d < gap) { float m = gap - d; if (m > .02f) m = .02f; P[0] += N[0] * m; P[1] += N[1] * m; P[2] += N[2] * m; float *Q = q + i * 3, t[3] = { P[0] - Q[0], P[1] - Q[1], P[2] - Q[2] }, tn = t[0] * N[0] + t[1] * N[1] + t[2] * N[2]; for (int k = 0; k < 3; k++) P[k] -= (t[k] - tn * N[k]) * mu; } if (P[1] < floor_y) { P[1] = floor_y; P[0] += (q[i * 3] - P[0]) * .6f; P[2] += (q[i * 3 + 2] - P[2]) * .6f; } }
    }
    if (self > 0 && s % 2 == 0) {        // keep folds from passing through each other
      memset(head, -1, HS * 4); float inv = 1.f / self;
#define KEY(a, b, c) (((unsigned)((a) * 73856093) ^ (unsigned)((b) * 19349663) ^ (unsigned)((c) * 83492791)) & (HS - 1))
      for (int i = 0; i < n; i++) { int a = (int)floorf(p[i * 3] * inv), b = (int)floorf(p[i * 3 + 1] * inv), c = (int)floorf(p[i * 3 + 2] * inv); unsigned k = KEY(a, b, c); next[i] = head[k]; head[k] = i; }
      for (int i = 0; i < n; i++) { int a = (int)floorf(p[i * 3] * inv), b = (int)floorf(p[i * 3 + 1] * inv), c = (int)floorf(p[i * 3 + 2] * inv);
        for (int A = -1; A < 2; A++) for (int B = -1; B < 2; B++) for (int C = -1; C < 2; C++) for (int j = head[KEY(a + A, b + B, c + C)]; j >= 0; j = next[j]) { if (j <= i) continue; float sw = w[i] + w[j]; if (sw <= 0) continue; float dx = p[j * 3] - p[i * 3], dy = p[j * 3 + 1] - p[i * 3 + 1], dz = p[j * 3 + 2] - p[i * 3 + 2], d2 = dx * dx + dy * dy + dz * dz; if (d2 >= self * self || d2 < 1e-12f) continue; float d = sqrtf(d2), f = (d - self) / d * .5f / sw; p[i * 3] += dx * f * w[i]; p[i * 3 + 1] += dy * f * w[i]; p[i * 3 + 2] += dz * f * w[i]; p[j * 3] -= dx * f * w[j]; p[j * 3 + 1] -= dy * f * w[j]; p[j * 3 + 2] -= dz * f * w[j]; } }
    }
    for (int i = 0; i < n * 3; i++) { v[i] = (p[i] - x[i]) / dt; x[i] = p[i]; }
  }
  free(p); free(q); free(head); free(next);
}
// push points out of the field to at least gap[i]
void push(int n, float *x, const float *gap, const float *grid, const int *dim, const float *org, float h, int it) { Grid G = { grid, dim[0], dim[1], dim[2], org[0], org[1], org[2], h }; for (int k = 0; k < it; k++) for (int i = 0; i < n; i++) { float N[3], d = at(&G, x[i * 3], x[i * 3 + 1], x[i * 3 + 2], N); if (d < gap[i]) { float m = gap[i] - d; if (m > .02f) m = .02f; for (int c = 0; c < 3; c++) x[i * 3 + c] += N[c] * m; } } }
void sample(int n, const float *x, float *o, const float *grid, const int *dim, const float *org, float h) { Grid G = { grid, dim[0], dim[1], dim[2], org[0], org[1], org[2], h }; for (int i = 0; i < n; i++) o[i] = at(&G, x[i * 3], x[i * 3 + 1], x[i * 3 + 2], 0); }
// p: screen x, y, depth per point; c: colour per point; out: W*H*3, z: W*H
void raster(int nt, const int *t, const float *p, const float *c, int W, int H, float *out, float *z) {
  for (int i = 0; i < nt; i++) { const float *a = p + t[i * 3] * 3, *b = p + t[i * 3 + 1] * 3, *d = p + t[i * 3 + 2] * 3; float ar = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]); if (fabsf(ar) < 1e-9f) continue;
    int x0 = (int)fmaxf(0, floorf(fminf(a[0], fminf(b[0], d[0])))), x1 = (int)fminf(W - 1, ceilf(fmaxf(a[0], fmaxf(b[0], d[0])))), y0 = (int)fmaxf(0, floorf(fminf(a[1], fminf(b[1], d[1])))), y1 = (int)fminf(H - 1, ceilf(fmaxf(a[1], fmaxf(b[1], d[1]))));
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float u = ((x - a[0]) * (d[1] - a[1]) - (y - a[1]) * (d[0] - a[0])) / ar, v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / ar; if (u < 0 || v < 0 || u + v > 1) continue; float q = a[2] + (b[2] - a[2]) * u + (d[2] - a[2]) * v; int k = y * W + x; if (q < z[k]) { z[k] = q; for (int m = 0; m < 3; m++) out[k * 3 + m] = c[t[i * 3] * 3 + m] * (1 - u - v) + c[t[i * 3 + 1] * 3 + m] * u + c[t[i * 3 + 2] * 3 + m] * v; } } }
}
