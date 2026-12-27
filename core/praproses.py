"""Membaca berkas gambar dari pengguna secara aman. Semua proses di memori, tanpa menulis ke disk."""

from __future__ import annotations

import hashlib
import warnings
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

from core.format import ukuran
from core.pengaturan import BATAS_FOTO, BATAS_PIKSEL, BATAS_SISI_MIN, FORMAT_BERKAS, UKURAN

Image.MAX_IMAGE_PIXELS = BATAS_PIKSEL
SISI_KERJA = 1600  # sisi terpanjang yang disimpan di sesi untuk pratinjau dan pengukuran


class BerkasDitolak(ValueError):
    """Berkas bermasalah. Pesannya aman ditampilkan kepada pengguna."""

    def __init__(self, kode: str, pesan: str):
        super().__init__(pesan)
        self.kode = kode


@dataclass(slots=True)
class Citra:
    masukan: Image.Image  # RGB 224 × 224, tepat seperti yang diterima model
    pratinjau: Image.Image  # RGB dengan sisi terpanjang dibatasi, tanpa metadata
    lebar: int
    tinggi: int
    format: str
    byte: int
    sidik: str  # SHA-256 isi berkas, hanya untuk mencari duplikat di sesi ini


def siapkan(im: Image.Image, fmt: str, byte: int, sidik: str) -> Citra:
    lebar, tinggi = im.size
    masukan = im.resize((UKURAN, UKURAN), Image.Resampling.BILINEAR)
    pratinjau = im.copy()
    pratinjau.thumbnail((SISI_KERJA, SISI_KERJA), Image.Resampling.LANCZOS)
    masukan.info.clear()
    pratinjau.info.clear()
    return Citra(masukan, pratinjau, lebar, tinggi, fmt, byte, sidik)


def baca(isi: bytes) -> Citra:
    """Periksa isi berkas (bukan ekstensinya), batas ukuran, dimensi, animasi, dan kerusakan."""
    if not isi:
        raise BerkasDitolak("kosong", "Berkas kosong.")
    if len(isi) > BATAS_FOTO:
        raise BerkasDitolak("besar", f"Ukuran {ukuran(len(isi))} melewati batas {ukuran(BATAS_FOTO)} per foto.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(isi), formats=list(FORMAT_BERKAS)) as im:
                if im.width * im.height > BATAS_PIKSEL:
                    raise BerkasDitolak("piksel", "Dimensi foto melewati batas 45 megapiksel.")
                if getattr(im, "is_animated", False):
                    raise BerkasDitolak("animasi", "Gambar bergerak tidak didukung. Gunakan foto diam.")
                if min(im.size) < BATAS_SISI_MIN:
                    raise BerkasDitolak("kecil", f"Foto terlalu kecil ({im.width} × {im.height} piksel). Sisi terpendek minimal {BATAS_SISI_MIN} piksel.")
                fmt = FORMAT_BERKAS[im.format]
                im.load()
                putar = ImageOps.exif_transpose(im)
                if putar.mode in ("RGBA", "LA", "PA") or "transparency" in putar.info:
                    # Latar transparan dijadikan putih supaya tidak berubah menjadi hitam.
                    rgba = putar.convert("RGBA")
                    dasar = Image.new("RGB", rgba.size, "white")
                    dasar.paste(rgba, mask=rgba.getchannel("A"))
                    rgb = dasar
                else:
                    rgb = putar.convert("RGB")
    except BerkasDitolak:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise BerkasDitolak("piksel", "Dimensi foto melewati batas 45 megapiksel.") from None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, KeyError, EOFError, MemoryError):
        raise BerkasDitolak("rusak", "Berkas tidak dapat dibaca sebagai foto JPG, PNG, atau WebP.") from None
    return siapkan(rgb, fmt, len(isi), hashlib.sha256(isi).hexdigest())


def potong(c: Citra, kotak: tuple[float, float, float, float]) -> Citra:
    """Potong dengan koordinat relatif 0–1 (kiri, atas, kanan, bawah) dari pratinjau."""
    w, h = c.pratinjau.size
    x0, y0, x1, y1 = kotak
    px = (int(x0 * w), int(y0 * h), max(int(x0 * w) + 1, round(x1 * w)), max(int(y0 * h) + 1, round(y1 * h)))
    if min(px[2] - px[0], px[3] - px[1]) < BATAS_SISI_MIN:
        raise BerkasDitolak("kecil", f"Area potongan terlalu kecil. Sisi terpendek minimal {BATAS_SISI_MIN} piksel.")
    im = c.pratinjau.crop(px)
    return siapkan(im, c.format, c.byte, hashlib.sha256((c.sidik + repr(px)).encode()).hexdigest())
