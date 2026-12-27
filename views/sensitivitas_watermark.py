import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka, gabung, persen, pp, selang
from core.pengaturan import ARSITEKTUR, SINGKAT, TAGS
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

w = data.ringkasan()["watermark"]
s = data.tabel("akurasi_status.csv").set_index("status")
iv, ef = data.tabel("intervensi.csv"), data.tabel("efek_guard.csv")
tema.kepala("sensitivitas-watermark", "Seberapa jauh prediksi berubah ketika tulisan watermark ditutup atau ditambahkan?",
            [(int(s.n["terdeteksi"]), 0, "", "citra uji dengan watermark terdeteksi"), (len(iv.jenis.unique()), 0, "", "jenis percobaan")])
tema.warta(f"<b>Eksploratif.</b> Detektor watermark belum divalidasi manusia. Precision, recall, dan IoU-nya masih NA karena label yang jelas berjumlah {angka(w['label_jelas'])} dari {angka(w['panel_label'])} sampel.", tenang=True)
st.space("small")

tema.subjudul("Akurasi menurut status watermark")
c1, c2 = tema.kolom([1.3, 1], gap="large", vertical_alignment="center")
with c1:
    nama = {"terdeteksi": "Terdeteksi", "tidak terdeteksi": "Tidak terdeteksi", "meragukan": "Meragukan"}
    g.tampil(g.berpasangan([dict(nama=f"{n} (n\u00a0=\u00a0{angka(s.n[k])})", CN=s.loc[k, narasi.A], RN=s.loc[k, narasi.B]) for k, n in nama.items()], "Akurasi pada data uji"), "akurasi_status")
    tema.bukti("akurasi_status.csv", "proporsi citra uji yang benar", "Checkpoint CN-O2 dan RN-O2, keduanya tanpa guard.")
with c2:
    st.markdown(f"Akurasi ConvNeXt-Tiny lebih rendah pada citra ber-watermark, {persen(s.loc['terdeteksi', narasi.A], 1)} dibanding {persen(s.loc['tidak terdeteksi', narasi.A], 1)}. Sekilas watermark tampak mengganggu.")
    kosong = [SINGKAT[i] for i in range(10) if (data.tabel("wm_prevalensi.csv").query("split == 'test' and class_id == @i").terdeteksi == 0).all()]
    st.markdown(f"Penjelasannya ada pada susunan kelas. {gabung(kosong)} tidak pernah memuat watermark, dan sebagian besar kelas itu termasuk yang paling mudah dikenali. Perbandingan yang adil harus dilakukan di dalam kelas yang sama.")

st.space("small")
tema.subjudul("Recall di dalam kelas yang sama")
tag = st.segmented_control("Model", [narasi.A, narasi.B], default=narasi.A, format_func=narasi.nama, key="tag_status") or narasi.A
r = data.tabel("recall_status_kelas.csv")
r = r[r.tag == tag].pivot(index="kelas", columns="status", values=["recall_pct", "n"])
r = r[(r["n"]["terdeteksi"] >= 5) & (r["n"]["tidak terdeteksi"] >= 5)]
bar = [dict(nama=k, nilai=x["recall_pct"]["terdeteksi"] - x["recall_pct"]["tidak terdeteksi"], ya=x["recall_pct"]["terdeteksi"], tidak=x["recall_pct"]["tidak terdeteksi"], n1=int(x["n"]["terdeteksi"]), n0=int(x["n"]["tidak terdeteksi"])) for k, x in r.iterrows()]
bar.sort(key=lambda b: -b["nilai"])
c1, c2 = tema.kolom([1.3, 1], gap="large", vertical_alignment="center")
with c1:
    g.tampil(g.dua_status(bar, g.WARNA_ARCH[tag[:2]]), "recall_status")
    tema.bukti("recall_status_kelas.csv", f"recall per kelas pada {tag}", "Hanya enam kelas yang memuat citra dengan dan tanpa watermark.")
with c2:
    naik = [b for b in bar if b["nilai"] > 10]
    st.markdown((f"Pada {gabung(b['nama'] for b in naik)}, recall justru lebih tinggi ketika watermark terdeteksi. Selisih terbesar ada pada {bar[0]['nama']}, {angka(bar[0]['nilai'], 1)} poin persentase." if naik else "Tidak ada kelas dengan selisih lebih dari 10 poin persentase."))
    st.markdown("Pola ini sesuai dengan dugaan bahwa model ikut memakai watermark atau hal lain yang menyertainya, seperti sumber dan gaya foto. Data ini belum dapat memisahkan kedua kemungkinan itu.")

st.space("small")
tema.subjudul("Tiga percobaan pada citra yang sama")
JENIS = {
    "Tutup watermark": ("oklusi", "Area watermark diburamkan pada citra yang watermark-nya terdeteksi. Pembandingnya lima area lain dengan bentuk dan luas yang sama."),
    "Tambah di lokasi umum": ("umum", "Tulisan transparan ditambahkan di lokasi watermark yang paling umum. Pembandingnya lima pola acak dengan jumlah tinta yang sama di tempat yang sama."),
    "Tambah di lokasi lain": ("geser", "Tulisan yang sama ditempatkan di luar area guard. Percobaan ini menguji apakah guard membantu ketika watermark pindah tempat."),
}
pilih = st.segmented_control("Percobaan", list(JENIS), default="Tutup watermark", key="jenis_intervensi") or "Tutup watermark"
jenis, uraian = JENIS[pilih]
q = iv[iv.jenis == jenis].set_index("tag")
st.markdown(uraian)
g.tampil(g.intervensi(iv, jenis), "intervensi")
tema.bukti("intervensi.csv", f"perubahan absolut probabilitas (skala 0 sampai 1) dikurangi rerata lima kontrol, n = {angka(q.n.iloc[0])} citra", "Interval 95% dari bootstrap grup. Nilai positif berarti watermark mengubah skor lebih besar daripada kontrolnya.")
a, b = q.loc[narasi.A], q.loc[narasi.B]
teks = {
    "oklusi": (f"Menutup watermark mengubah probabilitas {angka(a.absolut, 3)} pada ConvNeXt-Tiny dan {angka(b.absolut, 3)} pada ResNet50. Menutup area lain hanya mengubah {angka(a.absolut_kontrol, 3)} dan {angka(b.absolut_kontrol, 3)}. Prediksi berganti pada {persen(a.ganti_label, 0)} dan {persen(b.ganti_label, 0)} citra.",
               "Kedua checkpoint terpilih peka terhadap area watermark. Pada model dengan guard perubahannya nol karena area itu memang ditutup sejak desain, jadi nol di sana bukan bukti model menjadi lebih baik."),
    "umum": (f"Pada ResNet50, tulisan watermark mengubah skor {angka(b.absolut_bersih, 3, True)} lebih besar daripada pola acak, interval {selang(b.bersih_lo, b.bersih_hi, 3, True)}. Pada ConvNeXt-Tiny nilainya {angka(a.absolut_bersih, 3, True)}, interval {selang(a.bersih_lo, a.bersih_hi, 3, True)}.",
             "ResNet50 bereaksi khusus terhadap bentuk tulisan. ConvNeXt-Tiny justru lebih terganggu oleh pola acak daripada tulisannya. Nilai nol pada guard kembali berasal dari desainnya."),
    "geser": (f"Pada lokasi lain, respons ResNet50 tanpa guard {angka(b.absolut_bersih, 3, True)}, interval {selang(b.bersih_lo, b.bersih_hi, 3, True)}. ConvNeXt-Tiny {angka(a.absolut_bersih, 3, True)}, interval {selang(a.bersih_lo, a.bersih_hi, 3, True)}.",
              "Percobaan ini yang paling adil untuk menilai guard, karena tulisannya berada di luar area yang ditutup. Hasil perbandingannya ada di bagian berikut."),
}[jenis]
tema.tiga(*teks, "Area watermark dapat menutupi sebagian lesi, dan tulisannya dibuat ulang secara buatan. Sampelnya kecil, sehingga arah efek lebih dapat diandalkan daripada besarnya.")

st.space("small")
tema.subjudul("Apakah guard menyelesaikan masalahnya?")
baris = []
for x, y in ((narasi.A, "CN-G2"), (narasi.B, "RN-G2")):
    e, k = ef[(ef.original == x) & (ef.guard == y) & (ef.jenis == "geser")].iloc[0], data.kontras(x, y)
    baris.append(dict(arch=x[:2], e=e, k=k))
c1, c2 = tema.kolom(2, gap="large")
with c1:
    st.markdown("**Perubahan macro-F1 setelah guard dipasang**")
    g.tampil(g.selisih([dict(nama=ARSITEKTUR[z["arch"]], nilai=z["k"]["f1"], lo=z["k"]["f1_lo"], hi=z["k"]["f1_hi"], warna=g.WARNA_ARCH[z["arch"]], simbol="circle" if z["arch"] == "CN" else "diamond") for z in baris], "Guard dikurangi original (poin persentase)", 3), "guard_f1")
    tema.bukti("kontras.csv", f"poin persentase, {angka(data.ringkasan()['test'])} citra uji")
with c2:
    st.markdown("**Perubahan respons terhadap watermark di lokasi lain**")
    g.tampil(g.selisih([dict(nama=ARSITEKTUR[z["arch"]], nilai=z["e"].delta_bersih, lo=z["e"].delta_lo, hi=z["e"].delta_hi, warna=g.WARNA_ARCH[z["arch"]], simbol="circle" if z["arch"] == "CN" else "diamond") for z in baris], "Guard dikurangi original (skala 0 sampai 1)", 4, ""), "guard_geser")
    tema.bukti("efek_guard.csv", f"skor absolut dikurangi kontrol, n = {angka(baris[0]['e'].n)} citra", "Nilai negatif berarti guard mengurangi kepekaan.")
cn, rn = baris
tema.tiga(
    f"Dengan guard, macro-F1 berubah {pp(cn['k']['f1'], 3)} pada ConvNeXt-Tiny dan {pp(rn['k']['f1'], 3)} pada ResNet50. Pada watermark di lokasi lain, perubahannya {angka(cn['e'].delta_bersih, 4, True)} {selang(cn['e'].delta_lo, cn['e'].delta_hi, 4, True)} dan {angka(rn['e'].delta_bersih, 4, True)} {selang(rn['e'].delta_lo, rn['e'].delta_hi, 4, True)}.",
    "Pada ConvNeXt-Tiny, guard belum terbukti mengurangi kepekaan. Pada ResNet50 kepekaannya turun, tetapi dibayar dengan penurunan kinerja yang besar. Karena itu kedua checkpoint terpilih tidak memakai guard.",
    f"Percobaan ini memakai {angka(cn['e'].n)} citra dan satu seed. Kesimpulan tentang manfaat guard bersifat awal dan perlu diulang setelah detektor divalidasi manusia.")
with st.expander("Lihat semua konfigurasi"):
    t = iv.assign(jenis=iv.jenis.map({v[0]: k for k, v in JENIS.items()}))[["tag", "jenis", "n", "penurunan", "absolut", "absolut_kontrol", "absolut_bersih", "bersih_lo", "bersih_hi", "ganti_label", "ganti_label_kontrol"]]
    n = {"tag": "Kode", "jenis": "Percobaan", "n": "Citra", "penurunan": "Penurunan skor", "absolut": "Perubahan absolut", "absolut_kontrol": "Kontrol", "absolut_bersih": "Selisih", "bersih_lo": "Batas bawah", "bersih_hi": "Batas atas", "ganti_label": "Prediksi berganti", "ganti_label_kontrol": "Berganti pada kontrol"}
    tema.tabel(t.rename(columns=n), "intervensi", {"Citra": tema.bulat, **{k: tema.des(4) for k in list(n.values())[3:9]}, "Prediksi berganti": tema.pct(1), "Berganti pada kontrol": tema.pct(1)}, asli=iv)
with st.container(horizontal=True):
    tautan("watermark-guard", "Pelajari cara guard bekerja")
    tautan("atribusi-watermark", "Lihat atribusi XAI pada watermark")
tema.kaki("sensitivitas-watermark")
