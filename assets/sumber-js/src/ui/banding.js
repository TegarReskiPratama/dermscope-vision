// Pembanding dua gambar pada koordinat yang sama: geser batasnya, atau pakai lensa pembesar.
export function banding(root, data) {
  const b = root.querySelector(".banding"), A = b.querySelector(".a"), B = b.querySelector(".b"), r = b.querySelector("input"), garis = b.querySelector(".garis"), lensa = b.querySelector(".lensa"), tl = root.querySelector("[data-act=lensa]"), [la, lb] = b.querySelectorAll(".cap"); let pakai = false, d = data;
  const isi = () => { A.src = d.a; B.src = d.b; A.alt = d.label_a; B.alt = d.label_b; la.textContent = d.label_a; lb.textContent = d.label_b; const q = d.rasio || 1; b.style.aspectRatio = q; b.style.maxWidth = Math.round(620 * q) + "px"; geser(); };
  const geser = () => { const v = +r.value; B.style.clipPath = `inset(0 0 0 ${v}%)`; garis.style.left = v + "%"; r.setAttribute("aria-valuetext", `${100 - v}% ${d.label_b}`); };
  const lihat = (e) => { if (!pakai) return; const k = b.getBoundingClientRect(), x = Math.min(k.width, Math.max(0, e.clientX - k.left)), y = Math.min(k.height, Math.max(0, e.clientY - k.top)), Z = 3, S = lensa.offsetWidth / 2; lensa.hidden = false; lensa.style.left = x + "px"; lensa.style.top = y + "px";
    lensa.querySelectorAll("i").forEach((i, n) => { i.style.backgroundImage = `url(${n ? d.b : d.a})`; i.style.backgroundSize = `${k.width * Z}px ${k.height * Z}px`; const g = n ? S : 0; i.style.backgroundPosition = `${-(x * Z - S) - g}px ${-(y * Z - S)}px`; }); };
  r.oninput = geser; b.onpointermove = lihat; b.onpointerdown = lihat; b.onpointerleave = () => (lensa.hidden = true);
  tl.onclick = () => { pakai = !pakai; tl.setAttribute("aria-pressed", String(pakai)); tl.textContent = pakai ? "Tutup lensa" : "Buka lensa 3×"; b.classList.toggle("pakai", pakai); if (!pakai) lensa.hidden = true; }; isi();
  return { perbarui(n) { d = n; isi(); }, tutup() { } };
}
