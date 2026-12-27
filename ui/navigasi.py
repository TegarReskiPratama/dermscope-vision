"""Peta situs. Satu daftar untuk menu atas, subnavigasi, tautan sebelumnya dan berikutnya, serta pencarian halaman."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st


@dataclass(frozen=True, slots=True)
class Halaman:
    slug: str
    judul: str
    ikon: str
    isi: str  # satu kalimat untuk pencarian dan daftar halaman


GRUP: dict[str, tuple[str, list[Halaman]]] = {
    "Ikhtisar riset": ("Masalah, data, dan langkah penelitian dari citra mentah sampai aplikasi.", [
        Halaman("beranda", "Beranda", "home", "Ringkasan penelitian dan dua temuan utama."),
        Halaman("alur-penelitian", "Alur penelitian", "route", "Empat belas tahap, dari sumber data sampai aplikasi."),
        Halaman("eksplorasi-dataset", "Eksplorasi dataset", "bar_chart", "Sebaran 10 kelas dan ketimpangan data."),
        Halaman("kualitas-data", "Kualitas dan pembagian data", "rule", "Pembersihan, pengelompokan, dan pemeriksaan kebocoran."),
        Halaman("kamus-kelas", "Kamus 10 kelas", "menu_book", "Ciri umum, data, dan kinerja tiap kelas."),
    ]),
    "Analisis foto": ("Unggah, potret, bandingkan, jelaskan, ukur, dan catat foto kulit dalam satu sesi.", [
        Halaman("satu-foto", "Satu foto", "add_photo_alternate", "Unggah satu foto dan lihat hasil kedua model."),
        Halaman("banyak-foto", "Banyak foto", "photo_library", "Proses 2 sampai 10 foto sekaligus."),
        Halaman("kamera", "Kamera", "photo_camera", "Potret dengan kamera perangkat lalu analisis."),
        Halaman("bandingkan-model", "Bandingkan model", "compare", "ConvNeXt-Tiny dan ResNet50 pada foto yang sama."),
        Halaman("penjelasan-prediksi", "Penjelasan prediksi", "visibility", "Grad-CAM++, LIME, dan SHAP untuk satu hasil."),
        Halaman("ukur-bercak", "Ukur bercak", "straighten", "Ukur jarak dan luas dengan benda acuan."),
        Halaman("jurnal-bercak", "Jurnal bercak", "timeline", "Bandingkan foto dari waktu ke waktu dalam sesi."),
        Halaman("riwayat", "Riwayat dan unduhan", "history", "Hasil sesi ini, laporan PDF, dan CSV."),
    ]),
    "Pengembangan model": ("Dua arsitektur, pembatas watermark, konfigurasi, dan proses pelatihannya.", [
        Halaman("arsitektur", "Arsitektur", "account_tree", "Susunan ConvNeXt-Tiny dan ResNet50."),
        Halaman("watermark-guard", "Watermark Guard", "shield", "Cara area watermark dicari dan dibatasi."),
        Halaman("konfigurasi", "Konfigurasi", "tune", "Delapan konfigurasi dan parameter pelatihan."),
        Halaman("riwayat-pelatihan", "Riwayat pelatihan", "show_chart", "Kurva loss, akurasi, dan macro-F1."),
        Halaman("validasi-checkpoint", "Validasi dan checkpoint", "verified", "Cara checkpoint dipilih sebelum test dibuka."),
    ]),
    "Evaluasi model": ("Kinerja pada 3.961 citra uji yang sama, lengkap dengan interval dan batasnya.", [
        Halaman("perbandingan", "Perbandingan", "balance", "Model mana yang lebih baik dan seberapa besar bedanya."),
        Halaman("kinerja-kelas", "Kinerja per kelas", "format_list_numbered", "Precision, recall, dan F1 setiap kelas."),
        Halaman("matriks-konfusi", "Matriks konfusi", "grid_on", "Kelas yang sering tertukar."),
        Halaman("roc-kalibrasi", "ROC dan kalibrasi", "ssid_chart", "AUC, titik operasi, dan data yang masih diperlukan."),
        Halaman("analisis-kesalahan", "Analisis kesalahan", "troubleshoot", "Pasangan kesalahan terbanyak pada kedua model."),
        Halaman("sensitivitas-watermark", "Sensitivitas watermark", "water_drop", "Pengaruh oklusi dan sisipan watermark."),
        Halaman("uji-eksternal", "Uji eksternal", "public", "Status, protokol, dan skema data uji luar."),
    ]),
    "Explainable AI": ("Tiga metode penjelasan diukur pada citra dan kelas target yang sama.", [
        Halaman("eksplorasi-xai", "Eksplorasi XAI", "explore", "Cara kerja Grad-CAM++, LIME, dan SHAP."),
        Halaman("evaluasi-xai", "Evaluasi XAI", "science", "Fidelity gain per metode dan per fraksi."),
        Halaman("perbandingan-xai", "Perbandingan XAI", "leaderboard", "Metode mana yang cocok untuk tujuan apa."),
        Halaman("stabilitas-waktu", "Stabilitas dan waktu", "timer", "Konsistensi peta dan lama perhitungan."),
        Halaman("atribusi-watermark", "Atribusi watermark", "opacity", "Porsi atribusi pada area watermark."),
        Halaman("galeri-keputusan", "Galeri keputusan", "collections", "Contoh keputusan benar dan salah."),
    ]),
    "Dokumentasi": ("Temuan, batasan, sumber, artefak, dan panduan pemakaian.", [
        Halaman("temuan", "Temuan", "lightbulb", "Jawaban untuk setiap pertanyaan penelitian."),
        Halaman("keterbatasan", "Keterbatasan", "report", "Hal yang belum dapat disimpulkan."),
        Halaman("metode-referensi", "Metode dan referensi", "library_books", "Rumus, sumber dataset, dan paper asli."),
        Halaman("artefak-riset", "Artefak riset", "inventory_2", "Berkas data, status, dan unduhan."),
        Halaman("tentang", "Tentang penelitian", "info", "Judul, konteks, dan ruang lingkup."),
        Halaman("reproduksibilitas", "Reproduksibilitas", "replay", "Seed, versi, dan pemeriksaan lingkungan."),
        Halaman("privasi-panduan", "Privasi dan panduan", "lock", "Cara foto diproses dan cara memotret."),
        Halaman("tanya-jawab", "Tanya jawab UAP", "quiz", "Latihan pertanyaan beserta jawabannya."),
        Halaman("presentasi", "Mode presentasi UAP", "slideshow", "Paparan bertahap untuk ujian."),
    ]),
}

SEMUA = [h for _, isi in GRUP.values() for h in isi]
INDEKS = {h.slug: h for h in SEMUA}
GRUP_DARI = {h.slug: g for g, (_, isi) in GRUP.items() for h in isi}


def berkas(slug: str) -> str:
    return f"views/{slug.replace('-', '_')}.py"


def halaman_streamlit() -> dict[str, list]:
    return {g: [st.Page(berkas(h.slug), title=h.judul, icon=f":material/{h.ikon}:", url_path=None if h.slug == "beranda" else h.slug, default=h.slug == "beranda")
                for h in isi] for g, (_, isi) in GRUP.items()}


def buka(slug: str) -> None:
    st.switch_page(berkas(slug))


def tautan(slug: str, teks: str | None = None, **k) -> None:
    h = INDEKS[slug]
    st.page_link(berkas(slug), label=teks or h.judul, icon=f":material/{h.ikon}:", **k)


def tetangga(slug: str) -> tuple[Halaman | None, Halaman | None]:
    i = [h.slug for h in SEMUA].index(slug)
    return (SEMUA[i - 1] if i else None), (SEMUA[i + 1] if i + 1 < len(SEMUA) else None)
