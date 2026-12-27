import streamlit as st

from core import data, narasi
from core.format import angka, persen, pp, selang
from core.pengaturan import KELAS
from ui import tema
from ui.navigasi import tautan

A, B = narasi.A, narasi.B
u, x = narasi.unggul(), data.xai().set_index(["tag", "metode"])
iv = data.tabel("intervensi.csv")
ok = iv[iv.jenis == "oklusi"].set_index("tag")
ef = data.tabel("efek_guard.csv").query("jenis == 'geser'").set_index(["original", "guard"])
fa, fb = narasi.dampak_tahap("CN"), narasi.dampak_tahap("RN")
ga, gb = data.kontras(A, "CN-G2"), data.kontras(B, "RN-G2")
pk = data.per_kelas(A)
tema.kepala("temuan", "ConvNeXt-Tiny memberi klasifikasi terbaik, dan LIME memberi penjelasan paling setia. Watermark masih memengaruhi kedua model.",
            [(u["model"], 0, "", "model terbaik"), (narasi.xai_ringkas()["fidelity"][A], 0, "", "XAI paling setia")])
tema.subjudul("Pertanyaan penelitian", "Bagaimana arsitektur, pembukaan tahap terakhir, dan pembatasan fitur memengaruhi klasifikasi serta sensitivitas terhadap tulisan pada citra? Pertanyaan ini dijawab dalam enam temuan.")
st.space("small")


def iv_teks(k: dict) -> str:
    return selang(k["f1_lo"], k["f1_hi"], 3, True)


temuan = [
    ("Arsitektur mana yang lebih baik?", f"{u['model']}, dengan selisih sedang tetapi konsisten", f"{narasi.model_terbaik()} {narasi.selisih_model()} ConvNeXt-Tiny unggul pada {u['kelas']} dari 10 kelas menurut F1.",
     f"<b>Kuat dalam protokol ini.</b> {angka(u['a'].n)} citra uji berpasangan, {angka(data.ringkasan()['replikasi_bootstrap'])} bootstrap per grup.", "perbandingan", "Lihat perbandingan model"),
    ("Apakah membuka tahap terakhir membantu?", "Ya, pada keempat jalur", f"Fine-tuning menaikkan macro-F1 {pp(fa['f1'], 2)} {iv_teks(fa)} pada ConvNeXt-Tiny dan {pp(fb['f1'], 2)} {iv_teks(fb)} pada ResNet50. Kepala klasifikasi saja belum cukup untuk membedakan 10 kelas ini.",
     "<b>Kuat dalam protokol ini.</b> Tidak ada interval yang memuat nol.", "arsitektur", "Lihat jalur tahap 1 ke tahap 2"),
    ("Apakah watermark memengaruhi prediksi?", "Ya, pada kedua model terpilih", f"Menutup watermark mengubah skor {angka(ok.absolut_bersih[A], 3, True)} {selang(ok.bersih_lo[A], ok.bersih_hi[A], 3, True)} lebih besar daripada menutup area lain pada ConvNeXt-Tiny, dan {angka(ok.absolut_bersih[B], 3, True)} {selang(ok.bersih_lo[B], ok.bersih_hi[B], 3, True)} pada ResNet50. "
     f"Prediksi berganti pada {persen(ok.ganti_label[A], 0)} dan {persen(ok.ganti_label[B], 0)} citra.", f"<b>Eksploratif.</b> n = {angka(ok.n[A])} citra, dan detektornya belum divalidasi manusia.", "sensitivitas-watermark", "Lihat percobaan watermark"),
    ("Apakah Watermark Guard menyelesaikannya?", "Belum terbukti, dan ada biayanya", f"Dengan guard, macro-F1 berubah {pp(ga['f1'], 3)} pada ConvNeXt-Tiny dan {pp(gb['f1'], 3)} pada ResNet50. Terhadap watermark di lokasi lain, kepekaan ConvNeXt-Tiny berubah {angka(ef.delta_bersih[A, 'CN-G2'], 4, True)} {selang(ef.delta_lo[A, 'CN-G2'], ef.delta_hi[A, 'CN-G2'], 4, True)} "
     f"dan ResNet50 {angka(ef.delta_bersih[B, 'RN-G2'], 4, True)} {selang(ef.delta_lo[B, 'RN-G2'], ef.delta_hi[B, 'RN-G2'], 4, True)}. Karena itu kedua model terpilih tidak memakai guard.",
     f"<b>Kuat untuk kinerja, eksploratif untuk kepekaan.</b> Kepekaan diukur pada n = {angka(ef.n[A, 'CN-G2'])} citra.", "watermark-guard", "Pelajari Watermark Guard"),
    ("Metode XAI mana yang paling tepat?", "LIME untuk kesetiaan, Grad-CAM++ untuk pratinjau", f"{narasi.xai_terbaik()} SHAP menjadi pilihan ketika arah kontribusi yang stabil diperlukan, dengan gain {angka(x.gain[A, 'SHAP'], 3, True)} dan {angka(x.gain[B, 'SHAP'], 3, True)}.",
     f"<b>Eksploratif.</b> n = {angka(x.n_gain[A, 'LIME'])} citra, dua per kelas, tanpa interval.", "perbandingan-xai", "Lihat perbandingan XAI"),
    ("Kelas mana yang masih sulit?", "Kelompok ruam", f"F1 ConvNeXt-Tiny terendah ada pada {KELAS[int(pk.f1.idxmin())]} ({angka(pk.f1.min(), 3)}), diikuti {KELAS[int(pk.f1.sort_values().index[1])]} ({angka(pk.f1.sort_values().iloc[1], 3)}). F1 tertinggi {KELAS[int(pk.f1.idxmax())]} ({angka(pk.f1.max(), 3)}). Kekeliruan hampir selalu terjadi di antara kelas dengan jenis citra yang sama.",
     f"<b>Cukup.</b> Kelas terkecil hanya {angka(pk.n.min())} citra uji.", "analisis-kesalahan", "Lihat analisis kesalahan"),
]
for i, (tanya, jawab, isi, kuat, slug, teks) in enumerate(temuan, 1):
    a, b = st.columns([1, 2.6], gap="large")
    a.html(f'<p class="ds-tanya"><b>{i}</b>{tanya}</p>')
    with b:
        st.html(f'<div class="ds-jawab"><h3>{jawab}</h3><p>{isi}</p><p class="kuat">Kekuatan bukti: {kuat}</p></div>')
        tautan(slug, teks)
    st.space("small")

tema.subjudul("Kesimpulan")
st.html(f'<div class="ds-kunci"><p>Pada dataset dan protokol ini, <b>ConvNeXt-Tiny dengan partial fine-tuning tanpa guard (CN-O2)</b> adalah model terbaik, dengan akurasi {persen(u["a"].accuracy)} dan macro-F1 {angka(u["a"].macro_f1, 4)}. '
        "Untuk menjelaskan keputusannya, <b>LIME</b> paling setia terhadap model. Kedua model masih peka terhadap watermark, sehingga hasilnya perlu dibaca sebagai demonstrasi akademik. "
        + (narasi.kalimat_ponsel(luar) if (luar := narasi.luar()) else "Keduanya belum diuji pada data eksternal.") + "</p></div>")
with st.container(horizontal=True):
    tautan("keterbatasan", "Baca keterbatasan")
    tautan("presentasi", "Buka mode presentasi")
tema.kaki("temuan")
