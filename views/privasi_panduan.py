import streamlit as st

from core import sesi
from core.format import angka, ukuran
from core.pengaturan import BATAS_FOTO, BATAS_PIKSEL, BATAS_TOTAL, JUMLAH_BATCH, PESAN_TOLAK
from ui import komponen_web as kw
from ui import tema
from ui.ilustrasi import penampang
from ui.navigasi import tautan

tema.kepala("privasi-panduan", "Cara foto Anda diproses, apa yang tidak disimpan, dan cara memotret supaya hasilnya dapat dibaca.")
tema.subjudul("Perjalanan foto Anda")
st.html('<ol class="ds-langkah"><li><b>Anda menyetujui</b>Kotak unggah dan kamera baru muncul setelah persetujuan dicentang.</li><li><b>Foto dikirim ke server</b>Perhitungan berjalan di server aplikasi, bukan di ponsel atau browser Anda.</li>'
        '<li><b>Foto diproses di memori</b>Data EXIF seperti lokasi dan nama kamera tidak dipakai dan tidak disimpan.</li><li><b>Foto hilang</b>Foto dan hasil terhapus saat Anda menekan Hapus semua, menutup sesi, atau server dimulai ulang.</li></ol>')
st.space("small")
a, b = st.columns(2, gap="large")
with a:
    tema.subjudul("Yang tidak dilakukan aplikasi")
    st.markdown("- Menulis foto atau hasil ke disk server\n- Mengirim foto ke layanan AI lain\n- Memakai foto Anda untuk melatih model\n- Meminta nama, tanggal lahir, atau nomor identitas\n- Mencampur hasil antar pengunjung")
with b:
    tema.subjudul("Yang perlu Anda ketahui")
    st.markdown("- Bila aplikasi dibuka lewat Streamlit Community Cloud, servernya berada di Amerika Serikat.\n- Layanan itu mengumpulkan statistik pemakaian halaman. Foto Anda tidak termasuk di dalamnya.\n- Laporan PDF dan jurnal yang Anda unduh tersimpan di perangkat Anda. Jaga sendiri berkas itu.\n- Foto hanya masuk ke laporan bila Anda memilihnya.")
n = sesi.jumlah_isi()
c1, c2 = st.columns([2.2, 1], gap="large", vertical_alignment="center")
c1.markdown(f"**Isi sesi ini.** {angka(n)} hasil dan catatan tersimpan sementara." if n else "**Isi sesi ini.** Belum ada foto atau hasil yang tersimpan.")
if c2.button("Hapus semua data sesi", icon=":material/delete_sweep:", key="hapus_sesi_privasi", disabled=not n):
    sesi.hapus_semua()
    st.rerun()

st.space("small")
tema.subjudul("Cara memotret yang baik")
nama, html, css = penampang(kw.kurangi())
kw.buat(nama, html, css)(key="penampang_panduan")
st.space("small")
st.html('<ol class="ds-langkah"><li><b>Bersihkan lensa</b>Lensa yang buram menghasilkan foto yang ditandai kurang tajam.</li><li><b>Pakai cahaya merata</b>Berdirilah di dekat jendela atau di bawah cahaya putih. Hindari lampu kilat dan bayangan tangan.</li>'
        '<li><b>Dekatkan secukupnya</b>Bercak memenuhi sekitar setengah bingkai, dan kulit di sekitarnya masih terlihat.</li><li><b>Tegak lurus</b>Arahkan kamera lurus ke kulit. Sudut miring mengubah bentuk dan ukuran bercak.</li>'
        '<li><b>Satu bercak per foto</b>Singkirkan rambut, perhiasan, dan pakaian dari area itu.</li><li><b>Tanpa identitas</b>Jangan sertakan wajah, tato khas, gelang rumah sakit, atau nama.</li></ol>')
st.space("small")
x, y = st.columns(2, gap="large")
with x:
    tema.subjudul("Batas berkas")
    st.markdown(f"- Format JPG, PNG, atau WebP yang tidak bergerak\n- Paling besar {ukuran(BATAS_FOTO)} per foto dan {ukuran(BATAS_TOTAL)} untuk banyak foto\n- Paling banyak {angka(BATAS_PIKSEL / 1e6)} megapiksel\n- {JUMLAH_BATCH[0]} sampai {JUMLAH_BATCH[1]} foto sekaligus")
    st.markdown("Foto HEIC dari iPhone perlu diubah dulu ke JPG. Kamera memerlukan izin browser dan alamat HTTPS.")
with y:
    tema.subjudul(f"Bila muncul “{PESAN_TOLAK}”")
    st.markdown("Pesan ini berarti gambar tidak cukup mirip dengan foto kulit yang dipelajari model. Coba potret lebih dekat, dengan cahaya merata dan satu bercak di tengah.")
    st.markdown("**Penolakan tidak berarti kulit Anda sehat.** Sebaliknya, foto yang diterima juga belum tentu termasuk salah satu dari 10 kelas.")
tema.warta("<b>Temui dokter kulit</b> bila bercak berubah bentuk, warna, atau ukuran, berdarah, tidak sembuh, atau membuat Anda khawatir. Jangan menunggu hasil aplikasi ini.")
with st.container(horizontal=True):
    tautan("satu-foto", "Analisis satu foto")
    tautan("kamera", "Buka kamera")
    tautan("keterbatasan", "Baca keterbatasan")
tema.kaki("privasi-panduan")
