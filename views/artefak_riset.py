import pandas as pd
import streamlit as st

from core import aset, data
from core.format import angka, ukuran
from core.pengaturan import DATA
from ui import tema
from ui.navigasi import tautan

m = data.manifest()
berkas = m["berkas"]
baik = data.periksa_integritas()
tema.kepala("artefak-riset", "Setiap angka di aplikasi ini berasal dari berkas yang dapat diperiksa dan diunduh.",
            [(len(berkas), 0, "", "berkas data"), (sum(baik.values()), 0, "", "checksum cocok"), (len(data.tabel("matriks_bukti.csv")), 0, "", "bukti tercatat di notebook")])
tema.subjudul("Yang tersedia dan yang masih diperlukan")
t = pd.DataFrame(aset.daftar())
st.dataframe(t, hide_index=True, width="stretch", column_config={"Aset": st.column_config.TextColumn(width="medium"), "Berkas": st.column_config.TextColumn(width="medium"), "Dipakai untuk": st.column_config.TextColumn(width="large")}, height="content")
kurang = t[t.Status != aset.ADA]
st.markdown(f"{angka((t.Status == aset.ADA).sum())} dari {angka(len(t))} aset sudah tersedia. Aplikasi tetap berjalan tanpa aset lain, dan setiap fungsi yang bergantung padanya memberi tahu apa yang kurang.")
if len(kurang):
    with st.expander("Cara memasang aset yang belum tersedia"):
        st.markdown("Jalankan kedua perintah berikut di folder aplikasi. Perintah pertama membaca folder hasil eksperimen atau berkas ZIP-nya, memeriksa checksum, menolak berkas berbahaya, dan melaporkan apa yang diterima, ditolak, dan kurang. Perintah kedua mengalibrasi ambang penolakan setiap model, yang diperlukan sebelum foto bebas dapat dianalisis.")
        st.code('python tools/prepare_assets.py --source "lokasi/01_da4ec591c01c_penuh.zip"\npython tools/calibrate_ood.py --data-terbuka', language=None, wrap_lines=True)

st.space("small")
tema.subjudul("Unduh data", "Data berupa ringkasan. Tidak ada foto, ID citra, atau jalur komputer di dalamnya.")
pilih = st.selectbox("Berkas", berkas, format_func=lambda b: f"{b['berkas']} · {b['judul']}" if b.get("judul") else b["berkas"], key="berkas_unduh")
isi = (DATA / pilih["berkas"]).read_bytes()
a, b = tema.kolom([1.7, 1], gap="large")
with a:
    if pilih["berkas"].endswith(".csv"):
        q = data.tabel(pilih["berkas"])
        st.dataframe(q.head(200), hide_index=True, width="stretch", height=330)
        st.caption(f"{angka(len(q))} baris dan {angka(q.shape[1])} kolom." + (" Tabel menampilkan 200 baris pertama." if len(q) > 200 else "") + " Angka desimal memakai titik, sesuai berkas aslinya.")
    else:
        st.json(data.isi_json(pilih["berkas"]), expanded=1)
with b:
    st.markdown(f"**{pilih['berkas']}**")
    st.markdown(f"- Asal: {pilih['jenis']}\n- Sel notebook: {', '.join(map(str, pilih['sel']))}\n- Ukuran: {ukuran(len(isi))}\n- Checksum: {'cocok' if baik[pilih['berkas']] else 'tidak cocok'}")
    st.code(pilih["sha256"], language=None, wrap_lines=True)
    st.download_button("Unduh berkas ini", isi, pilih["berkas"], "text/csv" if pilih["berkas"].endswith(".csv") else "application/json", icon=":material/download:", on_click="ignore", type="primary")


@st.cache_data(show_spinner=False)
def _zip(sidik: str) -> bytes:
    import io
    import zipfile

    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for n in [b["berkas"] for b in berkas] + ["manifest.json"]:
            f.write(DATA / n, f"dermscope_data/{n}")
    return z.getvalue()


st.download_button("Unduh semua data (ZIP)", lambda: _zip("".join(b["sha256"][:8] for b in berkas)), "dermscope_data.zip", "application/zip", icon=":material/folder_zip:", on_click="ignore")

st.space("small")
tema.subjudul("Bukti yang dihasilkan notebook")
q = data.tabel("matriks_bukti.csv")
tema.tabel(q.rename(columns={"tahap": "Tahap", "sel": "Sel notebook", "berkas": "Berkas di folder hasil", "status": "Status"}), "matriks_bukti", {"Sel notebook": tema.bulat}, tinggi=380, asli=q)
tema.bukti("matriks_bukti.csv", "satu baris per bukti", "Status ADA berarti berkas ditemukan saat pemeriksaan akhir notebook.")
with st.container(horizontal=True):
    tautan("reproduksibilitas", "Lihat cara mengulang")
    tautan("metode-referensi", "Lihat metode dan referensi")
tema.kaki("artefak-riset")
