import streamlit as st

from core import data
from core.format import angka, persen
from ui import grafik as g
from ui import komponen_web as kw
from ui import tema
from ui.ilustrasi import penampang

k, r = data.kelas(), data.ringkasan()
besar, kecil = k.loc[k.lolos.idxmax()], k.loc[k.lolos.idxmin()]
tema.kepala("eksplorasi-dataset", "Dataset publik dengan 10 kelas, gabungan foto klinis dan citra dermoskopi. Jumlahnya tidak seimbang antar kelas.",
            [(r["lolos"], 0, "", "citra dipakai"), (len(k), 0, "", "kelas"), (besar.lolos / kecil.lolos, 1, " : 1", "kelas terbesar banding terkecil")])

a, b = tema.kolom([1, 1.1], gap="large", vertical_alignment="center")
with a:
    tema.subjudul("Dua jenis citra dalam satu dataset")
    klinis, derm = k[k.proksi_modalitas == "klinis"], k[k.proksi_modalitas == "dermoskopi"]
    st.markdown("Sebagian citra diambil dengan kamera biasa, sebagian lagi dengan dermoskop yang memakai lensa dan cahaya khusus. Keduanya bercampur dalam 10 folder kelas.")
    st.markdown(f"Berdasarkan label, {len(klinis)} kelas berisi {angka(klinis.lolos.sum())} citra yang kemungkinan foto klinis, dan {len(derm)} kelas berisi {angka(derm.lolos.sum())} citra yang kemungkinan dermoskopi. "
                f"Pembagian ini hanya perkiraan. Modalitas yang benar-benar terverifikasi pada data uji adalah {angka(r['modalitas_terverifikasi_test'])} dari {angka(r['test'])} citra.")
    st.link_button("Buka sumber dataset di Kaggle", r["sumber_dataset"], icon=":material/open_in_new:")
with b:
    nama, html, css = penampang(kw.kurangi())
    kw.buat(nama, html, css)(key="penampang_dataset")

st.space("small")
tema.subjudul("Sebaran citra per kelas")
kol = {"Semua yang dipakai": "lolos", "Latih": "train", "Validasi": "validasi", "Uji": "test", "Sebelum dibersihkan": "arsip"}
c1, c2 = st.columns([1.3, 1], gap="medium")
bagian = c1.pills("Bagian data", list(kol), default="Semua yang dipakai", key="bagian_data", width="stretch") or "Semua yang dipakai"
sorot = c2.selectbox("Sorot kelas", k.kelas, index=None, placeholder="Semua kelas", key="sorot_kelas")
kolom = kol[bagian]
g.tampil(g.distribusi(k, kolom, None if sorot is None else int(k.index[k.kelas == sorot][0])), "distribusi")
tema.bukti("kelas.csv", "citra")
b2, k2 = k.loc[k[kolom].idxmax()], k.loc[k[kolom].idxmin()]
s = "" if sorot is None else (lambda q: f" <b>{sorot}</b> menyumbang {angka(q[kolom])} citra, atau {persen(q[kolom] / k[kolom].sum(), 1)}.")(k[k.kelas == sorot].iloc[0])
tema.tiga(
    f"{b2.kelas} memuat {angka(b2[kolom])} citra, sedangkan {k2.kelas} hanya {angka(k2[kolom])}. Kelas terbesar {angka(b2[kolom] / k2[kolom], 1)} kali lebih banyak.{s}",
    "Model yang hanya mengejar akurasi bisa terlihat baik dengan mengutamakan kelas besar. Karena itu penelitian memakai macro-F1, yang memberi bobot sama untuk setiap kelas, dan bobot loss per kelas.",
    "Sebaran ini mengikuti sumber dataset, bukan frekuensi penyakit di masyarakat. Asal foto, usia, dan warna kulit pasien tidak tersedia.")

st.space("small")
tema.subjudul("Bobot loss untuk kelas kecil", "Setiap kelas mendapat bobot N / (10 × jumlah citra latih kelas tersebut). Kesalahan pada kelas kecil dihukum lebih besar saat pelatihan.")
g.tampil(g.bobot_kelas(k), "bobot_kelas")
tema.bukti("kelas.csv", "bobot tanpa satuan, dihitung dari data latih")
with st.expander("Lihat tabel lengkap"):
    nama = {"class_id": "ID", "kelas": "Kelas", "arsip": "Arsip", "lolos": "Dipakai", "train": "Latih", "validasi": "Validasi", "test": "Uji", "bobot_ce": "Bobot loss", "proksi_modalitas": "Perkiraan modalitas"}
    tema.tabel(k[list(nama)].rename(columns=nama), "kelas", {**{n: tema.bulat for n in ("Arsip", "Dipakai", "Latih", "Validasi", "Uji")}, "Bobot loss": tema.des(4)}, asli=k[list(nama)])
tema.kaki("eksplorasi-dataset")
