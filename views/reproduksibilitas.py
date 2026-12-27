import importlib.metadata as md
import platform

import pandas as pd
import streamlit as st

from core import data
from core.format import angka
from core.pengaturan import PROTOKOL
from ui import tema
from ui.navigasi import tautan

r, m = data.ringkasan(), data.manifest()
awal = data.tabel("pemeriksaan_awal.csv").set_index("pemeriksaan")
tema.kepala("reproduksibilitas", "Identitas eksperimen, versi perangkat lunak, dan langkah untuk memeriksa atau mengulang hasilnya.",
            [(r["seed"], 0, "", "seed"), (m["run"], 0, "", "ID eksperimen")])
a, b = tema.kolom(2, gap="large")
with a:
    tema.subjudul("Identitas eksperimen")
    tema.tabel(pd.DataFrame([("ID eksperimen", m["run"]), ("Protokol", PROTOKOL), ("Seed", str(r["seed"])), ("Sidik pembagian data", r["split"][:12]), ("Kunci data uji", r["kunci_test"]), ("Notebook", f"{m['sumber']['sel']} sel, SHA-256 {m['sumber']['sha256'][:12]}…"),
                             ("Perangkat", r["perangkat"]), ("Python", awal.nilai["Python"])], columns=["Butir", "Nilai"]), "identitas", unduh=False)
    st.caption("Kunci data uji dibuat setelah pemilihan checkpoint. Bila pilihan berubah, kuncinya ikut berubah.")
with b:
    tema.subjudul("Lingkungan aplikasi ini")
    paket = ["streamlit", "torch", "torchvision", "numpy", "pandas", "pillow", "scikit-image", "lime", "shap", "plotly", "reportlab"]

    def versi(p: str) -> str:
        try:
            return md.version(p)
        except md.PackageNotFoundError:
            return "Tidak terpasang"

    tema.tabel(pd.DataFrame([("python", platform.python_version()), *((p, versi(p)) for p in paket)], columns=["Paket", "Versi"]), "lingkungan", unduh=False)
    st.caption("Versi dibaca langsung dari server yang sedang berjalan.")

st.space("small")
tema.subjudul("Apa yang dijaga tetap sama")
st.html('<ul class="ds-daftar"><li><b>Praproses</b>Koreksi EXIF, RGB, ubah ukuran bilinear 224 × 224, skala 0 sampai 1, lalu normalisasi ImageNet. Aplikasi memakai langkah dan pustaka yang sama dengan paket model dari notebook.</li>'
        '<li><b>Urutan kelas</b>Indeks 0 sampai 9 dicocokkan dengan berkas konfigurasi model setiap kali bobot dimuat.</li><li><b>Bobot</b>SHA-256 diperiksa sebelum model dijalankan. Bobot yang berubah ditolak.</li>'
        '<li><b>Penjelasan</b>Mode Standar memakai 1.000 sampel LIME, 500 evaluasi SHAP, dan seed 42, sama dengan penelitian.</li></ul>')
c = data.tabel("muat_ulang_cpu.csv")
st.markdown(f"Notebook sudah memuat ulang kedua paket model di CPU pada {angka(c.n.iloc[0])} citra validasi. Selisih probabilitas terbesarnya {angka(c.selisih_maks.max(), 4)}, di bawah batas {angka(c.toleransi.iloc[0], 4)}.")

st.space("small")
x, y = st.columns(2, gap="large")
with x:
    tema.subjudul("Menjalankan aplikasi di komputer sendiri")
    st.markdown("Windows PowerShell:")
    st.code("py -3.12 -m venv .venv\n.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt\n.\\.venv\\Scripts\\python.exe -m streamlit run app.py", language=None)
    st.markdown("Linux atau macOS:")
    st.code("python3.12 -m venv .venv\n.venv/bin/python -m pip install -r requirements.txt\n.venv/bin/python -m streamlit run app.py", language=None)
with y:
    tema.subjudul("Memeriksa paket")
    st.markdown("Perintah pertama mencocokkan data, bobot, dan struktur proyek. Perintah kedua menjalankan seluruh pengujian.")
    st.code("python tools/verify_project.py\npython -m pytest", language=None)
    st.markdown("Perintah berikut memasang bobot dan log asli dari arsip eksperimen, lalu mengalibrasi ambang penolakan.")
    st.code('python tools/prepare_assets.py --source "lokasi/01_da4ec591c01c_penuh.zip"\npython tools/calibrate_ood.py --data-terbuka', language=None, wrap_lines=True)

st.space("small")
tema.subjudul("Periksa data aplikasi sekarang")
if st.button("Cocokkan checksum", icon=":material/fact_check:", key="cek_sidik"):
    data.periksa_integritas.cache_clear()
    h = data.periksa_integritas()
    if all(h.values()):
        st.success(f"Semua {angka(len(h))} berkas data cocok dengan manifest.", icon=":material/check_circle:")
    else:
        st.error("Berkas berikut berubah atau hilang: " + ", ".join(n for n, ok in h.items() if not ok), icon=":material/error:")
with st.expander("Pemeriksaan lingkungan saat eksperimen"):
    q = data.tabel("pemeriksaan_awal.csv")
    tema.tabel(q.rename(columns={"pemeriksaan": "Pemeriksaan", "status": "Status", "nilai": "Nilai", "tindakan": "Tindakan"}), "pemeriksaan_awal", asli=q)
with st.container(horizontal=True):
    tautan("artefak-riset", "Lihat berkas data")
    tautan("validasi-checkpoint", "Lihat pemeriksaan bobot")
tema.kaki("reproduksibilitas")
