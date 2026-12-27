import streamlit as st

from core import data
from core.format import angka
from core.referensi import RUJUKAN
from ui import tema
from ui.navigasi import tautan

r, k = data.ringkasan(), data.kelas()
n = sum(map(len, RUJUKAN.values()))
tema.kepala("metode-referensi", "Rumus yang dipakai, alasan memilihnya, dan sumber aslinya.", [(9, 0, "", "rumus"), (n, 0, "", "rujukan")])
bagian = st.segmented_control("Bagian", ["Metode", "Referensi"], default="Metode", key="bagian_metode") or "Metode"

if bagian == "Metode":
    kecil = k.loc[k.train.idxmin()]
    RUMUS = [
        ("Bobot kelas", r"w_c=\frac{N}{K\,n_c}", f"N adalah jumlah citra latih, K jumlah kelas, dan n<sub>c</sub> jumlah citra kelas c. Kelas yang jarang mendapat bobot lebih besar. Contohnya {kecil.kelas}: {angka(r['train'])} / (10 × {angka(kecil.train)}) = {angka(kecil.bobot_ce, 4)}."),
        ("Loss pelatihan", r"\mathcal{L}=-\frac{\sum_i w_{y_i}\log p_{i,y_i}}{\sum_i w_{y_i}}", "Cross-entropy berbobot. Kesalahan pada kelas yang jarang dihitung lebih berat."),
        ("Macro-F1", r"F_1^{\text{macro}}=\frac{1}{10}\sum_{c}\frac{2P_cR_c}{P_c+R_c}", "Setiap kelas dihitung sama penting. Ukuran ini dipakai untuk memilih checkpoint karena jumlah data antar kelas timpang."),
        ("Balanced accuracy", r"\text{BA}=\frac{1}{10}\sum_{c}R_c", "Rerata recall semua kelas. Nilainya tidak naik hanya karena kelas terbesar mudah dikenali."),
        ("Interval kepercayaan", r"\Delta^{*}_b=F_1(B;\,G^{*}_b)-F_1(A;\,G^{*}_b),\quad b=1,\dots,2000", "Grup citra diambil ulang dengan pengembalian, lalu kedua model dinilai pada grup yang sama. Persentil 2,5 dan 97,5 menjadi batas interval 95%."),
        ("Fidelity gain", r"\text{gain}=(p_0-p_{\text{peta}})-\frac{1}{5}\sum_{i=1}^{5}(p_0-p_{\text{acak},i})", "Penurunan skor setelah piksel pilihan peta dikaburkan, dikurangi penurunan rata-rata dari lima pilihan acak seluas sama."),
        ("Stabilitas", r"\rho=\text{corr}\big(\text{rank}(M_1),\,\text{rank}(M_2)\big)", "Korelasi Spearman antara dua peta. Nilai 1 berarti urutan piksel penting sama persis."),
        ("Kelebihan atribusi watermark", r"\text{kelebihan}=\frac{\sum_{(i,j)\in W}|M_{ij}|}{\sum_{(i,j)}|M_{ij}|}-\frac{|W|}{224^2}", "Porsi atribusi di area watermark W dikurangi luas areanya. Nilai positif berarti atribusi lebih terpusat di sana."),
        ("Skor energi", r"E(x)=-T\log\sum_{c}e^{z_c/T}", "Dipakai aplikasi untuk mengenali foto yang tidak mirip data latih. Nilai rendah berarti lebih mirip. Ambangnya ditentukan dari data kalibrasi, bukan data uji."),
    ]
    for nama, rumus, teks in RUMUS:
        a, b = st.columns([1.15, 1], gap="large", vertical_alignment="center")
        with a, st.container(border=True):
            st.latex(rumus)
        b.html(f'<div class="ds-jawab"><h3 style="font-size:19px">{nama}</h3><p>{teks}</p></div>')
    st.space("small")
    tema.subjudul("Rangkaian metode")
    st.markdown("Empat belas tahap lengkap, dari sumber data sampai aplikasi, ada di halaman Alur penelitian. Pengaturan pelatihan ada di halaman Konfigurasi.")
    with st.container(horizontal=True):
        tautan("alur-penelitian", "Buka alur penelitian")
        tautan("konfigurasi", "Lihat pengaturan pelatihan")
        tautan("reproduksibilitas", "Lihat cara mengulang")
else:
    cari = st.text_input("Cari judul, penulis, atau topik", placeholder="Misalnya LIME, dermoskopi, atau 2022", key="cari_rujukan").strip().lower()
    ada = 0
    for grup, daftar in RUJUKAN.items():
        cocok = [x for x in daftar if not cari or cari in f"{x.penulis} {x.tahun} {x.judul} {x.tempat} {x.peran}".lower()]
        if not cocok:
            continue
        ada += len(cocok)
        st.subheader(grup, anchor=False)
        for x in cocok:
            st.markdown(f"{x.penulis} ({x.tahun}). [{x.judul}]({x.tautan}). *{x.tempat}*.  \n{x.peran}")
        st.space("small")
    if not ada:
        st.info("Tidak ada rujukan yang cocok. Coba kata kunci lain.", icon=":material/search_off:")
    st.caption("Judul dan tautan sudah dicocokkan dengan halaman sumbernya. Rujukan untuk ciri tiap penyakit ada di Kamus 10 kelas.")
    st.space("small")
    tema.subjudul("Kata kunci untuk mencari rujukan tambahan")
    c = st.columns(3, gap="large")
    c[0].markdown("**Klasifikasi**  \n“skin disease classification” ConvNeXt, “dermoscopic image” transfer learning, “class imbalance” dermatology")
    c[1].markdown("**Explainable AI**  \n“explainable AI” dermatology, “saliency map” faithfulness, deletion insertion metric")
    c[2].markdown("**Keandalan**  \n“shortcut learning” dermatology, “external validation” skin lesion, “out-of-distribution” medical imaging")
tema.kaki("metode-referensi")
