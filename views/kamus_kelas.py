import pandas as pd
import streamlit as st

from core import data
from core.format import angka
from core.kamus import KAMUS
from core.pengaturan import ARSITEKTUR, PILIHAN
from ui import grafik as g
from ui import tema
from ui.ilustrasi import kelas as gambar
from ui.navigasi import tautan

k = data.kelas()
tema.kepala("kamus-kelas", "Ciri umum setiap kelas, jumlah datanya, dan seberapa baik kedua model mengenalinya.", [(len(k), 0, "", "kelas"), (k.lolos.sum(), 0, "", "citra")])
st.session_state.setdefault("kelas_kamus", 0)
i = st.pills("Pilih kelas", range(len(k)), format_func=lambda n: k.kelas[n], key="kelas_kamus")
i = 0 if i is None else i
b, e = KAMUS[i], k.iloc[i]
kiri, kanan = st.columns([1, 1.35], gap="large")
with kiri:
    st.image(gambar(i), width="stretch", caption="Ilustrasi skematis, bukan foto medis.", alt=f"Ilustrasi skematis {e.kelas}")
with kanan:
    st.markdown(f"### {e.kelas}")
    st.markdown(b["apa"])
    st.markdown("\n".join(f"- {c}" for c in b["ciri"]))
    st.caption("Sumber: " + ", ".join(f"[{n}]({u})" for n, u in b["sumber"]))

st.space("small")
cm, pk = {a: data.matriks(t) for a, t in PILIHAN.items()}, {a: data.per_kelas(t).iloc[i] for a, t in PILIHAN.items()}
c = st.columns(4, gap="medium")
c[0].metric("Citra dipakai", angka(e.lolos), border=True)
c[1].metric("Citra uji", angka(e.test), border=True)
c[2].metric(f"F1 {ARSITEKTUR['CN']}", angka(pk["CN"].f1, 4), border=True)
c[3].metric(f"F1 {ARSITEKTUR['RN']}", angka(pk["RN"].f1, 4), border=True)
st.space("small")
x, y = tema.kolom([1.2, 1], gap="large")
with x:
    st.markdown("#### Kinerja kedua model pada kelas ini")
    g.tampil(g.berpasangan([dict(nama=n, CN=pk["CN"][m], RN=pk["RN"][m]) for n, m in (("Precision", "precision"), ("Recall", "recall"), ("F1", "f1"))], "Nilai pada data uji", tinggi=260), "kamus_kinerja")
    tema.bukti("per_kelas.csv", f"proporsi, n = {angka(e.test)} citra uji kelas ini")
with y:
    st.markdown("#### Sering tertukar dengan")
    baris = []
    for a, m in cm.items():
        s = m[i].copy()
        s[i] = 0
        for j in s.argsort()[::-1][:3]:
            if s[j]:
                baris.append({"Model": ARSITEKTUR[a], "Diprediksi sebagai": k.kelas[int(j)], "Kasus": int(s[j]), "Dari kelas ini": s[j] / m[i].sum()})
    tema.tabel(pd.DataFrame(baris), "tertukar", {"Dari kelas ini": tema.pct(1)}, unduh=False)
    tema.bukti("matriks_konfusi.csv", "citra uji")
tema.peringatan()
tautan("matriks-konfusi", "Lihat matriks konfusi lengkap")
tema.kaki("kamus-kelas")
