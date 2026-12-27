import streamlit as st

from core import bobot, data, narasi
from core.format import angka, persen, pp, selang
from core.pengaturan import ARSITEKTUR, JUDUL, KELAS, PERINGATAN
from ui import grafik as g
from ui import komponen_web as kw
from ui import tema
from ui.navigasi import tautan

A, B = narasi.A, narasi.B
r, u, k, x = data.ringkasan(), narasi.unggul(), data.kelas(), data.xai()
d = x.set_index(["tag", "metode"])
ok = data.tabel("intervensi.csv").query("jenis == 'oklusi'").set_index("tag")


def angka_besar(*butir) -> None:
    st.html('<ul class="ds-angka">' + "".join(f"<li><b>{n}</b>{t}</li>" for n, t in butir) + "</ul>")


def masalah():
    angka_besar((str(len(KELAS)), "kelas penyakit dan lesi kulit"), ("2", "arsitektur yang dibandingkan"), ("3", "metode penjelasan yang diukur"))


def dataset():
    a, b = tema.kolom([1.5, 1], gap="large", vertical_alignment="center")
    with a:
        g.tampil(g.distribusi(k), "pres_data")
    with b:
        angka_besar((angka(r["lolos"]), "citra lolos pemeriksaan"), (angka(r["duplikat_eksak"] + r["konflik_label"]), "salinan dan label bertentangan dikeluarkan"), ("0", "irisan antara data latih dan data uji"))


def metode():
    kw.mikro([("224 × 224 × 3", "Citra masuk", "Foto diseragamkan dan dinormalisasi."), ("7 × 7 fitur", "Pola dikenali", "ConvNeXt-Tiny atau ResNet50."), ("10 skor", "Probabilitas", "Softmax membagi skor ke 10 kelas."), ("Peta 224 × 224", "Penjelasan", "Grad-CAM++, LIME, atau SHAP.")])


def evaluasi_model():
    a, b = tema.kolom([1.35, 1], gap="large", vertical_alignment="center")
    with a:
        g.tampil(g.berpasangan([dict(nama=n, CN=u["a"][c], RN=u["b"][c]) for n, c in (("Akurasi", "accuracy"), ("Balanced accuracy", "balanced"), ("Macro-F1", "macro_f1"), ("Top-3 accuracy", "top3"))], "Nilai pada data uji", tinggi=340), "pres_model")
    with b:
        angka_besar((pp(u["k"]["acc"], 2), f"akurasi, interval 95% {selang(u['k']['acc_lo'], u['k']['acc_hi'], 2, True)}"), (pp(u["k"]["f1"], 2), f"macro-F1, interval 95% {selang(u['k']['f1_lo'], u['k']['f1_hi'], 2, True)}"))


def evaluasi_xai():
    a, b = tema.kolom([1.35, 1], gap="large", vertical_alignment="center")
    with a:
        g.tampil(g.xai_gain(x), "pres_xai")
    with b:
        angka_besar((angka(d.gain[A, "LIME"], 3, True), "gain LIME, paling setia"), (f"{angka(d.detik[A, 'Grad-CAM++'], 3)} detik", "Grad-CAM++, paling cepat"), (angka(d.rho_kecerahan[A, "SHAP"], 3), "ρ kecerahan SHAP, bertanda dan stabil"))


def demonstrasi():
    s = [bobot.status(a, tunggu=False) for a in ARSITEKTUR]
    siap, diunduh = all(x.siap for x in s), any(x.kode == "menunggu" for x in s)
    a, b = tema.kolom(2, gap="large")
    with a:
        st.markdown("**Urutan yang disarankan**\n1. Buka Satu foto, pilih foto contoh, lalu jalankan analisis.\n2. Coba gambar yang bukan kulit untuk menunjukkan penolakan.\n3. Buka Penjelasan prediksi dan bandingkan ketiga peta.\n4. Unggah beberapa foto sekaligus dan unduh ringkasannya.")
    with b:
        st.markdown(f"**Status.** {'Kedua model siap dipakai.' if siap else 'Bobot model sedang diunduh dan siap dalam waktu sekitar satu menit.' if diunduh else 'Bobot model belum dipasang, jadi demonstrasi hanya dapat menunjukkan pemeriksaan berkas, mutu foto, dan penolakan gambar di luar cakupan.'}")
        with st.container(horizontal=True):
            tautan("satu-foto", "Satu foto")
            tautan("penjelasan-prediksi", "Penjelasan")
            tautan("banyak-foto", "Banyak foto")
            tautan("kamera", "Kamera")


def penutup():
    a, b = tema.kolom(2, gap="large")
    a.html(f'<ul class="ds-daftar"><li><b>Model</b>ConvNeXt-Tiny lebih baik, dengan akurasi {persen(u["a"].accuracy)} dan macro-F1 {angka(u["a"].macro_f1, 4)}.</li><li><b>Penjelasan</b>LIME paling setia, Grad-CAM++ paling cepat, SHAP bertanda dan stabil.</li>'
           f'<li><b>Watermark</b>Menutup watermark mengganti {persen(ok.ganti_label[A], 0)} prediksi ConvNeXt-Tiny. Guard belum menyelesaikannya.</li></ul>')
    luar = narasi.luar()
    b.html(f'<ul class="ds-daftar"><li><b>Satu dataset dan satu seed</b>{narasi.kalimat_ponsel(luar) if luar else "Uji eksternal belum dilakukan."}</li><li><b>Subset XAI kecil</b>20 citra, dua per kelas.</li><li><b>Bukan alat diagnosis</b>Kelas kulit sehat tidak ada, dan belum ada validasi klinis.</li></ul>')


SLIDE = [
    ("Masalah", "Dapatkah AI mengenali penyakit kulit dan menjelaskan alasannya?", "Banyak penyakit kulit tampak mirip. Model yang akurat saja belum cukup, karena pemakainya perlu tahu bagian foto mana yang menentukan jawaban.", masalah,
     f"Buka dengan judul penelitian: {JUDUL}. Sebutkan bahwa kebaruan utamanya adalah perbandingan adil dua arsitektur, pemeriksaan watermark, dan pengukuran tiga metode XAI.", 40),
    ("Dataset", f"{angka(r['lolos'])} citra, dibersihkan sebelum dibagi", "Salinan dan label yang bertentangan dikeluarkan. Foto yang mirip selalu berada di satu bagian data, sehingga data uji tidak bocor ke data latih.", dataset,
     f"Tekankan ketimpangan kelas: {k.loc[k.lolos.idxmax()].kelas} jauh lebih banyak daripada {k.loc[k.lolos.idxmin()].kelas}. Itulah alasan macro-F1 dipakai.", 60),
    ("Metode", "Dua arsitektur, aturan yang sama", f"Delapan konfigurasi dilatih: dua arsitektur, dengan dan tanpa Watermark Guard, pada dua tahap. Checkpoint dipilih dari data validasi sebelum data uji dibuka.", metode,
     "Jelaskan tahap 1 dan tahap 2 dengan singkat. Bila ditanya soal kebocoran, sebutkan kunci data uji dan pemeriksaan irisan.", 60),
    ("Evaluasi model", "ConvNeXt-Tiny lebih baik pada semua ukuran", f"Kedua model dinilai pada {angka(u['a'].n)} citra uji yang sama. Interval kepercayaan selisihnya tidak memuat nol.", evaluasi_model,
     f"Sebutkan angka utama: akurasi {persen(u['a'].accuracy)} dibanding {persen(u['b'].accuracy)}. Tambahkan bahwa ConvNeXt-Tiny unggul pada {u['kelas']} dari 10 kelas.", 60),
    ("Evaluasi XAI", "LIME paling setia menjelaskan model", "Piksel yang ditunjuk setiap peta dikaburkan, lalu penurunan skornya dibandingkan dengan piksel acak. Semakin besar selisihnya, semakin setia peta itu.", evaluasi_xai,
     "Tegaskan bahwa gain bukan akurasi XAI. Bila ditanya mengapa bukan Grad-CAM++, tunjukkan gain-nya pada ConvNeXt-Tiny yang hampir nol.", 60),
    ("Demonstrasi", "Mencoba model pada foto", "Bagian ini dilakukan langsung. Hasilnya berasal dari model dan tidak disiapkan sebelumnya.", demonstrasi,
     "Siapkan foto sebelum ujian: beberapa citra dari data uji penelitian dan satu gambar yang bukan kulit. Pada foto ponsel dari luar dataset, model sering keliru, dan itu dapat ditunjukkan sebagai keterbatasan. Buka aplikasi beberapa menit lebih awal supaya server sudah aktif.", 90),
    ("Kesimpulan dan keterbatasan", "ConvNeXt-Tiny dan LIME adalah pilihan terbaik pada penelitian ini", PERINGATAN, penutup,
     "Tutup dengan keterbatasan, bukan hanya keunggulan. Sebutkan uji eksternal sebagai langkah berikutnya.", 50),
]

tema.kepala("presentasi", "Paparan tujuh langkah untuk ujian, dari masalah sampai kesimpulan. Semua angka diambil langsung dari data penelitian.", [(len(SLIDE), 0, "", "langkah"), (round(sum(s[5] for s in SLIDE) / 60), 0, " menit", "perkiraan waktu")])
i = st.session_state.setdefault("slide", 0)


def pindah(n: int) -> None:
    st.session_state["slide"] = max(0, min(len(SLIDE) - 1, st.session_state["slide"] + n))


def ke(n: int) -> None:
    st.session_state["slide"] = n


with st.container(horizontal=True, key="langkah_pres"):
    for n, s in enumerate(SLIDE):
        st.button(s[0], key=f"pres_{n}", on_click=ke, args=(n,), type="primary" if n == i else "tertiary")
nama, judul, isi, gambar, catatan, waktu = SLIDE[i]
st.progress((i + 1) / len(SLIDE))
with st.container(border=True, key="slide_isi"):
    st.html(f'<div class="ds-slide" style="min-height:0"><small>{nama}</small><h2>{judul}</h2><p>{isi}</p></div>')
    st.space("small")
    gambar()
a, b, c = st.columns([1, 1, 2.4], gap="small", vertical_alignment="center")
a.button("Sebelumnya", on_click=pindah, args=(-1,), disabled=i == 0, key="pres_mundur", shortcut="left", width="stretch")
b.button("Berikutnya", on_click=pindah, args=(1,), disabled=i == len(SLIDE) - 1, key="pres_maju", shortcut="right", type="primary", width="stretch")
c.caption(f"Langkah {i + 1} dari {len(SLIDE)}, sekitar {waktu} detik. Tombol panah kiri dan kanan juga dapat dipakai.")
if st.toggle("Tampilkan catatan pembicara", key="catatan_pres", help="Matikan sebelum layar dibagikan ke penguji."):
    tema.warta(f"<b>Catatan pembicara.</b> {catatan}", tenang=True)
with st.container(horizontal=True):
    tautan("tanya-jawab", "Latihan tanya jawab")
    tautan("temuan", "Baca temuan lengkap")
tema.kaki("presentasi")
