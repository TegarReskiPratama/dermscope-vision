import { gerakKurang, kanvasHidup } from "./pita.js";

// Empat tahap: citra, fitur, probabilitas, peta. Gambar ini ilustrasi alur, bukan hasil pengukuran.
const acak = (n) => { const x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); };
// Sel kulit digambar sekali di kanvas terpisah, lalu dipakai ulang di tahap citra dan peta.
const PUSAT = (() => { const out = []; let i = 0; while (out.length < 90 && i < 4000) { const x = acak(i * 1.7), y = acak(i * 2.3 + 50); i++; if (out.every(([a, b]) => Math.hypot(a - x, b - y) > 0.078)) out.push([x, y]); } return out; })();
let DASAR = null;
function dasar() {
  if (DASAR) return DASAR; const N = 190, k = document.createElement("canvas"); k.width = k.height = N; const c = k.getContext("2d"), I = c.createImageData(N, N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const u = (i + 0.5) / N, v = (j + 0.5) / N; let a = 9, b = 9; for (const [x, y] of PUSAT) { const d = Math.hypot(u - x, v - y); d < a ? ((b = a), (a = d)) : d < b && (b = d); }
    const g = 0.66 + 0.34 * Math.min(1, (b - a) * 34), L = Math.exp(-Math.pow(((u - 0.56) ** 2 + (v - 0.46) ** 2) / 0.03, 1.4)), t = 0.96 + 0.08 * acak(i * 3.1 + j * 7.7), o = (j * N + i) * 4;
    I.data[o] = (238 * (1 - L) + 142 * L) * g * t; I.data[o + 1] = (186 * (1 - L) + 74 * L) * g * t; I.data[o + 2] = (180 * (1 - L) + 56 * L) * g * t; I.data[o + 3] = 255; }
  c.putImageData(I, 0, 0); return (DASAR = k);
}
function jaringan(ctx, w, h, t, panas) {
  const s = Math.min(w, h) * 0.94, ox = (w - s) / 2, oy = (h - s) / 2; ctx.save(); ctx.beginPath(); ctx.roundRect(ox, oy, s, s, 14); ctx.clip(); ctx.imageSmoothingQuality = "high"; ctx.drawImage(dasar(), ox, oy, s, s);
  if (panas) { const p = 0.86 + 0.14 * Math.sin(t * 1.8), g = ctx.createRadialGradient(ox + s * 0.56, oy + s * 0.46, 0, ox + s * 0.56, oy + s * 0.46, s * 0.44 * p); g.addColorStop(0, "rgba(255,226,92,.95)"); g.addColorStop(0.35, "rgba(255,170,60,.72)"); g.addColorStop(0.7, "rgba(255,96,44,.34)"); g.addColorStop(1, "rgba(255,82,33,0)"); ctx.fillStyle = g; ctx.fillRect(ox, oy, s, s); }
  ctx.restore();
}
function fitur(ctx, w, h, t) {
  const s = Math.min(w, h) * 0.56, L = 6;
  for (let k = 0; k < L; k++) { const x = (w - s) / 2 - (L / 2 - k) * s * 0.13 + s * 0.05, y = (h - s) / 2 + (L / 2 - k) * s * 0.1 - s * 0.04, c = s / 7;
    ctx.fillStyle = "rgba(8,22,43,.9)"; ctx.fillRect(x - 1.5, y - 1.5, s + 3, s + 3);
    for (let j = 0; j < 7; j++) for (let i = 0; i < 7; i++) { const v = 0.5 + 0.5 * Math.sin(t * 1.4 + acak(k * 49 + j * 7 + i) * 6.3), d = Math.exp(-((i - 3.6) ** 2 + (j - 3) ** 2) / 6); const q = 0.15 + 0.85 * v * (0.35 + 0.65 * d); ctx.fillStyle = `rgba(${(85 + 97 * (k / L)) | 0},${(220 - 53 * (k / L)) | 0},${(238 + 17 * (k / L)) | 0},${q.toFixed(3)})`; ctx.fillRect(x + i * c + 0.7, y + j * c + 0.7, c - 1.4, c - 1.4); } }
}
function skor(ctx, w, h, t) {
  const n = 10, s = Math.min(w, h) * 0.94, ox = (w - s) / 2, oy = (h - s) / 2, bh = s / n, P = [0.1, 0.22, 0.16, 0.08, 0.3, 1, 0.12, 0.18, 0.06, 0.1];
  for (let i = 0; i < n; i++) { const v = P[i] * (0.94 + 0.06 * Math.sin(t * 2 + i)), y = oy + i * bh; ctx.fillStyle = "rgba(255,255,255,.09)"; ctx.beginPath(); ctx.roundRect(ox, y + bh * 0.24, s, bh * 0.52, 4); ctx.fill(); ctx.fillStyle = i === 5 ? "#FF985A" : "#6C9BFF"; ctx.beginPath(); ctx.roundRect(ox, y + bh * 0.24, Math.max(6, s * 0.86 * v), bh * 0.52, 4); ctx.fill(); }
}
export function mikro(root, data) {
  let diam = gerakKurang(data); const kotak = [...root.querySelectorAll(".tahap")], G = [(c, w, h, t) => jaringan(c, w, h, t, false), fitur, skor, (c, w, h, t) => jaringan(c, w, h, t, true)];
  const hidup = kotak.map((k, i) => kanvasHidup(k.querySelector("canvas"), G[i], { diam: diam || i === 0, fps: i === 3 ? 12 : 20 }));
  let aktif = 0, waktu = 0; const nyala = () => { kotak.forEach((k, i) => { k.classList.toggle("aktif", diam || i === aktif); k.classList.toggle("lewat", diam || i <= aktif); }); };
  const maju = () => { aktif = (aktif + 1) % kotak.length; nyala(); }; nyala(); if (!diam) waktu = setInterval(maju, 1900);
  return { perbarui(d) { const n = gerakKurang(d); if (n !== diam) { diam = n; clearInterval(waktu); if (!n) waktu = setInterval(maju, 1900); hidup.forEach((x, i) => i && x.diam(n)); nyala(); } }, tutup() { clearInterval(waktu); hidup.forEach((x) => x.tutup()); } };
}
