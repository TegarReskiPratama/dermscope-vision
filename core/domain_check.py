"""Penyaring gambar di luar cakupan. Dua lapis yang diputuskan secara terpisah.

1. Gerbang domain: fitur MobileNetV3-Small dan kepala MLP kecil yang dilatih pada data terbuka untuk membedakan
   foto kondisi kulit dari hal lain. Tidak bergantung pada bobot penelitian, dan bila menolak kedua model diblokir.
2. Skor energi tiap checkpoint, E(x) = −T · logsumexp(z / T). Ambangnya berasal dari tools/calibrate_ood.py dan
   terikat pada SHA-256 bobot. Bila hanya satu model abstain, hasil model itu saja yang diblokir.

Penolakan tidak pernah dijamin 100%. Angka uji ada di models/domain/gerbang.json dan docs/HASIL_UJI.md.
"""

from __future__ import annotations

import hashlib
import json
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np

from core.pengaturan import DOMAIN, KELAS, RATA2, SIMPANGAN, folder_model

VERSI_ENERGI = "ood-energy-1"
ARAH = "terima_bila_skor_kurang_dari_atau_sama_dengan_ambang"
_KUNCI = threading.Lock()


class DomainError(RuntimeError):
    """Berkas penyaring hilang atau berubah."""


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def info_gerbang() -> dict:
    p = DOMAIN / "gerbang.json"
    if not p.is_file():
        raise DomainError("Konfigurasi penyaring domain tidak ditemukan.")
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _muat():
    import torch
    from torchvision.models import mobilenet_v3_small

    cfg = info_gerbang()
    for nama, sidik in cfg["berkas"].items():
        p = DOMAIN / nama
        if not p.is_file() or _sha(p) != sidik:
            raise DomainError(f"Berkas penyaring {nama} hilang atau berubah.")
    net = mobilenet_v3_small(weights=None)
    kurang = net.load_state_dict(torch.load(DOMAIN / "fitur_mobilenet_v3_small.pt", map_location="cpu", weights_only=True), strict=False)
    if kurang.unexpected_keys or any(not k.startswith("classifier") for k in kurang.missing_keys):
        raise DomainError("Bobot fitur penyaring tidak cocok.")
    with np.load(DOMAIN / "gerbang.npz", allow_pickle=False) as z:
        kepala = {k: z[k] for k in z.files}
    return net.requires_grad_(False).eval(), kepala


def skor_gerbang(masukan) -> float:
    """Skor kemiripan dengan foto kulit untuk citra PIL RGB. Lebih besar berarti lebih mirip."""
    import torch
    from PIL import Image

    with _KUNCI, torch.inference_mode():
        net, g = _muat()
        im = masukan.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)
        x = torch.from_numpy(np.array(im, dtype=np.uint8)).permute(2, 0, 1).float() / 255
        x = (x - torch.tensor(RATA2)[:, None, None]) / torch.tensor(SIMPANGAN)[:, None, None]
        f = net.avgpool(net.features(x[None])).flatten(1).numpy()
    z = (f - g["mu"]) / g["sd"]
    s = [float((np.maximum(z @ a.T + b, 0) @ c.T + d)[0, 0]) for a, b, c, d in zip(g["w1"], g["b1"], g["w2"], g["b2"])]
    s = float(np.mean(s))
    if not np.isfinite(s):
        raise DomainError("Skor penyaring tidak valid.")
    return s


def di_dalam_domain(masukan) -> bool:
    return skor_gerbang(masukan) >= info_gerbang()["ambang"]


def energi(logit, t: float = 1.0) -> float:
    """E(x) = −T · logsumexp(z / T). Lebih rendah berarti lebih mirip data latih."""
    z = np.asarray(logit, dtype=np.float64) / t
    m = z.max()
    return float(-t * (m + np.log(np.exp(z - m).sum())))


def msp(logit, t: float = 1.0) -> float:
    """Baseline Hendrycks dan Gimpel dengan tanda dibalik, −max softmax(z / T), supaya arahnya sama dengan energi."""
    z = np.asarray(logit, dtype=np.float64) / t
    p = np.exp(z - z.max())
    return float(-(p.max() / p.sum()))


SKOR = {"energy": energi, "msp": msp}


def berkas_energi() -> Path:
    """Ambang tersimpan di folder yang sama dengan bobot, sehingga keduanya selalu berpindah bersama."""
    return folder_model() / "domain" / "ood_config.json"


def periksa_konfigurasi(cfg: dict, arch: str, sha_bobot: str) -> dict:
    """Terima ambang hanya bila versi, urutan kelas, arah skor, dan hash bobot cocok."""
    if cfg.get("versi") != VERSI_ENERGI or cfg.get("kelas") != KELAS:
        raise ValueError("Versi atau urutan kelas pada kalibrasi tidak dikenali.")
    m = cfg.get("model", {}).get(arch)
    if not m:
        raise ValueError("Checkpoint ini belum dikalibrasi.")
    if m.get("sha256") != sha_bobot:
        raise ValueError("Kalibrasi dibuat untuk bobot yang berbeda.")
    if m.get("skor") not in SKOR or m.get("arah") != ARAH:
        raise ValueError("Jenis atau arah skor pada kalibrasi tidak dikenali.")
    if not (np.isfinite(m["ambang"]) and m["T"] > 0 and m.get("n_in", 0) >= 100):
        raise ValueError("Ambang, suhu, atau jumlah sampel kalibrasi tidak memadai.")
    return m


def kalibrasi_energi(arch: str, sha_bobot: str, berkas: Path | None = None) -> dict | None:
    """Ambang energi yang sah untuk checkpoint ini, atau None bila belum ada maupun tidak cocok."""
    p = berkas or berkas_energi()
    try:
        return periksa_konfigurasi(json.loads(p.read_text(encoding="utf-8")), arch, sha_bobot)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def laporan_kalibrasi() -> dict[str, dict]:
    """Kalibrasi yang sah untuk bobot pada config.json dan memuat laporan pengukurannya."""
    from core import bobot
    from core.pengaturan import ARSITEKTUR

    hasil = {}
    for a in ARSITEKTUR:
        s = bobot.sidik(a)
        k = kalibrasi_energi(a, s) if s else None
        if k and "laporan" in k:
            hasil[a] = k
    return hasil


def ketepatan_luar() -> dict[str, dict]:
    """Jawaban benar kedua model pada foto berlabel dari luar dataset, menurut sumbernya. Kosong bila belum diukur untuk kedua bobot ini."""
    from core.pengaturan import ARSITEKTUR

    k = {a: v["laporan"].get("luar") or {} for a, v in laporan_kalibrasi().items()}
    return {s: {a: k[a][s] for a in ARSITEKTUR} for s in ("isic", "scin") if all(s in k.get(a, {}) for a in ARSITEKTUR)}


def terima_energi(logit, kal: dict) -> bool:
    return SKOR[kal["skor"]](logit, kal["T"]) <= kal["ambang"]
