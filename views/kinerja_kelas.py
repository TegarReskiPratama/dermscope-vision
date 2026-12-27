import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka, gabung, persen
from core.pengaturan import KELAS, SINGKAT, TAGS
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

UKUR = {"F1": "f1", "Precision": "precision", "Recall": "recall"}
p, k = data.per_kelas(), data.kelas()
a, b = data.per_kelas(narasi.A), data.per_kelas(narasi.B)
atas, bawah = a.loc[a.f1.idxmax()], a.loc[a.f1.idxmin()]
tema.kepala("kinerja-kelas", f"{KELAS[int(atas.class_id)]} paling mudah dikenali, sedangkan {KELAS[int(bawah.class_id)]} paling sulit. Rerata saja tidak memperlihatkan perbedaan ini.",
            [(atas.f1, 3, "", "F1 kelas tertinggi"), (bawah.f1, 3, "", "F1 kelas terendah"), (narasi.unggul()["kelas"], 0, " dari 10", "kelas dimenangkan ConvNeXt-Tiny")])
mode = st.segmented_control("Yang dibandingkan", ["Pilihan validasi", "Semua konfigurasi"], default="Pilihan validasi", key="mode_kelas") or "Pilihan validasi"
ukur = st.segmented_control("Ukuran", list(UKUR), default="F1", key="ukuran_kelas", help="Precision: seberapa sering tebakan kelas itu benar. Recall: berapa banyak citra kelas itu yang ditemukan. F1: gabungan keduanya.") or "F1"
c = UKUR[ukur]
if mode == "Pilihan validasi":
    urut = st.toggle("Urutkan dari selisih terbesar", key="urut_selisih")
    baris = [dict(nama=KELAS[i], CN=a[c][i], RN=b[c][i]) for i in range(10)]
    baris.sort(key=(lambda x: -(x["CN"] - x["RN"])) if urut else (lambda x: -x["CN"]))
    g.tampil(g.berpasangan(baris, f"{ukur} pada data uji", tinggi=560), "kelas_pilihan")
    tema.bukti("per_kelas.csv", f"proporsi pada {angka(a.n.min())} sampai {angka(a.n.max())} citra uji per kelas")
    s = pd.Series([x["CN"] - x["RN"] for x in baris], [x["nama"] for x in baris])
    rn = [KELAS[i] for i in range(10) if b[c][i] >= a[c][i]]
    tema.tiga(
        f"Menurut {ukur if ukur == 'F1' else ukur.lower()}, selisih terbesar ada pada {s.idxmax()}, yaitu {angka(s.max() * 100, 1)} poin untuk ConvNeXt-Tiny." + (f" ResNet50 sama atau lebih tinggi pada {gabung(rn)}." if rn else " ConvNeXt-Tiny lebih tinggi pada semua kelas."),
        "Kelas dengan ciri dan jenis citra yang khas, seperti melanoma, nevus, dan karsinoma sel basal, dikenali lebih baik. Kelas ruam yang mirip satu sama lain lebih sering tertukar.",
        f"Kelas terkecil hanya punya {angka(a.n.min())} citra uji. Beberapa citra saja dapat menggeser nilainya, dan interval per kelas belum dihitung.")
else:
    z = p.pivot(index="class_id", columns="tag", values=c)[TAGS].to_numpy()
    g.tampil(g.panas(z, TAGS, KELAS, "angka", ukur, 560, zmin=0, zmax=1), "kelas_semua")
    tema.bukti("per_kelas.csv", "proporsi per kelas pada delapan konfigurasi")
    rn = p[p.tag == "RN-G1"]
    tema.tiga(
        f"Kolom RN-G1 paling pucat. {KELAS[int(rn.f1.values.argmin())]} hanya mencapai F1 {angka(rn.f1.min(), 3)} di sana, sedangkan pada CN-O2 {angka(a.f1[int(rn.f1.values.argmin())], 3)}.",
        "Kelas yang sulit cenderung sulit pada semua konfigurasi. Jadi penyebabnya lebih mungkin ada pada data dan kemiripan kelas daripada pada satu arsitektur.",
        "Semua konfigurasi memakai citra uji yang sama. Kemiripan pola antar konfigurasi tidak menggantikan pengujian pada dataset lain.")

st.space("small")
x, y = tema.kolom([1.2, 1], gap="large")
with x:
    tema.subjudul("Apakah data yang lebih banyak membantu?")
    g.tampil(g.pencar_kelas(pd.DataFrame({"singkat": SINGKAT, "train": k.train, "CN": a.f1, "RN": b.f1})), "pencar")
    tema.bukti(["per_kelas.csv", "kelas.csv"], "satu titik per kelas dan model")
with y:
    tema.subjudul("Yang terbaca dari grafik")
    rho = pd.Series(k.train.values).corr(a.f1, method="spearman")
    besar, kecil = k.loc[k.train.idxmax()], k.loc[k.train.idxmin()]
    st.markdown(f"Kelas terbesar, {besar.kelas}, punya {angka(besar.train)} citra latih dan F1 {angka(a.f1[int(besar.class_id)], 3)} pada ConvNeXt-Tiny. Kelas terkecil, {kecil.kelas}, punya {angka(kecil.train)} citra latih dan F1 {angka(a.f1[int(kecil.class_id)], 3)}.")
    st.markdown(f"Korelasi peringkat antara jumlah citra latih dan F1 adalah {angka(rho, 2)} untuk 10 kelas. Hubungannya searah, tetapi jumlah data bukan satu-satunya sebab. Jenis citra dan kemiripan antar penyakit juga berpengaruh, dan 10 titik terlalu sedikit untuk kesimpulan kuat.")

st.space("small")
tema.subjudul("Tabel per kelas")
c1, c2 = st.columns([1, 1.6], gap="medium")
tag = c1.selectbox("Konfigurasi", TAGS, index=TAGS.index(narasi.A), key="tag_kelas")
cari = c2.multiselect("Kelas", KELAS, placeholder="Semua kelas", key="cari_kelas")
q = data.per_kelas(tag)
q = q.assign(kelas=[KELAS[i] for i in q.class_id])
q = q[q.kelas.isin(cari)] if cari else q
nama = {"kelas": "Kelas", "n": "Citra uji", "tp": "Benar", "fp": "Salah tebak", "fn": "Terlewat", "precision": "Precision", "recall": "Recall", "f1": "F1"}
tema.tabel(q[list(nama)].rename(columns=nama), f"per_kelas_{tag}", {**{n: tema.bulat for n in ("Citra uji", "Benar", "Salah tebak", "Terlewat")}, **{n: tema.des(4) for n in ("Precision", "Recall", "F1")}}, asli=q)
st.caption("Salah tebak adalah citra kelas lain yang ditebak sebagai kelas ini. Terlewat adalah citra kelas ini yang ditebak sebagai kelas lain.")
with st.container(horizontal=True):
    tautan("matriks-konfusi", "Lihat ke mana kelas tertukar")
    tautan("kamus-kelas", "Baca ciri tiap kelas")
tema.kaki("kinerja-kelas")
