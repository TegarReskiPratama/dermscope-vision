import streamlit as st

from core import data
from core.isi_alur import tahap
from ui import komponen_web as kw
from ui import tema
from ui.navigasi import tautan

T = tahap()
r = data.ringkasan()
tema.kepala("alur-penelitian", "Empat belas tahap menghubungkan citra mentah dengan hasil di aplikasi. Setiap keputusan dikunci sebelum data uji dibuka.",
            [(len(T), 0, "", "tahap"), (r["lolos"], 0, "", "citra dipakai"), (data.konfigurasi().shape[0], 0, "", "konfigurasi diuji"), (r["seed"], 0, "", "seed")])

a, b = st.columns([1.15, 1], gap="large")
with a:
    tema.subjudul("Masalah yang diteliti")
    st.markdown("Foto penyakit kulit antar kelas sering terlihat mirip, sedangkan jumlah datanya tidak seimbang. Akurasi yang tinggi juga belum menjelaskan "
                "bagian citra yang dipakai model. Sebagian foto memuat tulisan situs sumber, sehingga model bisa saja belajar dari watermark dan bukan dari kulit.")
    st.markdown("ConvNeXt-Tiny dan ResNet50 dibandingkan karena keduanya jaringan konvolusi dengan ukuran serupa, tetapi rancangannya berbeda generasi. Tiga metode XAI "
                "dipilih karena masing-masing memakai prinsip berbeda: gradien, gangguan lokal, dan pembagian kontribusi.")
with b:
    tema.subjudul("Pertanyaan penelitian")
    st.html("""<ul class="ds-daftar"><li><b>Arsitektur mana yang lebih baik?</b>ConvNeXt-Tiny atau ResNet50 pada 10 kelas yang sama.</li>
<li><b>Apa pengaruh pembukaan blok terakhir?</b>Head-only dibandingkan dengan partial fine-tuning.</li>
<li><b>Apa pengaruh pembatas area watermark?</b>Fitur asli dibandingkan dengan Watermark Guard.</li>
<li><b>Metode XAI mana yang paling sesuai?</b>Dinilai dari fidelity, stabilitas, dan waktu.</li></ul>""")
st.space("small")

tema.subjudul("Garis waktu penelitian", "Pilih satu tahap untuk melihat masukan, prosedur, keluaran, pemeriksaan mutu, dan alasan langkah berikutnya.")
pilih = kw.alur([dict(id=t["id"], judul=t["judul"], angka=t["angka"]) for t in T], st.session_state.get("tahap_alur", "sumber"))
st.session_state["tahap_alur"] = pilih
i = [t["id"] for t in T].index(pilih)
t = T[i]
with st.container(border=True):
    st.markdown(f"#### {i + 1}. {t['judul']}")
    c = st.columns(3, gap="large")
    for kol, nama, kunci in zip(c, ("Masukan", "Prosedur", "Keluaran"), ("masukan", "prosedur", "keluaran")):
        kol.markdown(f"**{nama}**  \n{t[kunci]}")
    c = st.columns(3, gap="large")
    c[0].markdown(f"**Pemeriksaan mutu**  \n{t['mutu']}")
    c[1].markdown(f"**Mengapa lanjut ke tahap berikutnya**  \n{t['lanjut']}")
    with c[2]:
        st.markdown("**Bukti**")
        tautan(t["tautan"])

st.space("small")
tema.subjudul("Alur satu foto di aplikasi", "Bagian ini berbeda dari proses penelitian. Tidak ada pelatihan ulang, dan setiap foto baru melewati lima pemeriksaan berikut.")
langkah = [("1. Berkas", "Tipe asli, ukuran, dimensi, dan animasi diperiksa dari isi berkas."), ("2. Mutu", "Ketajaman, cahaya, dan resolusi dinilai untuk memberi saran."),
           ("3. Cakupan", "Penyaring terpisah menolak gambar yang bukan foto kondisi kulit."), ("4. Model", "Checkpoint pilihan menghitung skor 10 kelas, lalu skor energinya diperiksa."),
           ("5. Penjelasan", "Peta XAI dihitung hanya bila diminta untuk hasil yang diterima.")]
for kol, (j, s) in zip(st.columns(5, gap="small"), langkah):
    with kol, st.container(border=True, height="stretch"):
        st.markdown(f"**{j}**  \n{s}")
tema.kaki("alur-penelitian")
