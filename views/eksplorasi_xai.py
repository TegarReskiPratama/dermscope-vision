import pandas as pd
import streamlit as st

from core import data
from core.format import angka
from ui import komponen_web as kw
from ui import tema
from ui.isi_xai import isi_konsep
from ui.navigasi import tautan

c = data.tabel("xai_cakupan.csv")
citra, per_kelompok = int(c.citra.iloc[0]), int(c.diminta.iloc[0])
ulang = per_kelompok // citra
tema.kepala("eksplorasi-xai", "Tiga metode menjawab pertanyaan yang sama dengan cara berbeda: bagian gambar mana yang memengaruhi skor satu kelas?",
            [(c.metode.nunique(), 0, "", "metode"), (int(c.sah.sum()), 0, "", "peta penjelasan dihitung"), (citra, 0, "", "citra uji")])
tema.subjudul("Cara kerja tiap metode")
kw.konsep(isi_konsep())
st.space("small")
tema.subjudul("Perbedaan utamanya")
tema.tabel(pd.DataFrame([
    {"Yang dibandingkan": "Cara menghitung", "Grad-CAM++": "Gradien pada fitur akhir", "LIME": "Model linear lokal", "SHAP": "Andil bertingkat (Partition)"},
    {"Yang dibandingkan": "Satuan terkecil", "Grad-CAM++": "Petak 7 × 7", "LIME": "Segmen SLIC", "SHAP": "Blok yang dibelah dua"},
    {"Yang dibandingkan": "Kontribusi negatif", "Grad-CAM++": "Tidak ada", "LIME": "Ada", "SHAP": "Ada"},
    {"Yang dibandingkan": "Perlu bagian dalam model", "Grad-CAM++": "Ya", "LIME": "Tidak", "SHAP": "Tidak"},
    {"Yang dibandingkan": "Berubah saat diulang", "Grad-CAM++": "Tidak", "LIME": "Ya, karena pengambilan acak", "SHAP": "Tidak"},
    {"Yang dibandingkan": "Pengganti area yang ditutup", "Grad-CAM++": "Tidak diperlukan", "LIME": "Warna rata-rata segmen", "SHAP": "Versi buram 31 × 31"},
]), "beda_xai", unduh=False)

st.space("small")
tema.subjudul("Cara membaca peta")
a, b, d = st.columns(3, gap="large")
a.markdown("**Warna menunjukkan pengaruh, bukan penyakit.** Area terang atau merah menaikkan skor kelas target. Area itu belum tentu merupakan bagian yang sakit.")
b.markdown("**Biru menurunkan skor.** Hanya LIME dan SHAP yang menunjukkan arah ini. Pada Grad-CAM++, area gelap berarti dukungannya kecil atau nol.")
d.markdown("**Skala antar metode berbeda.** Kekuatan warna tidak dapat dibandingkan langsung. Karena itu ketiga metode dinilai dengan ukuran yang sama di halaman evaluasi.")

st.space("small")
tema.subjudul("Kelas mana yang dijelaskan?")
st.html('<div class="ds-tiga" style="grid-template-columns:repeat(2,1fr)"><div><h4>Pada evaluasi angka</h4><p>Target adalah <b>label acuan</b> citra, sama untuk kedua model. Dengan begitu ConvNeXt-Tiny dan ResNet50 menjawab pertanyaan yang identik, walau prediksinya berbeda.</p></div>'
        '<div><h4>Pada galeri dan foto Anda</h4><p>Target adalah <b>kelas yang diprediksi</b> model. Peta menunjukkan alasan model memilih kelas itu, termasuk ketika prediksinya keliru.</p></div></div>')

st.space("small")
tema.subjudul("Protokol evaluasi")
s = data.tabel("xai_subset.csv")
st.html(f'<ol class="ds-langkah"><li><b>Undi citra</b>{angka(citra)} citra uji, {angka(citra // s.kelas.nunique())} per kelas, dipilih sebelum benar atau salahnya prediksi diketahui.</li><li><b>Hitung peta</b>Tiga metode pada dua model, diulang dengan {angka(ulang)} seed. Jumlahnya {angka(c.sah.sum())} peta dan semuanya sah.</li>'
        '<li><b>Ukur kesetiaan</b>10%, 20%, dan 30% piksel teratas dikaburkan, lalu penurunan skornya dibandingkan dengan lima pola acak.</li><li><b>Ukur kestabilan</b>Peta dihitung ulang dengan seed lain dan dengan kecerahan yang digeser 1%.</li>'
        '<li><b>Catat waktu</b>Lama membuat satu peta diukur di GPU yang sama.</li><li><b>Periksa watermark</b>Porsi atribusi di area watermark dihitung pada citra yang memilikinya.</li></ol>')
with st.expander("Lihat citra yang dipakai"):
    tema.tabel(s.rename(columns={"nomor": "Nomor", "kelas": "Kelas", "status_wm": "Status watermark"}), "xai_subset", {"Nomor": tema.bulat})
    st.caption("ID citra tidak ditampilkan. Foto tidak dimuat karena hak tampilnya belum terkonfirmasi.")
tema.bukti(["xai_cakupan.csv", "xai_subset.csv"], "peta per metode dan model")
with st.container(horizontal=True):
    tautan("evaluasi-xai", "Lihat hasil evaluasi")
    tautan("penjelasan-prediksi", "Coba pada foto Anda")
tema.kaki("eksplorasi-xai")
