import streamlit as st

from core import data, narasi
from core.format import angka, persen
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

A, B = narasi.A, narasi.B
m = data.tabel("xai_massa_watermark.csv")
m = m.assign(kali=m.massa / m.luas)
d = m.set_index(["tag", "metode"])
tema.kepala("atribusi-watermark", "Ketiga metode menaruh atribusi di area watermark lebih banyak daripada luasnya. Ini tanda awal bahwa model ikut memperhatikan watermark.",
            [(m.luas.iloc[0] * 100, 1, "%", "luas area watermark"), (m.kali.min(), 1, " sampai " + angka(m.kali.max(), 1) + " kali", "porsi atribusi terhadap luas")])
tema.warta(f"<b>Eksploratif, n = {angka(m.n.iloc[0])}.</b> Hanya {angka(m.n.iloc[0])} dari 20 citra subset yang memiliki area watermark otomatis. Area itu belum diperiksa manusia.", tenang=True)
st.space("small")
tema.subjudul("Porsi atribusi di dalam area watermark")
g.tampil(g.xai_massa(m), "massa")
tema.bukti("xai_massa_watermark.csv", f"porsi atribusi absolut, rerata n = {angka(m.n.iloc[0])} citra", "Bila atribusi tersebar merata, porsinya akan sama dengan luas area, yaitu garis putus.")
atas = m.loc[m.kali.idxmax()]
bawah = m.loc[m.kali.idxmin()]
tema.tiga(
    f"Area watermark rata-rata menempati {persen(m.luas.iloc[0], 1)} bidang gambar. Porsi atribusinya {persen(bawah.massa, 1)} sampai {persen(atas.massa, 1)}, yang tertinggi {atas.metode} pada {atas.tag}.",
    f"Kelebihannya {angka(m.kelebihan.min() * 100, 1)} sampai {angka(m.kelebihan.max() * 100, 1)} poin persentase di atas luas area. Pola ini searah dengan percobaan penutupan watermark, yang mengubah skor lebih besar daripada penutupan area lain.",
    "Atribusi tinggi di suatu area tidak membuktikan sebab akibat. Watermark sering berada di dekat lesi atau tepi gambar, dan sembilan citra terlalu sedikit untuk membandingkan metode.")
st.space("small")
c1, c2 = tema.kolom([1.3, 1], gap="large")
with c1:
    tema.subjudul("Tabel atribusi")
    t = m.rename(columns={"tag": "Kode", "metode": "Metode", "massa": "Porsi atribusi", "luas": "Luas area", "kelebihan": "Kelebihan", "kali": "Kali luas", "n": "Citra"})
    tema.tabel(t, "massa_wm", {"Porsi atribusi": tema.pct(2), "Luas area": tema.pct(2), "Kelebihan": tema.pct(2), "Kali luas": tema.des(2), "Citra": tema.bulat})
with c2:
    tema.subjudul("Dua bukti yang saling melengkapi")
    iv = data.tabel("intervensi.csv").query("jenis == 'oklusi'").set_index("tag")
    st.html(f'<ul class="ds-daftar"><li><b>Atribusi</b>Menunjukkan ke mana perhatian model tertuju, tanpa mengubah gambar.</li><li><b>Intervensi</b>Mengubah gambar lalu mengukur dampaknya. Menutup watermark mengganti prediksi pada {persen(iv.ganti_label[A], 0)} citra untuk ConvNeXt-Tiny dan {persen(iv.ganti_label[B], 0)} untuk ResNet50.</li></ul>')
    st.markdown("Keduanya mengarah ke kesimpulan yang sama, yaitu model belum sepenuhnya bebas dari pengaruh watermark. Watermark Guard belum terbukti menyelesaikannya tanpa mengurangi kinerja.")
with st.container(horizontal=True):
    tautan("sensitivitas-watermark", "Lihat percobaan penutupan watermark")
    tautan("watermark-guard", "Pelajari Watermark Guard")
tema.kaki("atribusi-watermark")
