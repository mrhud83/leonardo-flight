// A flag in moving air: small steps, one pass of distance constraints each (XPBD), pressure and drag on every triangle from the wind that meets it. Built and driven by flags.py
#include <math.h>
#include <stdlib.h>
#include <string.h>
static float hs(int a, int b) { unsigned h = (unsigned)a * 374761393u + (unsigned)b * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffffff) / 16777215.f; }
static float n2(float x, float y, int s) { int i = (int)floorf(x), j = (int)floorf(y); float u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); float a = hs(i + s, j), b = hs(i + 1 + s, j), c = hs(i + s, j + 1), d = hs(i + 1 + s, j + 1); return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v - .5f; }
// n points (x, v), w = 1/mass, tris nt, constraints ne (pairs, rest, compliance). wind U along +x with eddies; m2 = mass per square metre. frames: every `every` steps the points are written to out
void flag(int n, float *x, float *v, const float *w, int nt, const int *t, int ne, const int *e, const float *l, const float *c, float U, float gust, int seed, float dt, int steps, int every, int skip, float wall, float *out) {
  float *p = malloc(n * 12), *f = malloc(n * 12); int k = 0;
  for (int s = 0; s < steps; s++) {
    float T = s * dt; memset(f, 0, n * 12); float G = 1 + gust * (1.3f * n2(T * .35f, 3, seed) + .9f * n2(T * 1.1f, 9, seed));
    for (int i = 0; i < nt; i++) {
      const int *a = t + i * 3; float P[3], V[3], N[3], A[3], B[3]; for (int q = 0; q < 3; q++) { P[q] = (x[a[0] * 3 + q] + x[a[1] * 3 + q] + x[a[2] * 3 + q]) / 3; V[q] = (v[a[0] * 3 + q] + v[a[1] * 3 + q] + v[a[2] * 3 + q]) / 3; A[q] = x[a[1] * 3 + q] - x[a[0] * 3 + q]; B[q] = x[a[2] * 3 + q] - x[a[0] * 3 + q]; }
      N[0] = A[1] * B[2] - A[2] * B[1]; N[1] = A[2] * B[0] - A[0] * B[2]; N[2] = A[0] * B[1] - A[1] * B[0]; float L = sqrtf(N[0] * N[0] + N[1] * N[1] + N[2] * N[2]) + 1e-12f, S = L * .5f; for (int q = 0; q < 3; q++) N[q] /= L;
      float u = U * G, X = P[0] - T * u * .8f, W[3] = { u * (1 + gust * .9f * n2(X * 1.1f, P[1] * 1.1f, seed + 50)), u * gust * 1.1f * n2(X * 1.3f, P[1] * 1.2f + 40, seed + 90) + .10f * u, u * gust * 2.4f * n2(X * 1.0f, P[1] * .8f + 80, seed + 130) };
      float R[3], rn = 0; for (int q = 0; q < 3; q++) { R[q] = W[q] - V[q]; rn += R[q] * N[q]; } float m = sqrtf(R[0] * R[0] + R[1] * R[1] + R[2] * R[2]);
      for (int q = 0; q < 3; q++) { float F = .6f * S * (1.35f * fabsf(rn) * rn * N[q] + .06f * m * R[q]) / 3; for (int j = 0; j < 3; j++) f[a[j] * 3 + q] += F; }
    }
    for (int i = 0; i < n; i++) for (int q = 0; q < 3; q++) { int a = i * 3 + q; if (w[i] > 0) { v[a] += dt * (f[a] * w[i] + (q == 1 ? -9.81f : 0)); v[a] *= 1 - .25f * dt; p[a] = x[a] + v[a] * dt; } else p[a] = x[a]; }
    for (int i = 0; i < ne; i++) { int a = e[i * 2], b = e[i * 2 + 1]; float W = w[a] + w[b]; if (W <= 0) continue; float d[3], L = 0; for (int q = 0; q < 3; q++) { d[q] = p[b * 3 + q] - p[a * 3 + q]; L += d[q] * d[q]; } L = sqrtf(L) + 1e-9f; float C = L - l[i]; if (c[i] < 0) { if (C > 0) continue; } float g = C / (W + fabsf(c[i]) / (dt * dt)) / L; for (int q = 0; q < 3; q++) { p[a * 3 + q] += w[a] * g * d[q]; p[b * 3 + q] -= w[b] * g * d[q]; } }
    if (wall > -9) for (int i = 0; i < n; i++) if (w[i] > 0 && p[i * 3] < wall) { p[i * 3] = wall; p[i * 3 + 1] += (x[i * 3 + 1] - p[i * 3 + 1]) * .3f; p[i * 3 + 2] += (x[i * 3 + 2] - p[i * 3 + 2]) * .3f; }      // a house wall behind it, a little rough
    for (int i = 0; i < n * 3; i++) { v[i] = (p[i] - x[i]) / dt; x[i] = p[i]; }
    if (s >= skip && (s - skip) % every == 0) memcpy(out + (size_t)n * 3 * k++, x, n * 12);
  }
  free(p); free(f);
}
