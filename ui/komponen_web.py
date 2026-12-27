"""Komponen antarmuka DermScope Vision memakai st.components.v2.

Skrip tampilan berada di static/js (hasil bundel dari assets/sumber-js). Tiap komponen punya HTML yang tetap
terbaca walau skripnya gagal dimuat, dan tidak bergantung pada DOM induk maupun server lain.
"""

from __future__ import annotations

import base64
import hashlib
from functools import lru_cache
from html import escape
from io import BytesIO
from pathlib import Path

import numpy as np
import streamlit as st
from PIL import Image

from core.format import angka
from core.pengaturan import JUDUL, PERINGATAN, STATIK

CSS = Path(__file__).parent / "css"

# Pemuat kecil. Skrip utama diambil dari berkas statis aplikasi dan dipasang satu kali per elemen.
_PEMUAT = """
const pasang = (window.__dermscope ??= new WeakMap());
async function ambil(nama, versi) {
  const alamat = new URL("app/static/js/" + nama + "?v=" + versi, document.baseURI).href;
  try { return await import(alamat); }
  catch (e) {
    const r = await fetch(alamat); if (!r.ok) throw e;
    const b = URL.createObjectURL(new Blob([await r.text()], { type: "text/javascript" }));
    try { return await import(b); } finally { URL.revokeObjectURL(b); }
  }
}
export default function (c) {
  const akar = c.parentElement, data = c.data;
  const api = { kirim: (n, v) => c.setTriggerValue(n, v), simpan: (n, v) => c.setStateValue(n, v) };
  let p = pasang.get(akar);
  const isi = akar.querySelector("[data-akar]");
  if (p && p.isi !== isi) { p.lepas(); p = null; }
  if (p) { p.data = data; p.api = api; p.inst?.perbarui?.(data, api); return p.lepas; }
  p = { data, api, isi, inst: null, mati: false }; pasang.set(akar, p);
  const jembatan = { kirim: (n, v) => p.api.kirim(n, v), simpan: (n, v) => p.api.simpan(n, v) };
  p.lepas = () => { p.mati = true; p.inst?.tutup?.(); p.inst = null; pasang.delete(akar); };
  ambil("__NAMA__", "__VERSI__").then((m) => { if (!p.mati) p.inst = m.mount(akar, p.data, jembatan); })
    .catch((e) => { console.warn("Animasi tidak dapat dimuat", e?.message); akar.querySelector("[data-akar]")?.classList.add("tanpa-js"); });
  return p.lepas;
}
"""

DASAR = """
:host,.ds{--n9:#08162B;--n8:#0D2145;--ink:#13233B;--ink2:#465877;--garis:#D5E0F0;--biru:#2156CE;--cyan:#55DCEE;--lav:#B6A7FF;--pink:#FF9EC7;--jingga:#FF985A;--cn:#2156CE;--rn:#D9602B;--cam:#0B8FA3;--lime:#D23F77;--shap:#6D4BD8}
*{box-sizing:border-box} button{font:inherit;color:inherit;cursor:pointer} [hidden]{display:none!important}
:focus-visible{outline:3px solid #FF985A;outline-offset:3px}
"""


@lru_cache(maxsize=32)
def _versi(berkas: str) -> str:
    return hashlib.sha256((STATIK / "js" / berkas).read_bytes()).hexdigest()[:12]


def buat(nama: str, html: str, css: str, berkas: str | None = None):
    """Daftarkan komponen. Nama memuat versi skrip agar perubahan berkas tidak memakai cache lama."""
    if berkas is None:
        return st.components.v2.component(nama, html=html, css=DASAR + css)
    v = _versi(berkas)
    return st.components.v2.component(nama, html=html, css=DASAR + css, js=_PEMUAT.replace("__NAMA__", berkas).replace("__VERSI__", v))


# ── Beranda ─────────────────────────────────────────────────────────────────────────────────────────────────
KULIT_SVG = """
<svg class="kulit-svg" viewBox="0 0 520 560" role="img" aria-label="Penampang kulit berlapis: epidermis, dermis, hipodermis">
<defs><linearGradient id="ga" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#A9D8FF"/><stop offset="1" stop-color="#5C86F6"/></linearGradient>
<linearGradient id="gb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C9B6FF"/><stop offset="1" stop-color="#E58CC4"/></linearGradient>
<linearGradient id="gc" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFC9A0"/><stop offset="1" stop-color="#FF8FB4"/></linearGradient></defs>
<g class="l3"><path d="M60 392 C120 380 180 408 250 396 S390 378 460 394 V470 C460 510 370 530 260 530 S60 510 60 470Z" fill="url(#gc)" fill-opacity=".86"/>
<g fill="#fff" fill-opacity=".34"><circle cx="112" cy="438" r="21"/><circle cx="162" cy="466" r="26"/><circle cx="214" cy="434" r="20"/><circle cx="264" cy="474" r="28"/><circle cx="318" cy="438" r="22"/><circle cx="372" cy="466" r="25"/><circle cx="420" cy="436" r="18"/></g></g>
<g class="l2"><path d="M60 236 C104 256 130 214 176 238 S250 216 292 240 S380 214 460 236 V392 C390 376 320 410 250 396 S120 380 60 392Z" fill="url(#gb)" fill-opacity=".84"/>
<g fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="3" stroke-linecap="round"><path d="M80 290 C140 268 180 316 240 292 S360 270 440 296"/><path d="M80 322 C150 344 190 300 250 326 S370 348 440 320"/><path d="M80 356 C140 336 200 378 260 354 S380 338 440 360"/></g>
<g fill="none" stroke="#E2475F" stroke-width="5" stroke-linecap="round"><path d="M96 372 C200 352 320 384 424 362"/><path d="M172 366 V262 C172 244 196 244 196 262 V362"/><path d="M330 372 V260 C330 242 354 242 354 260 V368"/></g></g>
<g class="l1"><path d="M60 150 C140 134 210 160 260 146 S390 136 460 150 V236 C380 214 334 260 292 240 S222 262 176 238 S104 256 60 236Z" fill="url(#ga)" fill-opacity=".95"/>
<ellipse cx="262" cy="150" rx="46" ry="12" fill="#FF985A"/><ellipse cx="262" cy="148" rx="24" ry="6" fill="#C2561F" fill-opacity=".7"/></g>
<g class="l0" fill="none"><ellipse cx="262" cy="74" rx="96" ry="24" stroke="#EAF6FF" stroke-width="9"/><ellipse cx="262" cy="74" rx="84" ry="19" stroke="#55DCEE" stroke-width="2"/></g></svg>"""

_HERO_HTML = f"""
<section class="hero ds" data-akar aria-label="Beranda DermScope Vision">
  <canvas tabindex="0" aria-label="Model kulit tiga dimensi. Geser untuk memutar, atau pakai panah kiri dan kanan."></canvas>
  <div class="cadangan">{KULIT_SVG}</div>
  <svg class="lead" aria-hidden="true"></svg><div class="labels" role="group" aria-label="Lapisan pada model"></div>
  <div class="teks">
    <p class="alis"><span class="titik"></span>Portal riset dan analisis citra kulit</p>
    <h1>Beyond Skin.<br><em>Beyond Prediction.</em></h1>
    <p class="judul">{escape(JUDUL)}</p>
    <p class="ringkas">Dua arsitektur dan tiga metode penjelasan diuji pada citra yang sama, lalu dibuka lengkap dari data mentah sampai keputusan akhir.</p>
    <div class="aksi"><button type="button" class="utama" data-nav="satu-foto">Analisis foto</button><button type="button" class="kedua" data-nav="perbandingan">Lihat hasil penelitian</button></div>
    <p class="catat">{escape(PERINGATAN)}</p>
  </div>
  <div class="info" aria-live="polite" hidden></div>
  <div class="kontrol" role="group" aria-label="Kontrol model kulit"><button type="button" data-act="open">Pisahkan lapisan</button><button type="button" data-act="play">Hentikan gerak</button></div>
</section>"""

_HERO_CSS = """
.hero{position:relative;overflow:hidden;border-radius:28px;min-height:640px;color:#fff;background:radial-gradient(120% 90% at 74% 46%,#143a86 0,#0B1E40 38%,#08162B 70%);font-family:var(--st-font),"Plus Jakarta Sans",system-ui,sans-serif;isolation:isolate}
canvas{position:absolute;inset:0;width:100%;height:100%;display:block;opacity:0;transition:opacity .9s ease} .hero.webgl.siap canvas{opacity:1}
.cadangan{position:absolute;right:5%;top:6%;width:min(44%,500px);display:none} .hero.svg .cadangan,.hero.tanpa-js .cadangan{display:block} .hero.svg canvas,.hero.svg .lead{display:none}
.kulit-svg{width:100%;height:auto;overflow:visible} .kulit-svg g[class]{transition:transform .9s cubic-bezier(.2,.8,.2,1)} .buka .l0{transform:translateY(-34px)}.buka .l1{transform:translateY(-22px)}.buka .l2{transform:translateY(10px)}.buka .l3{transform:translateY(40px)}
.svg:not(.diam) .l0{animation:apung 5s ease-in-out infinite} @keyframes apung{50%{translate:0 -9px}}
.teks{position:relative;z-index:3;width:min(50%,600px);padding:64px 0 64px 56px;pointer-events:none} .teks>*{pointer-events:auto}
.alis{display:inline-flex;align-items:center;gap:10px;margin:0 0 20px;font-size:14px;font-weight:600;color:#CFE0FF} .titik{width:9px;height:9px;border-radius:50%;background:var(--jingga);box-shadow:0 0 0 0 rgba(255,152,90,.7);animation:denyut 2.6s infinite} @keyframes denyut{70%{box-shadow:0 0 0 12px rgba(255,152,90,0)}100%{box-shadow:0 0 0 0 rgba(255,152,90,0)}}
h1{margin:0 0 22px;font-size:clamp(40px,5.1vw,72px);line-height:1.02;letter-spacing:-.035em;font-weight:800;text-wrap:balance} h1 em{font-style:normal;color:#FFB184}
.judul{margin:0 0 14px;font-size:clamp(17px,1.45vw,20px);line-height:1.45;font-weight:650;color:#fff;text-wrap:pretty}
.teks .ringkas{margin:0 0 28px;font-size:16px;line-height:1.65;color:#C6D6F2;max-width:52ch}
.aksi{display:flex;flex-wrap:wrap;gap:12px} .aksi button{min-height:50px;padding:0 26px;border-radius:999px;border:1.5px solid transparent;font-size:16px;font-weight:700;transition:transform .2s,background .2s,box-shadow .2s} .aksi button:hover{transform:translateY(-2px)}
.utama{background:#FF985A;color:#1D0E04;box-shadow:0 10px 34px -10px rgba(255,133,61,.75)} .utama:hover{background:#FFAB78} .kedua{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.42)!important;color:#fff;backdrop-filter:blur(8px)} .kedua:hover{background:rgba(255,255,255,.17)}
.catat{margin:22px 0 0;font-size:13.5px;color:#AFC3E6}
.lead{position:absolute;inset:0;width:100%;height:100%;z-index:2;pointer-events:none} .lead path{fill:none;stroke:#D9EEFF;stroke-opacity:.6;stroke-width:1.2}
.labels{position:absolute;inset:0;z-index:4;pointer-events:none} .lab{position:absolute;left:0;top:0;height:32px;padding:0 13px;border-radius:999px;border:1px solid rgba(217,238,255,.4);background:rgba(8,22,43,.62);backdrop-filter:blur(8px);font-size:13.5px;font-weight:650;color:#EAF3FF;pointer-events:auto;white-space:nowrap;transition:background .2s,border-color .2s} .lab:hover,.lab[aria-pressed=true]{background:#EAF3FF;color:#0B1B36;border-color:#fff}
.info{position:absolute;z-index:5;right:28px;bottom:84px;width:min(340px,40%);padding:16px 18px;border-radius:18px;background:rgba(8,22,43,.8);border:1px solid rgba(217,238,255,.26);backdrop-filter:blur(14px);font-size:14px;line-height:1.55;color:#D5E3FA} .info strong{display:block;margin-bottom:4px;color:#fff;font-size:15px}
.kontrol{position:absolute;z-index:5;right:28px;bottom:26px;display:flex;gap:8px} .kontrol button{height:42px;padding:0 17px;border-radius:999px;border:1px solid rgba(217,238,255,.34);background:rgba(8,22,43,.58);backdrop-filter:blur(8px);font-size:14px;font-weight:650;color:#EAF3FF} .kontrol button:hover{background:rgba(234,243,255,.18)}
.svg .labels{display:none}
@media (max-width:900px){.teks{width:56%;padding-left:36px}}
@media (max-width:820px){.hero{min-height:0;padding-bottom:0} .teks{width:100%;padding:36px 24px 0;text-shadow:0 1px 18px rgba(8,22,43,.6)} .aksi button{flex:1 1 200px} .hero::after{content:"";display:block;height:520px} .cadangan{position:absolute;top:auto;bottom:74px;right:12%;width:76%} .labels{inset:auto 16px 78px;display:flex;flex-wrap:wrap;gap:6px;justify-content:center} .lab{position:static;transform:none!important;font-size:13px;padding:0 11px} .lead{display:none} .kontrol{right:16px;left:16px;bottom:20px} .kontrol button{flex:1;padding:0 8px;font-size:13.5px;height:44px} .info{right:16px;left:16px;width:auto;bottom:160px}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""




def kurangi() -> bool:
    """Pilihan pengguna untuk mengurangi gerakan. Preferensi sistem operasi dihormati langsung di skrip."""
    return bool(st.session_state.get("kurangi_gerak"))


_LAYAR = """
export default function (c) {
  const ukur = ["(max-width: 640px)", "(max-width: 960px)"].map((q) => window.matchMedia(q));
  const lapor = () => { const n = ukur[0].matches ? 0 : ukur[1].matches ? 1 : 2; if (n !== c.data.lebar) c.setStateValue("lebar", n); };
  ukur.forEach((m) => m.addEventListener("change", lapor)); lapor();
  return () => ukur.forEach((m) => m.removeEventListener("change", lapor));
}
"""


def layar() -> None:
    """Catat lebar layar pengunjung: 0 ponsel, 1 tablet, 2 lebar. Tebakan awal dari User-Agent, lalu dipastikan oleh peramban."""
    if "lebar_layar" not in st.session_state:
        st.session_state["lebar_layar"] = 0 if "Mobi" in (st.context.headers.get("User-Agent") or "") else 2
    r = st.components.v2.component("dermscope_layar", html="<i hidden></i>", js=_LAYAR)(
        data=dict(lebar=st.session_state["lebar_layar"]), key="ukuran_layar", default=dict(lebar=None), on_lebar_change=lambda: None)
    if r.lebar is not None:
        st.session_state["lebar_layar"] = int(r.lebar)


def sempit() -> bool:
    """Layar selebar ponsel. Grafik melipat label dan menyusun panelnya ke bawah."""
    return st.session_state.get("lebar_layar", 2) == 0


def sedang() -> bool:
    """Layar tablet atau lebih kecil. Grafik yang berdampingan disusun ke bawah."""
    return st.session_state.get("lebar_layar", 2) < 2


@lru_cache(maxsize=32)
def _css(nama: str) -> str:
    return (CSS / f"{nama}.css").read_text(encoding="utf-8")


def _ui(nama: str, html: str, gaya: str):
    """Definisi komponen berlaku untuk semua sesi, jadi nama memuat sidik HTML-nya. Isi yang berbeda tidak saling menimpa."""
    return buat(f"dermscope_{nama}_{hashlib.sha256(html.encode()).hexdigest()[:8]}", html, _css(gaya), "ui.js")


def hero() -> str | None:
    """Tampilkan beranda. Mengembalikan slug halaman bila salah satu tombolnya diklik."""
    r = buat("dermscope_hero", _HERO_HTML, _HERO_CSS, "hero.js")(data=dict(kurangi=kurangi()), key="hero_beranda", on_nav_change=lambda: None)
    return r.nav


def _angka(nilai, desimal=0, akhiran="", awalan="") -> str:
    """Angka yang bergerak naik. Isi teksnya sudah nilai akhir, jadi tetap benar tanpa skrip."""
    return (f'<b data-angka="{float(nilai)}" data-desimal="{desimal}" data-akhir="{escape(akhiran)}" data-awal="{escape(awalan)}">'
            f"{escape(awalan)}{angka(nilai, desimal)}{escape(akhiran)}</b>")


def kepala(slug: str, bagian: str, judul: str, utama: str, fakta: list[tuple] = ()) -> None:
    """Kepala halaman dengan pita kolagen. ``fakta`` berisi (nilai, desimal, akhiran, keterangan) dari lapisan data."""
    li = "".join(f"<li>{_angka(n, d, a) if not isinstance(n, str) else f'<b>{escape(n)}</b>'}{escape(k)}</li>" for n, d, a, k in fakta)
    html = (f'<header class="kepala ds" data-akar data-jenis="kepala"><canvas aria-hidden="true"></canvas><div class="isi"><p class="jejak">{escape(bagian)}</p>'
            f'<h1>{escape(judul)}</h1><p class="utama">{escape(utama)}</p>{f"<ul class=fakta>{li}</ul>" if li else ""}</div></header>')
    _ui("kepala_" + slug.replace("-", "_"), html, "kepala")(data=dict(kurangi=kurangi()), key=f"kepala_{slug}")


def angka_utama(butir: list[tuple]) -> str | None:
    """Deretan angka besar yang dapat diklik. Butir: (nilai, desimal, akhiran, keterangan, ajakan, slug)."""
    isi = "".join(f'<button type="button" data-nav="{escape(s)}">{_angka(n, d, a)}<span>{escape(k)}</span><i>{escape(t)}</i></button>' for n, d, a, k, t, s in butir)
    r = _ui("angka_utama", f'<section class="angka ds" data-akar data-jenis="hitung" aria-label="Angka utama penelitian">{isi}</section>', "hitung")(
        data=dict(kurangi=kurangi()), key="angka_utama", on_nav_change=lambda: None)
    return r.nav


def alur(tahap: list[dict], pilih: str) -> str:
    r = _ui("alur", '<section class="alur ds" data-akar data-jenis="alur" aria-label="Tahap penelitian"><canvas aria-hidden="true"></canvas><ol></ol></section>', "alur")(
        data=dict(tahap=tahap, pilih=pilih, kurangi=kurangi()), key="alur_riset", default=dict(tahap=pilih), on_tahap_change=lambda: None)
    return r.tahap or pilih


def mikro(isi: list[tuple[str, str, str]]) -> None:
    """Citra → fitur → probabilitas → peta. Isi: (angka, judul, keterangan) untuk tiap tahap."""
    t = "".join(f'<div class="tahap"><div class="bingkai"><canvas aria-hidden="true"></canvas></div><b>{escape(a)}</b><strong>{escape(j)}</strong><p>{escape(k)}</p></div>' for a, j, k in isi)
    html = f'<section class="mikro ds" data-akar data-jenis="mikro"><div class="baris">{t}</div><p class="kaki">Gambar pada bagian ini ilustrasi alur dan bukan hasil pengukuran.</p></section>'
    _ui("mikro", html, "mikro")(data=dict(kurangi=kurangi()), key="mikro")


def arsitektur(arch: str, nama: str, blok: list[dict], ringkas: list[str], warna: list[str]) -> None:
    html = (f'<section class="ars ds" data-akar data-jenis="arsitektur"><div class="atasnya"><h3>{escape(nama)}</h3><div class="pilih" role="group" aria-label="Tahap pelatihan">'
            '<button type="button" data-tahap="1">Tahap 1</button><button type="button" data-tahap="2">Tahap 2</button></div></div><div class="gambar"></div>'
            f'<div class="leg"><span><i style="background:{warna[0]}"></i>Bobot dilatih</span><span><i style="background:#9FB3D1"></i>Bobot dibekukan</span></div><div class="rinci" aria-live="polite"></div></section>')
    _ui(f"arsitektur_{arch}", html, "arsitektur")(data=dict(nama=nama, blok=blok, ringkas=ringkas, warna=warna, tahap=2, kurangi=kurangi()), key=f"ars_{arch}")


def data_uri(im: Image.Image | np.ndarray, mutu: int = 90, sisi: int = 1100) -> str:
    im = im if isinstance(im, Image.Image) else Image.fromarray(im)
    if max(im.size) > sisi:
        im = im.copy()
        im.thumbnail((sisi, sisi))
    b = BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=mutu)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def banding(a, b, label_a: str, label_b: str, key: str) -> None:
    """Pembanding geser dan lensa 3× untuk dua gambar berukuran sama."""
    im = a if isinstance(a, Image.Image) else Image.fromarray(a)
    html = ('<div class="wadah ds" data-akar data-jenis="banding"><div class="banding"><img class="a" alt=""><img class="b" alt=""><input type="range" min="0" max="100" value="50" aria-label="Geser batas perbandingan">'
            '<div class="garis"></div><span class="cap ka"></span><span class="cap kb"></span><div class="lensa" hidden><i></i><i></i></div></div>'
            '<div class="alat"><button type="button" data-act="lensa" aria-pressed="false">Buka lensa 3×</button><span>Geser batasnya, atau arahkan lensa ke area yang sama pada kedua gambar.</span></div></div>')
    _ui("banding", html, "banding")(data=dict(a=data_uri(a), b=data_uri(b), label_a=label_a, label_b=label_b, rasio=round(im.width / im.height, 4)), key=key)


def ukur(im: Image.Image, cap: str, titik: dict, label: list[dict]) -> dict:
    html = ('<div class="wadah ds" data-akar data-jenis="ukur"><div class="alat" role="group" aria-label="Alat ukur"><button type="button" data-alat="acuan"><i style="background:#FF985A"></i>Benda acuan</button>'
            '<button type="button" data-alat="garis"><i style="background:#55DCEE"></i>Jarak</button><button type="button" data-alat="area"><i style="background:#B6A7FF"></i>Area</button>'
            '<button type="button" data-act="batal">Batalkan titik</button><button type="button" data-act="hapus">Hapus ukuran</button></div>'
            '<div class="ukur"><img alt="Foto yang diukur"><canvas aria-label="Bidang ukur"></canvas></div><p class="petunjuk" aria-live="polite"></p></div>')
    r = _ui("ukur", html, "ukur")(data=dict(gambar=data_uri(im), w=im.width, h=im.height, cap=cap, titik=titik, label=label), key="alat_ukur",
                                  default=dict(titik=None), on_titik_change=lambda: None)
    return r.titik if r.titik and r.titik.get("cap") == cap else titik


def konsep(isi: list[dict]) -> None:
    """Ilustrasi konsep tiga metode XAI. Isi: g, judul, warna, teks, butir."""
    art = "".join(f'<article><div class="panggung"><canvas data-g="{i["g"]}" role="img" aria-label="Ilustrasi {escape(i["judul"])}"></canvas></div><div class="t"><h3><i style="background:{i["warna"]}"></i>{escape(i["judul"])}</h3>'
                  f'<p>{escape(i["teks"])}</p><dl>{"".join(f"<dt>{escape(a)}</dt><dd>{escape(b)}</dd>" for a, b in i["butir"])}</dl></div></article>' for i in isi)
    _ui("konsep", f'<section class="konsep ds" data-akar data-jenis="konsep">{art}<p class="cat">Ilustrasi konsep dengan gambar skematis. Angka pada keterangan berasal dari penelitian.</p></section>', "konsep")(
        data=dict(kurangi=kurangi()), key="konsep_xai")


def pusaran(pesan: str, key: str) -> None:
    """Indikator proses. Pasang di dalam st.empty() dan kosongkan setelah pekerjaan selesai."""
    _ui("pusaran", '<div class="pusar ds" data-akar data-jenis="pusaran" role="status"><canvas aria-hidden="true"></canvas><p class="pesan"></p></div>', "pusaran")(
        data=dict(pesan=pesan, kurangi=kurangi()), key=key)
