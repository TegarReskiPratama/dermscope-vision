import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka, gabung
from core.pengaturan import METODE
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

A, B = narasi.A, narasi.B
x = data.xai()
d = x.set_index(["tag", "metode"])
r = narasi.xai_ringkas()
setia, cepat = r["fidelity"][A], r["cepat"][A]
tema.kepala("perbandingan-xai", f"{setia} adalah pilihan terbaik untuk menunjukkan piksel yang memengaruhi prediksi. {cepat} terbaik untuk pratinjau cepat.",
            [(setia, 0, "", "paling setia"), (cepat, 0, "", "paling cepat"), ("SHAP", 0, "", "bertanda dan stabil")])
kali = d.detik[A, setia] / d.detik[A, cepat]
st.html(f'<div class="ds-kunci"><h3>Jawaban singkat: {setia}</h3><p>{narasi.xai_terbaik()} SHAP berada di tengah: gain-nya {angka(d.gain[A, "SHAP"], 3, True)} dan {angka(d.gain[B, "SHAP"], 3, True)}, hasilnya tidak berubah saat diulang, dan arah kontribusinya terlihat.</p></div>')

st.space("small")
tema.subjudul("Pilih menurut tujuan")
TUJUAN = {
    "Menjelaskan satu keputusan dengan teliti": (setia, f"Fidelity gain {setia} paling tinggi, {angka(d.gain[A, setia], 3, True)} pada ConvNeXt-Tiny dan {angka(d.gain[B, setia], 3, True)} pada ResNet50. Satu peta memerlukan sekitar {angka(d.detik[A, setia], 1)} detik di GPU penelitian. "
                                                 f"Petanya sedikit berubah saat diulang (ρ {angka(d.rho_seed[A, setia], 2)} dan {angka(d.rho_seed[B, setia], 2)}), jadi pakai seed yang sama dan jangan menafsirkan segmen kecil."),
    "Melihat sekilas area perhatian": (cepat, f"{cepat} selesai dalam sekitar {angka(d.detik[A, cepat], 3)} detik, {angka(kali)} kali lebih cepat daripada {setia}. Petanya paling tahan terhadap perubahan kecerahan (ρ {angka(d.rho_kecerahan[A, cepat], 3)} dan {angka(d.rho_kecerahan[B, cepat], 3)}). "
                                              f"Pada ConvNeXt-Tiny gain-nya hanya {angka(d.gain[A, cepat], 3, True)}, sehingga peta ini tidak cukup sebagai satu-satunya bukti."),
    "Melihat bagian yang mendukung dan menurunkan": ("SHAP", f"SHAP menunjukkan kontribusi positif dan negatif, hasilnya sama ketika diulang, dan cukup tahan terhadap perubahan kecerahan (ρ {angka(d.rho_kecerahan[A, 'SHAP'], 3)} dan {angka(d.rho_kecerahan[B, 'SHAP'], 3)}). "
                                                     f"Gain-nya di bawah {setia}, dan waktunya sekitar {angka(d.detik[A, 'SHAP'], 1)} detik per peta."),
}
pilih = st.radio("Apa yang ingin Anda ketahui?", list(TUJUAN), key="tujuan_xai", horizontal=True)
m, alasan = TUJUAN[pilih]
st.html(f'<div class="ds-kunci"><h3><i class="ds-titik" style="--c:{g.WARNA_XAI[m]}"></i>Pakai {m}</h3><p>{alasan}</p></div>')

st.space("small")
a, b = tema.kolom([1.35, 1], gap="large", vertical_alignment="center")
with a:
    tema.subjudul("Waktu dan kesetiaan dalam satu gambar")
    g.tampil(g.xai_tukar(x), "tukar")
    tema.bukti("xai_ringkasan.csv", f"detik per peta di GPU dan fidelity gain, n = {angka(x.n_gain.iloc[0])} citra", "Bentuk menandai metode. Isi penuh adalah ConvNeXt-Tiny, isi kosong adalah ResNet50.")
with b:
    st.markdown("Tidak ada metode yang menang di semua sisi. Metode di kanan atas lebih setia tetapi lebih lambat, sedangkan metode di kiri bawah cepat tetapi kurang setia.")
    st.markdown("Ketiga ukuran sengaja **tidak digabung menjadi satu skor**. Bobot gabungan akan bergantung pada selera, padahal kebutuhan pembaca, pengembang, dan dosen penguji berbeda.")

st.space("small")
tema.subjudul("Semua ukuran berdampingan")
t = x[["tag", "metode", "gain", "rho_seed", "rho_kecerahan", "detik"]].rename(columns={"tag": "Kode", "metode": "Metode", "gain": "Fidelity gain", "rho_seed": "ρ antar-seed", "rho_kecerahan": "ρ kecerahan", "detik": "Detik per peta"})
tema.tabel(t, "xai_semua", {"Fidelity gain": tema.des(5, True), "ρ antar-seed": tema.des(5), "ρ kecerahan": tema.des(5), "Detik per peta": tema.des(5)})
unggul = {n: (r[k][A], r[k][B]) for n, k in (("Fidelity gain", "fidelity"), ("Tahan perubahan kecerahan", "stabil"), ("Kecepatan", "cepat"))}
tema.tiga(
    f"{gabung(f'{v[0]} unggul pada {n.lower()}' for n, v in unggul.items())}. Pemenangnya sama pada kedua arsitektur." if all(v[0] == v[1] for v in unggul.values()) else "Pemenang tiap ukuran berbeda antar arsitektur.",
    "Untuk laporan ilmiah, LIME memberi bukti terkuat tentang piksel yang benar-benar dipakai model. Grad-CAM++ cocok sebagai langkah pertama, dan SHAP melengkapi dengan arah kontribusi.",
    f"Urutan ini berasal dari {angka(x.n_gain.iloc[0])} citra dan satu checkpoint per arsitektur. Kesetiaan terhadap model tidak sama dengan kecocokan terhadap penilaian dokter, yang belum diuji.")
with st.container(horizontal=True):
    tautan("penjelasan-prediksi", "Bandingkan pada foto Anda")
    tautan("stabilitas-waktu", "Lihat kestabilan dan waktu")
    tautan("temuan", "Baca jawaban penelitian")
tema.kaki("perbandingan-xai")
