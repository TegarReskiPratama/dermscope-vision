import numpy as np
import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka, gabung, persen
from core.pengaturan import KELAS, SINGKAT, TAGS
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

ma, mb = data.matriks(narasi.A), data.matriks(narasi.B)
salah = {narasi.A: int(ma.sum() - ma.trace()), narasi.B: int(mb.sum() - mb.trace())}
tema.kepala("analisis-kesalahan", "Kesalahan tidak tersebar acak. Sebagian besar terjadi di antara kelas yang tampilannya memang mirip.",
            [(salah[narasi.A], 0, "", "citra salah pada ConvNeXt-Tiny"), (salah[narasi.B], 0, "", "citra salah pada ResNet50")])
c1, c2 = st.columns([1.2, 1], gap="medium")
tag = c1.segmented_control("Model", [narasi.A, narasi.B], default=narasi.A, format_func=narasi.nama, key="tag_salah") or narasi.A
banyak = c2.segmented_control("Jumlah pasangan", [5, 10, 15], default=10, key="banyak_salah") or 10
m = data.matriks(tag)
total = int(m.sum() - m.trace())

tema.subjudul("Pasangan yang paling sering tertukar")
s = data.salah_terbanyak(tag, banyak)
g.tampil(g.batang_salah([dict(nama=f"{SINGKAT[r.aktual_id]} → {SINGKAT[r.prediksi_id]}", jumlah=r.jumlah, porsi=r.proporsi_kelas) for r in s.itertuples()], g.WARNA_ARCH[tag[:2]]), "pasangan_salah")
tema.bukti("matriks_konfusi.csv", "jumlah citra, dengan proporsi terhadap kelas aktual di dalam kurung", "Kelas di kiri panah adalah kelas sebenarnya.")
porsi = s.jumlah.sum() / total
tema.tiga(f"{banyak} pasangan ini memuat {angka(s.jumlah.sum())} dari {angka(total)} kesalahan, atau {persen(porsi, 1)}. Padahal ada 90 pasangan yang mungkin.",
          "Perbaikan pada beberapa pasangan saja akan lebih berdampak daripada perbaikan merata. BCC dengan BKL dan Eczema dengan Psoriasis layak didahulukan.",
          "Label dataset berasal dari nama folder. Sebagian kesalahan bisa jadi berasal dari label yang keliru, bukan dari model.")

st.space("small")
tema.subjudul("Model hampir tidak pernah tertukar antar jenis citra")
derm = [i for i, p in enumerate(data.kelas().proksi_modalitas) if p == "dermoskopi"]
kl = [i for i in range(10) if i not in derm]


def pecah(m: np.ndarray) -> dict:
    lepas = m - np.diag(m.diagonal())
    return {"Sesama kelas dermoskopi": int(lepas[np.ix_(derm, derm)].sum()), "Sesama kelas klinis": int(lepas[np.ix_(kl, kl)].sum()), "Dermoskopi dengan klinis": int(lepas[np.ix_(derm, kl)].sum() + lepas[np.ix_(kl, derm)].sum())}


pa, pb = pecah(ma), pecah(mb)
x, y = tema.kolom([1.25, 1], gap="large", vertical_alignment="center")
with x:
    g.tampil(g.berpasangan([dict(nama=n, CN=pa[n] / salah[narasi.A], RN=pb[n] / salah[narasi.B]) for n in pa], "Porsi dari seluruh kesalahan", rentang=[-.13, .88]), "kelompok_salah")
    tema.bukti(["matriks_konfusi.csv", "kelas.csv"], "porsi kesalahan tiap model", f"Kelas dermoskopi adalah {gabung(SINGKAT[i] for i in derm)}.")
with y:
    st.markdown(f"Hanya {angka(pa['Dermoskopi dengan klinis'])} kesalahan ConvNeXt-Tiny ({persen(pa['Dermoskopi dengan klinis'] / salah[narasi.A], 1)}) dan {angka(pb['Dermoskopi dengan klinis'])} kesalahan ResNet50 ({persen(pb['Dermoskopi dengan klinis'] / salah[narasi.B], 1)}) melintasi dua kelompok itu.")
    st.markdown("Pada dataset ini empat kelas seluruhnya berasal dari citra dermoskopi dan enam kelas lain dari foto klinis. Model dapat memanfaatkan jenis citra untuk mempersempit pilihan. Pada foto baru yang jenisnya tidak lazim, keuntungan itu bisa hilang.")
    st.caption("Pengelompokan memakai proksi label. Dataset tidak menyertakan metadata jenis citra, jadi pengaruh murninya tidak dapat dipisahkan.")

st.space("small")
tema.subjudul("Kesalahan yang perlu diwaspadai", "Melanoma dan karsinoma sel basal adalah kanker kulit, sehingga citra yang terlewat pada kedua kelas ini lebih merugikan daripada kekeliruan biasa.")
baris = []
for n, mm in ((narasi.A, ma), (narasi.B, mb)):
    for i in (KELAS.index("Melanoma"), KELAS.index("Basal Cell Carcinoma")):
        l = mm[i].copy()
        l[i] = 0
        jinak = [KELAS.index("Melanocytic Nevi"), KELAS.index("Benign Keratosis-like Lesions")]
        baris.append({"Model": narasi.nama(n), "Kelas sebenarnya": KELAS[i], "Citra uji": int(mm[i].sum()), "Terlewat": int(l.sum()), "Porsi terlewat": l.sum() / mm[i].sum(), "Ditebak nevus atau BKL": int(l[jinak].sum()), "Ditebak paling sering": f"{SINGKAT[int(l.argmax())]} ({int(l.max())})"})
t = pd.DataFrame(baris)
tema.tabel(t, "kesalahan_kanker", {"Citra uji": tema.bulat, "Terlewat": tema.bulat, "Porsi terlewat": tema.pct(1), "Ditebak nevus atau BKL": tema.bulat})
mel = t[t["Kelas sebenarnya"] == "Melanoma"].set_index("Model")
st.markdown(f"ConvNeXt-Tiny melewatkan {angka(mel.Terlewat.iloc[0])} dari {angka(mel['Citra uji'].iloc[0])} melanoma, sedangkan ResNet50 melewatkan {angka(mel.Terlewat.iloc[1])}. Angka ini cukup besar untuk menunjukkan bahwa aplikasi tidak boleh dipakai untuk menunda pemeriksaan dokter.")

st.space("small")
tema.subjudul("Jawaban benar sering ada di tiga tebakan teratas")
d = data.konfigurasi().set_index("tag")
a, b = d.loc[narasi.A], d.loc[narasi.B]
st.markdown(f"Top-3 accuracy mencapai {persen(a.top3, 1)} pada ConvNeXt-Tiny dan {persen(b.top3, 1)} pada ResNet50. Artinya {persen((a.top3 - a.accuracy) / (1 - a.accuracy), 0)} kesalahan ConvNeXt-Tiny dan {persen((b.top3 - b.accuracy) / (1 - b.accuracy), 0)} kesalahan ResNet50 "
            "masih memuat kelas yang benar di urutan kedua atau ketiga. Karena itu aplikasi selalu menampilkan tiga kelas teratas, bukan satu jawaban saja.")
st.caption("Contoh foto yang salah tidak ditampilkan karena hak tampil citra dataset belum terkonfirmasi. Empat keputusan yang tercatat di notebook dibahas di Galeri keputusan.")
with st.container(horizontal=True):
    tautan("matriks-konfusi", "Buka matriks lengkap")
    tautan("galeri-keputusan", "Lihat empat contoh keputusan")
    tautan("sensitivitas-watermark", "Periksa pengaruh watermark")
tema.kaki("analisis-kesalahan")
