import pandas as pd
import streamlit as st

from core import data
from core.format import angka, persen
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

r, k = data.ringkasan(), data.kelas()
keluar = r["duplikat_eksak"] + r["konflik_label"]
tema.kepala("kualitas-data", "Salinan dan label yang bertentangan dikeluarkan, lalu citra yang mirip dijaga tetap berada dalam satu bagian data.",
            [(r["diperiksa"], 0, "", "citra diperiksa"), (keluar, 0, "", "dikeluarkan"), (r["grup"], 0, "", "grup"), (0, 0, "", "irisan antar bagian")])

tema.subjudul("Dari arsip ke data uji")
g.tampil(g.aliran(r), "aliran")
tema.bukti(["kelas.csv", "irisan_split.csv"], "citra")
tema.tiga(
    f"Dari {angka(r['diperiksa'])} citra, {angka(r['duplikat_eksak'])} salinan persis dan {angka(r['konflik_label'])} citra berlabel ganda dikeluarkan. Sisanya {angka(r['lolos'])} citra dibagi menjadi {angka(r['train'])} latih, {angka(r['validasi'])} validasi, dan {angka(r['test'])} uji.",
    "Salinan yang tersebar ke data latih dan uji membuat hasil tampak lebih baik dari kenyataan. Mengeluarkannya lebih dulu membuat angka pada data uji lebih jujur.",
    "Hash hanya menemukan berkas yang sama atau tampilan yang sangat mirip. Kesalahan label dari sumber dataset tidak dapat ditemukan dengan cara ini.")

st.space("small")
a, b = tema.kolom([1.1, 1], gap="large")
with a:
    tema.subjudul("Citra mirip dijaga dalam satu grup")
    st.markdown(f"Setiap citra diberi pHash, yaitu sidik ringkas dari tampilannya. Pasangan dengan jarak Hamming paling besar {r['jarak_hamming']} dianggap kandidat mirip dan digabung menjadi satu grup, "
                f"termasuk ketika labelnya berbeda. Hasilnya {angka(r['pasangan_mirip'])} pasangan kandidat dan {angka(r['grup'])} grup. Grup terbesar berisi {angka(r['grup_terbesar'])} citra.")
    st.markdown("Satu grup selalu masuk ke satu bagian data. Interval kepercayaan di halaman evaluasi juga dihitung per grup, karena citra dalam satu grup tidak saling bebas.")
with b:
    tema.subjudul("Pemeriksaan irisan")
    d = data.tabel("irisan_split.csv")
    nama = {"train": "latih", "validation": "validasi", "test": "uji"}
    st.dataframe(pd.DataFrame({"Pasangan": [f"{nama[x.split_a]} dan {nama[x.split_b]}" for x in d.itertuples()], "ID citra": d.image_id, "SHA-256": d.sha256, "Grup": d.group_id}), hide_index=True, width="stretch")
    tema.bukti("irisan_split.csv", "jumlah irisan", "Nol berarti tidak ada citra, berkas, atau grup yang muncul di dua bagian.")

st.space("small")
tema.subjudul("Pembagian per kelas mendekati 70 / 15 / 15")
t = pd.DataFrame({"Kelas": k.kelas, "Latih": k.train, "Validasi": k.validasi, "Uji": k.test, "Porsi latih": k.train / k.lolos, "Porsi validasi": k.validasi / k.lolos, "Porsi uji": k.test / k.lolos})
tema.tabel(t, "pembagian", {**{n: tema.bulat for n in ("Latih", "Validasi", "Uji")}, **{n: tema.pct() for n in ("Porsi latih", "Porsi validasi", "Porsi uji")}})
tema.bukti("kelas.csv", "citra dan proporsi")

st.space("small")
tema.subjudul("Yang belum dapat dipastikan")
c = st.columns(3, gap="medium")
for kol, j, s in zip(c, ("Pasien yang sama", "Jenis kamera", "Mutu label"), (
        "Dataset tidak menyediakan ID pasien. Dua foto pasien yang sama dengan pose berbeda masih mungkin berada di bagian yang berbeda.",
        f"Modalitas terverifikasi pada data uji {angka(r['modalitas_terverifikasi_test'])} dari {angka(r['test'])}. Kelompok klinis dan dermoskopi hanya diperkirakan dari label, sehingga bercampur dengan pengaruh kelas.",
        f"{persen(r['konflik_label'] / r['diperiksa'], 2)} citra pada arsip punya label bertentangan dan sudah dikeluarkan. Label yang salah tanpa salinan pembanding tidak terdeteksi.")):
    with kol, st.container(border=True, height="stretch"):
        st.markdown(f"**{j}**  \n{s}")
tautan("keterbatasan", "Baca semua keterbatasan penelitian")
tema.kaki("kualitas-data")
