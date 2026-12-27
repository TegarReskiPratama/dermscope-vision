import streamlit as st

from core import data
from core.format import angka
from core.pengaturan import JUDUL, KELAS, NAMA, TAGLINE
from ui import tema
from ui.navigasi import GRUP, SEMUA, tautan

r = data.ringkasan()
tema.kepala("tentang", JUDUL + ".")
a, b = st.columns([1.25, 1], gap="large")
with a:
    tema.subjudul("Penelitian ini")
    st.markdown(f"Penelitian ini membandingkan ConvNeXt-Tiny dan ResNet50 untuk mengenali {len(KELAS)} kelas penyakit dan lesi kulit dari foto. Keduanya dilatih dengan data, augmentasi, dan aturan yang sama pada {angka(r['lolos'])} citra. "
                "Tiga metode Explainable AI, yaitu Grad-CAM++, LIME, dan SHAP, kemudian diukur untuk mengetahui metode mana yang paling setia menunjukkan alasan model.")
    st.markdown("Pengaruh watermark juga diperiksa, karena tulisan pada foto dapat menjadi jalan pintas yang membuat model tampak pintar tanpa benar-benar mengenali penyakitnya.")
    st.markdown("**Konteks.** Ujian Akhir Praktikum Machine Learning, Informatika, Universitas Muhammadiyah Malang.")
with b:
    tema.subjudul("Aplikasi ini")
    st.markdown(f"**{NAMA}** ({TAGLINE}) menampilkan seluruh hasil penelitian dan menjalankan kedua modelnya pada foto baru. Isinya {len(SEMUA)} halaman dalam {len(GRUP)} kelompok.")
    st.html('<ul class="ds-daftar"><li><b>Untuk pembaca umum</b>Ringkasan, kamus kelas, dan analisis foto.</li><li><b>Untuk penguji dan peneliti</b>Data, interval, batas kesimpulan, dan berkas unduhan.</li><li><b>Untuk pengembang</b>Kode, pengujian, dan panduan deployment di dalam paket proyek.</li></ul>')

st.space("small")
tema.subjudul("10 kelas yang dikenali")
k = data.kelas()
kiri, kanan = st.columns(2, gap="large")
for kol, bagian, nama in ((kiri, k[k.proksi_modalitas == "dermoskopi"], "Umumnya citra dermoskopi"), (kanan, k[k.proksi_modalitas == "klinis"], "Umumnya foto klinis")):
    with kol:
        st.markdown(f"**{nama}**\n" + "\n".join(f"- {x.kelas}, {angka(x.lolos)} citra" for x in bagian.itertuples()))
st.caption("Jenis citra diperkirakan dari label karena dataset tidak menyertakan metadata.")

st.space("small")
tema.subjudul("Yang bisa dan tidak bisa dilakukan")
c1, c2 = st.columns(2, gap="large")
c1.markdown("**Bisa**\n- Memberi skor 10 kelas untuk satu foto, banyak foto, atau foto kamera\n- Membandingkan dua model pada foto yang sama\n- Menunjukkan bagian foto yang memengaruhi skor\n- Menolak banyak gambar yang bukan foto kulit\n- Mengukur bercak dengan benda acuan dan mencatat perubahannya")
c2.markdown("**Tidak bisa**\n- Memberi diagnosis, tingkat keparahan, atau saran obat\n- Menyatakan kulit sehat\n- Mengenali penyakit di luar 10 kelas\n- Menjamin semua gambar di luar cakupan ditolak\n- Menggantikan pemeriksaan dokter")
tema.peringatan()

st.space("small")
tema.subjudul("Teknologi dan lisensi")
c1, c2 = st.columns(2, gap="large")
c1.markdown("- **Aplikasi**: Python 3.12 dan Streamlit\n- **Model**: PyTorch dan torchvision, dijalankan di CPU\n- **Penjelasan**: Grad-CAM++ buatan sendiri, pustaka LIME dan SHAP\n- **Grafik**: Plotly\n- **Animasi 3D**: Three.js dengan pemandangan buatan sendiri\n- **Laporan**: ReportLab")
c2.markdown("- **Logo, ilustrasi, dan animasi** dibuat khusus untuk aplikasi ini\n- **Huruf**: Plus Jakarta Sans dan JetBrains Mono, SIL Open Font License\n- **Three.js**: lisensi MIT\n- **Foto contoh**: SCIN dan Open Images, dengan atribusi di halaman Satu foto\n- **Dataset penelitian**: foto aslinya tidak dimuat di aplikasi ini")
st.caption(f"{NAMA} dalam aplikasi ini adalah nama proyek akademik dan tidak berafiliasi dengan aplikasi atau perusahaan lain yang memakai nama serupa.")
with st.container(horizontal=True):
    tautan("temuan", "Baca temuan")
    tautan("privasi-panduan", "Privasi dan panduan foto")
    tautan("satu-foto", "Coba analisis foto")
tema.kaki("tentang")
