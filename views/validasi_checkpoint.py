import streamlit as st

from core import bobot, data, narasi
from core.format import angka, persen
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

r, d = data.ringkasan(), data.konfigurasi()
m = data.tabel("muat_ulang_cpu.csv")
tema.kepala("validasi-checkpoint", "Checkpoint dipilih dari data validasi, lalu dikunci. Data uji baru dibuka setelah pilihan itu selesai.",
            [(r["validasi"], 0, "", "citra validasi"), (r["test"], 0, "", "citra uji dibuka terakhir"), (int(m.n.sum()), 0, "", "citra uji muat ulang")])
tema.subjudul("Urutan keputusan")
st.html('<ol class="ds-langkah">'
        "<li><b>Nilai tiap epoch</b>Macro-F1 validasi dihitung setelah setiap epoch, tanpa augmentasi.</li>"
        "<li><b>Simpan yang terbaik</b>Macro-F1 tertinggi menang. Bila sama, loss validasi yang lebih rendah dipakai.</li>"
        f"<li><b>Kunci pilihan</b>{narasi.A} dan {narasi.B} terpilih, lalu identitas run dikunci dengan kode {r['kunci_test']}.</li>"
        "<li><b>Buka data uji</b>Metrik uji dihitung satu kali untuk semua konfigurasi, tanpa mengubah pilihan.</li></ol>")

st.space("small")
tema.subjudul("Validasi dan uji berjalan searah")
g.tampil(g.validasi_uji(d), "validasi_uji")
tema.bukti("konfigurasi.csv", f"macro-F1 pada {angka(r['validasi'])} citra validasi dan {angka(r['test'])} citra uji")
s = (d.macro_f1 - d.f1_validasi).abs()
urut = d.sort_values("f1_validasi", ascending=False).tag.tolist() == d.sort_values("macro_f1", ascending=False).tag.tolist()
tema.tiga(
    f"Selisih macro-F1 validasi dan uji paling besar {angka(s.max(), 4)}, pada {d.loc[s.idxmax()].tag}. Urutan delapan konfigurasi {'sama persis' if urut else 'hampir sama'} di kedua bagian data.",
    "Pilihan yang dibuat dari validasi tetap berlaku pada data uji. Tidak terlihat tanda bahwa pemilihan checkpoint hanya cocok untuk data validasi.",
    "Validasi dan uji berasal dari dataset yang sama. Kesamaan ini tidak menjamin kinerja pada kamera, klinik, atau populasi lain.")

st.space("small")
a, b = st.columns(2, gap="large")
with a:
    tema.subjudul("Bobot yang disimpan sama dengan yang diuji")
    nama = {"tag": "Kode", "n": "Citra", "selisih_maks": "Selisih terbesar", "toleransi": "Batas", "top1_sama": "Top-1 sama", "ukuran_mib": "Ukuran (MiB)", "presisi": "Presisi", "status": "Status"}
    tema.tabel(m[list(nama)].rename(columns=nama), "muat_ulang", {"Selisih terbesar": tema.des(4), "Batas": tema.des(4), "Ukuran (MiB)": tema.des(1)}, asli=m)
    st.caption("Paket model dimuat ulang di proses CPU yang terpisah. Probabilitasnya sama dengan hasil penelitian, dan ketiga metode XAI tetap berjalan.")
with b:
    tema.subjudul("Status bobot di aplikasi ini")
    for x in (bobot.status(a, tunggu=False) for a in ("CN", "RN")):
        st.markdown(f"{':material/check_circle:' if x.siap else ':material/pending:'} **{'ConvNeXt-Tiny' if x.arch == 'CN' else 'ResNet50'}**. {x.pesan}" + (f" SHA-256 `{x.sha256[:16]}…`" if x.siap else ""))
    st.caption("Aplikasi mencocokkan SHA-256 bobot dengan config.json sebelum memuatnya. Bila tidak cocok, prediksi tidak dijalankan.")
with st.expander("Pemeriksaan akhir run"):
    q = data.tabel("pemeriksaan_akhir.csv")
    tema.tabel(q.rename(columns={"pemeriksaan": "Pemeriksaan", "status": "Status", "detail": "Rincian"}), "pemeriksaan_akhir", asli=q)
    st.caption(f"{angka((q.status == 'PASS').sum())} dari {angka(len(q))} pemeriksaan lulus. Anotasi watermark perlu ditinjau karena label manusia belum ada.")
with st.expander("Uji coba XAI pada data validasi"):
    q = data.tabel("xai_pilot.csv")
    nama = {"tag": "Kode", "metode": "Metode", "status": "Status", "detik": "Detik", "fraksi_sah": "Fraksi sah", "galat_probabilitas_maks": "Selisih probabilitas"}
    tema.tabel(q.rename(columns=nama), "xai_pilot", {"Detik": tema.des(3), "Fraksi sah": tema.bulat, "Selisih probabilitas": tema.des(5)}, asli=q)
    st.caption("Ketiga metode dicoba pada citra validasi sebelum data uji dibuka, supaya masalah teknis tidak ditemukan setelah melihat data uji.")
with st.container(horizontal=True):
    tautan("perbandingan", "Lihat hasil pada data uji")
    tautan("reproduksibilitas", "Lihat langkah pengulangan")
tema.kaki("validasi-checkpoint")
