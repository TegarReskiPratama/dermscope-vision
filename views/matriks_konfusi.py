import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka, persen
from core.pengaturan import KELAS, TAGS
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

ma, mb = data.matriks(narasi.A), data.matriks(narasi.B)
tema.kepala("matriks-konfusi", "Baris adalah kelas sebenarnya dan kolom adalah tebakan model. Diagonal memuat jawaban yang benar.",
            [(int(ma.trace()), 0, "", "jawaban benar ConvNeXt-Tiny"), (int(mb.trace()), 0, "", "jawaban benar ResNet50"), (int(ma.sum()), 0, "", "citra uji")])
lihat = st.segmented_control("Tampilan", ["Satu konfigurasi", "Dua model berdampingan", "Selisih dua model"], default="Satu konfigurasi", key="tampilan_konfusi") or "Satu konfigurasi"
if lihat == "Satu konfigurasi":
    c1, c2 = st.columns([1.3, 1], gap="medium")
    tag = c1.selectbox("Konfigurasi", TAGS, index=TAGS.index(narasi.A), key="tag_konfusi")
    isi = c2.segmented_control("Isi sel", ["Proporsi", "Jumlah"], default="Proporsi", key="isi_konfusi") or "Proporsi"
    m = data.matriks(tag)
    g.tampil(g.konfusi(m, isi == "Proporsi"), "konfusi")
    tema.bukti("matriks_konfusi.csv", f"{'proporsi terhadap kelas aktual' if isi == 'Proporsi' else 'jumlah citra'}, {angka(m.sum())} citra uji")
    s = data.salah_terbanyak(tag, 5)
    t = s.iloc[0]
    tema.tiga(
        f"{tag} menjawab benar {angka(m.trace())} dari {angka(m.sum())} citra. Kekeliruan terbanyak adalah {KELAS[int(t.aktual_id)]} yang ditebak {KELAS[int(t.prediksi_id)]}, {angka(t.jumlah)} citra atau {persen(t.proporsi_kelas, 1)} dari kelas itu.",
        "Kesalahan berkumpul di dua kelompok. Kelompok pertama adalah lesi yang mirip pada dermoskopi, dan kelompok kedua adalah ruam serta infeksi pada foto klinis.",
        "Matriks ini hanya mencatat tebakan pertama. Citra yang jawabannya ada di urutan kedua atau ketiga tetap dihitung salah.")
    tema.subjudul("Lima pasangan yang paling sering tertukar")
    q = pd.DataFrame({"Kelas sebenarnya": [KELAS[i] for i in s.aktual_id], "Ditebak sebagai": [KELAS[i] for i in s.prediksi_id], "Citra": s.jumlah, "Dari kelas sebenarnya": s.proporsi_kelas})
    tema.tabel(q, f"tertukar_{tag}", {"Citra": tema.bulat, "Dari kelas sebenarnya": tema.pct(1)})
elif lihat == "Dua model berdampingan":
    for kol, n, t, m in zip(tema.kolom(2, gap="medium"), ("ConvNeXt-Tiny", "ResNet50"), (narasi.A, narasi.B), (ma, mb)):
        with kol:
            st.markdown(f"**{n} ({t})**")
            f = g.konfusi(m)
            f.update_traces(showscale=False, textfont_size=12)
            f.update_layout(height=500)
            g.tampil(f, f"konfusi_{t}")
    tema.bukti("matriks_konfusi.csv", "proporsi terhadap kelas aktual, citra uji yang sama")
    da, db = ma.diagonal() / ma.sum(1), mb.diagonal() / mb.sum(1)
    j = int((da - db).argmax())
    tema.tiga(f"Diagonal ConvNeXt-Tiny lebih gelap pada {angka((da > db).sum())} dari 10 kelas. Perbedaan terbesar ada pada {KELAS[j]}, {persen(da[j], 1)} dibanding {persen(db[j], 1)}.",
              "Kedua model keliru pada pasangan kelas yang hampir sama. Artinya kesulitan utamanya berasal dari kemiripan kelas, bukan dari satu arsitektur.",
              "Warna hanya menunjukkan proporsi. Kelas kecil dan besar terlihat setara walau jumlah citranya berbeda jauh.")
else:
    g.tampil(g.konfusi_selisih(ma, mb), "konfusi_selisih")
    tema.bukti("matriks_konfusi.csv", "poin persentase terhadap kelas aktual, ConvNeXt-Tiny dikurangi ResNet50")
    d = ma / ma.sum(1, keepdims=True) - mb / mb.sum(1, keepdims=True)
    lepas = d.copy()
    lepas[range(10), range(10)] = 0
    i, j = divmod(int(lepas.argmin()), 10)
    tema.tiga(f"Biru pada diagonal berarti ConvNeXt-Tiny lebih sering benar. Di luar diagonal, jingga berarti ConvNeXt-Tiny lebih jarang membuat kekeliruan itu, dan yang paling berkurang adalah {KELAS[i]} yang ditebak {KELAS[j]} ({angka(d[i, j] * 100, 1, True)} poin).",
              "Keunggulan ConvNeXt-Tiny terutama berasal dari berkurangnya beberapa kekeliruan besar, bukan dari perbaikan kecil yang merata.",
              "Selisih pada kelas kecil mudah berubah. Satu citra pada kelas dengan 172 citra uji bernilai sekitar 0,6 poin.")
with st.container(horizontal=True):
    tautan("analisis-kesalahan", "Bahas kesalahan lebih dalam")
    tautan("kinerja-kelas", "Lihat precision dan recall")
tema.kaki("matriks-konfusi")
