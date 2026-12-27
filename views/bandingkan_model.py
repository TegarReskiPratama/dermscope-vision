import pandas as pd
import streamlit as st

from core import data, narasi, sesi
from core.analisis import analisis_citra
from core.format import angka, persen
from core.pengaturan import ARSITEKTUR, KELAS, PILIHAN
from ui import foto, tema
from ui import grafik as g
from ui.navigasi import tautan

u = narasi.unggul()
tema.kepala("bandingkan-model", "Lihat bagaimana ConvNeXt-Tiny dan ResNet50 membaca foto yang sama, lalu cek rekam jejak keduanya pada kelas itu.",
            [(u["a"].accuracy * 100, 2, "%", "akurasi ConvNeXt-Tiny"), (u["b"].accuracy * 100, 2, "%", "akurasi ResNet50")])
siap = foto.kesiapan()
tema.subjudul("Pada foto Anda")
calon = [h for h in reversed(sesi.riwayat()) if h.status == "diterima"]
kelas = None
if calon:
    ids = [h.id for h in calon]
    aktif = st.session_state.get("terpilih")
    id_ = st.selectbox("Pilih hasil dari sesi ini", ids, index=ids.index(aktif) if aktif in ids else 0, format_func=lambda i: (lambda h: f"{h.nama}, {h.waktu:%H:%M}, ID {h.id}")(sesi.ambil(i)), key="bandingkan_id")
    h = sesi.ambil(id_)
    a, b = st.columns([1, 2.2], gap="large")
    with a:
        foto.gambar(h.citra.pratinjau, h.nama)
    with b:
        if len(h.model) < 2:
            lain = next(x for x in ARSITEKTUR if x not in h.model)
            st.markdown(f"Foto ini baru dihitung dengan {next(iter(h.model.values())).nama}.")
            if st.button(f"Hitung juga dengan {ARSITEKTUR[lain]}", type="primary", icon=":material/biotech:", key="lengkapi"):
                with st.spinner("Menghitung kedua model"):
                    baru = analisis_citra(h.citra, tuple(ARSITEKTUR), sumber=h.sumber, nama=h.nama)
                sesi.simpan(baru)
                st.rerun()
        foto.hasil(h, "bandingkan")
    kelas = h.model[h.diterima[0]].peringkat[0]["class_id"]
else:
    st.info("Belum ada foto yang diterima di sesi ini. Analisis satu foto dulu, lalu kembali ke sini. Rekam jejak per kelas di bawah tetap dapat dibuka.", icon=":material/image_search:")
    tautan("satu-foto", "Analisis satu foto")

st.space("small")
tema.subjudul("Rekam jejak kedua model per kelas", "Pilih kelas untuk melihat kinerja keduanya pada data uji penelitian.")
k = st.selectbox("Kelas", range(len(KELAS)), index=kelas or 0, format_func=lambda i: KELAS[i], key=f"kelas_banding_{kelas}")
p = {a: data.per_kelas(t).set_index("class_id").loc[k] for a, t in PILIHAN.items()}
a, b = tema.kolom([1.25, 1], gap="large")
with a:
    g.tampil(g.berpasangan([dict(nama=n, CN=p["CN"][c], RN=p["RN"][c]) for n, c in (("Precision", "precision"), ("Recall", "recall"), ("F1", "f1"))], f"Nilai pada {angka(p['CN'].n)} citra uji kelas ini", tinggi=250), "banding_kelas")
    tema.bukti("per_kelas.csv", f"{angka(p['CN'].n)} citra uji berlabel {KELAS[k]}")
with b:
    st.markdown("**Tiga tujuan keliru terbanyak dari kelas ini**")
    baris = []
    for a_, t in PILIHAN.items():
        m = data.matriks(t)[k].copy()
        n = int(m.sum())
        m[k] = 0
        baris += [{"Model": ARSITEKTUR[a_], "Ditebak sebagai": KELAS[j], "Citra": int(m[j]), "Porsi kelas": m[j] / n} for j in m.argsort()[::-1][:3] if m[j]]
    tema.tabel(pd.DataFrame(baris), "keliru_kelas", {"Citra": tema.bulat, "Porsi kelas": tema.pct(1)}, unduh=False)
unggul = "ConvNeXt-Tiny" if p["CN"].f1 > p["RN"].f1 else "ResNet50"
tema.tiga(
    f"Pada {KELAS[k]}, F1 ConvNeXt-Tiny {angka(p['CN'].f1, 4)} dan ResNet50 {angka(p['RN'].f1, 4)}. Recall-nya {persen(p['CN'].recall, 1)} dan {persen(p['RN'].recall, 1)}.",
    f"{unggul} lebih baik pada kelas ini di data uji. Precision menjawab seberapa sering tebakan kelas ini benar, sedangkan recall menjawab berapa banyak kasus kelas ini yang ditemukan.",
    "Angka ini berlaku untuk citra uji dari dataset penelitian. Foto dari ponsel dapat memberi kinerja yang berbeda, dan hal itu belum diuji.")
st.markdown("**Mengapa skor tertinggi tidak menentukan model terbaik?** Softmax dua model dilatih terpisah dan belum dikalibrasi. Skor 90% dari satu model tidak otomatis lebih dapat dipercaya daripada 70% dari model lain. Pilihan model terbaik memakai data uji berlabel.")
tautan("perbandingan", "Lihat perbandingan lengkap pada data uji")
foto.bantuan_bobot(siap)
tema.kaki("bandingkan-model")
