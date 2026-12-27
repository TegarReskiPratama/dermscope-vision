import { gambarPita, gerakKurang, kanvasHidup, lintasan } from "./pita.js";

// Garis waktu penelitian. Pita kolagen menjadi penghubung antartahap.
export function alur(root, data, api) {
  const box = root.querySelector(".alur"), daftar = root.querySelector("ol"), k = root.querySelector("canvas"); let diam = gerakKurang(data), L = null, pilih = data.pilih;
  daftar.innerHTML = "";
  const tombol = data.tahap.map((s, i) => {
    const li = document.createElement("li"), b = document.createElement("button"), no = document.createElement("span"), j = document.createElement("strong"), r = document.createElement("small");
    b.type = "button"; no.textContent = i + 1; no.className = "no"; j.textContent = s.judul; r.textContent = s.angka || ""; b.append(no, j, r); li.append(b); daftar.append(li);
    b.onclick = () => { pilih = s.id; tandai(); api.simpan("tahap", s.id); };
    b.onkeydown = (e) => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); const t = tombol[Math.min(tombol.length - 1, Math.max(0, i + d))]; t.focus(); t.click(); } };
    return b;
  });
  const tandai = () => data.tahap.forEach((s, i) => { tombol[i].setAttribute("aria-pressed", String(s.id === pilih)); tombol[i].classList.toggle("lewat", i <= data.tahap.findIndex((q) => q.id === pilih)); });
  const susun = () => {
    const w = box.clientWidth, kol = w >= 1000 ? 7 : w >= 600 ? 4 : 1; box.dataset.kolom = kol; daftar.style.gridTemplateColumns = `repeat(${kol},1fr)`;
    [...daftar.children].forEach((li, i) => { const b = Math.floor(i / kol), c = i % kol; li.style.gridRow = b + 1; li.style.gridColumn = (kol > 1 && b % 2 ? kol - 1 - c : c) + 1; });
    const o = box.getBoundingClientRect(), P = tombol.map((b) => { const r = b.querySelector(".no").getBoundingClientRect(); return [r.left - o.left + r.width / 2, r.top - o.top + r.height / 2]; });
    if (kol > 1) { // belokan halus di ujung baris
      const Q = []; P.forEach((p, i) => { Q.push(p); const n = P[i + 1]; if (n && Math.abs(n[1] - p[1]) > 30) { const arah = Math.floor(i / kol) % 2 ? -1 : 1, x = p[0] + arah * Math.min(64, (w / kol) * 0.42); Q.push([x, p[1] + (n[1] - p[1]) * 0.3], [x, p[1] + (n[1] - p[1]) * 0.7]); } }); L = lintasan(Q, 8);
    } else L = lintasan(P, 8);
  };
  susun(); tandai();
  const hidup = kanvasHidup(k, (ctx, w, h, t) => { susun(); if (L) gambarPita(ctx, L, t, { ampl: 10, lebar: 5, lilit: 120, terang: 0.9, ujung: 0.015 }); }, { diam, fps: 24 });
  return { perbarui(d) { data = d; pilih = d.pilih; tandai(); const n = gerakKurang(d); if (n !== diam) { diam = n; hidup.diam(n); } }, tutup() { hidup.tutup(); } };
}
