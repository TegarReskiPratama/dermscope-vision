import pandas as pd
import streamlit as st

from core import data
from core.format import angka, persen, pp, selang
from ui import grafik as g
from ui import komponen_web as kw
from ui import tema
from ui.ilustrasi import guard
from ui.navigasi import tautan

r = data.ringkasan()
w = r["watermark"]
prev = data.tabel("wm_prevalensi.csv").groupby("kelas", as_index=False)[["terdeteksi", "meragukan", "n"]].sum()
prev["p"] = prev.terdeteksi / prev.n
puncak, nol = prev.loc[prev.p.idxmax()], prev[prev.terdeteksi == 0].kelas.tolist()
tema.kepala("watermark-guard", "Sebagian citra memuat tulisan sumber gambar. Halaman ini menjelaskan cara area itu dicari, dibatasi, dan apa akibatnya bagi model.",
            [(w["terdeteksi"], 0, "", "citra dengan watermark terdeteksi"), (w["terdeteksi"] / w["total"] * 100, 1, "%", "dari seluruh citra"), (w["luas_guard"] * 100, 2, "%", "bidang yang dibatasi")])

tema.subjudul("Mengapa watermark diperiksa", "Bila watermark lebih sering muncul pada kelas tertentu, model dapat memakainya sebagai petunjuk dan mengabaikan kulitnya.")
g.tampil(g.wm_prevalensi(data.tabel("wm_prevalensi.csv")), "prevalensi")
tema.bukti("wm_prevalensi.csv", f"{angka(w['total'])} citra pada semua bagian data")
tema.tiga(
    f"Watermark terdeteksi pada {persen(puncak.p, 1)} citra {puncak.kelas}, tetapi tidak pada {len(nol)} kelas lain: {', '.join(nol)}.",
    "Watermark berkaitan kuat dengan kelas. Kelas tanpa watermark diperkirakan berisi citra dermoskopi, jadi watermark ikut menandai jenis citranya. Model berpeluang belajar dari sumber gambar, bukan hanya dari pola penyakit.",
    "Deteksi memakai kemiripan template dan belum dicocokkan dengan label manusia. Watermark yang bentuknya lain mungkin terlewat.")

st.space("small")
tema.subjudul("Cara area watermark dicari")
st.html('<ol class="ds-langkah">'
        f"<li><b>Belajar template</b>{angka(w['grup_template'])} grup citra latih dibandingkan untuk menemukan pola yang berulang. Hasilnya {w['template']} template.</li>"
        f"<li><b>Kalibrasi dengan cermin</b>Template dibalik lalu dicocokkan pada {angka(w['grup_kalibrasi'])} grup lain. Kemiripan yang muncul hanya kebetulan, sehingga menjadi dasar ambang.</li>"
        f"<li><b>Ambang dikunci</b>Skor mulai {angka(w['ambang_tinggi'], 2)} berarti terdeteksi, di bawah {angka(w['ambang_rendah'], 2)} berarti tidak terdeteksi, dan di antaranya meragukan. Pencarian memakai {len(w['skala'])} skala.</li>"
        f"<li><b>Bidang guard</b>Lokasi yang konsisten pada {angka(w['grup_guard'])} grup citra latih dirangkum menjadi dua kotak yang sama untuk semua citra.</li></ol>")
st.caption("Kelas penyakit dan nama berkas tidak dipakai saat menentukan status. Pembacaan teks otomatis (OCR) tidak aktif pada run ini.")

st.space("small")
tema.subjudul("Dari bidang citra ke fitur awal", "Guard bekerja di dalam jaringan. Citra tetap masuk utuh, lalu fitur awal yang melihat area guard dinolkan.")
nama, html, css = guard(kw.kurangi())
kw.buat(nama, html, css)(key="ilustrasi_guard")
c = data.tabel("wm_cakupan.csv").set_index("split")
tema.bukti(["guard_proyeksi.csv", "wm_cakupan.csv"], "lokasi fitur dan piksel", "Bidang guard digambar pada citra skematis, bukan pada foto pasien.")
tema.tiga(
    f"Bidang guard menutup seluruh {angka(c.loc['validasi'].n_mask)} mask kandidat pada data validasi. Pada ResNet50 bagian fitur yang hilang lebih luas, {persen(data.tabel('guard_proyeksi.csv').set_index('arsitektur').loc['RN'].fraksi_akhir, 2)}, karena jendela awalnya saling bertumpuk.",
    "Letaknya di tengah citra, tempat lesi biasanya berada. Guard dapat ikut menghapus petunjuk penyakit bersama watermark.",
    f"Rata-rata {persen(c.loc['validasi'].menonjol_tercakup, 1)} piksel yang paling menonjol pada citra validasi berada di dalam guard. Ukuran ini memakai perbedaan warna, bukan batas lesi dari dokter.")

st.space("small")
tema.subjudul("Akibatnya pada kinerja")
baris = []
for a, warna, simbol in (("CN", g.CN, "circle"), ("RN", g.RN, "diamond")):
    for t, tahap in ((1, "head-only"), (2, "fine-tuning")):
        k = data.kontras(f"{a}-O{t}", f"{a}-G{t}")
        baris.append(dict(nama=f"{a}, {tahap}", nilai=k["f1"], lo=k["f1_lo"], hi=k["f1_hi"], warna=warna, simbol=simbol))
g.tampil(g.selisih(baris, "Perubahan macro-F1 setelah guard dipasang (poin persentase)", 3), "efek_f1")
cn, rn = data.kontras("CN-O2", "CN-G2"), data.kontras("RN-O2", "RN-G2")
tema.bukti("kontras.csv", f"poin persentase, {angka(cn['n'])} citra uji, interval 95% dari {angka(r['replikasi_bootstrap'])} bootstrap per grup")
tema.tiga(
    f"Pada tahap 2, macro-F1 berubah {pp(cn['f1'], 3)} {selang(cn['f1_lo'], cn['f1_hi'], 3, True)} untuk ConvNeXt-Tiny dan {pp(rn['f1'], 3)} {selang(rn['f1_lo'], rn['f1_hi'], 3, True)} untuk ResNet50.",
    "Guard menurunkan kinerja pada kedua arsitektur, dan ResNet50 jauh lebih terganggu. Karena itu kedua checkpoint pilihan tidak memakai guard.",
    "Penurunan ini tidak membuktikan model bergantung pada watermark. Guard juga menutup kulit di tengah citra, sehingga kedua penyebab tercampur.")

st.space("small")
a, b = tema.kolom(2, gap="large")
with a:
    tema.subjudul("Pemeriksaan kontrak")
    k = data.tabel("guard_uji_kontrak.csv")
    tema.tabel(pd.DataFrame({"Model": k.arsitektur.map({"CN": "ConvNeXt-Tiny", "RN": "ResNet50"}), "Aktivasi asli di area guard": k.asli_dalam, "Setelah guard": k.guard_dalam, "Di luar guard": k.guard_luar}), "kontrak",
               {"Aktivasi asli di area guard": tema.des(3), "Setelah guard": tema.des(3), "Di luar guard": tema.des(3)}, asli=k)
    st.caption("Nilai di area guard menjadi tepat nol, sedangkan fitur di luar area tetap ada. Piksel masukan tidak berubah.")
with b:
    tema.subjudul("Belum dapat dinilai")
    tema.tabel(pd.DataFrame({"Ukuran": ["Precision deteksi", "Recall deteksi", "IoU mask"], "Nilai": [w["precision"], w["recall"], w["iou"]]}), "wm_na", unduh=False)
    st.caption(f"Panel pemeriksaan berisi {angka(w['panel_label'])} citra, tetapi label manusianya {angka(w['label_jelas'])}. Tanpa label acuan, ketepatan detektor tidak dapat dihitung dan tetap ditulis NA.")
with st.container(horizontal=True):
    tautan("sensitivitas-watermark", "Lihat uji oklusi dan sisipan watermark")
    tautan("atribusi-watermark", "Lihat atribusi XAI pada watermark")
tema.kaki("watermark-guard")
