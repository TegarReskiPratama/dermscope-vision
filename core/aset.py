"""Daftar aset riset dan statusnya, dalam bahasa yang dapat dibaca pengunjung. Tidak memuat jalur lokal."""

from __future__ import annotations

from core import bobot, data, domain_check
from core.pengaturan import ARSITEKTUR, PILIHAN, TAGS

ADA, BELUM, SEBAGIAN, DIUNDUH = "Tersedia", "Belum tersedia", "Sebagian", "Sedang diunduh"


def daftar() -> list[dict]:
    """Satu baris per aset: aset, status, berkas yang diperlukan, dan fungsi yang bergantung padanya."""
    s = {a: bobot.status(a, tunggu=False) for a in ARSITEKTUR}
    kal = {a: x.siap and domain_check.kalibrasi_energi(a, x.sha256) is not None for a, x in s.items()}
    asli = bool((data.tabel("kurva_pelatihan.csv").asal == "log asli").all())
    baris = [
        ("Hasil eksperimen", ADA, "30 berkas ringkasan", "Semua halaman data, evaluasi, dan XAI"),
        ("Penyaring foto di luar cakupan", ADA, "models/domain", "Menolak gambar yang bukan foto kulit"),
    ]
    for a, n in ARSITEKTUR.items():
        baris.append((f"Bobot {n} ({PILIHAN[a]})", ADA if s[a].siap else DIUNDUH if s[a].kode == "menunggu" else BELUM, f"deployment/{a}/model.pt dan config.json", "Prediksi dan peta XAI pada foto"))
    for a, n in ARSITEKTUR.items():
        baris.append((f"Ambang penolakan {n}", ADA if kal[a] else BELUM, "models/domain/ood_config.json", "Menampilkan nama kelas dengan aman"))
    baris += [
        ("Log pelatihan per epoch", ADA if asli else SEBAGIAN, "logs/*.csv", "Kurva pelatihan dengan nilai asli" if asli else "Saat ini sebagian titik dibaca dari gambar kurva"),
        ("Probabilitas setiap citra uji", ADA if data.ada("roc.csv") else BELUM, f"evaluation/*_prob.npz ({len(TAGS)} berkas)", "Kurva ROC, kalibrasi, ECE, log loss, dan Brier"),
        ("Uji eksternal", ADA if data.ada("uji_eksternal.json") else BELUM, "Dataset berlabel dari sumber lain", "Kinerja di luar dataset penelitian"),
        ("Label manusia untuk watermark", BELUM, "Anotasi 160 sampel", "Precision, recall, dan IoU detektor watermark"),
        ("Izin tampil foto dataset", BELUM, "Konfirmasi dari pemilik dataset", "Galeri dengan foto dan peta XAI asli"),
    ]
    return [dict(zip(("Aset", "Status", "Berkas", "Dipakai untuk"), b)) for b in baris]
