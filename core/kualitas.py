"""Pemeriksaan mutu foto. Heuristik sederhana untuk memberi saran, bukan untuk menilai kulit seseorang.

Semua ukuran memakai ketajaman, terang keseluruhan, area jenuh, dan variasi. Tidak ada ambang warna kulit.
Foto gelap dinilai dari sebaran seluruh piksel (persentil 95), bukan dari rerata, supaya warna kulit gelap
dalam pencahayaan cukup tidak ditandai.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from core.praproses import Citra

AMBANG = dict(sisi=224, tajam=20.0, gelap_p95=70.0, terang_p05=205.0, jenuh=0.25, polos=4.0)


@dataclass(slots=True)
class Mutu:
    status: str  # baik | perhatian | tidak_layak
    temuan: list[dict] = field(default_factory=list)
    ukuran: dict = field(default_factory=dict)


def periksa(c: Citra) -> Mutu:
    import cv2

    kecil = c.pratinjau.copy()
    kecil.thumbnail((512, 512))
    rgb = np.asarray(kecil, dtype=np.uint8)
    abu = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    tajam = float(cv2.Laplacian(abu, cv2.CV_64F).var())
    p05, p95 = (float(v) for v in np.percentile(abu, (5, 95)))
    jenuh = float((abu >= 252).mean())
    ragam = float(rgb.reshape(-1, 3).std(0).mean())
    u = dict(sisi_terpendek=min(c.lebar, c.tinggi), ketajaman=round(tajam, 1), gelap_p95=round(p95, 1), terang_p05=round(p05, 1),
             area_putih=round(jenuh, 4), variasi=round(ragam, 1))
    t = []
    if ragam < AMBANG["polos"]:
        return Mutu("tidak_layak", [dict(kode="polos", judul="Foto hampir satu warna", saran="Tidak ada detail yang dapat dianalisis. Ambil ulang foto.")], u)
    if p95 < AMBANG["gelap_p95"]:
        t.append(dict(kode="gelap", judul="Foto terlalu gelap", saran="Tambah cahaya dari samping atau pindah ke tempat yang lebih terang."))
    if p05 > AMBANG["terang_p05"] or jenuh > AMBANG["jenuh"]:
        t.append(dict(kode="terang", judul="Foto terlalu terang", saran="Matikan lampu kilat atau jauhkan sumber cahaya supaya warna tidak hilang."))
    if tajam < AMBANG["tajam"]:
        t.append(dict(kode="blur", judul="Foto tampak kurang tajam", saran="Pegang kamera dengan stabil, ketuk area kulit untuk fokus, lalu ambil ulang."))
    if min(c.lebar, c.tinggi) < AMBANG["sisi"]:
        t.append(dict(kode="kecil", judul="Resolusi rendah", saran="Foto lebih kecil dari masukan model 224 × 224 piksel, jadi detailnya terbatas."))
    return Mutu("perhatian" if t else "baik", t, u)
