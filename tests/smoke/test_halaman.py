"""Setiap halaman terbuka tanpa galat, dengan dan tanpa bobot, dan tidak memuat identitas pribadi."""

import re

import pytest
from conftest import sah, teks
from verify_project import POLA

from core.pengaturan import JUDUL, PERINGATAN
from ui.navigasi import GRUP, SEMUA, berkas

SLUG = [h.slug for h in SEMUA]


@pytest.mark.parametrize("keadaan", ["tanpa_bobot", "dengan_bobot"])
@pytest.mark.parametrize("slug", SLUG)
def test_halaman_terbuka(buka, request, slug, keadaan):
    request.getfixturevalue(keadaan)
    t = teks(sah(buka(slug)))
    assert PERINGATAN in t and t.count("<h1") == 1
    assert ("UJI TEKNIS" in t) == (keadaan == "dengan_bobot"), "Bobot fixture harus selalu bertanda, dan aplikasi biasa tidak."
    assert not [n for n, p in POLA.items() if p.search(t)]
    assert not re.search(r">\s*(nan|None|undefined)\s*<", t)


def test_setiap_berkas_halaman_ada_di_menu():
    from core.pengaturan import AKAR

    assert {berkas(s) for s in SLUG} == {f"views/{p.name}" for p in (AKAR / "views").glob("*.py")} and len(SLUG) == len(set(SLUG)) == 40


def test_menu_memuat_susunan_yang_diminta():
    """Kelompok dan halaman yang disebut dalam permintaan, ditambah kelompok Analisis foto."""
    diminta = {
        "Ikhtisar riset": ["Beranda", "Alur penelitian", "Eksplorasi dataset"], "Pengembangan model": ["Arsitektur", "Watermark Guard", "Konfigurasi", "Riwayat pelatihan"],
        "Evaluasi model": ["Perbandingan", "Kinerja per kelas", "Matriks konfusi", "ROC dan kalibrasi", "Uji eksternal"], "Explainable AI": ["Eksplorasi XAI", "Evaluasi XAI", "Perbandingan XAI"],
        "Dokumentasi": ["Temuan", "Keterbatasan", "Metode dan referensi", "Artefak riset", "Tentang penelitian"], "Analisis foto": ["Satu foto", "Banyak foto", "Kamera"],
    }
    assert all(set(v) <= {h.judul for h in GRUP[g][1]} for g, v in diminta.items())


def test_judul_lengkap_tampil(buka, tanpa_bobot):
    assert all(JUDUL in teks(sah(buka(s))) for s in ("beranda", "tentang"))
