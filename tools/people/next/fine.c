// The small folds: a fine cloth held near the solved one. Every thread wants its own length, which is a little more than the place it has, so the cloth buckles; bending decides how wide the folds are.
#include <math.h>
#include <string.h>
typedef float f;
// n points x, their places x0 on the solved cloth with normal nn; edges e with length el; pairs b across an edge with length bl; w 0 holds a point; out, in: how far it may go outwards and inwards, side: along the cloth
void fine(int n, f *x, const f *x0, const f *nn, const f *out, const f *in, const f *side, const f *w, int ne, const int *e, const f *el, int nb, const int *b, const f *bl, f kb, int it){
  for (int k = 0; k < it; k++) {
    f kk = k < it * 3 / 4 ? 1.f : .6f;
    for (int q = 0; q < 2; q++) { int m = q ? nb : ne; const int *a = q ? b : e; const f *l = q ? bl : el;
      for (int s = 0; s < m; s++) { int c = (k & 1) ? m - 1 - s : s; f *p = x + 3 * a[2 * c], *r = x + 3 * a[2 * c + 1]; f wa = w[a[2 * c]], wb = w[a[2 * c + 1]], ws = wa + wb; if (ws <= 0) continue; f d[3] = { r[0] - p[0], r[1] - p[1], r[2] - p[2] }, L = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]) + 1e-12f, g = (L - l[c]) / (L * ws) * (q ? (L < l[c] ? kb : 0.f) : kk); for (int j = 0; j < 3; j++) { p[j] += wa * g * d[j]; r[j] -= wb * g * d[j]; } } }
    for (int i = 0; i < n; i++) { if (w[i] <= 0) continue; f d[3], h = 0, t = 0; const f *N = nn + 3 * i; for (int j = 0; j < 3; j++) { d[j] = x[3 * i + j] - x0[3 * i + j]; h += d[j] * N[j]; } f g = h > out[i] ? out[i] + (h - out[i]) * .2f : h < -in[i] ? -in[i] : h; if (g > out[i] * 1.3f) g = out[i] * 1.3f;
      for (int j = 0; j < 3; j++) { d[j] -= h * N[j]; t += d[j] * d[j]; } t = sqrtf(t); f q = t > side[i] ? side[i] / t : 1.f; for (int j = 0; j < 3; j++) x[3 * i + j] = x0[3 * i + j] + N[j] * g + d[j] * q; }
  }
}
