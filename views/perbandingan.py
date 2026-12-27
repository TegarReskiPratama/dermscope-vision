import pandas as pd
import streamlit as st

from core import data, narasi
from core.format import angka, gabung, persen, pp, selang
from core.pengaturan import SINGKAT, TAGS
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

METRIK = {"accuracy": "Akurasi", "balanced": "Balanced accuracy", "macro_precision": "Macro precision", "macro_recall": "Macro recall", "macro_f1": "Macro-F1", "weighted_f1": "Weighted F1", "top3": "Top-3 accuracy", "auc_ovr_macro": "Macro AUC"}
u, d, r = narasi.unggul(), data.konfigurasi().set_index("tag"), data.ringkasan()
a, b, k = u["a"], u["b"], u["k"]
tema.kepala("perbandingan", f"{u['model']} memberi hasil lebih baik daripada ResNet50 pada {angka(a.n)} citra uji yang sama.",
            [(a.accuracy * 100, 2, "%", "akurasi ConvNeXt-Tiny"), (b.accuracy * 100, 2, "%", "akurasi ResNet50"), (k["f1"], 2, " poin", "selisih macro-F1")])
mode = st.segmented_control("Yang dibandingkan", ["Pilihan validasi", "Semua konfigurasi"], default="Pilihan validasi", key="mode_banding", help="Pilihan validasi hanya memuat checkpoint terbaik tiap arsitektur, CN-O2 dan RN-O2.") or "Pilihan validasi"

if mode == "Pilihan validasi":
    menang = [n for c, n in METRIK.items() if a[c] > b[c]]
    kalah = [SINGKAT[i] for i, (x, y) in enumerate(zip(data.per_kelas(narasi.A).f1, data.per_kelas(narasi.B).f1)) if x <= y]
    st.html(f'<div class="ds-kunci"><h3>Jawaban singkat: {u["model"]}</h3><p>{narasi.model_terbaik()} {narasi.selisih_model()} '
            f'{u["model"]} juga unggul pada {len(menang)} dari {len(METRIK)} ukuran dan pada {u["kelas"]} dari 10 kelas menurut F1.' + (f' ResNet50 unggul pada {gabung(kalah)}.' if kalah else "") + "</p></div>")
    st.space("small")
    c1, c2 = tema.kolom([1.15, 1], gap="large")
    with c1:
        tema.subjudul("Delapan ukuran kinerja")
        g.tampil(g.berpasangan([dict(nama=n, CN=a[c], RN=b[c]) for c, n in METRIK.items()], "Nilai pada data uji", tinggi=470), "metrik_pilihan")
        tema.bukti("konfigurasi.csv", f"proporsi pada {angka(a.n)} citra uji", "AUC dihitung one-vs-rest lalu dirata-ratakan antar kelas.")
    with c2:
        tema.subjudul("Seberapa pasti selisihnya?")
        g.tampil(g.selisih([dict(nama="Akurasi", nilai=k["acc"], lo=k["acc_lo"], hi=k["acc_hi"], warna=g.CN), dict(nama="Macro-F1", nilai=k["f1"], lo=k["f1_lo"], hi=k["f1_hi"], warna=g.CN)], "ConvNeXt-Tiny dikurangi ResNet50 (poin persentase)", 3), "delta_pilihan")
        tema.bukti("kontras.csv", f"poin persentase, interval 95% dari {angka(r['replikasi_bootstrap'])} bootstrap per grup", "Nilai positif berarti ConvNeXt-Tiny lebih tinggi.")
        st.markdown("**Biaya kedua model**")
        m = data.tabel("muat_ulang_cpu.csv").set_index("tag")
        tema.tabel(pd.DataFrame([{"Ukuran": "Parameter (juta)", "ConvNeXt-Tiny": a.param_total / 1e6, "ResNet50": b.param_total / 1e6}, {"Ukuran": "Berkas bobot (MiB)", "ConvNeXt-Tiny": m.loc[narasi.A].ukuran_mib, "ResNet50": m.loc[narasi.B].ukuran_mib},
                                 {"Ukuran": "Waktu per citra di GPU (ms)", "ConvNeXt-Tiny": a.ms_per_image, "ResNet50": b.ms_per_image}]), "biaya", {"ConvNeXt-Tiny": tema.des(2), "ResNet50": tema.des(2)}, unduh=False)
    tema.tiga(
        f"ConvNeXt-Tiny lebih tinggi pada {gabung([n.lower() for n in menang[:3]] + [f'{len(menang) - 3} ukuran lain'])}. Selisih akurasinya {pp(k['acc'], 3)} dan selisih macro-F1 {pp(k['f1'], 3)}.",
        f"Interval 95% untuk akurasi {selang(k['acc_lo'], k['acc_hi'], 3, True)} dan macro-F1 {selang(k['f1_lo'], k['f1_hi'], 3, True)} tidak memuat nol. Keunggulannya konsisten saat citra uji diambil ulang per grup, tetapi besarnya sedang.",
        "Interval ini hanya mencakup variasi citra uji. Variasi antar-seed, dataset lain, dan kondisi klinis belum diuji, sehingga hasil ini berlaku untuk dataset dan protokol ini.")
    with st.expander("Kapan ResNet50 masih layak dipertimbangkan?"):
        st.markdown(f"Berkas bobot ResNet50 lebih kecil {angka(m.loc[narasi.A].ukuran_mib - m.loc[narasi.B].ukuran_mib, 1)} MiB dan parameternya lebih sedikit {angka((a.param_total - b.param_total) / 1e6, 1)} juta. Pada pengukuran GPU penelitian ini, ConvNeXt-Tiny tetap lebih cepat per citra "
                    f"({angka(a.ms_per_image, 2)} ms dibanding {angka(b.ms_per_image, 2)} ms). Jadi alasan memilih ResNet50 terbatas pada ukuran berkas, bukan pada kinerja atau kecepatan.")
else:
    tema.subjudul("Delapan konfigurasi, delapan ukuran")
    g.tampil(g.panas(d.loc[TAGS, list(METRIK)].to_numpy(), list(METRIK.values()), TAGS, "persen", "Nilai", 440), "panas_semua")
    tema.bukti("konfigurasi.csv", f"proporsi pada {angka(a.n)} citra uji", "Warna lebih gelap berarti nilai lebih tinggi.")
    st.space("small")
    tema.subjudul("Pengaruh satu faktor pada satu waktu", "Tiap baris hanya mengubah satu faktor. Titik adalah selisihnya, garis adalah interval 95%.")
    jenis = {"Arsitektur": "arsitektur", "Fine-tuning": "fine-tuning", "Watermark Guard": "guard"}
    c1, c2 = st.columns(2)
    pilih = c1.segmented_control("Faktor", list(jenis), default="Arsitektur", key="faktor") or "Arsitektur"
    ukur = c2.segmented_control("Ukuran", ["Macro-F1", "Akurasi"], default="Macro-F1", key="ukuran_kontras") or "Macro-F1"
    kx = data.tabel("kontras.csv")
    q = kx[kx.jenis == jenis[pilih]]
    baris = []
    for x in q.itertuples():
        # Arsitektur ditampilkan sebagai ConvNeXt-Tiny dikurangi ResNet50, sama dengan mode pilihan validasi.
        awal, akhir = (x.B, x.A) if pilih == "Arsitektur" else (x.A, x.B)
        z = data.kontras(awal, akhir)
        s = "f1" if ukur == "Macro-F1" else "acc"
        baris.append(dict(nama=f"{akhir} − {awal}", nilai=z[s], lo=z[f"{s}_lo"], hi=z[f"{s}_hi"], warna=g.CN if pilih == "Arsitektur" else g.WARNA_ARCH[akhir[:2]], simbol="circle" if akhir[:2] == "CN" else "diamond"))
    g.tampil(g.selisih(baris, f"Selisih {ukur.lower() if ukur == 'Akurasi' else 'macro-F1'} (poin persentase)", 2), "kontras_semua")
    tema.bukti("kontras.csv", f"poin persentase, {angka(a.n)} citra uji berpasangan")
    lewat = [x["nama"] for x in baris if x["lo"] <= 0 <= x["hi"]]
    besar = max(baris, key=lambda x: abs(x["nilai"]))
    tema.tiga(
        f"Selisih terbesar pada faktor ini {angka(besar['nilai'], 2, True)} poin, pada {besar['nama']}." + (f" Interval {gabung(lewat)} memuat nol." if lewat else " Tidak ada interval yang memuat nol."),
        {"Arsitektur": "ConvNeXt-Tiny lebih tinggi pada keempat pasangan. Keunggulannya paling jelas saat fine-tuning dipakai atau saat guard dipasang.", "Fine-tuning": "Membuka tahap terakhir backbone menaikkan hasil pada keempat jalur, sehingga head-only saja tidak cukup.",
         "Watermark Guard": "Guard menurunkan hasil pada keempat pasangan, dan penurunan terbesar ada pada ResNet50."}[pilih] + (" Pasangan yang intervalnya memuat nol belum menunjukkan perbedaan yang jelas." if lewat else ""),
        "Interval dihitung untuk tiap pasangan tanpa koreksi perbandingan ganda, dan hanya dari satu seed. Bacalah sebagai besaran efek, bukan pembuktian akhir.")
    st.space("small")
    tema.subjudul("Tabel lengkap")
    t = d.loc[TAGS, list(METRIK)].reset_index().rename(columns={"tag": "Kode", **METRIK})
    tema.tabel(t, "semua_metrik", {n: tema.pct() for n in METRIK.values()})
with st.container(horizontal=True):
    tautan("kinerja-kelas", "Lihat kinerja per kelas")
    tautan("matriks-konfusi", "Lihat kelas yang tertukar")
    tautan("temuan", "Baca jawaban penelitian")
tema.kaki("perbandingan")
