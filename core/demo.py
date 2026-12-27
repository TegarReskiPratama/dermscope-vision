"""Mode demonstrasi terbatas untuk contoh riset berlabel milik pengelola.

Mode ini mati secara default. Pengelola mengaktifkannya lewat Secrets ([demo] aktif = true) atau DERMSCOPE_DEMO=1, lalu
menaruh foto beserta daftar.csv (kolom berkas, class_id, izin) di data/private/contoh. Contoh yang labelnya diketahui
tidak melewati penyaring, karena penyaring dibuat untuk foto bebas yang asalnya tidak diketahui.
"""

from __future__ import annotations

import csv
import os

import streamlit as st

from core.pengaturan import KELAS, PRIVAT

FOLDER = PRIVAT / "contoh"


def aktif() -> bool:
    if os.environ.get("DERMSCOPE_DEMO") == "1":
        return True
    try:
        return st.secrets.get("demo", {}).get("aktif") is True
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        return False


def daftar() -> list[dict]:
    """Contoh yang berkasnya ada, kelasnya sah, dan izin tampilnya dicatat."""
    p = FOLDER / "daftar.csv"
    if not aktif() or not p.is_file():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        baris = list(csv.DictReader(f))
    hasil = []
    for b in baris:
        jalur = (FOLDER / (b.get("berkas") or "")).resolve()
        kelas = (b.get("class_id") or "").strip()
        if jalur.is_relative_to(FOLDER.resolve()) and jalur.is_file() and kelas.isdigit() and int(kelas) < len(KELAS) and (b.get("izin") or "").strip():
            hasil.append(dict(jalur=jalur, class_id=int(kelas), izin=b["izin"].strip()))
    return hasil
