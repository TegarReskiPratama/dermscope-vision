import streamlit as st

from core import ekspor, sesi
from core.analisis import LABEL_STATUS, analisis_banyak
from core.format import angka, persen, ukuran
from core.pengaturan import BATAS_TOTAL, JUMLAH_BATCH
from ui import foto, tema
from ui import komponen_web as kw
from ui.navigasi import tautan

KELOMPOK = {"Semua": None, "Diterima": {"diterima"}, "Tidak diketahui": {"ditolak"}, "Perlu tindakan": {"belum_valid", "tanpa_bobot", "mutu", "berkas", "gagal"}}
kecil, besar = JUMLAH_BATCH

tema.kepala("banyak-foto", f"Proses {kecil} sampai {besar} foto dalam satu kali jalan. Tiap foto diperiksa terpisah, sehingga satu berkas rusak tidak menghentikan yang lain.",
            [(besar, 0, "", "foto paling banyak"), (foto.batas_ukuran(), 0, " MiB", "per foto"), (BATAS_TOTAL // 2**20, 0, " MiB", "seluruhnya")])
siap = foto.kesiapan()
boleh = foto.persetujuan("banyak")
berkas = st.file_uploader(f"Pilih {kecil} sampai {besar} foto", foto.JENIS, accept_multiple_files=True, key=f"unggah_banyak_{sesi.versi_widget()}", disabled=not boleh, max_upload_size=foto.batas_ukuran()) if boleh else \
    st.file_uploader(f"Pilih {kecil} sampai {besar} foto", foto.JENIS, accept_multiple_files=True, key="unggah_banyak_terkunci", disabled=True, max_upload_size=foto.batas_ukuran())
berkas = berkas or []
total = sum(b.size for b in berkas)
masalah = f"Pilih paling sedikit {kecil} foto." if 0 < len(berkas) < kecil else f"Ada {len(berkas)} foto. Kurangi sampai paling banyak {besar}." if len(berkas) > besar else \
    f"Ukuran seluruhnya {ukuran(total)}, melewati batas {ukuran(BATAS_TOTAL)}." if total > BATAS_TOTAL else ""
a, b = st.columns([2, 1], gap="medium", vertical_alignment="bottom")
with a:
    ars = foto.pilih_model("model_banyak")
with b:
    mulai = st.button(f"Analisis {len(berkas)} foto" if len(berkas) >= kecil else "Analisis foto", type="primary", icon=":material/biotech:", key="mulai_banyak", width="stretch", disabled=not berkas or bool(masalah))
if masalah:
    st.warning(masalah, icon=":material/info:")

if mulai:
    wadah = st.empty()
    with wadah.container():
        kw.pusaran(f"Menganalisis {len(berkas)} foto", key="pusaran_banyak")
        batang = st.progress(0.0, "Foto 1 sedang diperiksa")
        catatan = st.empty()
        jumlah = dict.fromkeys(KELOMPOK, 0)

        def progres(i, n, h):
            jumlah[next(k for k, s in KELOMPOK.items() if s and h.status in s)] += 1
            batang.progress(i / n, f"{i} dari {n} foto selesai" + (f", foto {i + 1} sedang diperiksa" if i < n else ""))
            catatan.markdown(", ".join(f"{k.lower()} {v}" for k, v in jumlah.items() if v))

        baru = analisis_banyak([x.getvalue() for x in berkas], ars, progres)
    wadah.empty()
    sesi.simpan(*baru)
    st.session_state["hasil_banyak"] = [h.id for h in baru]

hasil = [h for h in map(sesi.ambil, st.session_state.get("hasil_banyak", [])) if h]


@st.dialog("Rincian foto", width="large")
def rincian(id_: str) -> None:
    h = sesi.ambil(id_)
    if h is None:
        st.info("Hasil ini sudah dihapus.")
        return
    if h.citra is not None:
        st.image(h.citra.pratinjau, width=320, alt=h.nama)
    foto.hasil(h, "dialog", ringkas=True)


if hasil:
    st.divider()
    n = {k: sum(h.status in s for h in hasil) for k, s in KELOMPOK.items() if s}
    tema.subjudul(f"Hasil {len(hasil)} foto", f"{angka(n['Diterima'])} diterima, {angka(n['Tidak diketahui'])} tidak diketahui, dan {angka(n['Perlu tindakan'])} perlu tindakan.")
    c1, c2, c3 = st.columns([1.6, 1.4, 1], gap="medium", vertical_alignment="bottom")
    pilih = c1.segmented_control("Tampilkan", list(KELOMPOK), default="Semua", key="saring_banyak") or "Semua"
    kelas = sorted({h.model[a].peringkat[0]["label"] for h in hasil for a in h.diterima})
    saring = c2.selectbox("Kelas urutan pertama", kelas, index=None, placeholder="Semua kelas", key="saring_kelas", disabled=not kelas)
    c3.download_button("Unduh CSV", ekspor.csv_teks(ekspor.baris_hasil(hasil)), "dermscope_banyak_foto.csv", "text/csv", icon=":material/download:", key="csv_banyak", on_click="ignore", width="stretch")
    tampil = [h for h in hasil if (KELOMPOK[pilih] is None or h.status in KELOMPOK[pilih]) and (saring is None or any(h.model[a].peringkat[0]["label"] == saring for a in h.diterima))]
    if not tampil:
        st.info("Tidak ada foto dengan pilihan ini.")
    for awal in range(0, len(tampil), 4):
        for kol, h in zip(st.columns(4, gap="medium"), tampil[awal:awal + 4]):
            with kol, st.container(border=True, height="stretch"):
                if h.citra is not None:
                    st.image(h.citra.masukan, width="stretch", alt=h.nama)
                st.markdown(f"**{h.nama}** · {LABEL_STATUS[h.status]}")
                if h.status == "diterima":
                    for x in h.model.values():
                        p = x.peringkat[0] if x.status == "diterima" else None
                        st.markdown(f"{x.nama}  \n**{p['label']}** {persen(p['probability'], 1)}" if p else f"{x.nama}  \n{x.pesan}")
                else:
                    st.markdown(h.pesan if h.status == "ditolak" else h.alasan)
                if h.catatan:
                    st.caption(h.catatan)
                if st.button("Lihat rincian", key=f"rinci_{h.id}", width="stretch"):
                    rincian(h.id)
    if n["Diterima"]:
        foto.batas_luar()
    st.caption("CSV berisi status, tiga kelas teratas, dan waktu hitung. Nama berkas asli, foto, dan skor dari gambar yang ditolak tidak ikut.")
    with st.container(horizontal=True):
        tautan("penjelasan-prediksi", "Jelaskan salah satu hasil")
        tautan("riwayat", "Buka riwayat sesi")
    tema.peringatan()
else:
    foto.sebelum()
foto.bantuan_bobot(siap)
tema.kaki("banyak-foto")
