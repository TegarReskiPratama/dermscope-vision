import { gerakKurang, kanvasHidup } from "./pita.js";

// Ilustrasi konsep tiga metode XAI. Gambar kulitnya skematis dan angkanya bukan hasil eksperimen.
const les = (u, v) => Math.exp(-((u - 0.58) ** 2 + (v - 0.45) ** 2) / 0.03), acak = (n) => { const x = Math.sin(n * 91.7 + 3.3) * 43758.5453; return x - Math.floor(x); };
const kulit = (u, v) => { const L = les(u, v), n = 0.94 + 0.06 * acak(Math.round(u * 60) * 131 + Math.round(v * 60)); return [(232 * (1 - L) + 138 * L) * n, (180 * (1 - L) + 72 * L) * n, (168 * (1 - L) + 50 * L) * n]; };
const BENIH = Array.from({ length: 25 }, (_, i) => [((i % 5) + 0.15 + 0.7 * acak(i + 5)) / 5, (Math.floor(i / 5) + 0.15 + 0.7 * acak(i + 55)) / 5]);
const segmen = (u, v) => { let b = 0, m = 9; BENIH.forEach(([x, y], i) => { const d = (u - x) ** 2 + (v - y) ** 2; if (d < m) { m = d; b = i; } }); return b; };
function petak(ctx, w, h, N, warna) { const s = Math.min(w, h), ox = (w - s) / 2, oy = (h - s) / 2, c = s / N; ctx.save(); ctx.beginPath(); ctx.roundRect(ox, oy, s, s, 12); ctx.clip(); for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const [r, g, b] = warna((i + 0.5) / N, (j + 0.5) / N, i, j); ctx.fillStyle = `rgb(${r | 0},${g | 0},${b | 0})`; ctx.fillRect(ox + i * c, oy + j * c, c + 0.5, c + 0.5); } ctx.restore(); }
const campur = (a, b, q) => a.map((v, i) => v * (1 - q) + b[i] * q);
function cam(ctx, w, h, t) { const f = 0.5 - 0.5 * Math.cos(t * 0.9), kasar = (u, v) => { const g = 7, x = (Math.floor(u * g) + 0.5) / g, y = (Math.floor(v * g) + 0.5) / g; return les(x, y); }; petak(ctx, w, h, 42, (u, v) => { const q = (kasar(u, v) * (1 - f) + les(u, v) * f) * 0.82; return campur(kulit(u, v), [255, 82 + 147 * q, 33 + 55 * q], q); }); }
const SEG = Array.from({ length: 42 * 42 }, (_, i) => segmen(((i % 42) + 0.5) / 42, (Math.floor(i / 42) + 0.5) / 42)), KOEF = BENIH.map(([x, y], i) => les(x, y) * 1.1 - 0.2 * acak(i + 9));
function lime(ctx, w, h, t) { const fase = t % 7, ke = Math.floor(t * 2.2); petak(ctx, w, h, 42, (u, v, i, j) => { const s = SEG[j * 42 + i], k = kulit(u, v); if (fase < 4.2) return acak(s * 17 + ke * 3.1) > 0.5 ? k : [196, 184, 182]; const q = Math.min(1, (fase - 4.2) * 2) * Math.min(0.8, Math.abs(KOEF[s]) * 1.3); return campur(k, KOEF[s] > 0 ? [236, 49, 53] : [20, 106, 241], q); }); }
function shap(ctx, w, h, t) { const fase = Math.min(4, Math.floor((t % 7) / 1.2)), g = 2 ** Math.max(1, fase); petak(ctx, w, h, 48, (u, v) => { const x = (Math.floor(u * g) + 0.5) / g, y = (Math.floor(v * g) + 0.5) / g; let c = 0; for (const a of [-0.25, 0.25]) for (const b of [-0.25, 0.25]) c += les(x + a / g, y + b / g); c = c / 4 - 0.07; const tepi = Math.min((u * g) % 1, (v * g) % 1) < 0.055 * (g / 8 + 0.4) ? 0.25 : 0; return campur(campur(kulit(u, v), c > 0 ? [236, 49, 53] : [20, 106, 241], Math.min(0.8, Math.abs(c) * 1.5)), [255, 255, 255], tepi); }); }
export function konsep(root, data) {
  let diam = gerakKurang(data); const F = { cam, lime, shap }, H = [...root.querySelectorAll("canvas")].map((c) => kanvasHidup(c, F[c.dataset.g], { diam, fps: c.dataset.g === "cam" ? 14 : 6 }));
  return { perbarui(d) { const n = gerakKurang(d); if (n !== diam) { diam = n; H.forEach((h) => h.diam(n)); } }, tutup() { H.forEach((h) => h.tutup()); } };
}
