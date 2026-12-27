import streamlit as st

from core import data, narasi
from core.format import angka, gabung, persen
from core.pengaturan import ARSITEKTUR, METODE
from ui import grafik as g
from ui import komponen_web as kw
from ui import tema
from ui.ilustrasi import fidelity
from ui.navigasi import tautan

x, f, r = data.xai(), data.tabel("xai_fraksi.csv"), narasi.xai_ringkas()
d = x.set_index(["tag", "metode"])
juara = r["fidelity"][narasi.A]
tema.kepala("evaluasi-xai", f"{juara} paling setia pada kedua model. Piksel yang ditunjuknya paling banyak menurunkan skor ketika dikaburkan.",
            [(f"{angka(d.gain[narasi.A, juara], 3, True)}", 0, "", f"gain {juara} pada ConvNeXt-Tiny"), (f"{angka(d.gain[narasi.B, juara], 3, True)}", 0, "", f"gain {juara} pada ResNet50")])
tema.subjudul("Bagaimana kesetiaan diukur?", "Fidelity gain adalah penurunan skor ketika piksel terpenting menurut peta dikaburkan, dikurangi penurunan rata-rata ketika piksel acak seluas sama dikaburkan.")
kw.buat(*fidelity())(key="ilustrasi_fidelity")
st.latex(r"\text{gain}=\big(p_0-p_{\text{peta}}\big)-\frac{1}{5}\sum_{i=1}^{5}\big(p_0-p_{\text{acak},i}\big)")
st.caption("Nilai 0 berarti peta tidak lebih baik daripada pilihan acak. Nilai negatif berarti lebih buruk. Ukuran ini menilai kesetiaan peta terhadap model, bukan ketepatan diagnosis.")

st.space("small")
tema.subjudul("Rerata fidelity gain")
a, b = st.columns(2, gap="medium")
model = a.pills("Model", [narasi.A, narasi.B], default=[narasi.A, narasi.B], selection_mode="multi", format_func=narasi.nama, key="xai_model") or [narasi.A, narasi.B]
metode = b.pills("Metode", METODE, default=METODE, selection_mode="multi", key="xai_metode") or METODE
q = x[x.tag.isin(model) & x.metode.isin(metode)]
g.tampil(g.xai_gain(q), "gain")
tema.bukti("xai_ringkasan.csv", f"penurunan probabilitas (skala 0 sampai 1), rerata {angka(x.n_gain.iloc[0])} citra dan tiga fraksi")

st.space("small")
tema.subjudul("Apakah hasilnya sama untuk luas area yang berbeda?")
for kol, t in zip(tema.kolom(len(model), gap="large"), model):
    with kol:
        st.markdown(f"**{narasi.nama(t)}**")
        g.tampil(g.xai_fraksi(f[f.metode.isin(metode)], t), f"fraksi_{t}")
n = f.groupby("fraksi").n.first()
tema.bukti("xai_fraksi.csv", f"fidelity gain per fraksi, n = {gabung(f'{angka(v)} citra pada {persen(k, 0)}' for k, v in n.items())}", "Satu citra tidak memiliki cukup piksel pendukung pada fraksi 30%.")
cam = f[(f.tag == narasi.A) & (f.metode == "Grad-CAM++")].sort_values("fraksi").gain.tolist()
urut = {t: x[x.tag == t].sort_values("gain", ascending=False).metode.tolist() for t in (narasi.A, narasi.B)}
tema.tiga(
    f"{juara} tertinggi pada kedua model, {angka(d.gain[narasi.A, juara], 3, True)} dan {angka(d.gain[narasi.B, juara], 3, True)}. Urutan lengkapnya {' > '.join(urut[narasi.A])}" + (", sama pada kedua model." if urut[narasi.A] == urut[narasi.B] else f" pada ConvNeXt-Tiny dan {' > '.join(urut[narasi.B])} pada ResNet50."),
    f"Grad-CAM++ pada ConvNeXt-Tiny hampir tidak lebih baik daripada piksel acak. Gain-nya {gabung(angka(v, 3, True) for v in cam)} untuk 10%, 20%, dan 30% piksel. Pada ResNet50 metode yang sama masih berguna, {angka(d.gain[narasi.B, 'Grad-CAM++'], 3, True)}.",
    f"Subset ini hanya {angka(x.n_gain.iloc[0])} citra, dua per kelas, dan interval kepercayaannya belum dihitung. Mengaburkan piksel juga menghasilkan gambar yang tidak wajar bagi model.")
with st.expander("Lihat angka lengkap"):
    t = f.rename(columns={"tag": "Kode", "metode": "Metode", "fraksi": "Fraksi piksel", "gain": "Fidelity gain", "n": "Citra"})
    tema.tabel(t, "xai_fraksi", {"Fraksi piksel": tema.pct(0), "Fidelity gain": tema.des(5, True), "Citra": tema.bulat})
    st.caption(f"Rerata per kelas dan per fraksi tersedia di keluaran notebook, tetapi tidak dicetak. {ARSITEKTUR['CN']} dan {ARSITEKTUR['RN']} memakai citra dan seed yang sama.")
with st.container(horizontal=True):
    tautan("perbandingan-xai", "Lihat metode untuk tiap tujuan")
    tautan("stabilitas-waktu", "Lihat kestabilan dan waktu")
tema.kaki("evaluasi-xai")
