import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka, gabung, persen
from core.pengaturan import SINGKAT, TAGS
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

d = data.konfigurasi().set_index("tag")
ada = data.ada("roc.csv") and data.ada("kalibrasi.csv")
a, b = d.loc[narasi.A], d.loc[narasi.B]
tema.kepala("roc-kalibrasi", "AUC mengukur seberapa baik model mengurutkan kelas yang benar di atas kelas lain. Kalibrasi mengukur apakah keyakinannya dapat dipercaya.",
            [(a.auc_ovr_macro, 4, "", "macro AUC ConvNeXt-Tiny"), (b.auc_ovr_macro, 4, "", "macro AUC ResNet50")])

tema.subjudul("Macro AUC delapan konfigurasi")
urut = d.loc[TAGS].sort_values("auc_ovr_macro", ascending=False)
c1, c2 = tema.kolom([1.5, 1], gap="large", vertical_alignment="center")
with c1:
    g.tampil(g.titik_baris([dict(nama=t, nilai=r.auc_ovr_macro, warna=g.WARNA_ARCH[t[:2]], simbol="circle" if t[:2] == "CN" else "diamond") for t, r in urut.iterrows()], "Macro AUC one-vs-rest"), "auc_semua")
    tema.bukti("konfigurasi.csv", f"rerata AUC one-vs-rest dari 10 kelas, {angka(a.n)} citra uji", "Lingkaran biru adalah ConvNeXt-Tiny, belah ketupat jingga adalah ResNet50.")
with c2:
    st.markdown(f"**{urut.index[0]}** berada di urutan teratas dengan {angka(urut.auc_ovr_macro.iloc[0], 4)}. Bila satu citra dari suatu kelas dan satu citra dari kelas lain diambil acak, model memberi skor lebih tinggi pada citra dari kelas itu dalam sekitar {persen(urut.auc_ovr_macro.iloc[0], 1)} pasangan.")
    st.markdown(f"Urutan AUC hampir sama dengan urutan macro-F1. AUC tetap tinggi walau macro-F1 hanya {angka(a.macro_f1, 3)}, karena AUC menilai urutan skor dan tidak memeriksa apakah tebakan pertama benar.")

st.space("small")
if ada:
    roc, kal, rp = data.tabel("roc.csv"), data.tabel("kalibrasi.csv"), data.tabel("probabilitas_ringkasan.csv").set_index("tag")
    tersedia = [t for t in TAGS if t in set(roc.tag)]
    tema.subjudul("Kurva ROC dan kalibrasi", "Analisis tambahan. Dihitung dari probabilitas uji yang disimpan saat eksperimen, tanpa mengubah model atau memilih ulang checkpoint.")
    kiri, kanan = tema.kolom(2, gap="large")
    with kiri:
        tag = st.selectbox("Konfigurasi", tersedia, index=tersedia.index(narasi.A) if narasi.A in tersedia else 0, key="tag_roc")
        g.tampil(g.roc(roc, tag), "kurva_roc")
        q = roc[roc.tag == tag].groupby("class_id").auc.first()
        tema.bukti("roc.csv", "satu garis per kelas, one-vs-rest", f"AUC tertinggi {SINGKAT[int(q.idxmax())]} ({angka(q.max(), 4)}) dan terendah {SINGKAT[int(q.idxmin())]} ({angka(q.min(), 4)}).")
    with kanan:
        pilih = st.multiselect("Konfigurasi pada diagram kalibrasi", tersedia, default=[t for t in (narasi.A, narasi.B) if t in tersedia], key="tag_kalibrasi") or tersedia[:1]
        g.tampil(g.reliabilitas(kal, pilih), "kalibrasi")
        tema.bukti("kalibrasi.csv", "10 bin keyakinan Top-1 yang sama lebar", "Titik di bawah garis putus berarti model terlalu yakin.")
    nama = {"auc_macro": "Macro AUC", "ece": "ECE berbobot", "log_loss": "Log loss", "brier": "Brier multikelas", "keyakinan": "Rerata keyakinan", "accuracy": "Akurasi"}
    tema.tabel(rp.loc[tersedia, list(nama)].reset_index().rename(columns={"tag": "Kode", **nama}), "probabilitas", {n: tema.des(4) for n in nama.values()})
    if narasi.A in rp.index and narasi.B in rp.index:
        x, y = rp.loc[narasi.A], rp.loc[narasi.B]
        arah = lambda r: "terlalu yakin" if r.keyakinan > r.accuracy else "kurang yakin"
        tema.tiga(f"ECE {narasi.A} adalah {angka(x.ece, 4)} dan {narasi.B} adalah {angka(y.ece, 4)}. Rerata keyakinannya {persen(x.keyakinan, 1)} dan {persen(y.keyakinan, 1)}, sedangkan akurasinya {persen(x.accuracy, 1)} dan {persen(y.accuracy, 1)}.",
                  f"{'ConvNeXt-Tiny' if x.ece < y.ece else 'ResNet50'} lebih terkalibrasi. {narasi.A} rata-rata {arah(x)} dan {narasi.B} rata-rata {arah(y)}, jadi persentase pada hasil foto tidak boleh dibaca sebagai peluang diagnosis.",
                  "Analisis ini dibuat setelah eksperimen selesai dan tidak dipakai untuk memilih model. Tidak ada penyesuaian suhu yang diterapkan.")
else:
    tema.subjudul("Titik operasi per kelas", "Setiap titik berasal dari keputusan tebakan pertama. Ini bukan kurva ROC, karena satu ambang hanya menghasilkan satu titik per kelas.")
    tag = st.segmented_control("Model", [narasi.A, narasi.B], default=narasi.A, format_func=narasi.nama, key="tag_titik") or narasi.A
    q = data.per_kelas(tag)
    g.tampil(g.titik_operasi(data.per_kelas(), [tag]), "titik_operasi")
    tema.bukti("per_kelas.csv", f"satu titik per kelas, {angka(a.n)} citra uji", "Semakin ke kiri atas, semakin baik.")
    tinggi = q.loc[q.fpr.idxmax()]
    tema.tiga(
        f"Pada {tag}, false positive rate semua kelas berada di bawah {persen(q.fpr.max() + .0005, 1)}. Yang tertinggi adalah {tinggi.kelas} dengan {persen(tinggi.fpr, 2)}, sedangkan recall terendah ada pada {q.kelas[q.recall.idxmin()]} ({persen(q.recall.min(), 1)}).",
        "Model jarang menuduhkan suatu kelas secara keliru, tetapi masih melewatkan cukup banyak citra pada kelas ruam. Inilah sebabnya AUC tinggi dapat berjalan bersama recall yang sedang.",
        "Bentuk kurva di antara titik-titik ini tidak diketahui. Kurva ROC penuh dan kalibrasi hanya dapat dihitung dari probabilitas setiap citra uji.")
    st.space("small")
    tema.subjudul("Apa yang masih diperlukan?")
    x, y = tema.kolom(2, gap="large")
    with x:
        st.markdown("Kurva ROC, diagram kalibrasi, ECE, log loss, dan skor Brier **belum tersedia**. Notebook sudah menyimpan bahannya di folder hasil eksperimen, tetapi berkas itu belum ada di aplikasi ini.")
        st.dataframe(pd.DataFrame({"Berkas yang diperlukan": [f"evaluation/{t}_prob.npz" for t in TAGS], "Status": ["Belum tersedia"] * len(TAGS)}), hide_index=True, width="stretch")
    with y:
        st.markdown("Jalankan perintah ini di folder aplikasi. Hanya ringkasan yang disimpan, bukan probabilitas per citra.")
        st.code("python tools/prepare_assets.py --source <folder hasil eksperimen>", language=None, wrap_lines=True)
        st.html('<ul class="ds-daftar"><li><b>Kurva ROC</b>One-vs-rest untuk 10 kelas beserta AUC tiap kelas.</li><li><b>Diagram kalibrasi</b>Akurasi terhadap keyakinan Top-1 pada 10 bin yang sama lebar.</li>'
                '<li><b>Ukuran ringkas</b>ECE berbobot, log loss, dan skor Brier multikelas.</li></ul>')
with st.container(horizontal=True):
    tautan("kinerja-kelas", "Lihat precision dan recall")
    tautan("artefak-riset", "Lihat berkas yang tersedia")
tema.kaki("roc-kalibrasi")
