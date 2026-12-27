// Pita kolagen: tiga serat yang saling melilit sepanjang sebuah lintasan. Kolagen memang tersusun dari tiga rantai.
export const WARNA = { cyan: [85, 220, 238], lavender: [182, 167, 255], jingga: [255, 152, 90], biru: [33, 86, 206], pink: [255, 158, 199] };

export const gerakKurang = (data) => !!data?.kurangi || window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Lintasan halus melewati titik-titik (Catmull-Rom), diberi arah normal.
export function lintasan(titik, langkah = 7) {
  const p = [titik[0], ...titik, titik[titik.length - 1]], out = []; let s = 0;
  for (let i = 1; i < p.length - 2; i++) {
    const [a, b, c, d] = [p[i - 1], p[i], p[i + 1], p[i + 2]], n = Math.max(2, Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / langkah));
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t, f = (j) => 0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t2 + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t3);
      out.push({ x: f(0), y: f(1) });
    }
  }
  out.push({ x: titik[titik.length - 1][0], y: titik[titik.length - 1][1] });
  for (let i = 0; i < out.length; i++) {
    const a = out[Math.max(0, i - 1)], b = out[Math.min(out.length - 1, i + 1)], L = Math.hypot(b.x - a.x, b.y - a.y) || 1;
    if (i) s += Math.hypot(out[i].x - out[i - 1].x, out[i].y - out[i - 1].y);
    Object.assign(out[i], { nx: -(b.y - a.y) / L, ny: (b.x - a.x) / L, s });
  }
  return out;
}

export function gambarPita(ctx, L, t, { ampl = 20, lebar = 9, lilit = 150, warna = [WARNA.cyan, WARNA.lavender, WARNA.jingga], terang = 1, gelap = true, ujung = 0.08 } = {}) {
  const total = L[L.length - 1].s || 1, n = L.length, seg = [];
  for (let i = 0; i < n; i++) {
    const p = L[i], u = p.s / total, env = Math.min(1, u / ujung, (1 - u) / ujung), e = Math.max(0, env);
    for (let k = 0; k < 3; k++) {
      const a = (p.s / lilit) * Math.PI * 2 + (k * Math.PI * 2) / 3 - t * 0.55, off = Math.sin(a) * ampl * e, z = Math.cos(a), w = lebar * (0.28 + 0.72 * Math.abs(Math.cos(a * 0.5 + k)));
      seg.push({ i, k, z, e, x: p.x + p.nx * off, y: p.y + p.ny * off, nx: p.nx, ny: p.ny, w });
    }
  }
  const at = (i, k) => seg[i * 3 + k], urut = [];
  for (let i = 0; i < n - 1; i++) for (let k = 0; k < 3; k++) urut.push([i, k, at(i, k).z]);
  urut.sort((a, b) => a[2] - b[2]);
  ctx.globalCompositeOperation = "source-over";
  for (const [i, k, z] of urut) {
    const a = at(i, k), b = at(i + 1, k), [r, g, bl] = warna[k], d = (z + 1) / 2, al = (0.16 + 0.74 * d) * Math.min(a.e, 1) * terang, m = gelap ? 0.55 + 0.45 * d : 0.8 + 0.2 * d;
    ctx.fillStyle = `rgba(${(r * m) | 0},${(g * m) | 0},${(bl * m) | 0},${al.toFixed(3)})`;
    ctx.beginPath(); ctx.moveTo(a.x + a.nx * a.w, a.y + a.ny * a.w); ctx.lineTo(b.x + b.nx * b.w, b.y + b.ny * b.w); ctx.lineTo(b.x - b.nx * b.w, b.y - b.ny * b.w); ctx.lineTo(a.x - a.nx * a.w, a.y - a.ny * a.w); ctx.closePath(); ctx.fill();
  }
  // garis serat halus di tiap pita
  ctx.lineWidth = 0.8;
  for (let k = 0; k < 3; k++) for (const q of [-0.45, 0, 0.45]) {
    ctx.strokeStyle = gelap ? `rgba(255,255,255,${0.2 * terang})` : `rgba(255,255,255,${0.55 * terang})`; ctx.beginPath();
    for (let i = 0; i < n; i++) { const p = at(i, k); p.z > -0.35 ? (i && at(i - 1, k).z > -0.35 ? ctx.lineTo(p.x + p.nx * p.w * q, p.y + p.ny * p.w * q) : ctx.moveTo(p.x + p.nx * p.w * q, p.y + p.ny * p.w * q)) : 0; }
    ctx.stroke();
  }
}

// Kanvas yang mengikuti ukuran induk, berhenti saat tidak terlihat, dan digambar sekali bila gerak dikurangi.
export function kanvasHidup(canvas, gambar, { diam = false, fps = 30 } = {}) {
  const ctx = canvas.getContext("2d"); let w = 0, h = 0, raf = 0, tampak = true, akhir = 0, mulai = performance.now(), t = 0, henti = diam;
  const ukur = () => { const r = canvas.getBoundingClientRect(), d = Math.min(2, window.devicePixelRatio || 1); w = r.width; h = r.height; if (!w || !h) return; canvas.width = Math.round(w * d); canvas.height = Math.round(h * d); ctx.setTransform(d, 0, 0, d, 0, 0); lukis(); };
  const lukis = () => { if (!w) return; ctx.clearRect(0, 0, w, h); gambar(ctx, w, h, t); };
  const putar = (now) => { raf = 0; if (henti || !tampak) return; if (now - akhir >= 1000 / fps - 2) { t += Math.min(0.1, (now - akhir || 33) / 1000); akhir = now; lukis(); } raf = requestAnimationFrame(putar); };
  const jalan = () => { if (!raf && !henti && tampak) { akhir = performance.now(); raf = requestAnimationFrame(putar); } };
  const ro = new ResizeObserver(ukur); ro.observe(canvas);
  const io = new IntersectionObserver(([e]) => { tampak = e.isIntersecting; jalan(); }); io.observe(canvas);
  if (diam) t = 2.2; ukur(); jalan();
  return { gambar: ukur, diam(v) { henti = v; v ? lukis() : jalan(); }, tutup() { henti = true; cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); } };
}

// Angka naik dari nol satu kali saat terlihat. Teks akhir sudah ada di HTML, jadi tetap benar tanpa skrip.
export function hitungNaik(root, diam) {
  const el = [...root.querySelectorAll("[data-angka]")]; if (diam || !el.length) return () => {};
  const f = (v, d) => v.toLocaleString("id-ID", { minimumFractionDigits: d, maximumFractionDigits: d });
  const io = new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) { io.unobserve(e.target); const n = e.target, akhir = +n.dataset.angka, d = +(n.dataset.desimal || 0), teks = n.textContent, s = performance.now();
    const go = (now) => { const u = Math.min(1, (now - s) / 1100), k = 1 - (1 - u) ** 4; n.textContent = u < 1 ? (n.dataset.awal || "") + f(akhir * k, d) + (n.dataset.akhir || "") : teks; if (u < 1) requestAnimationFrame(go); }; requestAnimationFrame(go); } }, { threshold: 0.4 });
  el.forEach((n) => io.observe(n)); return () => io.disconnect();
}
