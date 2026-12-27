"""Format angka bahasa Indonesia. Titik untuk ribuan, koma untuk desimal, dan NA tetap NA."""

from __future__ import annotations

import math

MINUS = "−"


def _kosong(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def angka(v, desimal: int = 0, tanda: bool = False) -> str:
    if _kosong(v):
        return "NA"
    teks = f"{abs(float(v)):,.{desimal}f}".replace(",", "\0").replace(".", ",").replace("\0", ".")
    nol = float(teks.replace(".", "").replace(",", ".")) == 0
    if v < 0 and not nol:
        return MINUS + teks
    return ("+" if tanda and not nol else "") + teks


def persen(v, desimal: int = 2) -> str:
    """Nilai 0–1 menjadi persen."""
    return "NA" if _kosong(v) else f"{angka(v * 100, desimal)}%"


def pp(v, desimal: int = 2) -> str:
    return "NA" if _kosong(v) else f"{angka(v, desimal, tanda=True)} pp"


def selang(lo, hi, desimal: int = 2, tanda: bool = False) -> str:
    return "NA" if _kosong(lo) or _kosong(hi) else f"[{angka(lo, desimal, tanda)}; {angka(hi, desimal, tanda)}]"


def detik(v) -> str:
    if _kosong(v):
        return "NA"
    return f"{angka(v * 1000, 0 if v >= .1 else 1)} ms" if v < 1 else f"{angka(v, 2)} detik"


def ukuran(byte: float) -> str:
    if byte < 2**20:
        return f"{angka(byte / 1024, 0)} KiB"
    return f"{angka(byte / 2**20, 0 if byte % 2**20 == 0 else 1)} MiB"


def gabung(butir) -> str:
    butir = [str(b) for b in butir]
    if len(butir) < 2:
        return "".join(butir)
    return ", ".join(butir[:-1]) + (", dan " if len(butir) > 2 else " dan ") + butir[-1]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Interval 95% Wilson untuk proporsi k dari n."""
    p, d = k / n, 1 + z * z / n
    tengah, lebar = (p + z * z / (2 * n)) / d, z * (p * (1 - p) / n + z * z / (4 * n * n)) ** .5 / d
    return max(0., tengah - lebar), min(1., tengah + lebar)
