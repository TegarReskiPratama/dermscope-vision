import streamlit as st

from core import data, narasi
from core.domain_check import info_gerbang
from core.format import angka, persen
from ui import tema
from ui.navigasi import tautan

r, x, luar = data.ringkasan(), data.xai(), narasi.luar()
w, k, body = r["watermark"], data.kelas(), info_gerbang()["uji"]["per_sumber"]["body"]
tema.kepala("keterbatasan", "Bagian ini menjelaskan apa yang belum diketahui, supaya hasil penelitian tidak dibaca lebih jauh daripada buktinya.")
tema.peringatan()
st.space("small")
KELOMPOK = {
    "Data": [
        ("Satu sumber dataset", "Data latih, validasi, dan uji berasal dari kumpulan Kaggle yang sama. " + ("Kinerja pada klinik dan populasi lain baru diperiksa dalam jumlah kecil." if luar else "Kinerja pada kamera, klinik, atau populasi lain belum diukur.")),
        ("Label dari nama folder", f"Label tidak diperiksa ulang oleh dokter. {angka(r['konflik_label'])} citra dengan label bertentangan sudah dikeluarkan, tetapi label keliru tanpa pembanding tidak terdeteksi."),
        ("Tidak ada ID pasien", "Foto berbeda dari pasien yang sama masih mungkin berada di data latih dan data uji. Pengelompokan hanya memakai kemiripan tampilan."),
        ("Kelas tidak seimbang", f"Data latih berkisar dari {angka(k.train.min())} sampai {angka(k.train.max())} citra per kelas. Bobot loss membantu, tetapi kelas kecil tetap lebih sulit."),
        ("Jenis citra terikat pada kelas", "Empat kelas berisi dermoskopi dan enam kelas berisi foto klinis. Model dapat memanfaatkan jenis citra, bukan hanya ciri penyakitnya."),
        ("Tipe kulit tidak tercatat", "Dataset tidak menyertakan tipe kulit, sehingga keadilan model antar warna kulit belum dapat diperiksa."),
    ],
    "Model": [
        ("Satu seed", "Setiap konfigurasi dilatih satu kali. Interval kepercayaan mencakup variasi citra uji, bukan variasi antar pelatihan."),
        ("Dua arsitektur berukuran serupa", "Kesimpulan hanya berlaku untuk ConvNeXt-Tiny dan ResNet50 dengan bobot awal ImageNet, bukan untuk seluruh keluarga arsitektur."),
        ("Fine-tuning sebagian", "Hanya tahap terakhir backbone yang dibuka. Pelatihan seluruh lapisan mungkin memberi hasil berbeda."),
        ("Skor bukan peluang diagnosis", "Softmax selalu membagi 100% ke 10 kelas, termasuk ketika foto tidak sesuai dengan kelas mana pun. " + ("Kalibrasinya ada di halaman ROC dan kalibrasi." if data.ada("kalibrasi.csv") else "Kalibrasinya belum dihitung.")),
    ],
    "Watermark": [
        ("Detektor belum divalidasi", f"Label manusia yang jelas berjumlah {angka(w['label_jelas'])} dari {angka(w['panel_label'])} sampel. Precision, recall, dan IoU detektor tetap NA."),
        ("Sampel percobaan kecil", "Percobaan menutup watermark memakai 60 citra dan percobaan menambah watermark memakai 100 citra."),
        ("Penutupan bisa mengenai lesi", "Area watermark kadang menutupi kulit yang sakit. Sebagian perubahan skor dapat berasal dari situ."),
    ],
    "Explainable AI": [
        ("Subset kecil", f"Evaluasi memakai {angka(x.n_gain.iloc[0])} citra, dua per kelas, tanpa interval kepercayaan. Urutan metode dapat berubah pada sampel lain."),
        ("Setia pada model, belum tentu benar", "Fidelity menilai apakah peta sesuai dengan cara kerja model. Kecocokan dengan penilaian dokter belum diuji."),
        ("Atribusi watermark hanya 9 citra", "Hasilnya cukup untuk memberi peringatan, tetapi terlalu sedikit untuk membandingkan metode."),
    ],
    "Aplikasi": [
        *([("Sering keliru pada foto ponsel", f"{narasi.kalimat_ponsel(luar)} {narasi.kalimat_dermoskopi(luar)} Skor yang tinggi tidak menjamin jawabannya benar.")] if luar else []),
        ("Tidak mengenal kulit sehat", "Kelas kulit sehat tidak ada. Foto kulit tanpa keluhan tetap dapat menghasilkan nama penyakit."),
        ("Penyakit di luar 10 kelas", "Penyakit kulit lain dapat dipaksa masuk ke salah satu dari 10 kelas bila lolos penyaring."),
        ("Penyaring tidak sempurna", f"Pada pengujian, {angka(body['diterima'])} dari {angka(body['n'])} foto bagian tubuh tanpa keluhan masih diterima ({persen(body['proporsi_diterima'], 1)}). Penolakan 100% tidak dijamin."),
        ("Ukuran dan jurnal bukan alat medis", "Ketelitian pengukuran bergantung pada letak benda acuan dan sudut foto. Perubahan ukuran kecil bisa berasal dari cara memotret."),
    ],
}
for nama, isi in KELOMPOK.items():
    a, b = st.columns([1, 3.2], gap="large")
    a.subheader(nama, anchor=False)
    b.html('<ul class="ds-daftar">' + "".join(f"<li><b>{j}</b>{t}</li>" for j, t in isi) + "</ul>")
    st.space("small")
tema.subjudul("Kesimpulan yang tidak boleh ditarik")
tema.warta("Hasil ini <b>tidak</b> menunjukkan bahwa aplikasi dapat mendiagnosis pasien, setara dengan dokter, aman untuk skrining melanoma, atau bekerja sama baiknya pada semua warna kulit. Belum ada validasi klinis.")
st.space("small")
tema.subjudul("Langkah penelitian berikutnya")
st.html('<ol class="ds-langkah"><li><b>Uji eksternal</b>Uji kedua model pada dataset dari sumber lain tanpa mengubah checkpoint.</li><li><b>Beberapa seed</b>Ulangi pelatihan dengan tiga sampai lima seed dan laporkan variasinya.</li>'
        '<li><b>Anotasi watermark</b>Lengkapi label manusia pada panel sampel supaya detektor dan guard dapat dinilai.</li><li><b>XAI yang lebih luas</b>Tambah jumlah citra, hitung interval, dan libatkan penilaian dokter kulit.</li></ol>')
with st.container(horizontal=True):
    tautan("uji-eksternal", "Lihat protokol uji eksternal")
    tautan("temuan", "Kembali ke temuan")
tema.kaki("keterbatasan")
