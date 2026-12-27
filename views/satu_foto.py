import streamlit as st

from core import demo, sesi
from core.pengaturan import KELAS
from ui import foto, tema
from ui.navigasi import tautan

tema.kepala("satu-foto", "Unggah satu foto kulit. Aplikasi memeriksa berkas, mutu, dan cakupannya sebelum model menghitung 10 kelas.",
            [(2, 0, "", "model"), (len(KELAS), 0, "", "kelas"), (foto.batas_ukuran(), 0, " MiB", "batas ukuran foto")])
siap = foto.kesiapan()
riset = demo.daftar()
asal = st.segmented_control("Asal foto", ["Foto saya", "Foto contoh"] + (["Contoh riset"] if riset else []), default="Foto saya", key="asal_foto") or "Foto saya"
if asal == "Foto saya":
    boleh = foto.persetujuan("satu_foto")
    berkas = st.file_uploader("Pilih foto kulit", foto.JENIS, key=f"unggah_satu_{sesi.versi_widget()}", disabled=not boleh, max_upload_size=foto.batas_ukuran(),
                              help="JPG, PNG, atau WebP diam. Isi berkas diperiksa, bukan hanya ekstensinya.")
    if berkas is not None and boleh:
        st.divider()
        foto.alur_satu(berkas.getvalue(), "satu_foto", "unggah")
    else:
        foto.sebelum()
elif asal == "Contoh riset":
    tema.warta("<b>Mode demonstrasi terbatas.</b> Contoh ini berasal dari data penelitian yang labelnya diketahui, jadi tidak melewati penyaring foto. Foto bebas tetap diperiksa seperti biasa.", tenang=True)
    c = riset[st.selectbox("Contoh riset", range(len(riset)), format_func=lambda i: f"Contoh {i + 1}, label {KELAS[riset[i]['class_id']]}", key="contoh_riset")]
    st.divider()
    foto.alur_satu(c["jalur"].read_bytes(), "riset", "riset", "Contoh riset", f"Label pada dataset: {KELAS[c['class_id']]}. Izin: {c['izin']}.", berlabel=True)
else:
    c = foto.pilih_contoh()
    if c:
        st.divider()
        label = f"Label dokter kulit di sumbernya {c['label_sumber']}. " if c["cakupan"] == "dalam" else "Contoh gambar di luar cakupan. "
        foto.alur_satu((foto.CONTOH / c["berkas"]).read_bytes(), "contoh", "contoh", f"Contoh {c['judul']}", f"{label}Sumber {c['sumber']}, {c['lisensi']}. {c['perubahan']}.")
    else:
        st.info("Pilih salah satu foto contoh untuk melihat alurnya.", icon=":material/touch_app:")
foto.bantuan_bobot(siap)
with st.container(horizontal=True):
    tautan("banyak-foto", "Punya beberapa foto? Proses sekaligus")
    tautan("privasi-panduan", "Cara memotret dan perlakuan foto")
tema.kaki("satu-foto")
