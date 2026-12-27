import streamlit as st

from core import data, narasi
from core.format import angka, persen
from core.pengaturan import KELAS
from ui import grafik as g
from ui import tema
from ui.ilustrasi import kelas as gambar
from ui.navigasi import tautan

q = data.tabel("xai_galeri.csv")
tema.kepala("galeri-keputusan", "Satu keputusan benar dan satu keputusan salah dari tiap model, dipilih acak saat eksperimen.",
            [(int((q.benar == "ya").sum()), 0, "", "keputusan benar"), (int((q.benar == "tidak").sum()), 0, "", "keputusan salah")])
tema.warta("<b>Gambar di halaman ini adalah ilustrasi.</b> Foto asli dan peta XAI-nya tidak ditampilkan karena hak tampil citra dataset belum terkonfirmasi. Label, prediksi, dan skornya berasal dari notebook.", tenang=True)
st.space("small")


def ulasan(r) -> str:
    m = data.matriks(r.tag)
    n = int(m[r.label_id, r.target_id])
    if r.benar == "ya":
        return f"Model hampir pasti dan benar. Pada seluruh data uji, {r.tag} mengenali {persen(m[r.label_id, r.label_id] / m[r.label_id].sum(), 1)} citra {KELAS[r.label_id]}."
    if r.p_target >= .8:
        return f"Skornya tinggi, tetapi jawabannya keliru. Kekeliruan ini terjadi pada {angka(n)} dari {angka(m[r.label_id].sum())} citra {KELAS[r.label_id]}. Skor tinggi tidak menjamin prediksi benar."
    return f"Model ragu, dan jawabannya keliru. Kekeliruan ini terjadi pada {angka(n)} dari {angka(m[r.label_id].sum())} citra {KELAS[r.label_id]}. Kedua kelas ini memang mirip pada dermoskopi."


tag = st.segmented_control("Model", [narasi.A, narasi.B], default=narasi.A, format_func=narasi.nama, key="tag_galeri") or narasi.A
for kol, r in zip(st.columns(2, gap="large"), q[q.tag == tag].itertuples()):
    with kol, st.container(border=True):
        st.image(gambar(int(r.label_id)), width="stretch", caption=f"Ilustrasi {KELAS[r.label_id]}, bukan foto pasien.", alt=f"Ilustrasi skematis {KELAS[r.label_id]}")
        st.badge("Benar" if r.benar == "ya" else "Salah", icon=":material/check:" if r.benar == "ya" else ":material/close:", color="green" if r.benar == "ya" else "red")
        st.html(f'<div class="ds-hasil"><small>Label sebenarnya</small><h3 style="font-size:20px">{KELAS[r.label_id]}</h3><small>Prediksi model</small><h3 style="font-size:20px">{KELAS[r.target_id]}</h3></div>'
                f'<div class="ds-batang"><span>Skor {KELAS[r.target_id]}</span><b>{persen(r.p_target, 2)}</b><i style="--w:{r.p_target * 100:.1f}%;--c:{g.WARNA_ARCH[tag[:2]]}"></i></div>')
        st.markdown(ulasan(r))
tema.bukti("xai_galeri.csv", "satu citra per kartu, di luar subset evaluasi angka", "Target peta adalah kelas yang diprediksi model.")
a, b = q[(q.tag == narasi.A) & (q.benar == "tidak")].iloc[0], q[(q.tag == narasi.B) & (q.benar == "tidak")].iloc[0]
tema.tiga(
    f"{narasi.A} salah menebak {KELAS[a.label_id]} sebagai {KELAS[a.target_id]} dengan skor {persen(a.p_target, 1)}. {narasi.B} salah menebak {KELAS[b.label_id]} sebagai {KELAS[b.target_id]} dengan skor {persen(b.p_target, 1)}.",
    "Kesalahan dapat muncul dengan skor tinggi maupun rendah. Karena itu peta XAI dan tiga kelas teratas perlu dibaca bersama skornya.",
    "Empat contoh tidak mewakili seluruh data uji. Peluang tiap kekeliruan ada di halaman Matriks konfusi.")
st.space("small")
tema.subjudul("Buat galeri Anda sendiri", "Unggah foto atau pilih foto contoh, lalu bandingkan peta ketiga metode pada kedua model.")
with st.container(horizontal=True):
    tautan("satu-foto", "Analisis satu foto")
    tautan("penjelasan-prediksi", "Buka penjelasan prediksi")
    tautan("analisis-kesalahan", "Bahas pola kesalahan")
tema.kaki("galeri-keputusan")
