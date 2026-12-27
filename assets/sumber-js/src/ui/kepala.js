import { gambarPita, gerakKurang, hitungNaik, kanvasHidup, lintasan } from "./pita.js";

export function kepala(root, data) {
  const k = root.querySelector("canvas"); let diam = gerakKurang(data), L = null, lw = 0;
  const hidup = kanvasHidup(k, (ctx, w, h, t) => {
    if (lw !== w) { lw = w; const y = h * 0.5, x0 = w < 700 ? -40 : w * 0.53; L = lintasan([[x0, y + h * 0.34], [x0 + (w - x0) * 0.32, y - h * 0.1], [x0 + (w - x0) * 0.68, y + h * 0.12], [w + 60, y - h * 0.3]], 7); }
    const g = ctx.createRadialGradient(w * 0.82, h * 0.42, 0, w * 0.82, h * 0.42, h * 1.5); g.addColorStop(0, "rgba(255,133,61,.30)"); g.addColorStop(0.45, "rgba(33,86,206,.22)"); g.addColorStop(1, "rgba(8,22,43,0)"); ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    gambarPita(ctx, L, t, { ampl: w < 700 ? 16 : 27, lebar: w < 700 ? 6 : 10, lilit: 215, terang: w < 700 ? 0.42 : 0.95, ujung: 0.2 });
  }, { diam });
  const lepas = hitungNaik(root, diam);
  return { perbarui(d) { const n = gerakKurang(d); if (n !== diam) { diam = n; hidup.diam(n); } }, tutup() { hidup.tutup(); lepas(); } };
}

export function hitung(root, data, api) {
  root.querySelectorAll("[data-nav]").forEach((b) => (b.onclick = () => api.kirim("nav", b.dataset.nav)));
  return { tutup: hitungNaik(root, gerakKurang(data)) };
}
