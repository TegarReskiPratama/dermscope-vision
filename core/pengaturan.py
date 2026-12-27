"""Pengaturan terpusat: jalur relatif, batas unggahan, dan konstanta yang dipakai lintas halaman."""

from __future__ import annotations

import os
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
DATA = AKAR / "data" / "public"
MODEL = AKAR / "models"
DOMAIN = MODEL / "domain"
STATIK = AKAR / "static"
# Bobot yang diunduh saat cold start dan figur lokal milik pengelola tidak pernah masuk Git.
CACHE = Path(os.environ.get("DERMSCOPE_CACHE", AKAR / ".cache"))
PRIVAT = AKAR / "data" / "private"

NAMA = "DermScope Vision"
TAGLINE = "Beyond Skin. Beyond Prediction"
JUDUL = ("Klasifikasi Penyakit Kulit Menggunakan Arsitektur ConvNeXt-Tiny dan ResNet50 "
         "dengan Explainable Artificial Intelligence")
PERINGATAN = "Demonstrasi akademik. Hasil model tidak menggantikan diagnosis dokter."
PESAN_TOLAK = "Maaf, gambar tidak diketahui."
PESAN_BELUM_VALID = "Pemeriksaan gambar di luar cakupan belum tervalidasi."

MIB = 2**20
BATAS_FOTO = 12 * MIB
BATAS_TOTAL = 40 * MIB
BATAS_PIKSEL = 45_000_000
BATAS_SISI_MIN = 64
JUMLAH_BATCH = (2, 10)
RIWAYAT_MAKS = 40
FORMAT_BERKAS = {"JPEG": "JPG", "PNG": "PNG", "WEBP": "WebP"}

ARSITEKTUR = {"CN": "ConvNeXt-Tiny", "RN": "ResNet50"}
PILIHAN = {"CN": "CN-O2", "RN": "RN-O2"}
TAGS = ["CN-O1", "CN-O2", "CN-G1", "CN-G2", "RN-O1", "RN-O2", "RN-G1", "RN-G2"]
METODE = ["Grad-CAM++", "LIME", "SHAP"]
KELAS = [
    "Atopic Dermatitis", "Basal Cell Carcinoma", "Benign Keratosis-like Lesions", "Eczema", "Melanocytic Nevi",
    "Melanoma", "Psoriasis dan penyakit terkait", "Seborrheic Keratoses dan tumor jinak lain",
    "Tinea dan infeksi jamur lain", "Warts dan infeksi virus lain",
]
SINGKAT = ["Atopic", "BCC", "BKL", "Eczema", "Nevi", "Melanoma", "Psoriasis", "Seborrheic", "Tinea", "Warts"]
RATA2, SIMPANGAN, UKURAN = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225], 224
PROTOKOL = "UAP-2.2-final-1"


def folder_model() -> Path:
    """Folder bobot dan ambang penolakan. DERMSCOPE_MODELS dipakai bila keduanya disimpan di luar proyek."""
    return Path(os.environ.get("DERMSCOPE_MODELS", MODEL))
