from functools import partial

import streamlit as st

from core import ekspor, sesi
from core.analisis import LABEL_STATUS
from core.format import angka, persen
from core.tumpang import tumpang
from ui import foto, tema
from ui.navigasi import tautan

r = list(reversed(sesi.riwayat()))
tema.kepala("riwayat", "Semua hasil di sesi ini. Riwayat tidak disimpan di server dan hilang saat sesi berakhir.", [(len(r), 0, "", "hasil"), (len(sesi.peta()), 0, "", "peta penjelasan")])


@st.dialog("Hapus semua data sesi?")
def tanya_hapus() -> None:
    st.markdown("Foto, hasil, peta, ukuran, dan jurnal di sesi ini akan dihapus dari memori server. Tindakan ini tidak dapat dibatalkan.")
    a, b = st.columns(2)
    if a.button("Hapus semua", type="primary", width="stretch", key="ya_hapus"):
        sesi.hapus_semua()
        st.rerun()
    if b.button("Batal", width="stretch", key="batal_hapus"):
        st.rerun()


if not r:
    st.info("Belum ada hasil. Mulai dari unggah foto, pilih beberapa foto, atau pakai kamera.", icon=":material/history:")
    with st.container(horizontal=True):
        tautan("satu-foto", "Unggah satu foto")
        tautan("banyak-foto", "Unggah banyak foto")
        tautan("kamera", "Buka kamera")
else:
    a, b, c = st.columns([2.2, 1, 1], gap="medium", vertical_alignment="bottom")
    ada = [s for s in LABEL_STATUS if any(h.status == s for h in r)]
    saring = a.pills("Status", ada, selection_mode="multi", format_func=lambda s: LABEL_STATUS[s], key="saring_riwayat")
    b.download_button("Unduh semua CSV", ekspor.csv_teks(ekspor.baris_hasil(sesi.riwayat())), "dermscope_riwayat.csv", "text/csv", icon=":material/download:", key="csv_riwayat", on_click="ignore", width="stretch")
    if c.button("Hapus semua", icon=":material/delete_sweep:", key="hapus_semua", width="stretch"):
        tanya_hapus()
    tampil = [h for h in r if not saring or h.status in saring]
    for h in tampil:
        with st.container(border=True):
            x, y, z = st.columns([.7, 3, 1.5], gap="medium", vertical_alignment="center")
            with x:
                if h.citra is not None:
                    st.image(h.citra.masukan, width=112, alt=h.nama)
                else:
                    st.markdown(":material/broken_image: tanpa gambar")
            with y:
                st.markdown(f"**{h.pesan if h.status != 'diterima' else ' dan '.join(dict.fromkeys(h.model[i].peringkat[0]['label'] for i in h.diterima))}**")
                if h.status == "diterima":
                    st.markdown(", ".join(f"{h.model[i].nama} {persen(h.model[i].peringkat[0]['probability'], 1)}" for i in h.diterima))
                st.caption(f"{h.nama}, {foto.SUMBER_TEKS[h.sumber].lower()}, {h.waktu:%d-%m-%Y %H:%M} WIB, ID {h.id}" + (". Uji teknis" if h.uji else ""))
            with z:
                if h.diterima and st.button("Jelaskan", icon=":material/visibility:", key=f"r_xai_{h.id}", width="stretch"):
                    sesi.pilih(h.id)
                    st.switch_page("views/penjelasan_prediksi.py")
                st.button("Hapus", icon=":material/delete:", key=f"r_hapus_{h.id}", width="stretch", on_click=sesi.hapus, args=(h.id,))
            with st.expander("Susun laporan PDF"):
                peta = [(k, v) for k, v in sesi.peta().items() if k[0] == h.id and v["status"] == "ok"]
                p, q = st.columns(2, gap="medium")
                sertakan = p.checkbox("Sertakan foto", key=f"r_foto_{h.id}", disabled=h.citra is None)
                pakai = q.checkbox(f"Sertakan {angka(len(peta))} peta penjelasan", key=f"r_peta_{h.id}", disabled=not peta or not h.diterima)
                import numpy as np
                dasar = np.asarray(h.citra.masukan) if h.citra is not None else None
                isi = [(f"{h.model[k[1]].tag}", v, tumpang(dasar, v["map"], v["signed"])) for k, v in peta] if pakai else None
                st.download_button("Unduh PDF", partial(ekspor.pdf, h, isi, sertakan), f"dermscope_{h.id}.pdf", "application/pdf", icon=":material/picture_as_pdf:", key=f"r_pdf_{h.id}", on_click="ignore")
                st.caption("Laporan tidak pernah memuat nama berkas, lokasi, atau data kamera.")
tema.peringatan()
tema.kaki("riwayat")
