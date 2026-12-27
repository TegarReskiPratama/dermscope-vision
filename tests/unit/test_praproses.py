"""Berkas bermasalah harus ditolak dengan alasan yang jelas, dan foto sah harus sama persis dengan masukan notebook."""

from io import BytesIO

import numpy as np
import pytest
from conftest import berkas, contoh, derau
from PIL import Image

from core import praproses
from core.pengaturan import BATAS_FOTO
from core.praproses import BerkasDitolak, baca, potong


def kode(isi: bytes) -> str:
    with pytest.raises(BerkasDitolak) as e:
        baca(isi)
    assert "Traceback" not in str(e.value) and "/" not in str(e.value).replace("JPG, PNG, atau WebP", "")
    return e.value.kode


def test_berkas_kosong():
    assert kode(b"") == "kosong"


@pytest.mark.parametrize("isi", [b"halo ini teks biasa", b"%PDF-1.7\n", b"\x89PNG\r\n\x1a\n" + b"0" * 64, b"MZ" + b"\0" * 500, b"<svg xmlns='http://www.w3.org/2000/svg'/>"])
def test_ekstensi_palsu(isi):
    assert kode(isi) == "rusak"


@pytest.mark.parametrize("fmt", ["GIF", "BMP", "TIFF"])
def test_format_di_luar_daftar(fmt):
    assert kode(berkas(derau(), fmt)) == "rusak"


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_berkas_terpotong(fmt):
    isi = berkas(derau(400, 300), fmt)
    assert kode(isi[: len(isi) // 2]) == "rusak"


@pytest.mark.parametrize("fmt", ["PNG", "WEBP"])
def test_gambar_bergerak(fmt):
    assert kode(berkas(derau(), fmt, save_all=True, append_images=[derau(benih=1), derau(benih=2)], duration=80)) == "animasi"


def test_melewati_batas_ukuran():
    assert kode(contoh("psoriasis.jpg") + b"\0" * BATAS_FOTO) == "besar"


def test_melewati_batas_piksel():
    assert kode(berkas(Image.new("L", (9000, 5001)))) == "piksel"
    assert kode(berkas(Image.new("1", (20000, 10000)))) == "piksel"


def test_terlalu_kecil():
    assert kode(berkas(derau(300, 63))) == "kecil"


@pytest.mark.parametrize("fmt, nama", [("JPEG", "JPG"), ("PNG", "PNG"), ("WEBP", "WebP")])
def test_tiga_format_diterima(fmt, nama):
    c = baca(berkas(derau(640, 480), fmt))
    assert (c.format, c.lebar, c.tinggi, c.masukan.size, c.masukan.mode) == (nama, 640, 480, (224, 224), "RGB")


def test_orientasi_exif_diterapkan_dan_metadata_dibuang():
    im = Image.new("RGB", (400, 200), "white")
    im.paste("red", (0, 0, 100, 200))
    ex = Image.Exif()
    ex[274], ex[271], ex[315] = 6, "KameraRahasia", "Nama Orang"
    ex.get_ifd(34853)[2] = (7.0, 0.0, 0.0)
    c = baca(berkas(im, "JPEG", exif=ex, quality=95))
    assert (c.lebar, c.tinggi) == (200, 400) and c.masukan.getpixel((112, 10))[1] < 60 < c.masukan.getpixel((112, 200))[1]
    for g in (c.masukan, c.pratinjau):
        b = BytesIO()
        g.save(b, "JPEG")
        assert not g.info and not g.getexif() and b"KameraRahasia" not in b.getvalue()


def test_latar_transparan_menjadi_putih():
    im = Image.new("RGBA", (200, 200), (255, 0, 0, 0))
    assert baca(berkas(im)).masukan.getpixel((100, 100)) == (255, 255, 255)
    p = Image.new("P", (200, 200), 0)
    p.info["transparency"] = 0
    assert baca(berkas(p, transparency=0)).masukan.getpixel((10, 10)) == (255, 255, 255)


@pytest.mark.parametrize("mode", ["L", "CMYK", "I;16", "P"])
def test_mode_warna_lain_menjadi_rgb(mode):
    im = derau().convert("L") if mode == "I;16" else derau().convert(mode)
    im = im.convert("I;16") if mode == "I;16" else im
    assert baca(berkas(im, "JPEG" if mode == "CMYK" else "PNG")).masukan.mode == "RGB"


def test_masukan_sama_dengan_langkah_notebook():
    isi = contoh("psoriasis.jpg")
    with Image.open(BytesIO(isi)) as im:
        acuan = im.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)
    np.testing.assert_array_equal(np.asarray(baca(isi).masukan), np.asarray(acuan))


def test_pratinjau_dibatasi_dan_potongan_dari_pratinjau():
    c = baca(berkas(derau(3000, 1500), "JPEG"))
    assert c.pratinjau.size == (praproses.SISI_KERJA, 800)
    p = potong(c, (.25, .25, .75, .75))
    assert (p.lebar, p.tinggi) == (800, 400) and p.sidik != c.sidik
    with pytest.raises(BerkasDitolak):
        potong(c, (.1, .1, .11, .11))
