"""Penyimpanan sementara di sesi pengguna. Tidak ada foto atau hasil yang ditulis ke disk atau cache bersama."""

from __future__ import annotations

import streamlit as st

from core.analisis import Hasil, ringkas_citra
from core.pengaturan import RIWAYAT_MAKS

PETA_MAKS = 24


def riwayat() -> list[Hasil]:
    return st.session_state.setdefault("riwayat", [])


def simpan(*hasil: Hasil) -> None:
    r = riwayat()
    r.extend(ringkas_citra(h) for h in hasil)
    del r[:-RIWAYAT_MAKS]
    if hasil:
        st.session_state["terpilih"] = hasil[-1].id


def ambil(id_: str | None) -> Hasil | None:
    return next((h for h in riwayat() if h.id == id_), None)


def terpilih() -> Hasil | None:
    return ambil(st.session_state.get("terpilih"))


def pilih(id_: str) -> None:
    st.session_state["terpilih"] = id_


def dapat_dijelaskan() -> list[Hasil]:
    return [h for h in reversed(riwayat()) if h.diterima]


def peta() -> dict:
    return st.session_state.setdefault("peta", {})


def simpan_peta(kunci: tuple, isi: dict) -> None:
    p = peta()
    p[kunci] = isi
    while len(p) > PETA_MAKS:
        p.pop(next(iter(p)))


def hapus(id_: str) -> None:
    st.session_state["riwayat"] = [h for h in riwayat() if h.id != id_]
    st.session_state["peta"] = {k: v for k, v in peta().items() if k[0] != id_}
    st.session_state["hasil_banyak"] = [i for i in st.session_state.get("hasil_banyak", []) if i != id_]
    if st.session_state.get("terpilih") == id_:
        st.session_state.pop("terpilih", None)


def versi_widget() -> int:
    """Nomor yang ikut di key uploader dan kamera. Menaikkannya mengosongkan widget beserta berkasnya."""
    return st.session_state.setdefault("versi_widget", 0)


ISI_SESI = ("riwayat", "peta", "terpilih", "hasil_banyak", "jurnal", "bawa_jurnal", "bacaan", "contoh_aktif", "foto_aktif", "ukur", "uji_hapus", "xai_gagal")


def jumlah_isi() -> int:
    """Banyaknya hasil dan catatan yang masih tersimpan di sesi."""
    return len(st.session_state.get("riwayat", [])) + len(st.session_state.get("jurnal", []))


def hapus_semua() -> None:
    """Kosongkan semua foto, hasil, peta, dan catatan. Uploader dan kamera ikut dikosongkan lewat nomor versi."""
    for k in ISI_SESI:
        st.session_state.pop(k, None)
    st.session_state["versi_widget"] = versi_widget() + 1


def setuju() -> bool:
    return bool(st.session_state.get("persetujuan"))
