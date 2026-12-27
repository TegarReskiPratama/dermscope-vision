import datetime as dt

import plotly.graph_objects as go
import streamlit as st

from core import jurnal, sesi
from core.analisis import WIB
from core.format import angka, persen
from core.praproses import BerkasDitolak
from ui import foto, tema
from ui import grafik as g
from ui import komponen_web as kw
from ui.navigasi import tautan

isi: list[jurnal.Catatan] = st.session_state.setdefault("jurnal", [])
tema.kepala("jurnal-bercak", "Susun foto bercak yang sama menurut tanggal, lalu lihat perubahannya. Catatan hanya ada di sesi ini, jadi unduh jurnal sebelum menutup halaman.",
            [(len(isi), 0, "", "catatan"), (len(jurnal.kelompok(isi)), 0, "", "bercak")])
bawa = st.session_state.get("bawa_jurnal")
ada = [h for h in reversed(sesi.riwayat()) if h.citra is not None]

with st.expander("Tambah catatan", icon=":material/add:", expanded=not isi or bawa is not None):
    asal = "Dari ukuran" if bawa else st.segmented_control("Asal foto", ["Dari sesi ini", "Unggah foto"], default="Dari sesi ini" if ada else "Unggah foto", key="asal_jurnal", disabled=not ada) or "Unggah foto"
    im = hasil = ukuran = None
    a, b = st.columns([1, 1.5], gap="large")
    with a:
        if bawa:
            im, ukuran = bawa["gambar"], bawa["ukuran"]
            st.caption("Foto dan ukuran dari halaman Ukur bercak.")
        elif asal == "Dari sesi ini" and ada:
            ids = [h.id for h in ada]
            aktif = st.session_state.get("terpilih")
            h = sesi.ambil(st.selectbox("Foto", ids, index=ids.index(aktif) if aktif in ids else 0, format_func=lambda i: (lambda h: f"{h.nama}, {h.waktu:%H:%M}, ID {h.id}")(sesi.ambil(i)), key="jurnal_id"))
            im, hasil = h.citra.pratinjau, jurnal.ringkas_hasil(h)
        elif foto.persetujuan("jurnal"):
            berkas = st.file_uploader("Foto bercak", foto.JENIS, key=f"unggah_jurnal_{sesi.versi_widget()}", max_upload_size=foto.batas_ukuran())
            if berkas is not None:
                try:
                    im = foto.muat(berkas.getvalue()).pratinjau
                except BerkasDitolak as e:
                    st.error(str(e), icon=":material/broken_image:")
        if im is not None:
            foto.gambar(im, "Foto untuk jurnal", tinggi=420)
    with b, st.form("form_jurnal", border=False):
        nama = st.text_input("Nama bercak", placeholder="Contoh: lengan kiri", max_chars=60, help="Pakai nama yang sama untuk bercak yang sama. Jangan menulis nama orang.")
        tanggal = st.date_input("Tanggal foto", dt.datetime.now(WIB).date(), max_value=dt.datetime.now(WIB).date(), format="DD/MM/YYYY")
        teks = st.text_area("Catatan", placeholder="Contoh: gatal berkurang, tidak ada luka baru", max_chars=600)
        if st.form_submit_button("Simpan catatan", type="primary", icon=":material/save:"):
            try:
                if im is None:
                    raise ValueError("Pilih foto lebih dulu.")
                if len(isi) >= jurnal.MAKS_CATATAN:
                    raise ValueError(f"Jurnal paling banyak {jurnal.MAKS_CATATAN} catatan. Unduh lalu hapus sebagian.")
                isi.append(jurnal.buat(nama, tanggal, teks, im, ukuran, hasil))
                st.session_state.pop("bawa_jurnal", None)
                st.rerun()
            except ValueError as e:
                st.error(str(e))

for bercak, daftar in jurnal.kelompok(isi).items():
    st.space("small")
    tema.subjudul(bercak)
    for awal in range(0, len(daftar), 4):
        for kol, c in zip(st.columns(4, gap="medium"), daftar[awal:awal + 4]):
            with kol, st.container(border=True, height="stretch"):
                if c.gambar is not None:
                    st.image(c.gambar, width="stretch", alt=f"{bercak}, {c.tanggal:%d-%m-%Y}")
                st.markdown(f"**{c.tanggal:%d-%m-%Y}**")
                if c.ukuran:
                    st.markdown("Terpanjang " + f"{angka(c.ukuran.get('panjang_mm'), 1)} mm" + (f", luas {angka(c.ukuran['luas_mm2'], 1)} mm²" if c.ukuran.get("luas_mm2") else ""))
                for r in c.hasil or []:
                    st.caption(f"{r['model']}: {r['kelas']}, {persen(r['skor'], 1)}")
                if c.catatan:
                    st.text(c.catatan)
                if st.button("Hapus", key=f"hapus_jurnal_{c.id}", icon=":material/delete:", width="stretch"):
                    st.session_state["jurnal"] = [x for x in isi if x.id != c.id]
                    st.rerun()
    ukur = [c for c in daftar if c.ukuran and c.ukuran.get("panjang_mm")]
    if len(ukur) > 1:
        fig = go.Figure(go.Scatter(x=[c.tanggal for c in ukur], y=[c.ukuran["panjang_mm"] for c in ukur], mode="lines+markers+text", line=dict(color=g.CN, width=2.5), marker=dict(size=12, color=g.CN, line=dict(width=2, color="#fff")),
                                   text=[f"{angka(c.ukuran['panjang_mm'], 1)} mm" for c in ukur], textposition="top center", cliponaxis=False, hovertemplate="%{x|%d-%m-%Y}<br>%{y:.1f} mm<extra></extra>"))
        g._dasar(fig, 300)
        fig.update_yaxes(title_text="Diameter terpanjang (mm)", rangemode="tozero")
        fig.update_xaxes(tickformat="%d-%m-%Y", tickvals=[c.tanggal for c in ukur])
        g.tampil(fig, f"ukur_{daftar[0].id}")
        x, y = ukur[0].ukuran["panjang_mm"], ukur[-1].ukuran["panjang_mm"]
        st.markdown(f"Diameter terpanjang tercatat {angka(x, 1)} mm pada {ukur[0].tanggal:%d-%m-%Y} dan {angka(y, 1)} mm pada {ukur[-1].tanggal:%d-%m-%Y}. Selisihnya {angka(y - x, 1, True)} mm, dan sebagian dapat berasal dari perbedaan sudut foto.")
    foto2 = [c for c in daftar if c.gambar is not None]
    if len(foto2) > 1:
        with st.expander("Bandingkan dua tanggal"):
            opsi = [c.id for c in foto2]
            f = {c.id: c for c in foto2}
            a, b = st.columns(2)
            p = f[a.selectbox("Foto kiri", opsi, index=0, format_func=lambda i: f"{f[i].tanggal:%d-%m-%Y}", key=f"jp_{daftar[0].id}")]
            q = f[b.selectbox("Foto kanan", opsi, index=len(opsi) - 1, format_func=lambda i: f"{f[i].tanggal:%d-%m-%Y}", key=f"jq_{daftar[0].id}")]
            kw.banding(p.gambar, q.gambar.resize(p.gambar.size), f"{p.tanggal:%d-%m-%Y}", f"{q.tanggal:%d-%m-%Y}", f"banding_{daftar[0].id}")
            st.caption("Foto kanan disamakan ukurannya dengan foto kiri. Sudut dan cahaya yang berbeda dapat terlihat seperti perubahan pada kulit.")

st.space("small")
a, b = st.columns(2, gap="large")
with a, st.container(border=True, height="stretch"):
    st.markdown("#### Simpan jurnal")
    st.markdown("Unduh berkas jurnal ke perangkat Anda. Berkasnya dapat dibuka lagi di halaman ini.")
    sertakan = st.checkbox("Sertakan foto di dalam berkas", value=False, key="jurnal_foto", disabled=not isi)
    st.download_button("Unduh jurnal", jurnal.ekspor(isi, sertakan) if isi else b"", "dermscope_jurnal.json", "application/json", icon=":material/download:", key="unduh_jurnal", on_click="ignore", disabled=not isi)
with b, st.container(border=True, height="stretch"):
    st.markdown("#### Buka jurnal")
    berkas = st.file_uploader("Berkas jurnal dari DermScope Vision", ["json"], key=f"buka_jurnal_{sesi.versi_widget()}_{st.session_state.get('jurnal_ke', 0)}", max_upload_size=40)
    if berkas is not None and st.button("Tambahkan ke jurnal", icon=":material/upload:", key="impor_jurnal"):
        try:
            baru = jurnal.impor(berkas.getvalue())
            if len(isi) + len(baru) > jurnal.MAKS_CATATAN:
                raise ValueError(f"Gabungannya melewati {jurnal.MAKS_CATATAN} catatan.")
            st.session_state["jurnal"] = isi + baru
            st.session_state["jurnal_ke"] = st.session_state.get("jurnal_ke", 0) + 1
            st.rerun()
        except ValueError as e:
            st.error(str(e))
with st.container(horizontal=True):
    tautan("ukur-bercak", "Ukur bercak dulu")
    tautan("satu-foto", "Analisis foto baru")
tema.warta("Bila bercak cepat membesar, berubah warna, berdarah, atau tidak sembuh, segera periksakan ke dokter. Jangan menunggu catatan berikutnya.")
tema.kaki("jurnal-bercak")
