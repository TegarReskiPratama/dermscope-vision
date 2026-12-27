import streamlit as st

from core import data
from core.format import angka
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

d, w = data.konfigurasi(), data.tabel("estimasi_waktu.csv")
tema.kepala("konfigurasi", "Delapan konfigurasi menggabungkan dua arsitektur, dua kondisi watermark, dan dua tahap pelatihan.",
            [(len(d), 0, "", "konfigurasi"), (4, 0, "", "jalur pelatihan"), (int(d.epoch_dijalankan.sum()), 0, "", "epoch dijalankan")])
a, b = tema.kolom([1, 1.2], gap="large")
with a:
    tema.subjudul("Cara membaca kode")
    st.html('<ul class="ds-daftar"><li><b>CN atau RN</b>Arsitektur. CN untuk ConvNeXt-Tiny, RN untuk ResNet50.</li><li><b>O atau G</b>Kondisi. O memakai citra apa adanya, G menambahkan Watermark Guard.</li>'
            "<li><b>1 atau 2</b>Tahap. 1 hanya melatih kepala, 2 melanjutkan dengan membuka tahap terakhir backbone.</li></ul>")
    st.markdown("Contoh, **CN-O2** adalah ConvNeXt-Tiny tanpa guard yang sudah melewati fine-tuning. Kode ini dipakai di semua grafik dan tabel.")
with b:
    tema.subjudul("Aturan yang sama untuk semua")
    aturan = [("Optimizer", "AdamW, weight decay 0,0001"), ("Learning rate", f"{angka(d[d.tahap == 1].lr.iloc[0], 3)} pada tahap 1 dan {angka(d[d.tahap == 2].lr.iloc[0], 5)} pada tahap 2"),
              ("Batch", f"{angka(d.batch.iloc[0])} citra dengan presisi campuran"), ("Epoch paling banyak", f"{angka(d[d.tahap == 1].epoch_maks.iloc[0])} pada tahap 1 dan {angka(d[d.tahap == 2].epoch_maks.iloc[0])} pada tahap 2"),
              ("Berhenti lebih awal", "Setelah 5 epoch tanpa perbaikan macro-F1 validasi"), ("Loss", "Cross-entropy berbobot, dihitung dari data latih"),
              ("Augmentasi latih", "Rotasi sampai 12°, cermin, kecerahan dan kontras 10%"), ("Seed", angka(data.ringkasan()["seed"]))]
    import pandas as pd
    tema.tabel(pd.DataFrame(aturan, columns=["Aturan", "Nilai"]), "aturan", unduh=False)

st.space("small")
tema.subjudul("Hasil validasi menentukan pilihan", "Checkpoint terbaik tiap arsitektur dipilih dari data validasi, sebelum data uji dibuka.")
lihat = st.segmented_control("Ukuran", ["Macro-F1 validasi", "Loss validasi", "Macro-F1 uji", "Akurasi uji"], default="Macro-F1 validasi", key="ukuran_konfig") or "Macro-F1 validasi"
kol, fmt = {"Macro-F1 validasi": ("f1_validasi", "angka"), "Loss validasi": ("loss_validasi", "angka"), "Macro-F1 uji": ("macro_f1", "angka"), "Akurasi uji": ("accuracy", "persen")}[lihat]
g.tampil(g.konfigurasi(d, kol, lihat, fmt), "konfig")
tema.bukti("konfigurasi.csv", f"{angka(data.ringkasan()['validasi'])} citra validasi dan {angka(d.n.iloc[0])} citra uji")
p = d[d.pilihan_validasi].set_index("kode")
guard = d[(d.kondisi == "guard") & (d.tahap == 2)].set_index("kode")
tema.tiga(
    f"Macro-F1 validasi tertinggi dimiliki {p.loc['CN'].tag} ({angka(p.loc['CN'].f1_validasi, 4)}) dan {p.loc['RN'].tag} ({angka(p.loc['RN'].f1_validasi, 4)}). Keduanya tanpa guard dan memakai fine-tuning.",
    f"Pada kedua arsitektur, fine-tuning mengungguli head-only dan versi tanpa guard mengungguli versi guard. Penurunan akibat guard jauh lebih besar pada ResNet50, sampai {angka(guard.loc['RN'].f1_validasi, 4)}.",
    "Setiap konfigurasi dilatih satu kali dengan satu seed. Urutan yang selisihnya kecil dapat berubah pada seed lain.")

st.space("small")
tema.subjudul("Tabel lengkap")
c1, c2, c3 = st.columns(3)
fa = c1.pills("Arsitektur", list(dict.fromkeys(d.arsitektur)), selection_mode="multi", key="f_ars")
fk = c2.pills("Kondisi", ["original", "guard"], selection_mode="multi", key="f_kon")
ft = c3.pills("Tahap", [1, 2], selection_mode="multi", format_func=lambda t: f"Tahap {t}", key="f_tahap")
q = d[(d.arsitektur.isin(fa) if fa else True) & (d.kondisi.isin(fk) if fk else True) & (d.tahap.isin(ft) if ft else True)] if (fa or fk or ft) else d
nama = {"tag": "Kode", "arsitektur": "Arsitektur", "kondisi": "Kondisi", "pelatihan": "Pelatihan", "induk": "Bobot awal", "lr": "Learning rate", "epoch_dijalankan": "Epoch", "epoch_terbaik": "Terbaik", "param_dilatih": "Parameter dilatih",
        "f1_validasi": "F1 validasi", "loss_validasi": "Loss validasi", "macro_f1": "F1 uji", "accuracy": "Akurasi uji", "ms_per_image": "ms per citra"}
tema.tabel(q[list(nama)].rename(columns=nama), "konfigurasi", {"Learning rate": tema.des(5), "Epoch": tema.bulat, "Terbaik": tema.bulat, "Parameter dilatih": tema.bulat, "F1 validasi": tema.des(4), "Loss validasi": tema.des(4), "F1 uji": tema.des(4),
                                                                "Akurasi uji": tema.pct(), "ms per citra": tema.des(2)}, asli=q[list(nama)])
st.caption(f"Waktu ms per citra diukur dengan forward dan softmax setelah pemanasan pada {data.ringkasan()['perangkat']}, batch {angka(d.batch.iloc[0])}. Waktu di server aplikasi ini berbeda.")
with st.expander("Perkiraan lama pelatihan"):
    t = w.assign(arsitektur=w.arsitektur.map({"CN": "ConvNeXt-Tiny", "RN": "ResNet50"}))
    nw = {"arsitektur": "Arsitektur", "tahap": "Tahap", "detik_per_epoch": "Detik per epoch", "epoch_maks": "Epoch maksimum", "jam_semua_kondisi": "Jam untuk dua kondisi"}
    tema.tabel(t.rename(columns=nw), "estimasi", {"Detik per epoch": tema.des(1), "Jam untuk dua kondisi": tema.des(2)}, asli=t)
    st.caption("Perkiraan dari tiga batch per konfigurasi sebelum pelatihan penuh, dengan anggapan seluruh jatah epoch terpakai. ConvNeXt-Tiny tahap 1 diukur paling awal, jadi angkanya mungkin memuat penyiapan perangkat.")
tautan("riwayat-pelatihan", "Lihat kurva pelatihan tiap konfigurasi")
tema.kaki("konfigurasi")
