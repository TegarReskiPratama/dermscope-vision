"""Pengukuran jarak dan luas dari titik pada foto. Skala berasal dari benda acuan yang diisi pengguna."""

from __future__ import annotations

import math

# Koin mengikuti PBI 18/26/PBI/2016 dan 18/28/PBI/2016, kartu mengikuti format ID-1 pada ISO/IEC 7810.
ACUAN = {"Koin Rp1.000, diameter 24,1 mm": 24.1, "Koin Rp200, diameter 25 mm": 25.0, "Sisi panjang kartu bank atau KTP, 85,6 mm": 85.6, "Penggaris, 10 mm": 10.0, "Ukuran lain": None}


def jarak(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def skala(piksel: float, mm: float) -> float:
    """Milimeter per piksel."""
    if not (piksel > 0 and mm > 0):
        raise ValueError("Panjang acuan harus lebih dari nol.")
    return mm / piksel


def luas_poligon(titik) -> float:
    n = len(titik)
    if n < 3:
        return 0.0
    return abs(sum(titik[i][0] * titik[(i + 1) % n][1] - titik[(i + 1) % n][0] * titik[i][1] for i in range(n))) / 2


def keliling(titik) -> float:
    return sum(jarak(titik[i], titik[(i + 1) % len(titik)]) for i in range(len(titik))) if len(titik) > 1 else 0.0


def diameter_terpanjang(titik) -> float:
    return max((jarak(a, b) for i, a in enumerate(titik) for b in titik[i + 1:]), default=0.0)


def ringkas(titik: dict, mm: float) -> dict:
    """Semua ukuran dari titik yang ditandai. Nilai milimeter hanya ada bila benda acuan sudah lengkap."""
    acuan, garis, area = titik.get("acuan", []), titik.get("garis", []), titik.get("area", [])
    px = jarak(*acuan) if len(acuan) == 2 else 0.0
    s = skala(px, mm) if px > 0 else None
    garis = [(garis[i], garis[i + 1]) for i in range(0, len(garis) - 1, 2)]
    out = dict(skala=s, acuan_px=px, garis=[dict(a=a, b=b, px=jarak(a, b), mm=jarak(a, b) * s if s else None) for a, b in garis], area=None)
    if len(area) >= 3:
        luas, kel, dia = luas_poligon(area), keliling(area), diameter_terpanjang(area)
        out["area"] = dict(luas_px=luas, keliling_px=kel, diameter_px=dia, luas_mm2=luas * s * s if s else None, keliling_mm=kel * s if s else None, diameter_mm=dia * s if s else None,
                           pusat=(sum(p[0] for p in area) / len(area), sum(p[1] for p in area) / len(area)))
    return out
