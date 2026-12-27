"""Sumber gambar terbuka dan gambar buatan untuk melatih serta mengkalibrasi penyaring foto.

Dipakai oleh 1_ambil_data.py, 2_ekstrak_fitur.py, dan tools/calibrate_ood.py. Setiap sumber memiliki lisensi sendiri,
sehingga gambarnya diunduh langsung dari penyedianya dan tidak disertakan di proyek ini.
"""

from __future__ import annotations

import glob
import hashlib
import io
import os
import random
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

SCIN = "https://storage.googleapis.com/dx-scin-public-data/"
OPEN_IMAGES = "https://open-images-dataset.s3.amazonaws.com/validation/"
ISIC = "https://isic-archive.s3.amazonaws.com/challenges/2018/"
BATAS_BYTE = 40 * 2**20
BERKAS_HURUF = ("/usr/share/fonts/**/*.ttf", "C:/Windows/Fonts/*.ttf", "/System/Library/Fonts/**/*.ttf")
KATA = ("hasil data nilai laporan tabel kelas waktu model gambar surat nomor tanggal jumlah akun total kode proses uji pesan layar "
        "menu daftar judul bagian halaman").split()


def bagian(kunci: str) -> str:
    """Pembagian latih, kalibrasi, dan uji per kasus atau gambar. Hasilnya tetap untuk kunci yang sama."""
    v = int(hashlib.sha256(("s" + kunci).encode()).hexdigest(), 16) % 1000
    return "train" if v < 600 else "cal" if v < 750 else "test"


@lru_cache(maxsize=1)
def sesi():
    import requests

    s = requests.Session()
    s.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=32, max_retries=3))
    return s


def ambil(url: str) -> bytes:
    with sesi().get(url, timeout=60, stream=True) as r:
        r.raise_for_status()
        isi = r.raw.read(BATAS_BYTE + 1, decode_content=True)
    if len(isi) > BATAS_BYTE:
        raise ValueError("berkas terlalu besar")
    return isi


class ZipJauh(io.RawIOBase):
    """Baca anggota ZIP di server lewat permintaan rentang, tanpa mengunduh seluruh arsip."""

    def __init__(self, url: str, blok: int = 2**18) -> None:
        r = sesi().head(url, timeout=30, allow_redirects=True)
        r.raise_for_status()
        self.url, self.blok, self.n, self.pos, self.simpanan = url, blok, int(r.headers["Content-Length"]), 0, (0, b"")

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, geser: int, dari: int = 0) -> int:
        self.pos = (0, self.pos, self.n)[dari] + geser
        return self.pos

    def read(self, k: int = -1) -> bytes:
        k = self.n - self.pos if k < 0 else min(k, self.n - self.pos)
        awal, isi = self.simpanan
        if not awal <= self.pos <= self.pos + k <= awal + len(isi):
            akhir = min(self.n, self.pos + max(k, self.blok)) - 1
            r = sesi().get(self.url, headers={"Range": f"bytes={self.pos}-{akhir}"}, timeout=60)
            if r.status_code != 206:
                raise OSError("Server tidak mendukung pengunduhan sebagian.")
            self.simpanan = awal, isi = self.pos, r.content
        hasil = isi[self.pos - awal:self.pos - awal + k]
        self.pos += len(hasil)
        return hasil


def buka_zip(url: str) -> zipfile.ZipFile:
    return zipfile.ZipFile(ZipJauh(url))


def rgb(isi: bytes, kotak: tuple[float, float, float, float] | None = None, sisi: int | None = 384) -> Image.Image:
    """Gambar RGB setelah koreksi EXIF, dengan potongan relatif (x0, x1, y0, y1) dan sisi terpendek dibatasi."""
    with Image.open(io.BytesIO(isi)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    if kotak:
        w, h = im.size
        im = im.crop((int(kotak[0] * w), int(kotak[2] * h), int(kotak[1] * w), int(kotak[3] * h)))
    s = sisi / min(im.size) if sisi else 1
    return im.resize((round(im.width * s), round(im.height * s)), Image.Resampling.LANCZOS) if s < 1 else im


# ── Gambar buatan: dokumen, grafik, tangkapan layar, bidang polos, dan derau ────────────────────────────────
@lru_cache(maxsize=1)
def huruf() -> list[str]:
    def terbaca(f: str) -> bool:
        try:
            return ImageFont.truetype(f, 20).getlength("hasil data") > 40
        except OSError:
            return False

    return [f for pola in BERKAS_HURUF for f in sorted(glob.glob(pola, recursive=True)) if "moji" not in os.path.basename(f) and terbaca(f)][:60]


def dokumen(r: random.Random, gaya: str) -> Image.Image:
    """Halaman teks, tabel, grafik, layar aplikasi, peta, atau kode kotak. Gaya a untuk latih, gaya b untuk uji."""
    w, h = r.choice([(600, 800), (800, 600), (700, 700)])
    latar = r.choice([(255, 255, 255), (250, 248, 240), (245, 245, 250), (30, 32, 40)] if gaya == "a" else [(255, 255, 255), (252, 252, 246), (20, 22, 30), (235, 240, 250)])
    im = Image.new("RGB", (w, h), latar)
    d, tinta = ImageDraw.Draw(im), (20, 20, 30) if sum(latar) > 380 else (230, 232, 240)
    f = ImageFont.truetype(r.choice(huruf()), r.randint(13, 30)) if huruf() else None
    jenis = r.choice(["text", "table", "chart", "ui", "receipt"] if gaya == "a" else ["text", "chart", "map", "qr", "slide"])
    if jenis in ("text", "receipt", "slide"):
        y = r.randint(10, 60)
        while y < h - 30:
            x = r.randint(20, 50)
            d.text((x, y), " ".join(r.choice(KATA) for _ in range(r.randint(2, 12))), fill=tinta, font=f)
            y += r.randint(20, 46)
        if jenis == "slide":
            d.rectangle([0, 0, w, r.randint(50, 120)], fill=tuple(r.randint(20, 220) for _ in range(3)))
    elif jenis == "table":
        n, m = r.randint(4, 12), r.randint(3, 7)
        for i in range(n + 1):
            d.line([30, 40 + i * (h - 80) // n, w - 30, 40 + i * (h - 80) // n], fill=tinta)
        for j in range(m + 1):
            d.line([30 + j * (w - 60) // m, 40, 30 + j * (w - 60) // m, h - 40], fill=tinta)
        for i in range(n):
            for j in range(m):
                d.text((36 + j * (w - 60) // m, 46 + i * (h - 80) // n), str(r.randint(0, 9999)), fill=tinta, font=f)
    elif jenis == "chart":
        d.line([60, 30, 60, h - 50, w - 30, h - 50], fill=tinta, width=2)
        n, c = r.randint(4, 14), tuple(r.randint(20, 230) for _ in range(3))
        if r.random() < .5:
            for i in range(n):
                x = 70 + i * (w - 110) // n
                d.rectangle([x, h - 50 - r.randint(20, h - 120), x + (w - 110) // n - 6, h - 50], fill=c)
        else:
            d.line([(70 + i * (w - 110) // n, r.randint(50, h - 80)) for i in range(n)], fill=c, width=4)
    elif jenis == "ui":
        for _ in range(r.randint(5, 14)):
            x, y = r.randint(0, w - 80), r.randint(0, h - 50)
            d.rounded_rectangle([x, y, x + r.randint(60, 300), y + r.randint(20, 120)], 8, fill=tuple(r.randint(30, 240) for _ in range(3)))
    elif jenis == "map":
        for _ in range(r.randint(10, 30)):
            d.line([(r.randint(0, w), r.randint(0, h)) for _ in range(r.randint(2, 5))], fill=tuple(r.randint(60, 230) for _ in range(3)), width=r.randint(2, 14))
    else:
        s = r.randint(8, 20)
        for y in range(40, h - 40, s):
            for x in range(40, w - 40, s):
                if r.random() < .5:
                    d.rectangle([x, y, x + s, y + s], fill=tinta)
    return im


def bidang(r: random.Random) -> Image.Image:
    """Warna polos, gradien, derau, kotak-kotak, atau gumpalan warna halus."""
    a = np.array([[r.random() * 255 for _ in range(3)]])
    jenis = r.choice(["solid", "grad", "noise", "checker", "smooth"])
    if jenis == "solid":
        im = np.ones((224, 224, 3)) * a
    elif jenis == "grad":
        t, b = np.linspace(0, 1, 224)[:, None, None], np.array([r.random() * 255 for _ in range(3)])
        im = np.broadcast_to(a * t + b * (1 - t), (224, 224, 3))
    elif jenis == "noise":
        im = np.random.default_rng(r.randint(0, 10**9)).integers(0, 256, (224, 224, 3))
    elif jenis == "checker":
        s = r.randint(6, 40)
        y, x = np.mgrid[:224, :224]
        b = np.array([r.random() * 255 for _ in range(3)])
        im = np.where((((x // s) + (y // s)) % 2)[..., None], a, b)
    else:
        kecil = np.random.default_rng(r.randint(0, 10**9)).integers(0, 256, (r.randint(2, 7), r.randint(2, 7), 3))
        im = np.asarray(Image.fromarray(kecil.astype("uint8")).resize((224, 224), Image.Resampling.BICUBIC))
    return Image.fromarray(np.asarray(im).clip(0, 255).astype("uint8"))


def buatan(kunci: str) -> Image.Image:
    """Gambar buatan dari kuncinya, misalnya doc:b:12 atau flat:b:3."""
    jenis, gaya, _ = kunci.split(":")
    r = random.Random(kunci)
    return dokumen(r, gaya) if jenis == "doc" else bidang(r)


def simpan(im: Image.Image, p: Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p, quality=92)
