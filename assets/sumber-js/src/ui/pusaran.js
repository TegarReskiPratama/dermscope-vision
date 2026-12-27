import { gerakKurang, kanvasHidup } from "./pita.js";

// Pusaran biru. Komponen ini hanya dipasang selama server sedang bekerja.
export function pusaran(root, data) {
  const teks = root.querySelector(".pesan"), diam = gerakKurang(data); teks.textContent = data.pesan || "Memproses…";
  const N = 90, B = Array.from({ length: N }, (_, i) => ({ r: 0.16 + 0.84 * Math.sqrt((i + 0.5) / N), a: i * 2.399963, l: 0.7 + 1.5 * ((i * 7919) % 100) / 100, w: 0.8 + 3.4 * ((i * 104729) % 100) / 100, c: i % 9 === 0 ? "255,152,90" : i % 4 === 0 ? "182,167,255" : i % 3 === 0 ? "85,220,238" : "76,136,255" }));
  const hidup = kanvasHidup(root.querySelector("canvas"), (ctx, w, h, t) => {
    const cx = w < 600 ? w / 2 : w * 0.5, cy = h * 0.5, R = Math.min(w * 0.46, h * 0.95); ctx.globalCompositeOperation = "lighter"; ctx.lineCap = "round";
    for (const b of B) { const a = b.a + t * (1.5 - b.r * 0.9), r = b.r * R; ctx.strokeStyle = `rgba(${b.c},${(0.34 * (1.05 - b.r)).toFixed(3)})`; ctx.lineWidth = b.w; ctx.beginPath(); ctx.ellipse(cx, cy, r, r * 0.42, -0.16, a, a + b.l); ctx.stroke(); }
    ctx.globalCompositeOperation = "source-over";
  }, { diam });
  return { perbarui(d) { teks.textContent = d.pesan || teks.textContent; }, tutup() { hidup.tutup(); } };
}
