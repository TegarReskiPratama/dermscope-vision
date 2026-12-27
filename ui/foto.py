"""Bagian yang dipakai bersama halaman foto: persetujuan, kesiapan, potongan, pilihan model, dan tampilan hasil."""

from __future__ import annotations

import hashlib
import json
from contextlib import nullcontext
from functools import lru_cache, partial
from html import escape

import streamlit as st

from core import bobot, data, domain_check, ekspor, narasi, sesi
from core.analisis import LABEL_STATUS, Hasil, HasilModel, analisis_citra
from core.format import angka, detik, gabung, persen, ukuran
from core.pengaturan import AKAR, ARSITEKTUR, BATAS_FOTO, KELAS, MIB, PILIHAN
from core.praproses import BerkasDitolak, Citra, baca, potong
from ui import grafik as g
from ui import komponen_web as kw
from ui import tema
from ui.navigasi import tautan

CONTOH = AKAR / "assets" / "contoh"
JENIS = ["jpg", "jpeg", "png", "webp"]
MODEL_TEKS = {"Keduanya": ("CN", "RN"), ARSITEKTUR["CN"]: ("CN",), ARSITEKTUR["RN"]: ("RN",)}
BOBOT_TEKS = {"tidak_ada": "bobot belum dipasang", "unduh": "bobot gagal diunduh"}
SUMBER_TEKS = {"unggah": "Unggah", "banyak": "Banyak foto", "kamera": "Kamera", "contoh": "Foto contoh", "riset": "Contoh riset"}


# ── Sebelum foto dipakai ────────────────────────────────────────────────────────────────────────────────────
def _simpan_setuju(kunci: str) -> None:
    st.session_state["persetujuan"] = st.session_state[kunci]


def persetujuan(slug: str) -> bool:
    """Jelaskan perjalanan foto dan minta persetujuan. Pilihan berlaku untuk semua halaman foto dalam sesi ini."""
    kunci = f"setuju_{slug}"
    with st.container(border=True):
        st.markdown("**Sebelum memakai foto Anda.** Foto dikirim ke server aplikasi untuk dihitung, hanya berada di memori sesi ini, dan hilang saat Anda menghapusnya atau sesi berakhir. "
                    "Foto tidak ditulis ke disk dan tidak dikirim ke layanan lain. Pilih foto tanpa wajah, nama, atau tanda pengenal.")
        st.checkbox("Saya mengerti dan berhak memakai foto ini", value=sesi.setuju(), key=kunci, on_change=_simpan_setuju, args=(kunci,))
    return sesi.setuju()


def kesiapan() -> dict[str, bobot.Status]:
    """Baris status bagian sistem yang dipakai halaman foto. Mengembalikan status bobot tiap arsitektur."""
    menunggu = st.spinner("Mengunduh bobot model. Ini terjadi sekali setelah aplikasi bangun.") if bobot.sedang_diunduh() else nullcontext()
    with menunggu:
        s = {a: bobot.status(a) for a in ARSITEKTUR}
    butir = [("Pemeriksaan berkas", "aktif", True), ("Penyaring cakupan", "aktif", True)]
    for a, x in s.items():
        kal = x.siap and domain_check.kalibrasi_energi(a, x.sha256) is not None
        teks = "siap" if kal else "ambang belum dikalibrasi" if x.siap else BOBOT_TEKS.get(x.kode, "perlu diperiksa")
        butir.append((ARSITEKTUR[a], teks, bool(kal)))
    st.html('<ul class="ds-siap" aria-label="Kesiapan sistem">' + "".join(f'<li class="{"ya" if ok else "tunggu"}"><b>{escape(n)}</b><span>{escape(t)}</span></li>' for n, t, ok in butir) + "</ul>")
    return s


def bantuan_bobot(s: dict[str, bobot.Status]) -> None:
    """Penjelasan singkat untuk pengunjung dan langkah untuk pengelola selama bobot belum siap."""
    if all(x.siap and domain_check.kalibrasi_energi(a, x.sha256) for a, x in s.items()):
        return
    with st.expander("Mengapa nama kelas belum muncul?"):
        for a, x in s.items():
            if not x.siap:
                st.markdown(f"- **{ARSITEKTUR[a]}**: {x.pesan}")
            elif domain_check.kalibrasi_energi(a, x.sha256) is None:
                st.markdown(f"- **{ARSITEKTUR[a]}**: bobot sudah terpasang, tetapi ambang penolakannya belum dikalibrasi.")
        st.markdown("Pemeriksaan berkas, mutu, dan cakupan tetap berjalan. Aplikasi tidak memakai bobot pengganti, sehingga nama kelas hanya muncul dari model hasil penelitian.\n\n"
                    "**Untuk pengelola.** Pasang bobot dari arsip hasil pelatihan, kalibrasi ambang penolakannya, lalu muat ulang halaman.")
        st.code('python tools/prepare_assets.py --source "lokasi/01_da4ec591c01c_penuh.zip"\npython tools/calibrate_ood.py --data-terbuka', language=None)
        if any(x.kode in ("unduh", "rusak", "config") for x in s.values()):
            st.button("Periksa bobot lagi", icon=":material/refresh:", on_click=bobot.coba_lagi, key="periksa_bobot")


def gambar(im, alt: str, caption: str | None = None, tinggi: int = 560) -> None:
    """Foto selebar kolom, kecuali foto tegak yang akan menjadi terlalu tinggi."""
    st.image(im, width="stretch" if im.height <= im.width else int(tinggi * im.width / im.height), caption=caption, alt=alt)


# ── Membaca, memotong, dan memilih ──────────────────────────────────────────────────────────────────────────
def muat(isi: bytes) -> Citra:
    """Baca berkas satu kali. Hanya citra terakhir yang disimpan di sesi, supaya geser slider tidak membaca ulang."""
    sidik = hashlib.sha256(isi).hexdigest()
    lama = st.session_state.get("bacaan")
    if lama and lama[0] == sidik:
        if isinstance(lama[1], BerkasDitolak):
            raise lama[1]
        return lama[1]
    try:
        c = baca(isi)
    except BerkasDitolak as e:
        st.session_state["bacaan"] = (sidik, e)
        raise
    st.session_state["bacaan"] = (sidik, c)
    return c


@lru_cache(maxsize=1)
def daftar_contoh() -> list[dict]:
    return json.loads((CONTOH / "contoh.json").read_text(encoding="utf-8"))


def pilih_contoh() -> dict | None:
    """Kisi foto contoh berlisensi terbuka. Foto ini bukan bagian dari dataset penelitian."""
    isi = daftar_contoh()
    st.caption("Foto contoh berlisensi terbuka dari sumber lain, bukan dari dataset penelitian. Dua yang terakhir sengaja bukan foto kulit.")
    for awal in range(0, len(isi), 4):
        for kol, c in zip(st.columns(4, gap="small"), isi[awal:awal + 4]):
            with kol:
                st.image(kotak((CONTOH / c["berkas"]).read_bytes()), width="stretch", alt=f"Foto contoh {c['judul']}")
                if st.button(c["judul"], key=f"contoh_{c['berkas']}", width="stretch"):
                    st.session_state["contoh_aktif"] = c["berkas"]
    aktif = st.session_state.get("contoh_aktif")
    return next((c for c in isi if c["berkas"] == aktif), None)


@lru_cache(maxsize=16)
def kotak(isi: bytes):
    """Potongan persegi di tengah untuk kisi foto contoh. Hanya dipakai untuk berkas milik aplikasi."""
    im = baca(isi).pratinjau
    s = min(im.size)
    x, y = (im.width - s) // 2, (im.height - s) // 2
    return im.crop((x, y, x + s, y + s)).resize((360, 360))


def pilih_model(kunci: str) -> tuple[str, ...]:
    p = st.segmented_control("Model", list(MODEL_TEKS), default="Keduanya", key=kunci, help=f"{PILIHAN['CN']} dan {PILIHAN['RN']} adalah checkpoint yang dipilih dari data validasi. Keduanya tidak memakai Watermark Guard.")
    return MODEL_TEKS[p or "Keduanya"]


def atur_potongan(c: Citra, kunci: str) -> Citra:
    """Potongan opsional dengan dua penggeser. Model memakai area di dalam bingkai."""
    with st.expander("Potong foto supaya kulit memenuhi bingkai"):
        x = st.slider("Kiri dan kanan", 0, 100, (0, 100), format="%d%%", key=f"{kunci}_x_{c.sidik[:8]}")
        y = st.slider("Atas dan bawah", 0, 100, (0, 100), format="%d%%", key=f"{kunci}_y_{c.sidik[:8]}")
        if (x, y) == ((0, 100), (0, 100)):
            st.caption("Foto dipakai utuh. Geser kedua ujungnya untuk membuang latar.")
            return c
        try:
            p = potong(c, (x[0] / 100, y[0] / 100, x[1] / 100, y[1] / 100))
        except BerkasDitolak as e:
            st.warning(str(e))
            return c
        st.caption("Area di dalam bingkai dipakai untuk analisis.")
        return p


# ── Menjalankan ─────────────────────────────────────────────────────────────────────────────────────────────
def jalankan(c: Citra, arsitektur: tuple[str, ...], sumber: str, nama: str = "Foto", berlabel: bool = False) -> Hasil:
    """Jalankan analisis dengan indikator yang mengikuti langkah sebenarnya, lalu simpan ke riwayat sesi."""
    wadah = st.empty()
    with wadah.container():
        kw.pusaran("Menganalisis foto", key=f"pusaran_{sumber}")
        teks = st.empty()
        h = analisis_citra(c, arsitektur, sumber=sumber, nama=nama, contoh=berlabel, langkah=lambda t: teks.markdown(f"**{t}**"))
    wadah.empty()
    sesi.simpan(h)
    return h


def alur_satu(isi: bytes, slug: str, sumber: str, nama: str = "Foto", catatan: str = "", berlabel: bool = False) -> None:
    """Pratinjau, potongan, pilihan model, tombol analisis, dan hasil untuk satu foto."""
    try:
        asli = muat(isi)
    except BerkasDitolak as e:
        st.error(str(e), icon=":material/broken_image:")
        st.caption(f"Format yang didukung JPG, PNG, dan WebP diam, paling besar {ukuran(BATAS_FOTO)} per foto.")
        return
    kiri, kanan = st.columns([1, 1.35], gap="large")
    with kiri:
        tempat = st.empty()
        c = atur_potongan(asli, slug)
        with tempat.container():
            gambar(c.pratinjau, "Foto yang akan dianalisis", f"{c.format}, {angka(asli.lebar)} × {angka(asli.tinggi)} piksel, {ukuran(asli.byte)}")
        if catatan:
            st.caption(catatan)
        ars = pilih_model(f"model_{slug}")
        tekan = st.button("Analisis foto", type="primary", icon=":material/biotech:", key=f"mulai_{slug}", width="stretch")
    cap = (c.sidik, ars)
    aktif = st.session_state.setdefault("foto_aktif", {})
    with kanan:
        if tekan:
            aktif[slug] = (cap, jalankan(c, ars, sumber, nama, berlabel).id)
        lama = aktif.get(slug)
        h = sesi.ambil(lama[1]) if lama and lama[0] == cap else None
        if h is not None:
            hasil(h, slug)
        elif lama and sesi.ambil(lama[1]) is not None:
            tema.warta("<b>Foto, potongan, atau pilihan model sudah berubah.</b> Tekan Analisis foto untuk mendapatkan hasil yang baru. Hasil sebelumnya tersimpan di Riwayat.", tenang=True)
        else:
            sebelum()


def sebelum() -> None:
    """Panduan singkat sebelum ada hasil."""
    st.markdown("#### Supaya hasilnya lebih dapat dipercaya")
    st.html('<ol class="ds-langkah">'
            "<li><b>Dekatkan kamera</b>Bercak mengisi sepertiga sampai setengah bingkai. Foto seluruh tubuh atau wajah biasanya ditolak.</li>"
            "<li><b>Pakai cahaya merata</b>Cahaya siang dari samping lebih baik daripada lampu kilat yang memantul.</li>"
            "<li><b>Pastikan tajam</b>Ketuk area kulit untuk fokus dan tahan ponsel dengan dua tangan.</li>"
            "<li><b>Bersihkan latar</b>Singkirkan pakaian, perhiasan, dan tulisan. Potong foto bila latarnya masih lebar.</li></ol>")


# ── Hasil ───────────────────────────────────────────────────────────────────────────────────────────────────
def konteks_uji(tag: str, class_id: int) -> str:
    """Seberapa sering jawaban kelas ini benar pada data uji penelitian, dihitung dari matriks konfusi."""
    m = data.matriks(tag)
    kol, benar = m[:, class_id].copy(), int(m[class_id, class_id])
    kol[class_id] = 0
    j, total = int(kol.argmax()), benar + int(kol.sum())
    return (f"Pada data uji, {angka(benar)} dari {angka(total)} jawaban kelas ini benar ({persen(benar / total, 1)}). "
            f"Kekeliruan terbanyak sebenarnya {KELAS[j]}, {angka(kol[j])} citra.")


def batang(m: HasilModel, n: int = 3) -> str:
    w = g.WARNA_ARCH[m.arch]
    return '<div class="ds-batang">' + "".join(
        f'<span>{escape(r["label"])}</span><b>{persen(r["probability"], 1)}</b><i style="--w:{r["probability"] * 100:.2f}%;--c:{w}"></i>' for r in m.peringkat[:n]) + "</div>"


def kartu_model(m: HasilModel) -> None:
    with st.container(border=True, height="stretch"):
        if m.status != "diterima":
            st.html(f'<div class="ds-hasil"><small>{escape(m.nama)} · {m.tag}</small><h3>{escape(m.pesan)}</h3></div>')
            if m.status == "abstain":
                st.caption("Pola foto ini terlalu berbeda dari data latih model ini.")
            return
        a, b = m.peringkat[:2]
        st.html(f'<div class="ds-hasil"><small>{escape(m.nama)} · {m.tag} · tanpa guard</small><h3>{escape(a["label"])}</h3></div>{batang(m)}')
        st.caption(f"Jarak ke urutan kedua {angka((a['probability'] - b['probability']) * 100, 1)} poin. Dihitung dalam {detik(m.detik)}.")
        st.caption(konteks_uji(m.tag, a["class_id"]))


def kalimat_model(h: Hasil) -> str:
    """Ringkasan netral atas dua hasil, berisi HTML. Skor softmax tidak dipakai untuk memilih pemenang."""
    ok = [h.model[a] for a in h.diterima]
    if len(ok) == 1:
        return f"{ok[0].nama} menempatkan <b>{ok[0].peringkat[0]['label']}</b> di urutan pertama."
    p, q = (m.peringkat[0] for m in ok)
    if p["class_id"] == q["class_id"]:
        return f"Kedua model menempatkan <b>{p['label']}</b> di urutan pertama."
    sama = [r["label"] for r in ok[0].peringkat[:3] if r["class_id"] in {x["class_id"] for x in ok[1].peringkat[:3]}]
    return (f"Kedua model berbeda pada urutan pertama. {ok[0].nama} menempatkan <b>{p['label']}</b>, sedangkan {ok[1].nama} menempatkan <b>{q['label']}</b>. "
            + (f"{gabung(sama)} muncul di tiga teratas keduanya." if sama else "Tidak ada kelas yang sama di tiga teratas keduanya."))


def panel_tolak(h: Hasil) -> None:
    saran = {"ditolak": "Coba foto yang lebih dekat, tajam, dan hanya memperlihatkan kulit. Penolakan tidak berarti kulit sehat, jadi periksakan keluhan kepada dokter.",
             "belum_valid": "Hasil baru ditampilkan setelah ambang penolakannya divalidasi pada data terpisah.",
             "tanpa_bobot": "", "mutu": "", "berkas": "", "gagal": "Foto Anda tidak bermasalah. Coba jalankan lagi, atau pakai satu model saja."}[h.status]
    st.html(f'<div class="ds-tolak" role="status"><h2>{escape(h.pesan)}</h2><p>{escape(h.alasan)}</p>{f"<p>{escape(saran)}</p>" if saran else ""}</div>')


def batas_luar() -> None:
    """Ketepatan terukur di luar dataset, ditaruh di dekat nama kelas karena skor tinggi mudah disangka pasti benar."""
    d = narasi.luar()
    if d:
        tema.warta(f"<b>Di luar dataset penelitian, nama ini sering keliru.</b> {narasi.kalimat_ponsel(d)} {narasi.kalimat_dermoskopi(d)}")


def mutu(h: Hasil) -> None:
    if h.mutu is None:
        return
    if h.mutu.status == "baik":
        st.markdown(":material/check_circle: Mutu foto memadai.")
    for t in h.mutu.temuan:
        st.markdown(f":material/lightbulb: **{t['judul']}.** {t['saran']}")


def hasil(h: Hasil, slug: str, ringkas: bool = False) -> None:
    """Tampilkan satu hasil. Hasil yang tidak diterima tidak pernah memuat nama kelas, skor, atau peta."""
    if h.uji:
        tema.warta("<b>UJI TEKNIS.</b> Angka di bawah berasal dari model fixture dan bukan hasil penelitian.")
    if h.status != "diterima":
        panel_tolak(h)
        mutu(h)
    else:
        st.html(f'<p class="ds-simpul">{kalimat_model(h)}</p>')
        if not h.lengkap:
            tema.warta("<b>Perbandingan belum lengkap.</b> Salah satu model tidak memberi hasil untuk foto ini.", tenang=True)
        for kol, m in zip(st.columns(len(h.model), gap="medium"), h.model.values()):
            with kol:
                kartu_model(m)
        batas_luar()
        with st.expander("Skor semua kelas", expanded=not ringkas):
            g.tampil(g.skor_model(h.model), f"skor_{slug}_{h.id}")
            st.caption("Skor softmax membagi angka 100% ke 10 kelas yang dikenal model. Skor tinggi bukan peluang seseorang menderita penyakit itu, dan skor dua model tidak dapat dipakai untuk memilih pemenang.")
        mutu(h)
    aksi(h, slug)
    tema.peringatan()


def aksi(h: Hasil, slug: str) -> None:
    with st.container(horizontal=True, gap="small", key=f"aksi_{slug}_{h.id}"):
        if h.diterima:
            if st.button("Jelaskan prediksi", icon=":material/visibility:", key=f"xai_{slug}_{h.id}"):
                sesi.pilih(h.id)
                st.switch_page("views/penjelasan_prediksi.py")
        if h.citra is not None:
            if st.button("Catat di jurnal", icon=":material/timeline:", key=f"jur_{slug}_{h.id}"):
                sesi.pilih(h.id)
                st.switch_page("views/jurnal_bercak.py")
        st.download_button("Laporan PDF", partial(ekspor.pdf, h), f"dermscope_{h.id}.pdf", "application/pdf", icon=":material/picture_as_pdf:", key=f"pdf_{slug}_{h.id}", on_click="ignore")
    st.caption(f"ID {h.id}, {h.waktu:%d-%m-%Y %H:%M} WIB, status {LABEL_STATUS[h.status].lower()}. Laporan tidak memuat foto. Pilih isinya di Riwayat bila ingin menyertakan foto atau peta.")


def batas_ukuran() -> int:
    return BATAS_FOTO // MIB


__all__ = ["persetujuan", "kesiapan", "bantuan_bobot", "muat", "pilih_contoh", "daftar_contoh", "pilih_model", "atur_potongan", "jalankan", "alur_satu", "hasil", "panel_tolak", "kartu_model",
           "kalimat_model", "konteks_uji", "batang", "mutu", "sebelum", "JENIS", "SUMBER_TEKS", "tautan"]
