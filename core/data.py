"""Satu lapisan data untuk seluruh halaman riset.

Semua angka di antarmuka dibaca dari data/public/ lewat modul ini. Berkas dibuat oleh
tools/build_public_data.py dan dapat diperbarui tools/prepare_assets.py dari arsip run asli.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache

import numpy as np
import pandas as pd
import streamlit as st

from core.pengaturan import DATA, PILIHAN, SINGKAT


@st.cache_data(show_spinner=False)
def _csv(nama: str, versi: int) -> pd.DataFrame:
    return pd.read_csv(DATA / nama)


def tabel(nama: str) -> pd.DataFrame:
    p = DATA / nama
    return _csv(nama, p.stat().st_mtime_ns).copy()


def ada(nama: str) -> bool:
    return (DATA / nama).is_file()


@st.cache_data(show_spinner=False)
def _json(nama: str, versi: int):
    return json.loads((DATA / nama).read_text(encoding="utf-8"))


def isi_json(nama: str):
    return _json(nama, (DATA / nama).stat().st_mtime_ns)


def manifest() -> dict:
    return isi_json("manifest.json")


def berkas(nama: str) -> dict:
    return next(b for b in manifest()["berkas"] if b["berkas"] == nama)


def ringkasan() -> dict:
    return isi_json("ringkasan.json")


def konfigurasi() -> pd.DataFrame:
    return tabel("konfigurasi.csv")


def model(tag: str) -> pd.Series:
    return konfigurasi().set_index("tag").loc[tag]


def kelas() -> pd.DataFrame:
    return tabel("kelas.csv")


def per_kelas(tag: str | None = None) -> pd.DataFrame:
    d = tabel("per_kelas.csv")
    return d if tag is None else d[d.tag == tag].reset_index(drop=True)


def matriks(tag: str) -> np.ndarray:
    d = tabel("matriks_konfusi.csv")
    return d[d.tag == tag].pivot(index="aktual_id", columns="prediksi_id", values="jumlah").to_numpy()


def kontras(a: str, b: str) -> dict:
    """Kontras B − A. Bila hanya arah sebaliknya yang tersedia, tanda dan urutan batas interval ikut dibalik."""
    d = tabel("kontras.csv")
    q = d[(d.A == a) & (d.B == b)]
    if len(q):
        r = q.iloc[0]
        return dict(acc=r.delta_acc_pp, acc_lo=r.acc_lo, acc_hi=r.acc_hi, bal=r.delta_bal_pp, f1=r.delta_f1_pp, f1_lo=r.f1_lo, f1_hi=r.f1_hi, n=int(r.n))
    q = d[(d.A == b) & (d.B == a)]
    if not len(q):
        raise KeyError(f"Kontras {a} dan {b} tidak tersedia.")
    r = q.iloc[0]
    return dict(acc=-r.delta_acc_pp, acc_lo=-r.acc_hi, acc_hi=-r.acc_lo, bal=-r.delta_bal_pp, f1=-r.delta_f1_pp, f1_lo=-r.f1_hi, f1_hi=-r.f1_lo, n=int(r.n))


def xai() -> pd.DataFrame:
    return tabel("xai_ringkasan.csv")


def pemenang_xai(kolom: str, terbesar: bool = True) -> dict[str, str]:
    d = xai()
    return {t: g.sort_values(kolom, ascending=not terbesar).metode.iloc[0] for t, g in d.groupby("tag")}


def kelas_menang() -> int:
    a, b = per_kelas(PILIHAN["CN"]).f1, per_kelas(PILIHAN["RN"]).f1
    return int((a > b).sum())


def salah_terbanyak(tag: str, n: int = 5) -> pd.DataFrame:
    d = tabel("matriks_konfusi.csv")
    return d[(d.tag == tag) & (d.aktual_id != d.prediksi_id)].sort_values(["jumlah", "aktual_id"], ascending=[False, True]).head(n).reset_index(drop=True)


@lru_cache(maxsize=1)
def periksa_integritas() -> dict:
    """Cocokkan ukuran dan SHA-256 setiap berkas publik dengan manifest."""
    hasil = {}
    for b in json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))["berkas"]:
        p = DATA / b["berkas"]
        hasil[b["berkas"]] = p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == b["sha256"]
    return hasil


def mask_guard() -> np.ndarray:
    m = np.zeros((224, 224), bool)
    for x0, y0, x1, y1 in ringkasan()["watermark"]["kotak_guard"]:
        m[y0:y1, x0:x1] = True
    return m


__all__ = ["tabel", "ada", "isi_json", "manifest", "berkas", "ringkasan", "konfigurasi", "model", "kelas", "per_kelas", "matriks",
           "kontras", "xai", "pemenang_xai", "kelas_menang", "salah_terbanyak", "periksa_integritas", "mask_guard", "SINGKAT"]
