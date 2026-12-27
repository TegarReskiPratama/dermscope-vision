"""Unduhan tidak boleh memuat hasil yang ditolak, identitas berkas, atau rumus yang dapat dijalankan spreadsheet."""

import csv
import io
import re

import numpy as np
import pytest
from conftest import contoh
from PIL import Image
from pypdf import PdfReader

from core import ekspor
from core.analisis import Hasil, HasilModel, _baru
from core.kualitas import periksa
from core.pengaturan import JUDUL, KELAS, PERINGATAN, PESAN_TOLAK
from core.praproses import baca

PERINGKAT = [dict(class_id=i, label=KELAS[i], probability=p) for i, p in zip((5, 4, 1, 0, 2, 3, 6, 7, 8, 9), (.61, .2, .1, .03, .02, .02, .01, .005, .003, .002))]


def hasil(**status) -> Hasil:
    """Hasil dengan status per model yang ditentukan, tanpa memuat bobot."""
    c = baca(contoh("psoriasis.jpg"))
    model = {a: HasilModel(a, "diterima", "", PERINGKAT, .05) if s == "diterima" else HasilModel(a, s, PESAN_TOLAK) for a, s in status.items()}
    ok = "diterima" in status.values()
    return _baru("unggah", "Foto 1", "diterima" if ok else "ditolak", "" if ok else PESAN_TOLAK, citra=c, mutu=periksa(c), model=model)


def baca_csv(b: bytes) -> list[dict]:
    assert b.startswith(b"\xef\xbb\xbf")
    return list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))


def teks_pdf(b: bytes) -> str:
    return re.sub(r"\s+", " ", " ".join(p.extract_text() for p in PdfReader(io.BytesIO(b)).pages))


@pytest.mark.parametrize("awal", ["=", "+", "-", "@", "\t", "\r", "\n"])
def test_formula_dinetralkan(awal):
    jahat = awal + 'HYPERLINK("http://contoh","x")'
    r = baca_csv(ekspor.csv_teks([dict(a=jahat, b=-1.5, c="aman = ya")]))[0]
    assert r["a"].startswith("'") and r["b"] == "-1.5" and r["c"] == "aman = ya"


def test_csv_hasil_diterima():
    r = baca_csv(ekspor.csv_teks(ekspor.baris_hasil([hasil(CN="diterima", RN="diterima")])))
    assert [x["model"] for x in r] == ["CN-O2", "RN-O2"] and r[0]["kelas_1"] == "Melanoma" and float(r[0]["skor_1"]) == .61


@pytest.mark.parametrize("status", [dict(CN="ditolak", RN="ditolak"), dict(CN="abstain", RN="abstain"), {}])
def test_csv_hasil_ditolak_tanpa_kelas_dan_skor(status):
    isi = ekspor.csv_teks(ekspor.baris_hasil([hasil(**status)]))
    for r in baca_csv(isi):
        assert not any(r[k] for k in ("kelas_1", "kelas_2", "kelas_3", "skor_1", "skor_2", "skor_3", "detik"))
    assert not any(k in isi.decode("utf-8") for k in KELAS)


def test_csv_satu_model_abstain_hanya_memblokir_model_itu():
    r = baca_csv(ekspor.csv_teks(ekspor.baris_hasil([hasil(CN="diterima", RN="abstain")])))
    assert r[0]["kelas_1"] == "Melanoma" and r[1]["kelas_1"] == "" and r[1]["pesan"] == PESAN_TOLAK


def test_csv_tanpa_identitas_berkas():
    h = hasil(CN="diterima")
    kolom = baca_csv(ekspor.csv_teks(ekspor.baris_hasil([h])))[0]
    assert h.citra.sidik not in str(kolom) and not {"nama_berkas", "path", "exif", "sha256"} & set(kolom)


def test_pdf_diterima_dan_ditolak():
    ok, tolak = teks_pdf(ekspor.pdf(hasil(CN="diterima", RN="diterima"))), teks_pdf(ekspor.pdf(hasil(CN="abstain", RN="abstain")))
    assert "Melanoma" in ok and "61" in ok and PERINGATAN in ok and JUDUL.split()[0] in ok
    assert PESAN_TOLAK in tolak and PERINGATAN in tolak and not any(k in tolak for k in KELAS) and "61," not in tolak


def test_pdf_tanpa_metadata_pribadi():
    b = ekspor.pdf(hasil(CN="diterima"), sertakan_foto=True)
    assert b.startswith(b"%PDF") and b"/home/" not in b and b"psoriasis.jpg" not in b


def test_png_dan_csv_peta():
    im = Image.open(io.BytesIO(ekspor.png(np.zeros((8, 8, 3), np.uint8))))
    m = np.linspace(-1, 1, 224 * 224).reshape(224, 224).astype("float32")
    d = np.loadtxt(io.BytesIO(ekspor.csv_peta(dict(map=m))), delimiter=",")
    assert im.size == (8, 8) and d.shape == (224, 224) and np.allclose(d, m, atol=1e-6)


def test_pdf_menyebut_ketepatan_luar_bila_sudah_diukur(luar_terukur):
    t = teks_pdf(ekspor.pdf(hasil(CN="diterima", RN="diterima")))
    assert "Pada 50 foto ponsel dari luar dataset" in t and "belum diuji pada dataset eksternal" not in t


def test_pdf_menyebut_belum_diuji_bila_belum_diukur(tanpa_bobot):
    assert "belum diuji pada dataset eksternal" in teks_pdf(ekspor.pdf(hasil(CN="diterima", RN="diterima")))
