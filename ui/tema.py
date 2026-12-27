"""Bagian antarmuka yang berulang: gaya, kepala dan kaki halaman, panel tiga pertanyaan, catatan bukti, tabel."""

from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from core import bobot, data
from core.ekspor import csv_teks
from core.format import angka, persen
from core.pengaturan import NAMA, PERINGATAN, TAGLINE
from ui import komponen_web as kw
from ui.navigasi import GRUP, GRUP_DARI, INDEKS, SEMUA, buka, tautan, tetangga

GAYA = """
.ds-tiga{display:grid;grid-template-columns:repeat(3,1fr);border:1px solid #D5E0F0;border-radius:20px;background:#fff;overflow:hidden}
.ds-tiga>div{padding:20px 24px 22px;border-left:1px solid #D5E0F0}.ds-tiga>div:first-child{border-left:0}
.ds-tiga h4{margin:0 0 8px;padding:0;font-size:16.5px;font-weight:750;color:#0D2145;letter-spacing:-.01em}.ds-tiga p{margin:0;font-size:15.5px;line-height:1.65;color:#2F4263}.ds-tiga p+p{margin-top:8px}
.ds-bukti{font-size:14px;line-height:1.55;color:#465877;margin:0}.ds-bukti b{color:#13233B;font-weight:650}
.ds-warta{display:flex;gap:14px;align-items:flex-start;padding:15px 20px;border-radius:16px;background:#FFF3EA;border:1px solid #FFD2B3;color:#5B2A0C;font-size:15.5px;line-height:1.6}.ds-warta b{color:#3F1B05}
.ds-tenang{background:#EEF4FF;border-color:#C9DAF8;color:#24406F}.ds-tenang b{color:#0D2145}
.ds-tolak{padding:30px 32px;border-radius:22px;background:#08162B;color:#D6E3FA}.ds-tolak h2{margin:0 0 8px;padding:0;font-size:30px;line-height:1.2;letter-spacing:-.02em;font-weight:800;color:#fff}.ds-tolak p{margin:0;font-size:16px;line-height:1.65;max-width:64ch}
.ds-hasil{padding:4px 0 2px}.ds-hasil small{font-size:14px;color:#465877;font-weight:600}.ds-hasil h3{margin:2px 0 4px;padding:0;font-size:27px;line-height:1.2;letter-spacing:-.02em;font-weight:800;color:#0D2145}.ds-hasil p{margin:0;font-size:15.5px;line-height:1.6;color:#2F4263}
.ds-simpul{margin:0;font-size:20px;line-height:1.5;letter-spacing:-.01em;color:#2F4263;text-wrap:pretty}.ds-simpul b{color:#0D2145;font-weight:800}
.ds-batang{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:3px 14px;margin:11px 0 0;font-size:15px;color:#13233B}.ds-batang i{grid-column:1/-1;display:block;height:9px;border-radius:5px;background:#E6EDF8;overflow:hidden}.ds-batang i::before{content:"";display:block;height:100%;width:var(--w);background:var(--c);border-radius:0 5px 5px 0}.ds-batang b{font-variant-numeric:tabular-nums;font-weight:700}
.ds-kunci{border-radius:20px;border:1px solid #D5E0F0;background:#fff;padding:24px 26px}.ds-kunci h3{margin:0 0 8px;padding:0;font-size:22px;line-height:1.3;font-weight:780;letter-spacing:-.018em;color:#0D2145}.ds-kunci p{margin:0;font-size:16px;line-height:1.65;color:#2F4263}
.ds-titik{display:inline-block;width:14px;height:14px;border-radius:4px;background:var(--c);margin-right:10px;vertical-align:1px}
.ds-jawab{padding:2px 0 0}.ds-jawab h3{margin:0 0 6px;padding:0;font-size:21px;line-height:1.35;font-weight:780;letter-spacing:-.015em;color:#0D2145}.ds-jawab p{margin:0 0 6px;font-size:16px;line-height:1.65;color:#2F4263;max-width:78ch}.ds-jawab .kuat{font-size:14px;color:#465877}.ds-jawab .kuat b{color:#13233B;font-weight:650}
.ds-tanya{margin:0;font-size:16px;line-height:1.5;color:#465877;text-wrap:balance}.ds-tanya b{display:block;font-size:34px;line-height:1;font-weight:800;letter-spacing:-.03em;color:#2156CE;margin-bottom:10px}
.ds-slide{min-height:210px}.ds-slide small{font-size:14.5px;font-weight:650;color:#A2491B}.ds-slide h2{margin:6px 0 12px;padding:0;font-size:clamp(28px,3.6vw,46px);line-height:1.12;letter-spacing:-.03em;font-weight:800;color:#0D2145;text-wrap:balance;max-width:26ch}.ds-slide p{margin:0;font-size:19px;line-height:1.6;color:#2F4263;max-width:66ch}
.ds-angka{display:flex;flex-wrap:wrap;gap:20px 44px;margin:6px 0 4px!important;padding:0!important;list-style:none!important}.ds-angka li{margin:0!important;padding:0!important;font-size:15.5px;color:#465877;max-width:24ch}.ds-angka b{display:block;font-size:40px;line-height:1.1;font-weight:800;letter-spacing:-.03em;color:#0D2145}
.ds-daftar{margin:0!important;padding:0!important;list-style:none!important;display:grid;gap:12px}.ds-daftar li{margin:0!important;padding:0 0 0 18px!important;border-left:3px solid #2156CE;font-size:16px;line-height:1.6;color:#2F4263}.ds-daftar b{display:block;color:#0D2145}
.ds-siap{display:flex;flex-wrap:wrap;gap:8px 26px;margin:2px 0 0!important;padding:0!important;list-style:none!important}.ds-siap li{display:flex;align-items:center;gap:8px;margin:0!important;padding:0!important;font-size:15px;color:#465877}.ds-siap li::before{content:"";width:10px;height:10px;border-radius:50%;background:#1E8E5A;flex:none}.ds-siap .tunggu::before{background:transparent;border:2.5px solid #C2561F}.ds-siap b{color:#13233B;font-weight:650}
.ds-langkah{counter-reset:l;margin:0!important;padding:0!important;list-style:none!important;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px 28px}.ds-langkah li{counter-increment:l;position:relative;margin:0!important;padding:0 0 0 46px!important;font-size:15.5px;line-height:1.6;color:#2F4263}.ds-langkah li::before{content:counter(l);position:absolute;left:0;top:2px;width:32px;height:32px;border-radius:50%;display:grid;place-items:center;font-weight:750;font-size:15px;background:linear-gradient(135deg,#E4DCFF,#FFD9E9);color:#3A2A78}.ds-langkah b{display:block;color:#0D2145;font-size:16.5px}
.st-key-subnav{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:thin;padding-bottom:2px}.st-key-subnav>div{flex:0 0 auto!important;width:auto!important}
.st-key-subnav [data-testid=stPageLink] a{white-space:nowrap}
[data-testid=stCaptionContainer]{color:#465877!important;opacity:1}[data-testid=stCaptionContainer] p{color:#465877}
@media(max-width:820px){.ds-tiga{grid-template-columns:1fr}.ds-tiga>div{border-left:0;border-top:1px solid #D5E0F0;padding:18px 20px}.ds-tiga>div:first-child{border-top:0}.ds-tolak{padding:24px 22px}.ds-tolak h2{font-size:25px}}
@media(hover:none){[data-testid=stDataFrame]{margin-top:30px}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}
"""


def gaya() -> None:
    st.html(f"<style>{GAYA}</style>")


def kepala(slug: str, utama: str, fakta: list[tuple] = ()) -> None:
    """Kepala halaman, lalu tautan ke halaman lain dalam kelompok yang sama."""
    g = GRUP_DARI[slug]
    kw.kepala(slug, g, INDEKS[slug].judul, utama, fakta)
    with st.container(horizontal=True, key="subnav", gap="small"):
        for h in GRUP[g][1]:
            tautan(h.slug, width="content")
    if slug == GRUP[g][1][0].slug:
        st.caption(GRUP[g][0])


def subjudul(teks: str, isi: str | None = None) -> None:
    st.subheader(teks, anchor=False)
    if isi:
        st.markdown(isi)


def kolom(lebar: int | list[float], **k) -> list:
    """Kolom untuk grafik dan tabel. Di layar tablet isinya disusun ke bawah supaya grafik tetap terbaca."""
    if kw.sedang():
        return [st.container() for _ in range(lebar if isinstance(lebar, int) else len(lebar))]
    return st.columns(lebar, **k)


def tiga(terlihat: str, arti: str, batas: str) -> None:
    """Panel tetap di setiap evaluasi. Isi boleh memuat <b>, angka selalu berasal dari lapisan data."""
    st.html('<div class="ds-tiga">' + "".join(f"<div><h4>{j}</h4><p>{t}</p></div>" for j, t in
            (("Apa yang terlihat?", terlihat), ("Apa artinya?", arti), ("Apa batasnya?", batas))) + "</div>")


def bukti(berkas: str | list[str], unit: str, tambahan: str = "") -> None:
    """Asal data, unit, dan jumlah sampel untuk grafik atau tabel di atasnya."""
    nama = [berkas] if isinstance(berkas, str) else berkas
    sel = sorted({s for n in nama for s in data.berkas(n)["sel"]})
    jenis = data.berkas(nama[0])["jenis"]
    daftar = ", ".join(map(str, sel[:6])) + (f", dan {len(sel) - 6} sel lain" if len(sel) > 6 else "")
    st.html(f'<p class="ds-bukti"><b>Sumber</b> {jenis}, sel notebook {daftar}. <b>Unit</b> {unit}.{" " + tambahan if tambahan else ""}</p>')


def warta(teks: str, tenang: bool = False) -> None:
    st.html(f'<div class="ds-warta{" ds-tenang" if tenang else ""}" role="note"><div>{teks}</div></div>')


def peringatan() -> None:
    warta(f"<b>{PERINGATAN}</b> Kelas kulit sehat tidak tersedia, dan penyakit di luar 10 kelas tidak dapat dikenali.")


def uji_teknis() -> None:
    if bobot.izinkan_uji():
        warta("<b>UJI TEKNIS.</b> Aplikasi berjalan dengan paket model fixture untuk pengujian. Semua hasil di halaman ini bukan hasil penelitian.")


def unduh_csv(df: pd.DataFrame, nama: str, key: str, label: str = "Unduh CSV") -> None:
    st.download_button(label, csv_teks(df.to_dict("records")), f"dermscope_{nama}.csv", "text/csv", icon=":material/download:", key=key, on_click="ignore")


def bulat(v) -> str:
    return angka(v)


def des(n: int, tanda: bool = False):
    return lambda v: angka(v, n, tanda)


def pct(n: int = 2):
    return lambda v: persen(v, n)


def tabel(df: pd.DataFrame, nama: str, fmt: dict | None = None, *, asli: pd.DataFrame | None = None, tinggi: int | str = "auto", unduh: bool = True, kolom: dict | None = None) -> None:
    """Tabel yang dapat diurutkan. Tampilan memakai format Indonesia, sedangkan CSV memuat nilai asli."""
    teks = [k for k in df if df[k].dtype == object]
    df = df.assign(**{k: df[k].where(df[k].notna(), "NA") for k in teks})
    st.dataframe(df.style.format(fmt or {}, na_rep="NA"), hide_index=True, width="stretch", column_config=kolom, height=tinggi, key=f"tabel_{nama}")
    if unduh:
        unduh_csv(asli if asli is not None else df, nama, f"unduh_{nama}")


def _cari() -> None:
    s = st.session_state.get("cari_halaman")
    if s:
        st.session_state["buka_halaman"] = s
        st.session_state["cari_halaman"] = None


def kaki(slug: str) -> None:
    """Navigasi sebelumnya dan berikutnya, pencarian halaman, pilihan gerak, dan peringatan."""
    st.divider()
    lalu, lanjut = tetangga(slug)
    if kw.sedang():
        (a, c), b = st.columns(2, gap="medium"), st.container()
    else:
        a, b, c = st.columns([1, 1.25, 1], gap="medium", vertical_alignment="bottom")
    with a:
        if lalu:
            st.page_link(f"views/{lalu.slug.replace('-', '_')}.py", label=f"Kembali ke {lalu.judul}", icon=":material/arrow_back:")
    with b:
        st.selectbox("Cari halaman", [h.slug for h in SEMUA], index=None, format_func=lambda s: f"{INDEKS[s].judul} · {INDEKS[s].isi}", placeholder="Ketik nama halaman atau topik",
                     key="cari_halaman", on_change=_cari)
    with c:
        if lanjut:
            st.page_link(f"views/{lanjut.slug.replace('-', '_')}.py", label=f"Lanjut ke {lanjut.judul}", icon=":material/arrow_forward:")
    d, e = st.columns([2.4, 1], gap="medium", vertical_alignment="center")
    with d:
        st.caption(f"**{NAMA}**, {TAGLINE}. {PERINGATAN}")
    with e:
        st.toggle("Kurangi gerakan", key="kurangi_gerak", help="Menghentikan animasi dekoratif di semua halaman.")


def arahkan() -> None:
    """Jalankan perpindahan halaman yang diminta dari pencarian."""
    s = st.session_state.pop("buka_halaman", None)
    if s:
        buka(s)
