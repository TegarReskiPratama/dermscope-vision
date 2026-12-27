"""Inferensi model penelitian. Fungsi inti mengikuti sel 188 notebook (INFERENCE_SOURCE).

Tambahan di atas sumber asli: pemeriksaan kontrak paket yang lebih ketat, akses ke logit untuk skor energi,
dan kunci bersama karena XAI memakai hook serta generator acak global.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps

from core.pengaturan import ARSITEKTUR, BATAS_PIKSEL, KELAS, PILIHAN, PROTOKOL, RATA2, SIMPANGAN, UKURAN
from core.skin_model import SkinModel

KUNCI = threading.RLock()
MODE_PENUH = "EKSPERIMEN PENUH"
MODE_UJI = "UJI TEKNIS"


class KontrakError(ValueError):
    """Paket model tidak cocok dengan kontrak penelitian."""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for blok in iter(lambda: f.read(2**20), b""):
            h.update(blok)
    return h.hexdigest()


def periksa_config(cfg: dict, arch: str | None = None, izinkan_uji: bool = False) -> dict:
    """Pastikan konfigurasi paket sama dengan yang dipakai saat penelitian. Menolak urutan kelas yang tertukar."""
    try:
        if cfg["arch"] not in ARSITEKTUR or arch and cfg["arch"] != arch:
            raise KontrakError("Arsitektur paket tidak sesuai dengan foldernya.")
        if cfg["tag"] != PILIHAN[cfg["arch"]]:
            raise KontrakError(f"Tag paket {cfg['tag']} bukan checkpoint pilihan {PILIHAN[cfg['arch']]}.")
        if list(cfg["classes"]) != KELAS:
            raise KontrakError("Urutan atau nama kelas berbeda dari penelitian.")
        if bool(cfg["guarded"]) != (cfg["tag"][3] == "G"):
            raise KontrakError("Status guard tidak cocok dengan tag.")
        if int(cfg["size"]) != UKURAN or not np.allclose(cfg["mean"], RATA2) or not np.allclose(cfg["std"], SIMPANGAN):
            raise KontrakError("Ukuran atau normalisasi citra berbeda dari penelitian.")
        if cfg["version"] != PROTOKOL:
            raise KontrakError(f"Versi protokol {cfg['version']} tidak dikenali.")
        if cfg["storage"] not in ("FP32", "FP16"):
            raise KontrakError("Format simpan harus FP32 atau FP16.")
        uji = MODE_UJI in cfg["mode"].upper()
        if cfg["mode"] != MODE_PENUH and not (uji and izinkan_uji):
            raise KontrakError("Bobot bukan berasal dari eksperimen penuh.")
        if len(cfg["sha256"]) != 64:
            raise KontrakError("Checksum pada konfigurasi tidak lengkap.")
    except KeyError as e:
        raise KontrakError(f"Konfigurasi tidak memuat {e.args[0]}.") from None
    return cfg


def load_bundle(directory, device="cpu", *, berkas: Path | None = None, izinkan_uji: bool = False):
    """Muat pasangan (model, cfg). Bobot hanya dibaca setelah checksum cocok dan selalu dengan weights_only=True."""
    root = Path(directory)
    cfg = periksa_config(json.loads((root / "config.json").read_text(encoding="utf-8")), izinkan_uji=izinkan_uji)
    path = Path(berkas) if berkas else root / "model.pt"
    if sha256(path) != cfg["sha256"]:
        raise KontrakError("Checksum bobot berubah.")
    state = torch.load(path, map_location="cpu", weights_only=True)
    if cfg["storage"] == "FP16":
        state = {k: v.float() if v.is_floating_point() else v for k, v in state.items()}
    guard = state["guard"][0, 0] if cfg["guarded"] else None
    net = SkinModel(cfg["arch"], guard)
    net.load_state_dict(state, strict=True)
    return net.to(device).requires_grad_(False).eval(), cfg


def prepare_image(image, cfg):
    if not isinstance(image, Image.Image):
        with Image.open(image) as im:
            return prepare_image(im, cfg)
    if image.width * image.height > BATAS_PIKSEL:
        raise ValueError("Dimensi melebihi batas 45 megapiksel.")
    im = ImageOps.exif_transpose(image).convert("RGB")
    im = im.resize((cfg["size"], cfg["size"]), Image.Resampling.BILINEAR)
    x = torch.frombuffer(bytearray(im.tobytes()), dtype=torch.uint8)
    x = x.view(1, cfg["size"], cfg["size"], 3).permute(0, 3, 1, 2).float() / 255.
    return (x - torch.tensor(cfg["mean"])[None, :, None, None]) / torch.tensor(cfg["std"])[None, :, None, None]


@torch.inference_mode()
def logits_image(image, bundle) -> torch.Tensor:
    """Sepuluh logit sebelum softmax. Dipakai untuk probabilitas dan skor energi dari satu kali forward."""
    net, cfg = bundle
    x = prepare_image(image, cfg).to(next(net.parameters()).device)
    z = net.eval()(x)[0].float().cpu()
    if z.shape != (len(cfg["classes"]),) or not torch.isfinite(z).all():
        raise FloatingPointError("Logit tidak valid.")
    return z


def ranking(z: torch.Tensor, cfg: dict) -> list[dict]:
    p = z.softmax(0)
    if not torch.isfinite(p).all() or (p < 0).any() or abs(float(p.sum()) - 1) > 1e-5:
        raise FloatingPointError("Probabilitas tidak valid.")
    return [{"class_id": int(j), "label": cfg["classes"][j], "probability": float(p[j])}
            for j in p.argsort(descending=True, stable=True)]


def predict_image(image, bundle) -> list[dict]:
    """Peringkat class_id, label, probability. API dan nilai sama dengan notebook."""
    return ranking(logits_image(image, bundle), bundle[1])


def prediksi_terukur(image, bundle) -> tuple[list[dict], np.ndarray, float]:
    """Peringkat, logit, dan waktu aktual dalam detik pada mesin yang menjalankan aplikasi."""
    with KUNCI:
        t = time.perf_counter()
        z = logits_image(image, bundle)
        dt = time.perf_counter() - t
    return ranking(z, bundle[1]), z.numpy(), dt
