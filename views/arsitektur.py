import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka, persen
from ui import grafik as g
from ui import isi_model as im
from ui import komponen_web as kw
from ui import tema
from ui.navigasi import tautan

d = data.konfigurasi().set_index("tag")
cn, rn = d.loc[narasi.A], d.loc[narasi.B]
tema.kepala("arsitektur", "Dua backbone dengan cara kerja berbeda diberi data, augmentasi, dan aturan pelatihan yang sama, sehingga perbandingannya adil.",
            [(cn.param_total / 1e6, 1, " juta", "parameter ConvNeXt-Tiny"), (rn.param_total / 1e6, 1, " juta", "parameter ResNet50"), (10, 0, "", "kelas keluaran")])
tema.subjudul("Susunan kedua model", "Pilih tahap pelatihan untuk melihat bagian mana yang dilatih. Klik sebuah blok untuk membaca fungsinya.")
for a, n in (("CN", "ConvNeXt-Tiny"), ("RN", "ResNet50")):
    kw.arsitektur(a, n, im.blok(a), im.ringkas(a), im.WARNA[a])
tema.bukti("konfigurasi.csv", "parameter", "Rincian tiap blok dihitung dari definisi model yang sama dengan notebook.")

st.space("small")
a, b = tema.kolom([1.15, 1], gap="large")
with a:
    tema.subjudul("Perbedaan cara kerja")
    tema.tabel(pd.DataFrame(im.BEDA), "beda_arsitektur", unduh=False)
    st.markdown("ConvNeXt mengolah tiap kanal dengan jendela 7 × 7 yang lebih luas sebelum mencampur kanal. ResNet memakai jendela 3 × 3 di dalam bottleneck dan mengandalkan tumpukan lapisan untuk memperluas jangkauannya.")
with b:
    tema.subjudul("Bagian yang dilatih")
    baris = [{"Model": n, "Tahap": t, "Dilatih": d.loc[k].param_dilatih, "Total": d.loc[k].param_total, "Porsi": d.loc[k].param_dilatih / d.loc[k].param_total}
             for k, n, t in (("CN-O1", "ConvNeXt-Tiny", "1, head-only"), ("CN-O2", "ConvNeXt-Tiny", "2, fine-tuning"), ("RN-O1", "ResNet50", "1, head-only"), ("RN-O2", "ResNet50", "2, fine-tuning"))]
    tema.tabel(pd.DataFrame(baris), "parameter", {"Dilatih": tema.bulat, "Total": tema.bulat, "Porsi": tema.pct()})
    st.markdown("Bobot awal berasal dari ImageNet. Lapisan awal dibekukan karena sudah mengenali tepi, warna, dan tekstur umum, sedangkan lapisan akhir disesuaikan dengan citra kulit.")

st.space("small")
tema.subjudul("Empat jalur dari tahap 1 ke tahap 2", "Tiap model tahap 2 melanjutkan checkpoint terbaik tahap 1 miliknya sendiri. Garis menghubungkan induk dan turunannya.")
g.tampil(g.jalur_tahap(data.konfigurasi()), "jalur")
tema.bukti("konfigurasi.csv", f"macro-F1 pada {angka(cn.n)} citra uji")
c, r = narasi.dampak_tahap("CN"), narasi.dampak_tahap("RN")
tema.tiga(
    f"Pada jalur original, macro-F1 ConvNeXt-Tiny naik dari {angka(d.loc['CN-O1'].macro_f1, 4)} menjadi {angka(cn.macro_f1, 4)}, dan ResNet50 dari {angka(d.loc['RN-O1'].macro_f1, 4)} menjadi {angka(rn.macro_f1, 4)}.",
    f"Membuka tahap terakhir backbone menambah {angka(c['f1'], 2)} poin persentase pada ConvNeXt-Tiny dan {angka(r['f1'], 2)} poin pada ResNet50. Fitur ImageNet saja belum cukup untuk membedakan 10 kelas ini.",
    f"Fine-tuning melatih {persen(cn.param_dilatih / cn.param_total, 1)} parameter ConvNeXt-Tiny. Membuka lapisan yang lebih awal belum diuji, sehingga hasil terbaik kedua arsitektur mungkin belum tercapai.")
with st.container(horizontal=True):
    tautan("konfigurasi", "Lihat delapan konfigurasi")
    tautan("perbandingan", "Lihat hasil perbandingan")
tema.kaki("arsitektur")
