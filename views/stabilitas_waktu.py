import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

A, B = narasi.A, narasi.B
x = data.xai()
d = x.set_index(["tag", "metode"])
tema.kepala("stabilitas-waktu", "LIME paling setia, tetapi juga paling mudah berubah saat diulang dan paling lama dihitung.",
            [(d.rho_seed[A, "LIME"], 3, "", "ρ antar-seed LIME, ConvNeXt-Tiny"), (d.detik[A, "LIME"], 2, " detik", "per peta LIME")])
a, b = tema.kolom([1.15, 1], gap="large")
with a:
    tema.subjudul("Seberapa stabil petanya?")
    g.tampil(g.xai_stabil(x), "stabil")
    tema.bukti("xai_ringkasan.csv", f"korelasi peringkat Spearman, n = {angka(x.n_rho_seed.iloc[0])} citra", "Nilai 1 berarti urutan piksel penting sama persis.")
with b:
    tema.subjudul("Dua jenis pengujian")
    st.markdown("**Antar-seed.** Peta dihitung lima kali pada citra yang sama dengan bilangan acak berbeda. Grad-CAM++ dan SHAP Partition tidak memakai pengambilan acak, sehingga nilainya selalu 1.")
    st.markdown("**Kecerahan.** Citra digelapkan atau diterangkan 1%, perubahan yang hampir tidak terlihat mata. Peta yang baik seharusnya hampir tidak berubah.")
    st.markdown(f"Nilai 1 pada kolom pertama belum berarti peta itu benar. Grad-CAM++ stabil sempurna, tetapi fidelity gain-nya pada ConvNeXt-Tiny hanya {angka(d.gain[A, 'Grad-CAM++'], 3, True)}.")
tema.tiga(
    f"Korelasi antar-seed LIME {angka(d.rho_seed[A, 'LIME'], 3)} pada ConvNeXt-Tiny dan {angka(d.rho_seed[B, 'LIME'], 3)} pada ResNet50. Terhadap perubahan kecerahan, urutannya Grad-CAM++ ({angka(d.rho_kecerahan[A, 'Grad-CAM++'], 3)}), SHAP ({angka(d.rho_kecerahan[A, 'SHAP'], 3)}), lalu LIME ({angka(d.rho_kecerahan[A, 'LIME'], 3)}).",
    "Area besar pada peta LIME cenderung bertahan, sedangkan segmen kecil dapat berubah tanda. Sebutkan seed dan jumlah sampelnya setiap kali peta LIME dilaporkan.",
    "Pergeseran kecerahan 1% hanya satu jenis gangguan. Rotasi, kompresi, dan perbedaan kamera belum diuji.")

st.space("small")
tema.subjudul("Berapa lama satu peta dihitung?")
g.tampil(g.xai_waktu(x), "waktu")
tema.bukti("xai_ringkasan.csv", f"detik per peta di {data.ringkasan()['perangkat']}, n = {angka(x.n_detik.iloc[0])} citra", "Sumbu memakai skala logaritmik. Tiap garis berikutnya berarti sepuluh kali lebih lama.")
kali = {t: (d.detik[t, "LIME"] / d.detik[t, "Grad-CAM++"], d.detik[t, "SHAP"] / d.detik[t, "Grad-CAM++"]) for t in (A, B)}
c1, c2 = tema.kolom([1, 1], gap="large")
with c1:
    st.markdown(f"Pada ConvNeXt-Tiny, LIME memerlukan waktu {angka(kali[A][0])} kali Grad-CAM++, dan SHAP {angka(kali[A][1])} kali. Selisih itu muncul karena Grad-CAM++ hanya memerlukan satu kali maju dan mundur, sedangkan LIME dan SHAP menjalankan model ratusan sampai seribu kali.")
    st.markdown("Aplikasi ini berjalan di CPU, sehingga waktunya lebih lama daripada angka di atas. Mode Cepat memakai anggaran lebih kecil agar tetap nyaman, dan hasilnya hanya untuk demonstrasi.")
with c2:
    from core.explain import ANGGARAN

    tema.tabel(pd.DataFrame([{"Pengaturan": n, "Sampel LIME": k["lime_samples"], "Evaluasi SHAP": k["shap_evals"], "Segmen": k["segments"]} for n, k in ANGGARAN.items()]), "anggaran", {k: tema.bulat for k in ("Sampel LIME", "Evaluasi SHAP", "Segmen")}, unduh=False)
    st.caption("Mode Standar sama dengan pengaturan penelitian. Angka evaluasi di halaman ini berasal dari pengaturan itu.")
with st.container(horizontal=True):
    tautan("evaluasi-xai", "Lihat kesetiaan peta")
    tautan("atribusi-watermark", "Lihat atribusi watermark")
tema.kaki("stabilitas-waktu")
