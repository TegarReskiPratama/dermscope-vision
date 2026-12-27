import { gerakKurang } from "./pita.js";

// Diagram blok isometrik untuk ConvNeXt-Tiny dan ResNet50. Ukuran blok mengikuti resolusi dan jumlah kanal (skala log).
const NS = "http://www.w3.org/2000/svg", el = (n, a, p) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); p?.append(e); return e; };

export function arsitektur(root, data) {
  const wadah = root.querySelector(".gambar"), rinci = root.querySelector(".rinci"), tombol = [...root.querySelectorAll("[data-tahap]")]; let tahap = data.tahap || 2, pilih = null, diam = gerakKurang(data);
  const W = 1120, H = 330; wadah.innerHTML = ""; const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "group", "aria-label": `Diagram ${data.nama}` }, wadah);
  const df = el("defs", {}, svg), gr = (id, a, b) => { const g = el("linearGradient", { id, x1: 0, y1: 0, x2: 1, y2: 1 }, df); el("stop", { offset: 0, "stop-color": a }, g); el("stop", { offset: 1, "stop-color": b }, g); };
  gr("beku", "#C9D6EA", "#9FB3D1"); gr("bekuA", "#E3EBF7", "#C6D4E9"); gr("latih", data.warna[0], data.warna[1]); gr("latihA", data.warna[2], data.warna[0]);
  const n = data.blok.length, celah = 36, lebar = data.blok.map((b) => 26 + Math.log2(b.kanal || 10) * 9), tot = lebar.reduce((a, b) => a + b, 0) + celah * (n - 1), geser = (W - tot - 50) / 2; let x = geser;
  const alas = 246, tengah = alas - 84; el("path", { d: `M${geser - 40} ${tengah} H${W - geser + 26}`, class: "jalur" }, svg); el("path", { d: `M${geser - 40} ${tengah} H${W - geser + 26}`, class: "arus" }, svg);
  const G = data.blok.map((b, i) => {
    const w = lebar[i], h = b.sisi ? 16 + Math.log2(b.sisi) * 17 : 36, d = b.sisi ? h * 0.2 : 9, y = tengah - h / 2 + d * 0.31, g = el("g", { class: "blok", tabindex: 0, role: "button", "aria-label": `${b.nama}. ${b.rinci}` }, svg);
    el("path", { d: `M${x} ${y} l${d} ${-d * 0.62} h${w} l${-d} ${d * 0.62} z`, class: "atas" }, g); el("path", { d: `M${x + w} ${y} l${d} ${-d * 0.62} v${h} l${-d} ${d * 0.62} z`, class: "sisi" }, g); el("rect", { x, y, width: w, height: h, rx: 2, class: "muka" }, g);
    if (b.ulang > 1) { const t = el("text", { x: x + w / 2, y: y + h / 2 + 6, class: "ulang" }, g); t.textContent = `×${b.ulang}`; }
    const t1 = el("text", { x: x + w / 2, y: alas + 26, class: "nama" }, g); t1.textContent = b.singkat; const t2 = el("text", { x: x + w / 2, y: alas + 46, class: "ukuran" }, g); t2.textContent = b.sisi ? `${b.sisi}×${b.sisi}` : ""; const t3 = el("text", { x: x + w / 2, y: alas + 64, class: "ukuran" }, g); t3.textContent = b.kanal ? `${b.kanal}` : "";
    x += w + celah; const buka = () => { pilih = pilih === i ? null : i; tulis(); }; g.addEventListener("click", buka); g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); buka(); } }); return g;
  });
  const cap = el("text", { x: 16, y: 26, class: "kaki" }, svg); cap.textContent = "Angka di bawah blok: resolusi fitur, lalu jumlah kanal";
  function tulis() {
    G.forEach((g, i) => { g.classList.toggle("latih", data.blok[i].tahap <= tahap); g.classList.toggle("dipilih", i === pilih); });
    tombol.forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.tahap === tahap))); rinci.innerHTML = ""; const j = document.createElement("strong"), p = document.createElement("span");
    if (pilih == null) { j.textContent = tahap === 1 ? "Tahap 1, head-only" : "Tahap 2, partial fine-tuning"; p.textContent = data.ringkas[tahap - 1]; } else { const b = data.blok[pilih]; j.textContent = b.nama; p.textContent = `${b.rinci} ${b.tahap <= tahap ? "Bobotnya ikut dilatih pada tahap ini." : "Bobotnya dibekukan pada tahap ini."}`; }
    rinci.append(j, p); wadah.classList.toggle("diam", diam);
  }
  tombol.forEach((b) => (b.onclick = () => { tahap = +b.dataset.tahap; tulis(); })); tulis();
  return { perbarui(d) { diam = gerakKurang(d); tulis(); }, tutup() { } };
}
