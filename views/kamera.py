import streamlit as st

from core import sesi
from ui import foto, tema
from ui import komponen_web as kw
from ui.navigasi import tautan

tema.kepala("kamera", "Potret kulit dengan kamera perangkat, tinjau hasilnya, lalu analisis. Tiap potret adalah satu foto diam, bukan pemantauan terus-menerus.")
siap = foto.kesiapan()
boleh = foto.persetujuan("kamera")
v = sesi.versi_widget()
nyala = st.toggle("Nyalakan kamera", key=f"kamera_nyala_{v}", disabled=not boleh, help="Peramban akan meminta izin kamera. Kamera mati lagi saat sakelar ini dimatikan.")
if nyala and boleh:
    a, b = st.columns([1.5, 1], gap="large")
    with a:
        ambil = st.camera_input("Ambil foto", key=f"kamera_{v}", resolution="720p", help="Pakai tombol ganti kamera untuk memilih kamera belakang.")
    with st.expander("Kamera tidak muncul?") if kw.sempit() else b:
        if not kw.sempit():
            st.markdown("#### Kamera tidak muncul?")
        st.markdown("- Izinkan kamera pada ikon gembok di bilah alamat, lalu muat ulang halaman.\n- Kamera hanya bekerja lewat alamat HTTPS atau localhost.\n- Tutup aplikasi lain yang sedang memakai kamera.\n- Bila tetap gagal, potret dengan aplikasi kamera lalu unggah fotonya.")
        tautan("satu-foto", "Unggah foto dari galeri")
    if ambil is not None:
        st.divider()
        foto.alur_satu(ambil.getvalue(), "kamera", "kamera", "Potret kamera")
        st.caption("Ingin mengulang? Tekan Clear photo di bawah potret untuk mengambil ulang.")
else:
    foto.sebelum()
foto.bantuan_bobot(siap)
tema.kaki("kamera")
