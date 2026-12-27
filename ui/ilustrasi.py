"""Ilustrasi skematis buatan sendiri. Bukan foto medis dan tidak berasal dari dataset."""

from __future__ import annotations

import math
import random
from functools import lru_cache

NADA = [("#F1C9B0", "#E3AE92"), ("#E9BD9C", "#D6A17E"), ("#C98F68", "#B27850"), ("#F3CDB8", "#E6B39A"), ("#A9704B", "#8E5A39"), ("#EFC4A8", "#DDA888"), ("#D9A27C", "#C48962"), ("#F0C7AC", "#DFAE8F"), ("#8D5B3C", "#74472C"), ("#E6B796", "#D19D7A")]


def _gumpal(r: random.Random, cx, cy, rx, ry, liar=.08, n=14) -> str:
    """Bentuk tertutup dengan tepi yang tidak rata."""
    t = [(cx + rx * (1 + r.uniform(-liar, liar)) * math.cos(a), cy + ry * (1 + r.uniform(-liar, liar)) * math.sin(a)) for a in (i * 2 * math.pi / n for i in range(n))]
    d = f"M{(t[-1][0] + t[0][0]) / 2:.1f} {(t[-1][1] + t[0][1]) / 2:.1f}"
    for i, p in enumerate(t):
        q = t[(i + 1) % n]
        d += f"Q{p[0]:.1f} {p[1]:.1f} {(p[0] + q[0]) / 2:.1f} {(p[1] + q[1]) / 2:.1f}"
    return d + "Z"


def _acak(r, cx, cy, rx, ry, n):
    out = []
    while len(out) < n:
        x, y = r.uniform(-1, 1), r.uniform(-1, 1)
        if x * x + y * y <= 1:
            out.append((cx + x * rx, cy + y * ry))
    return out


def _isi(i: int, r: random.Random) -> str:
    c, y = 180, 120
    if i == 0:
        s = "".join(f'<path d="{_gumpal(r, c + dx, y + dy, rx, ry, .2)}" fill="#C8443E" fill-opacity=".34" filter="url(#b)"/>' for dx, dy, rx, ry in ((-20, -8, 92, 46), (48, 26, 60, 34), (-66, 34, 44, 26)))
        s += '<path d="M20 78C110 116 230 118 342 74M16 150C112 132 236 134 346 156" stroke="#9C4B3B" stroke-opacity=".5" stroke-width="3" fill="none"/>'
        return s + "".join(f'<path d="M{x:.0f} {v:.0f}l{r.uniform(8, 20):.0f} {r.uniform(-7, 7):.0f}" stroke="#A5342F" stroke-opacity=".55" stroke-width="1.6"/>' for x, v in _acak(r, c - 8, y, 104, 46, 34))
    if i == 1:
        s = f'<path d="{_gumpal(r, c, y, 72, 62, .05)}" fill="url(#m)"/><path d="{_gumpal(r, c + 4, y + 4, 22, 17, .16)}" fill="#B3473F" fill-opacity=".62"/>'
        for a in (-2.6, -1.9, -.9, -.2, .7, 1.7, 2.7):
            x, v = c + 62 * math.cos(a), y + 53 * math.sin(a)
            mx, my = c + 40 * math.cos(a + .25), y + 34 * math.sin(a + .25)
            s += f'<path d="M{x:.0f} {v:.0f}Q{mx:.0f} {my:.0f} {c + 25 * math.cos(a):.0f} {y + 21 * math.sin(a):.0f}M{mx:.0f} {my:.0f}l{r.uniform(-14, 14):.0f} {r.uniform(-12, 12):.0f}" stroke="#C2283A" stroke-width="2.3" fill="none" stroke-linecap="round"/>'
        return s + f'<ellipse cx="{c - 26}" cy="{y - 32}" rx="17" ry="8" fill="#fff" fill-opacity=".72" transform="rotate(-28 {c - 26} {y - 32})"/>'
    if i == 2:
        s = f'<path d="{_gumpal(r, c, y, 92, 58, .1, 22)}" fill="#8A5A35" fill-opacity=".86"/><path d="{_gumpal(r, c + 14, y - 6, 58, 34, .16)}" fill="#A8744A" fill-opacity=".7"/>'
        return s + "".join(f'<circle cx="{x:.0f}" cy="{v:.0f}" r="{r.uniform(1.8, 4):.1f}" fill="#4E2F19" fill-opacity=".62"/>' for x, v in _acak(r, c, y, 78, 46, 38))
    if i == 3:
        s = f'<path d="{_gumpal(r, c, y, 112, 66, .16)}" fill="#D4504A" fill-opacity=".46" filter="url(#b)"/>'
        s += "".join(f'<circle cx="{x:.0f}" cy="{v:.0f}" r="{r.uniform(3, 6.4):.1f}" fill="#F4C9B4" fill-opacity=".85" stroke="#B9352F" stroke-opacity=".6"/>' for x, v in _acak(r, c, y, 92, 50, 30))
        return s + "".join(f'<path d="{_gumpal(r, x, v, 7, 5, .3, 7)}" fill="#D9A441" fill-opacity=".85"/>' for x, v in _acak(r, c, y, 72, 38, 9))
    if i == 4:
        s = f'<path d="{_gumpal(r, c, y, 62, 54, .03)}" fill="#5A3318"/><path d="{_gumpal(r, c, y, 48, 41, .03)}" fill="#432411"/>'
        return s + "".join(f'<circle cx="{c + k * 13 + (j % 2) * 6.5:.0f}" cy="{y + j * 11}" r="4.4" fill="none" stroke="#8A5A35" stroke-opacity=".75"/>' for j in range(-3, 4) for k in range(-3, 4) if (k * 13) ** 2 + (j * 13) ** 2 < 1700)
    if i == 5:
        s = f'<path d="{_gumpal(r, c, y, 92, 60, .27, 17)}" fill="#3A2016"/><path d="{_gumpal(r, c - 36, y + 8, 40, 32, .3)}" fill="#150F14"/><path d="{_gumpal(r, c + 38, y - 14, 34, 24, .3)}" fill="#8B4A2A"/>'
        s += f'<path d="{_gumpal(r, c + 8, y + 22, 27, 15, .3)}" fill="#5C6F93" fill-opacity=".85"/><path d="{_gumpal(r, c + 58, y + 18, 17, 12, .3)}" fill="#B4473E" fill-opacity=".9"/>'
        return s + "".join(f'<circle cx="{x:.0f}" cy="{v:.0f}" r="{r.uniform(1.5, 4):.1f}" fill="#120C10"/>' for x, v in _acak(r, c + 6, y, 88, 56, 24))
    if i == 6:
        s = f'<path d="{_gumpal(r, c, y, 114, 68, .07, 20)}" fill="#C23B3B"/><path d="{_gumpal(r, c, y, 107, 62, .07, 20)}" fill="#D2534E"/>'
        return s + "".join(f'<path d="{_gumpal(r, x, v, r.uniform(8, 19), r.uniform(4, 9), .34, 8)}" fill="#F5F3F4" fill-opacity="{r.uniform(.55, .94):.2f}" transform="rotate({r.uniform(-35, 35):.0f} {x:.0f} {v:.0f})"/>' for x, v in _acak(r, c, y, 88, 48, 44))
    if i == 7:
        s = f'<path d="{_gumpal(r, c + 5, y + 8, 86, 62, .06, 20)}" fill="#4A2C18" fill-opacity=".34" filter="url(#b)"/><path d="{_gumpal(r, c, y, 84, 60, .06, 20)}" fill="#6E4426"/><path d="{_gumpal(r, c, y - 3, 75, 52, .06, 20)}" fill="#8A5B35"/>'
        s += "".join(f'<path d="M{x:.0f} {v:.0f}q{r.uniform(8, 18):.0f} {r.uniform(-12, 12):.0f} {r.uniform(20, 34):.0f} {r.uniform(-6, 6):.0f}" stroke="#4A2C18" stroke-opacity=".75" stroke-width="3" fill="none" stroke-linecap="round"/>' for x, v in _acak(r, c - 14, y - 2, 52, 40, 22))
        return s + "".join(f'<circle cx="{x:.0f}" cy="{v:.0f}" r="3.3" fill="#F6E7CF"/>' for x, v in _acak(r, c, y - 2, 60, 42, 13))
    if i == 8:
        s = f'<path d="{_gumpal(r, c, y, 100, 74, .05, 22)}" fill="#C4433C" fill-opacity=".82"/><path d="{_gumpal(r, c, y, 74, 53, .07, 20)}" fill="{NADA[8][0]}"/><path d="{_gumpal(r, c, y, 74, 53, .07, 20)}" fill="#C4433C" fill-opacity=".17"/>'
        return s + "".join(f'<path d="M{c + 88 * math.cos(a) + r.uniform(-7, 7):.0f} {y + 64 * math.sin(a) + r.uniform(-6, 6):.0f}l{r.uniform(5, 11):.0f} {r.uniform(-5, 5):.0f}" stroke="#F3DCD2" stroke-width="3.4" stroke-linecap="round" stroke-opacity=".9"/>' for a in (k * 2 * math.pi / 46 for k in range(46)))
    s = ""
    for x, v, q in ((150, 116, 48), (232, 88, 25), (236, 154, 32)):
        s += f'<path d="{_gumpal(r, x, v, q, q * .92, .12, 18)}" fill="#C79A78"/><path d="{_gumpal(r, x, v - 3, q * .84, q * .77, .16, 18)}" fill="#DDB492"/>'
        s += "".join(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="{r.uniform(2.4, 5):.1f}" fill="#EACBAF" stroke="#B2835F" stroke-width=".9"/>' for a, b in _acak(r, x, v, q * .72, q * .66, int(q * .7)))
        s += "".join(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="1.9" fill="#3B1715"/>' for a, b in _acak(r, x, v, q * .6, q * .5, int(q / 5)))
    return s


@lru_cache(maxsize=10)
def kelas(i: int) -> str:
    r = random.Random(100 + i)
    a, b = NADA[i]
    garis = "".join(f'<path d="M{x} -10q{r.uniform(-24, 24):.0f} 130 {r.uniform(-14, 14):.0f} 262" stroke="#6B3A22" stroke-opacity=".09" stroke-width="1.4" fill="none"/>' for x in range(-10, 380, 17))
    garis += "".join(f'<path d="M-10 {v}q190 {r.uniform(-20, 20):.0f} 382 {r.uniform(-10, 10):.0f}" stroke="#6B3A22" stroke-opacity=".09" stroke-width="1.4" fill="none"/>' for v in range(0, 250, 16))
    # ID gradien dibuat unik karena beberapa ilustrasi dapat tampil di satu halaman.
    isi = _isi(i, r).replace("url(#b)", f"url(#b{i})").replace("url(#m)", f"url(#m{i})")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 240" width="720" height="480"><defs><radialGradient id="d{i}" cx=".5" cy=".42" r=".8"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient>'
            f'<radialGradient id="m{i}" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#FFF1EA"/><stop offset=".45" stop-color="#F0C0B0"/><stop offset="1" stop-color="#CF8A7C"/></radialGradient><filter id="b{i}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter></defs>'
            f'<rect width="360" height="240" fill="url(#d{i})"/>{garis}{isi}</svg>')


# ── Penampang kulit lavender untuk pengenalan dataset dan panduan foto ───────────────────────────────────────
_CSS_PENAMPANG = """
.pen{position:relative;border-radius:24px;overflow:hidden;background:linear-gradient(160deg,#F3EEFF 0,#FFEFF6 52%,#E9F4FF 100%);border:1px solid #E1D8FA;font-family:var(--st-font),"Plus Jakarta Sans",system-ui,sans-serif;color:var(--ink)}
.pen svg{display:block;width:100%;height:auto} .cahaya{animation:nafas 4.5s ease-in-out infinite} @keyframes nafas{50%{opacity:.35}} .naik{animation:naik 5s ease-in-out infinite;transform-box:fill-box} @keyframes naik{50%{transform:translateY(-7px)}} .diam *{animation:none!important}
.pen text{font-size:15px;font-weight:650;fill:#2A2358} .pen .k{font-size:13.5px;font-weight:500;fill:#51497C}
.pen figcaption{display:none} @media(max-width:560px){.pen text{display:none} .pen figcaption{display:grid;gap:10px;padding:14px 18px 16px;font-size:14.5px;line-height:1.55;color:#51497C} .pen figcaption b{display:block;color:#2A2358}} @media(prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def _lapisan() -> str:
    r = random.Random(4)
    sel = "".join(f'<ellipse cx="{x + (j % 2) * 15 + r.uniform(-2, 2):.0f}" cy="{205 + j * 13}" rx="14" ry="6.4" fill="#fff" fill-opacity="{.62 - j * .11:.2f}" stroke="#8C7BE0" stroke-opacity=".5"/>' for j in range(4) for x in range(2, 880, 31))
    serat = "".join(f'<path d="M{x} {v}q36 {r.uniform(-20, 20):.0f} 74 {r.uniform(-5, 5):.0f}t70 {r.uniform(-7, 7):.0f}" stroke="#fff" stroke-opacity=".62" stroke-width="{r.uniform(1.6, 3.6):.1f}" fill="none" stroke-linecap="round"/>' for v in range(276, 366, 13) for x in range(-20, 860, 118))
    lemak = "".join(f'<circle cx="{x + (j % 2) * 24}" cy="{406 + j * 36}" r="{r.uniform(17, 23):.0f}" fill="#fff" fill-opacity=".5" stroke="#FFB37F" stroke-opacity=".65"/>' for j in range(2) for x in range(0, 880, 46))
    pemb = '<path d="M-10 356C190 340 380 376 580 352S800 356 880 348" stroke="#E2587C" stroke-width="7" stroke-opacity=".78" fill="none"/><path d="M168 350V268q0-14 13-14t13 14v78M548 350V266q0-14 13-14t13 14v80" stroke="#E2587C" stroke-width="4.5" stroke-opacity=".78" fill="none"/>'
    return (f'<path d="M-10 196C140 184 260 200 420 192S700 184 880 196V262C740 250 600 276 480 258S210 280 -10 260Z" fill="url(#pa)"/>{sel}<path d="M-10 260C210 280 360 240 480 258S740 250 880 262V380C660 366 460 398 280 382S60 372 -10 384Z" fill="url(#pb)"/>{serat}{pemb}'
            f'<path d="M-10 384C60 372 130 370 280 382S660 366 880 380V480H-10Z" fill="url(#pc)"/>{lemak}')


_DEFS = ('<defs><linearGradient id="pa" x2="1"><stop stop-color="#A5C8FF"/><stop offset=".5" stop-color="#B6A7FF"/><stop offset="1" stop-color="#C9B4FF"/></linearGradient><linearGradient id="pb" x2="1"><stop stop-color="#D3B7FA"/><stop offset="1" stop-color="#FFB3D3"/></linearGradient>'
         '<linearGradient id="pc" x2="1"><stop stop-color="#FFD3B4"/><stop offset="1" stop-color="#FFC1D2"/></linearGradient><linearGradient id="ps" x2="0" y2="1"><stop stop-color="#55DCEE" stop-opacity=".75"/><stop offset="1" stop-color="#55DCEE" stop-opacity="0"/></linearGradient></defs>')


def penampang(diam: bool) -> tuple[str, str, str]:
    """Dua cara mengambil citra kulit: kamera melihat permukaan, dermoskop melihat pola di bawahnya."""
    kamera = ('<g class="naik"><rect x="116" y="42" width="132" height="78" rx="15" fill="#2A2358"/><rect x="150" y="30" width="44" height="18" rx="6" fill="#2A2358"/><circle cx="182" cy="82" r="27" fill="#6D4BD8"/><circle cx="182" cy="82" r="17" fill="#BFE9FF"/><circle cx="176" cy="76" r="5" fill="#fff"/></g>'
              '<path class="cahaya" d="M160 120L96 196H268L204 120Z" fill="url(#ps)"/>')
    dermoskop = ('<g class="naik"><rect x="544" y="18" width="34" height="78" rx="12" fill="#2A2358"/><ellipse cx="561" cy="112" rx="66" ry="19" fill="#2A2358"/><ellipse cx="561" cy="117" rx="54" ry="13" fill="#BFE9FF"/></g><path class="cahaya" d="M509 126L499 306H623L613 126Z" fill="url(#ps)"/>')
    teks = ('<text x="272" y="66">Foto klinis</text><text class="k" x="272" y="87">Kamera biasa, melihat</text><text class="k" x="272" y="106">permukaan dan sebaran ruam</text>'
            '<text x="648" y="66">Dermoskopi</text><text class="k" x="648" y="87">Lensa dan cahaya khusus,</text><text class="k" x="648" y="106">melihat pola di bawahnya</text>')
    svg = f'<svg viewBox="0 0 870 470" role="img" aria-label="Penampang kulit dengan kamera biasa dan dermoskop">{_DEFS}{_lapisan()}{kamera}{dermoskop}{teks}</svg>'
    ket = ('<figcaption><span><b>Foto klinis, kiri</b>Kamera biasa, melihat permukaan dan sebaran ruam.</span>'
           '<span><b>Dermoskopi, kanan</b>Lensa dan cahaya khusus, melihat pola di bawahnya.</span></figcaption>')
    return "penampang_diam" if diam else "penampang", f'<figure class="pen ds {"diam" if diam else ""}" style="margin:0">{svg}{ket}</figure>', _CSS_PENAMPANG


def sel_guard(rf: int, langkah: int, padding: int, sisi: int = 56) -> "np.ndarray":
    """Lokasi fitur yang medan penerimaannya bersinggungan dengan area guard pada citra 224 × 224."""
    import numpy as np

    from core import data

    m = data.mask_guard()
    out = np.zeros((sisi, sisi), bool)
    for i in range(sisi):
        y0, y1 = max(0, i * langkah - padding), min(224, i * langkah - padding + rf)
        for j in range(sisi):
            x0, x1 = max(0, j * langkah - padding), min(224, j * langkah - padding + rf)
            out[i, j] = m[y0:y1, x0:x1].any()
    return out


def guard(diam: bool = False) -> tuple[str, str, str]:
    """Tiga bidang: area guard pada citra, lalu lokasi fitur yang ditutup pada kedua model."""
    from core import data
    from core.format import persen

    kotak = data.ringkasan()["watermark"]["kotak_guard"]
    p = data.tabel("guard_proyeksi.csv").set_index("arsitektur")

    def jalur(m):
        return "".join(f"M{j} {i}h{lebar}v1h-{lebar}z" for i in range(len(m)) for j, lebar in _rentang(m[i]))

    def bidang(isi, sisi, judul, teks):
        return (f'<figure><svg viewBox="0 0 {sisi} {sisi}" role="img" aria-label="{judul}. {teks}"><defs><radialGradient id="k{sisi}{judul[0]}" cx=".55" cy=".42" r=".8"><stop offset="0" stop-color="#F2B9A6"/><stop offset=".25" stop-color="#F6D2C3"/><stop offset="1" stop-color="#EBC3D6"/></radialGradient></defs>'
                f'<rect width="{sisi}" height="{sisi}" fill="url(#k{sisi}{judul[0]})"/>{isi}</svg><figcaption><b>{judul}</b><span>{teks}</span></figcaption></figure>')

    a = "".join(f'<rect class="g" x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}"/>' for x0, y0, x1, y1 in kotak)
    isi = [bidang(a, 224, "Citra 224 × 224", f"Dua kotak mencakup {persen(data.ringkasan()['watermark']['luas_guard'], 2)} bidang. Piksel citra tidak diubah.")]
    for k, n in (("CN", "ConvNeXt-Tiny, fitur 56 × 56"), ("RN", "ResNet50, fitur 56 × 56")):
        q = p.loc[k]
        garis = "".join(f'<path d="M{i} 0V56M0 {i}H56" class="kisi"/>' for i in range(4, 56, 4))
        isi.append(bidang(f'{garis}<path class="g rata" d="{jalur(sel_guard(int(q.rf), int(q.langkah), int(q.padding)))}"/>', 56, n, f"{persen(q.fraksi_akhir, 2)} lokasi fitur dinolkan, karena melihat area guard."))
    css = """
.guard{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;font-family:var(--st-font),"Plus Jakarta Sans",system-ui,sans-serif;color:#13233B} figure{margin:0} svg{display:block;width:100%;height:auto;border-radius:20px;background:#F6E3DA}
.g{fill:#FF985A;fill-opacity:.88;stroke:#8A3A0E;stroke-width:.4;animation:nyala 5s ease-in-out infinite} .rata{stroke:none;shape-rendering:crispEdges} .kisi{stroke:#fff;stroke-opacity:.35;stroke-width:.12} figcaption{padding:12px 2px 0;font-size:15px;line-height:1.55;color:#2F4263} figcaption b{display:block;color:#0D2145;font-size:16.5px}
@keyframes nyala{0%,100%{fill-opacity:.88}50%{fill-opacity:.55}} .diam .g{animation:none} @media(max-width:700px){.guard{grid-template-columns:1fr}svg{max-width:420px;margin:auto}} @media(prefers-reduced-motion:reduce){.g{animation:none}}
"""
    return f"dermscope_guard{'_diam' if diam else ''}", f'<div class="guard{" diam" if diam else ""}">{"".join(isi)}</div>', css


def fidelity() -> tuple[str, str, str]:
    """Cara fidelity gain diukur: kaburkan piksel pilihan peta, bandingkan dengan piksel acak seluas sama."""
    r = random.Random(7)
    lesi = _gumpal(r, 112, 100, 46, 38, .16)

    def dasar(tambah: str, uid: str) -> str:
        return (f'<svg viewBox="0 0 224 200" aria-hidden="true"><defs><radialGradient id="f{uid}" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="#F4CDB6"/><stop offset="1" stop-color="#E2AE91"/></radialGradient><filter id="h{uid}"><feGaussianBlur stdDeviation="7"/></filter></defs>'
                f'<rect width="224" height="200" rx="16" fill="url(#f{uid})"/><path d="{lesi}" fill="#A8483E"/><path d="{_gumpal(random.Random(9), 104, 96, 22, 18, .2)}" fill="#6E2A26"/>{tambah}</svg>')

    pilih = f'<path d="{_gumpal(random.Random(4), 112, 100, 50, 42, .1)}" fill="#E3B49B" filter="url(#hb)"/><path d="{_gumpal(random.Random(4), 112, 100, 50, 42, .1)}" fill="none" stroke="#D23F77" stroke-width="3" stroke-dasharray="7 5" class="garis"/>'
    acak = "".join(f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="#EBC3AC" stroke="#6B7A92" stroke-opacity=".55"/>' for x in range(6, 212, 18) for y in range(8, 188, 18) if r.random() < .22)
    isi = [("Foto asli", dasar("", "a"), "p0", 1.0, "#2156CE", "Skor kelas target sebelum foto diubah."), ("Piksel pilihan peta dikaburkan", dasar(pilih, "b"), "p", .34, "#D23F77", "Bila peta benar, skor turun banyak."),
           ("Piksel acak dikaburkan", dasar(acak, "c"), "p acak", .82, "#6B7A92", "Lima pola acak dengan luas yang sama menjadi pembanding.")]
    html = "".join(f'<figure>{g}<div class="skor"><span>Skor</span><i style="--w:{w * 100:.0f}%;--c:{c}"></i></div><figcaption><b>{j}</b><span>{t}</span></figcaption></figure>' for j, g, _, w, c, t in isi)
    css = """
.fid{display:grid;grid-template-columns:repeat(3,1fr);gap:22px;font-family:var(--st-font),"Plus Jakarta Sans",system-ui,sans-serif;color:#13233B} figure{margin:0} svg{display:block;width:100%;height:auto}
.skor{display:flex;align-items:center;gap:12px;margin:12px 2px 0;font-size:14px;color:#465877} .skor i{flex:1;height:10px;border-radius:5px;background:#E3EBF7;overflow:hidden} .skor i::before{content:"";display:block;height:100%;width:var(--w);background:var(--c);border-radius:0 5px 5px 0;animation:isi 1.4s cubic-bezier(.2,.7,.2,1) both}
@keyframes isi{from{width:100%}} .garis{animation:jalan 1.4s linear infinite} @keyframes jalan{to{stroke-dashoffset:-24}} figcaption{padding:9px 2px 0;font-size:15px;line-height:1.55} figcaption b{display:block;font-weight:700;color:#0D2145} figcaption span{color:#465877}
.cat{margin:14px 2px 0;font-size:14px;color:#465877} @media(max-width:700px){.fid{grid-template-columns:1fr;gap:26px}svg{max-width:420px}} @media(prefers-reduced-motion:reduce){*{animation:none!important}}
"""
    return "dermscope_fidelity", f'<div class="fid">{html}</div><p class="cat">Ilustrasi cara kerja. Panjang batang bukan hasil pengukuran.</p>', css


def _rentang(baris) -> list[tuple[int, int]]:
    out, awal = [], None
    for j, v in enumerate([*baris, False]):
        if v and awal is None:
            awal = j
        elif not v and awal is not None:
            out.append((awal, j - awal))
            awal = None
    return out
