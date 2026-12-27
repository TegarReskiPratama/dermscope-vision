import pandas as pd
import streamlit as st

from core import data, domain_check, eksternal, narasi
from core.domain_check import info_gerbang
from core.format import angka, persen, selang, wilson
from core.pengaturan import PILIHAN
from core.referensi import SEMUA
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

u = info_gerbang()["uji"]
hasil = data.isi_json(eksternal.RINGKASAN) if data.ada(eksternal.RINGKASAN) else None
luar = narasi.luar()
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
elif luar:
    dalam, S = {"CN": data.model(narasi.A), "RN": data.model(narasi.B)}, {"isic": "Dermoskopi lain (ISIC 2018)", "scin": "Foto ponsel (SCIN)"}
    por = lambda s, x, k="benar", n="n": luar[s][x][k] / luar[s][x][n]
    tema.kepala("uji-eksternal", f"Uji eksternal yang lengkap belum dilakukan. Pemeriksaan awal pada {angka(sum(v['CN']['n'] for v in luar.values()))} foto dari sumber lain menunjukkan ketepatan yang turun jauh, terutama pada foto ponsel.",
                [(dalam["CN"].accuracy * 100, 1, "%", "ConvNeXt-Tiny pada data uji"), (por("isic", "CN") * 100, 1, "%", "pada dermoskopi lain"), (por("scin", "CN") * 100, 1, "%", "pada foto ponsel")])
    tema.subjudul("Ketepatan turun di luar dataset", "Kedua model dipakai apa adanya pada foto berlabel dari dua sumber terbuka. Ini pemeriksaan tambahan di aplikasi, bukan bagian dari percobaan di notebook.")
    g.tampil(g.berpasangan([dict(nama="Data uji penelitian", CN=dalam["CN"].accuracy, RN=dalam["RN"].accuracy)] + [dict(nama=n, CN=por(s, "CN"), RN=por(s, "RN")) for s, n in S.items()], "Akurasi Top-1"), "luar_dataset")
    tema.tabel(pd.DataFrame([{"Sumber": n, "Kode": PILIHAN[x], "Foto": luar[s][x]["n"], "Benar": luar[s][x]["benar"], "Akurasi": por(s, x), "IK 95%": selang(*(v * 100 for v in wilson(luar[s][x]["benar"], luar[s][x]["n"])), 1) + " %",
                              "Top-3": por(s, x, "benar_tiga"), "Eczema dan Atopic digabung": por(s, x, "benar_rumpun")} for s, n in S.items() for x in ("CN", "RN")]), "luar_dataset", {k: tema.pct(1) for k in ("Akurasi", "Top-3", "Eczema dan Atopic digabung")})
    p, q = luar["scin"]["CN"], luar["scin"]["RN"]
    tema.tiga(f"Akurasi ConvNeXt-Tiny turun dari {persen(dalam['CN'].accuracy, 1)} pada data uji menjadi {persen(por('isic', 'CN'), 1)} pada dermoskopi lain dan {persen(por('scin', 'CN'), 1)} pada foto ponsel. ResNet50 mengikuti pola yang sama.",
              f"Model mengenali foto yang mirip dengan data latihnya, dan gaya foto ponsel berbeda. Skor tinggi juga tidak menolong. Dari {angka(p['n_yakin'])} foto ponsel dengan skor ConvNeXt-Tiny paling sedikit 90%, hanya {angka(p['benar_yakin'])} yang benar.",
              f"Label dari sumber lain dipetakan ke 10 kelas. SCIN memakai satu label eksim, yaitu {angka(p['n_eksim'])} dari {angka(p['n'])} foto, tanpa memisahkan Atopic Dermatitis. Bila keduanya digabung, ConvNeXt-Tiny benar pada {persen(p['benar_rumpun'] / p['n'], 1)} dan ResNet50 pada {persen(q['benar_rumpun'] / q['n'], 1)}.")
    st.space("small")
    tema.subjudul("Mengapa uji yang lengkap tetap perlu?", "Pemeriksaan ini kecil dan hanya mencakup sembilan dari 10 kelas. Uji yang lengkap memerlukan dataset yang memang dirancang untuk itu, dengan label dokter untuk setiap kelas dan interval per pasien.")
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
tema.subjudul("Penyaring foto pada data terbuka", "Penyaring diuji terpisah dari model. Pengujian ini hanya menilai apakah foto kulit diterima dan foto lain ditolak. Ini bukan akurasi klasifikasi penyakit.")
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
