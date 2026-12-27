import streamlit as st

from core import data
from core.format import angka
from core.pengaturan import AKAR, TAGS
from ui import grafik as g
from ui import tema
from ui.navigasi import tautan

k, d = data.tabel("kurva_pelatihan.csv"), data.konfigurasi().set_index("tag")
asli = bool((k.asal == "log asli").all())
tema.kepala("riwayat-pelatihan", "Kurva latih dan validasi per epoch menunjukkan kapan model membaik, berhenti membaik, atau mulai menghafal.",
            [(int(d.epoch_dijalankan.sum()), 0, "", "epoch dijalankan"), (len(TAGS), 0, "", "konfigurasi")])
a, b = st.columns([1, 1.2], gap="large", vertical_alignment="bottom")
tag = a.selectbox("Konfigurasi", TAGS, index=TAGS.index("CN-O2"), format_func=lambda t: f"{t}, {d.loc[t].arsitektur} {d.loc[t].kondisi}, tahap {d.loc[t].tahap}", key="tag_kurva")
metrik = b.pills("Ukuran", list(g.NAMA_METRIK), default=list(g.NAMA_METRIK), selection_mode="multi", format_func=g.NAMA_METRIK.get, key="metrik_kurva") or list(g.NAMA_METRIK)
r = d.loc[tag]
g.tampil(g.kurva(k, tag, int(r.epoch_terbaik), [m for m in g.NAMA_METRIK if m in metrik]), "kurva")
tema.bukti("kurva_pelatihan.csv", f"nilai per epoch, {angka(data.ringkasan()['train'])} citra latih dan {angka(data.ringkasan()['validasi'])} citra validasi",
           "Semua titik berasal dari log pelatihan asli." if asli else "Titik penuh memakai angka yang tercetak di notebook. Titik kosong dibaca dari gambar kurva notebook, dengan selisih paling besar 0,004 terhadap angka yang tercetak.")
f = k[(k.tag == tag) & (k.metrik == "macro_f1")].pivot(index="epoch", columns="bagian", values="nilai")
akhir = int(f.index.max())
tema.tiga(
    f"Pada {tag}, macro-F1 validasi mencapai {angka(r.f1_validasi, 4)} di epoch {angka(r.epoch_terbaik)} dari {angka(r.epoch_dijalankan)} epoch. Garis putus jingga menandai epoch itu.",
    f"Pada epoch terbaik, macro-F1 latih lebih {'tinggi' if r.celah_f1_pp > 0 else 'rendah'} {angka(abs(r.celah_f1_pp), 2)} poin persentase daripada validasi. " + (
        "Celah selebar ini menandakan model mulai menghafal data latih, sehingga checkpoint diambil dari nilai validasi terbaik." if r.celah_f1_pp > 10 else "Celahnya kecil, jadi model belum menghafal data latih." if r.celah_f1_pp >= 0 else "Data latih memakai augmentasi, sehingga dapat lebih sulit daripada data validasi."),
    (f"Nilai terbaik muncul di epoch terakhir yang diizinkan ({angka(r.epoch_maks)}), jadi pelatihan lebih lama mungkin masih menaikkan hasil." if int(r.epoch_terbaik) == int(r.epoch_maks) else f"Pelatihan berhenti di epoch {angka(akhir)} karena tidak ada perbaikan selama 5 epoch.") + " Kurva berasal dari satu seed.")
with st.expander("Lihat gambar kurva asli dari notebook"):
    st.image(str(AKAR / "assets" / "figur" / f"kurva_{tag}.png"), width="stretch", caption=f"Keluaran notebook untuk {tag}", alt=f"Kurva pelatihan asli {tag}")
with st.expander("Lihat tabel nilai"):
    t = k[(k.tag == tag) & k.metrik.isin(metrik)][["epoch", "metrik", "bagian", "nilai", "asal"]].rename(columns={"epoch": "Epoch", "metrik": "Ukuran", "bagian": "Bagian", "nilai": "Nilai", "asal": "Asal"})
    tema.tabel(t, f"kurva_{tag}", {"Nilai": tema.des(4)})

st.space("small")
tema.subjudul("Empat jalur pada tahap yang sama")
c1, c2 = st.columns(2, gap="medium")
tahap = c1.segmented_control("Tahap", [1, 2], default=2, format_func=lambda t: "Tahap 1, head-only" if t == 1 else "Tahap 2, fine-tuning", key="tahap_banding") or 2
m = c2.segmented_control("Ukuran pembanding", list(g.NAMA_METRIK), default="macro_f1", format_func=g.NAMA_METRIK.get, key="metrik_banding") or "macro_f1"
g.tampil(g.kurva_banding(k, tahap, m), "kurva_banding")
tema.bukti("kurva_pelatihan.csv", "nilai validasi per epoch")
rn = d.loc[f"RN-G{tahap}"]
st.markdown(f"Pada tahap {tahap}, jalur ResNet50 dengan guard paling tertinggal. Macro-F1 validasi terbaiknya {angka(rn.f1_validasi, 4)}, sedangkan ResNet50 tanpa guard {angka(d.loc[f'RN-O{tahap}'].f1_validasi, 4)}.")
tautan("validasi-checkpoint", "Lihat cara checkpoint dipilih")
tema.kaki("riwayat-pelatihan")
