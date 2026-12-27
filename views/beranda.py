import streamlit as st

from core import bobot, data, narasi
from core.format import angka
from ui import grafik as g
from ui import komponen_web as kw
from ui import tema
from ui.navigasi import buka, tautan

tujuan = kw.hero()
r, u, x = data.ringkasan(), narasi.unggul(), data.xai()
klik = kw.angka_utama([
    (r["lolos"], 0, "", "citra kulit lolos pemeriksaan", "Lihat sebarannya", "eksplorasi-dataset"),
    (len(data.kelas()), 0, "", "kelas penyakit dan lesi kulit", "Buka kamus kelas", "kamus-kelas"),
    (data.konfigurasi().kode.nunique(), 0, "", "arsitektur dibandingkan", "Lihat susunannya", "arsitektur"),
    (x.metode.nunique(), 0, "", "metode Explainable AI diukur", "Pahami cara kerjanya", "eksplorasi-xai"),
])
if tujuan or klik:
    buka(tujuan or klik)

st.space("small")
tema.subjudul("Dua temuan utama")
a, b = tema.kolom(2, gap="medium")
with a, st.container(border=True, height="stretch"):
    st.markdown(f"#### {u['model']} mengungguli ResNet50")
    st.markdown(narasi.model_terbaik())
    g.tampil(g.berpasangan([dict(nama=n, CN=u["a"][k], RN=u["b"][k]) for n, k in (("Akurasi", "accuracy"), ("Balanced accuracy", "balanced"), ("Macro-F1", "macro_f1"))], "Nilai pada data uji", tinggi=250), "beranda_model")
    tautan("perbandingan", "Lihat bukti perbandingan model")
with b, st.container(border=True, height="stretch"):
    st.markdown(f"#### {narasi.xai_ringkas()['fidelity']['CN-O2']} paling setia, Grad-CAM++ paling cepat")
    st.markdown(narasi.xai_terbaik())
    g.tampil(g.xai_gain(x), "beranda_xai")
    tautan("perbandingan-xai", "Lihat bukti perbandingan XAI")

st.space("small")
tema.subjudul("Dari piksel ke penjelasan", "Setiap foto melewati empat langkah yang sama, baik di penelitian maupun di aplikasi ini.")
kw.mikro([
    ("224 × 224 × 3", "Citra masuk", "Foto diseragamkan ke RGB 224 piksel dan dinormalisasi."),
    ("7 × 7 fitur", "Pola dikenali", "ConvNeXt-Tiny menghasilkan 768 kanal, ResNet50 menghasilkan 2.048 kanal."),
    ("10 skor", "Probabilitas", "Softmax membagi skor relatif ke 10 kelas dengan jumlah 100%."),
    ("224 × 224 nilai", "Peta penjelasan", "XAI menandai piksel yang menaikkan atau menurunkan skor kelas target."),
])

st.space("small")
tema.subjudul("Coba dengan foto Anda")
k = tema.kolom(3, gap="medium")
for kol, slug, judul, ajakan, isi in zip(k, ("satu-foto", "banyak-foto", "kamera"), ("Unggah satu foto", "Unggah banyak foto", "Pakai kamera"), ("Pilih foto", "Pilih beberapa foto", "Nyalakan kamera"), (
        "Pilih satu foto kulit, periksa mutunya, lalu bandingkan hasil kedua model.",
        "Proses 2 sampai 10 foto dalam satu kali jalan. Status setiap foto terpisah.",
        "Potret langsung dari ponsel atau laptop, tinjau hasilnya, lalu analisis.")):
    with kol, st.container(border=True, height="stretch"):
        st.markdown(f"#### {judul}")
        st.markdown(isi)
        tautan(slug, ajakan)
siap = [bobot.status(a, tunggu=False) for a in ("CN", "RN")]
if any(s.kode == "menunggu" for s in siap):
    tema.warta("<b>Bobot model sedang diunduh.</b> Ini terjadi sekali setelah aplikasi bangun. Halaman foto siap dalam waktu sekitar satu menit.", tenang=True)
elif not all(s.siap for s in siap):
    tema.warta("<b>Bobot model belum dipasang di aplikasi ini.</b> Pemeriksaan foto dan penolakan gambar di luar cakupan sudah berjalan. Nama kelas dan peta penjelasan muncul setelah berkas bobot hasil pelatihan ditambahkan.", tenang=True)
tema.peringatan()
st.caption(f"Seluruh angka berasal dari run {r['run']} dengan seed {r['seed']} dan {angka(r['test'])} citra uji.")
tema.kaki("beranda")
