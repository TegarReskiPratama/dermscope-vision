import random
import re

import streamlit as st

from core import data
from ui import tema
from ui.navigasi import tautan

soal = data.isi_json("tanya_jawab.json")
# Halaman yang memuat bukti untuk tiap pertanyaan.
BUKTI = {1: "arsitektur", 2: "kinerja-kelas", 3: "kualitas-data", 4: "konfigurasi", 5: "watermark-guard", 6: "sensitivitas-watermark", 7: "eksplorasi-xai", 8: "eksplorasi-xai", 9: "eksplorasi-xai", 10: "validasi-checkpoint"}
SEDERHANA = {
    1: "ConvNeXt mengolah setiap kanal dengan jendela lebar, sedangkan ResNet menumpuk konvolusi kecil dengan jalur pintas. Pada data ini ConvNeXt-Tiny lebih baik.",
    2: "Supaya kelas kecil dihitung sama penting dengan kelas besar. Akurasi saja dapat terlihat tinggi hanya karena nevus sangat banyak.",
    3: "Salinan dibuang, foto yang mirip dijaga dalam satu grup, dan satu grup hanya boleh berada di satu bagian data.",
    4: "Kepala baru perlu menyesuaikan diri dulu. Bila semua lapisan langsung dilatih, fitur bawaan ImageNet bisa rusak.",
    5: "Belum dapat dinilai, karena belum ada label manusia sebagai acuan. Karena itu hasil watermark disebut eksploratif.",
    6: "Tulisan ditutup atau ditambahkan, lalu perubahan skornya dibandingkan dengan area lain yang sama luas.",
    7: "Area yang paling kuat mendukung kelas target pada lapisan konvolusi terakhir. Petanya kasar karena hanya 7 × 7 petak.",
    8: "Merah berarti potongan itu menaikkan skor, biru berarti menurunkan.",
    9: "SHAP membandingkan foto dengan versi buramnya, lalu membagi selisih skornya ke blok gambar.",
    10: "Model dimuat ulang di komputer tanpa GPU, lalu hasilnya dibandingkan dengan hasil penelitian. Selisihnya nol pada citra yang diuji.",
}


def rapi(t: str) -> str:
    """Format angka Indonesia untuk teks notebook. Isi kalimatnya tidak diubah."""
    t = t.replace("0.00e+00", "0").replace("1.0e-04", "0,0001").replace("**", "")
    t = re.sub(r"(?<=\d)\.(?=\d)", ",", t)
    return re.sub(r"(?<![\w,.])-(?=\d)", "−", t)


tema.kepala("tanya-jawab", "Sepuluh pertanyaan yang mungkin muncul saat ujian, lengkap dengan jawaban dari notebook dan versi sederhananya.", [(len(soal), 0, "", "pertanyaan")])
mode = st.segmented_control("Cara belajar", ["Latihan", "Baca semua"], default="Latihan", key="mode_tanya") or "Latihan"

if mode == "Latihan":
    s = st.session_state.setdefault("latihan", dict(urut=[q["nomor"] - 1 for q in soal], ke=0, buka=False, paham=[]))
    q = soal[s["urut"][s["ke"]]]
    st.progress(len(s["paham"]) / len(soal), text=f"{len(s['paham'])} dari {len(soal)} sudah dikuasai")
    with st.container(border=True, key="kartu_latihan"):
        st.html(f'<div class="ds-slide" style="min-height:0"><small>Pertanyaan {s["ke"] + 1} dari {len(soal)}</small><h2 style="font-size:30px">{q["pertanyaan"]}</h2></div>')
        if s["buka"]:
            st.markdown(f"**Jawaban sederhana.** {SEDERHANA[q['nomor']]}")
            st.markdown(f"**Jawaban dari notebook.** {rapi(q['jawaban'])}")
            tautan(BUKTI[q["nomor"]], "Lihat buktinya")
        else:
            st.markdown("Coba jawab dengan kata-kata Anda sendiri, lalu buka jawabannya.")
    with st.container(horizontal=True):
        if not s["buka"]:
            if st.button("Tampilkan jawaban", type="primary", icon=":material/visibility:", key="buka_jawaban"):
                s["buka"] = True
                st.rerun()
        else:
            if st.button("Sudah paham", type="primary", icon=":material/check:", key="paham"):
                s["paham"] = sorted({*s["paham"], q["nomor"]})
                s.update(ke=(s["ke"] + 1) % len(soal), buka=False)
                st.rerun()
        if st.button("Pertanyaan berikutnya", icon=":material/arrow_forward:", key="lanjut_soal"):
            s.update(ke=(s["ke"] + 1) % len(soal), buka=False)
            st.rerun()
        if st.button("Acak urutan", icon=":material/shuffle:", key="acak_soal"):
            urut = s["urut"][:]
            random.shuffle(urut)
            s.update(urut=urut, ke=0, buka=False)
            st.rerun()
else:
    for q in soal:
        with st.expander(f"{q['nomor']}. {q['pertanyaan']}"):
            st.markdown(f"**Jawaban sederhana.** {SEDERHANA[q['nomor']]}")
            st.markdown(f"**Jawaban dari notebook.** {rapi(q['jawaban'])}")
            tautan(BUKTI[q["nomor"]], "Lihat buktinya")
tema.bukti("tanya_jawab.json", "pertanyaan latihan", "Jawaban sederhana ditulis untuk aplikasi ini.")
with st.container(horizontal=True):
    tautan("presentasi", "Buka mode presentasi")
    tautan("temuan", "Baca temuan")
tema.kaki("tanya-jawab")
