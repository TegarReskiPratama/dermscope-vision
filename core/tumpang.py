"""Warna overlay peta atribusi. Skala relatif dihitung per peta, sama dengan aplikasi rujukan sel 195."""

from __future__ import annotations

import numpy as np

MERAH, BIRU = (236, 49, 53), (20, 106, 241)


def _skala(peta: np.ndarray) -> np.ndarray:
    m = float(np.abs(peta).max())
    if not np.isfinite(m) or m == 0:
        raise ValueError("Peta nol atau tidak valid tidak boleh dinormalisasi.")
    return peta / m


def tumpang(rgb: np.ndarray, peta: np.ndarray, bertanda: bool, opasitas: float = .86) -> np.ndarray:
    s = _skala(np.asarray(peta, dtype=np.float32))
    if bertanda:
        warna = np.where(s[..., None] >= 0, MERAH, BIRU)
    else:
        warna = np.stack([np.full_like(s, 255), 82 + 147 * s, 33 + 55 * s], axis=-1)
    alfa = float(opasitas) * np.abs(s[..., None]) ** .65
    return np.clip(np.asarray(rgb, dtype=np.float32) * (1 - alfa) + warna * alfa, 0, 255).astype(np.uint8)


def besarkan(peta: np.ndarray, ukuran: tuple[int, int]) -> np.ndarray:
    """Peta 224 × 224 diregangkan ke ukuran foto (lebar, tinggi). Kebalikan dari pengecilan masukan model."""
    import cv2

    return cv2.resize(np.asarray(peta, dtype=np.float32), tuple(ukuran), interpolation=cv2.INTER_LINEAR)


def peta_saja(peta: np.ndarray, bertanda: bool) -> np.ndarray:
    """Peta di atas abu-abu netral, untuk diunduh tanpa foto."""
    return tumpang(np.full((*np.shape(peta), 3), 244, np.uint8), peta, bertanda, 1.0)
