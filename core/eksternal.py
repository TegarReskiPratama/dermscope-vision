"""Skema data uji eksternal. Dipakai bersama oleh halaman Uji eksternal dan tools/evaluate_external.py."""

from __future__ import annotations

from core.pengaturan import KELAS

SKEMA = [
    ("berkas", "Wajib", "Jalur gambar, relatif terhadap folder data", "gambar/0001.jpg"),
    ("kelas", "Wajib", "Salah satu dari 10 nama kelas penelitian", KELAS[5]),
    ("modalitas", "Wajib", "klinis atau dermoskopi", "dermoskopi"),
    ("kelompok", "Wajib", "ID pasien atau lesi, untuk bootstrap per kelompok", "P-014"),
    ("sumber", "Wajib", "Nama dataset asal", "Nama dataset"),
    ("lisensi", "Wajib", "Lisensi atau izin pemakaian gambar", "CC BY 4.0"),
]
KOLOM = [k for k, *_ in SKEMA]
MODALITAS = ("klinis", "dermoskopi")
# Ringkasan agregat yang boleh tampil di aplikasi. Tidak memuat nama berkas atau hasil per citra.
RINGKASAN = "uji_eksternal.json"


def templat() -> str:
    """CSV contoh dengan satu baris isian."""
    return "\ufeff" + ",".join(KOLOM) + "\r\n" + ",".join(c for *_, c in SKEMA) + "\r\n"
