import pandas as pd
import streamlit as st

from core import data, domain_check, eksternal, narasi
from core.domain_check import info_gerbang
from core.format import angka, persen, selang
from core.pengaturan import PILIHAN
from core.referensi import SEMUA
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

u = info_gerbang()["uji"]
hasil = data.isi_json(eksternal.RINGKASAN) if data.ada(eksternal.RINGKASAN) else None
if hasil:
    tema.kepala("uji-eksternal", f"Kedua model diuji pada {angka(hasil['n'])} citra dari {hasil['nama']}, sumber yang tidak dipakai saat pelatihan.", [(hasil["n"], 0, "", "citra eksternal"), (hasil["kelompok"], 0, "", "kelompok pasien atau lesi")])
    tema.subjudul("Hasil pada data eksternal", f"Sumber: {hasil['nama']}. Lisensi: {hasil['lisensi']}. Kelas yang diuji: {', '.join(hasil['kelas'])}.")
    b = {t: hasil["model"][t] for t in (narasi.A, narasi.B) if t in hasil["model"]}
    if len(b) == 2:
        x, y = b[narasi.A], b[narasi.B]
        g.tampil(g.berpasangan([dict(nama=n, CN=x[k], RN=y[k]) for k, n in (("accuracy", "Akurasi"), ("balanced", "Balanced accuracy"), ("macro_f1", "Macro-F1"), ("top3", "Top-3 accuracy"))], "Nilai pada data eksternal"), "eksternal")
    tema.tabel(pd.DataFrame([{"Kode": t, "Akurasi": v["accuracy"], "IK 95% akurasi": selang(v["acc_lo"] * 100, v["acc_hi"] * 100, 1) + " %", "Balanced accuracy": v["balanced"], "Macro-F1": v["macro_f1"], "Lolos penyaring": v["cakupan"], "Akurasi pada yang lolos": v["accuracy_lolos"]} for t, v in b.items()]), "eksternal",
               {k: tema.pct() for k in ("Akurasi", "Balanced accuracy", "Macro-F1", "Lolos penyaring", "Akurasi pada yang lolos")})
    tema.tiga(f"Akurasi {narasi.A} pada data eksternal {persen(x['accuracy'], 1)}, sedangkan pada data uji internal {persen(data.model(narasi.A).accuracy, 1)}." if len(b) == 2 else "Hasil tersedia untuk satu model.",
              "Selisih dari data uji internal menunjukkan seberapa jauh model bertahan pada sumber foto baru.", hasil.get("catatan") or "Hasil hanya mewakili satu dataset dan kelas yang tersedia di dalamnya.")
else:
    tema.kepala("uji-eksternal", "Belum dilakukan. Semua kinerja di aplikasi ini berasal dari satu dataset, sehingga kemampuannya pada foto dari sumber lain belum diketahui.", [("Belum dilakukan", 0, "", "status uji eksternal")])
    tema.warta("<b>Belum ada angka kinerja eksternal.</b> Foto yang diunggah pengunjung tidak pernah dihitung sebagai data uji, karena label sebenarnya tidak diketahui.")
    st.space("small")
    tema.subjudul("Mengapa uji eksternal penting?", "Data latih dan data uji berasal dari kumpulan yang sama. Model bisa saja mengenali gaya foto, kamera, atau watermark dari kumpulan itu. Kinerja pada sumber lain biasanya lebih rendah, dan besarnya penurunan hanya bisa diketahui lewat pengujian.")

st.space("small")
tema.subjudul("Protokol pengujian")
st.html('<ol class="ds-langkah"><li><b>Kunci model</b>Pakai checkpoint CN-O2 dan RN-O2 apa adanya. Checkpoint dan ambang tidak boleh diubah setelah hasil terlihat.</li><li><b>Pilih sumber baru</b>Gunakan dataset berlabel dokter dengan izin yang jelas dan sumber yang berbeda dari data latih.</li>'
        '<li><b>Periksa tumpang tindih</b>Bandingkan SHA-256 dan pHash dengan data latih. Citra yang sama atau mirip dikeluarkan.</li><li><b>Petakan kelas</b>Hanya kelas yang definisinya sama yang dipakai. Kelas lain dicatat, bukan dipaksakan.</li>'
        '<li><b>Jalankan kedua model</b>Praproses dan urutan kelas sama dengan aplikasi. Citra yang ditolak penyaring dilaporkan terpisah.</li><li><b>Laporkan dengan interval</b>Akurasi, balanced accuracy, macro-F1, dan recall per kelas dengan bootstrap per pasien atau lesi.</li></ol>')
st.space("small")
a, b = tema.kolom([1.35, 1], gap="large")
with a:
    tema.subjudul("Skema data")
    st.dataframe(pd.DataFrame(eksternal.SKEMA, columns=["Kolom", "Sifat", "Isi", "Contoh"]), hide_index=True, width="stretch")
    st.download_button("Unduh templat CSV", eksternal.templat(), "templat_uji_eksternal.csv", "text/csv", icon=":material/download:", on_click="ignore")
with b:
    tema.subjudul("Menjalankan secara lokal")
    st.markdown("Pengujian dijalankan di komputer sendiri, sehingga foto pasien tidak perlu diunggah.")
    st.code("python tools/evaluate_external.py --data <folder> --csv daftar.csv", language=None, wrap_lines=True)
    st.markdown("Tambahkan `--tampilkan` untuk menaruh ringkasannya di halaman ini. Nama berkas dan hasil per citra tetap berada di komputer Anda.")
tema.subjudul("Calon dataset", "Kedua dataset ini belum dipakai di penelitian. Kesesuaian kelas, lisensi, dan tumpang tindih tetap harus diperiksa sebelum dipakai.")
c1, c2 = st.columns(2, gap="large")
c1.markdown(f"**[PAD-UFES-20]({SEMUA['pad'].tautan})** memuat 2.298 foto lesi dari ponsel pada 1.373 pasien. Kelas BCC, melanoma, nevus, dan keratosis seboroik beririsan dengan penelitian ini.")
c2.markdown(f"**[Fitzpatrick 17k]({SEMUA['fitz'].tautan})** memuat 16.577 foto klinis dari 114 kondisi kulit, lengkap dengan perkiraan tipe kulit. Cocok untuk memeriksa kelas ruam dan keadilan antar tipe kulit.")

st.space("small")
tema.subjudul("Yang sudah diuji di luar dataset penelitian", "Penyaring foto diuji pada data terbuka. Pengujian ini hanya menilai apakah foto kulit diterima dan foto lain ditolak. Ini bukan akurasi klasifikasi penyakit.")
WARNA = {"in": "#0B8FA3", "out": "#6B7A92"}
c1, c2 = tema.kolom([1.5, 1], gap="large", vertical_alignment="center")
with c1:
    g.tampil(g.batang_terima([dict(nama=v["nama"], nilai=v["proporsi_diterima"], n=v["n"], lo=v["ik95"][0], hi=v["ik95"][1], warna=WARNA[v["peran"]]) for v in u["per_sumber"].values()]), "uji_gerbang")
    st.html('<p class="ds-bukti"><b>Sumber</b> uji penyaring foto, data terbuka yang tidak dipakai saat melatihnya. <b>Unit</b> porsi foto yang diterima dengan interval 95%. Hijau kebiruan seharusnya diterima, abu-abu seharusnya ditolak.</p>')
with c2:
    st.markdown(f"Penyaring menerima **{persen(u['penerimaan_in'], 1)}** foto kulit dan meloloskan **{persen(u['ood_lolos'], 1)}** gambar lain, dengan AUROC {angka(u['auroc'], 4)}.")
    x = u["per_sumber"]["body"]
    st.markdown(f"Titik lemahnya adalah foto bagian tubuh tanpa keluhan. {angka(x['diterima'])} dari {angka(x['n'])} foto seperti itu masih lolos, jadi foto kulit sehat bisa tetap mendapat nama penyakit.")
    t = u["per_tipe_kulit"]
    rendah = min((v for v in t.values() if v["n"] >= 50), key=lambda v: v["proporsi_diterima"])
    st.markdown(f"Menurut tipe kulit Fitzpatrick, foto yang diterima berkisar dari {persen(min(v['proporsi_diterima'] for v in t.values()), 1)} sampai {persen(max(v['proporsi_diterima'] for v in t.values()), 1)}. Tipe VI hanya diwakili {angka(t['FST6']['n'])} foto, sehingga perkiraannya belum pasti.")

st.space("small")
tema.subjudul("Penolakan oleh setiap model", "Setelah lolos penyaring foto, skor setiap model diperiksa sekali lagi. Ambangnya terikat pada bobot model itu.")
kal = domain_check.laporan_kalibrasi()
if kal:
    porsi = lambda m, p: m["laporan"]["gabungan"][p]["proporsi"]
    tema.tabel(pd.DataFrame([{"Kode": PILIHAN[x], "Skor": {"energy": "Energi", "msp": "Softmax tertinggi"}[m["skor"]], "AUROC": m["laporan"]["auroc"], "Foto dalam 10 kelas diterima": porsi(m, "in"), "Gambar lain lolos": porsi(m, "out"),
                              "Penyakit di luar 10 kelas lolos": porsi(m, "dekat"), "Cakupan foto berlabel": m["laporan"]["berlabel"]["cakupan"], "Akurasi pada yang diterima": m["laporan"]["berlabel"]["akurasi_diterima"]} for x, m in kal.items()]), "penolakan_model",
               {"AUROC": tema.des(4), **{k: tema.pct() for k in ("Foto dalam 10 kelas diterima", "Gambar lain lolos", "Penyakit di luar 10 kelas lolos", "Cakupan foto berlabel", "Akurasi pada yang diterima")}})
    m = next(iter(kal.values()))
    st.markdown(f"Ambang dipilih dari {angka(m['n_in'])} foto kulit dan {angka(m['n_out'])} gambar lain, lalu diukur pada bagian lain yang tidak dipakai memilih. {m['catatan']} Angka ini terpisah dari metrik klasifikasi pada data uji penelitian.")
else:
    st.markdown("Ambang untuk CN-O2 dan RN-O2 **belum dikalibrasi**, karena bobot keduanya belum terpasang. Sampai kalibrasi selesai, aplikasi menahan nama kelas dan menampilkan pesan bahwa pemeriksaan di luar cakupan belum tervalidasi.")
    st.code("python tools/calibrate_ood.py --data-terbuka", language=None)
with st.container(horizontal=True):
    tautan("keterbatasan", "Baca semua keterbatasan")
    tautan("privasi-panduan", "Cara foto diproses")
tema.kaki("uji-eksternal")
