"""Tiga metode penjelasan dari sel 190 notebook (CAM_SOURCE dan EXPLAIN_SOURCE), plus uji penghapusan satu citra.

Peta dikembalikan pada skala asli. Tidak ada peta yang dibuat dari tepian, tekstur, atau heuristik lain.
"""

from __future__ import annotations

import math
import operator
import time

import numpy as np
import torch
from PIL import Image, ImageOps
from torch.nn import functional as F

from core.inference import KUNCI, prepare_image
from core.pengaturan import BATAS_PIKSEL

XAI_METHODS = ("Grad-CAM++", "LIME", "SHAP")
ANGGARAN = {
    "Cepat": dict(lime_samples=48, shap_evals=32, segments=25, batch_size=8),
    "Standar": dict(lime_samples=1000, shap_evals=500, segments=100, batch_size=16),
}
FRAKSI = (0.10, 0.20, 0.30)


def gradcam_pp(image, bundle, target):
    net, cfg = bundle
    layer = net.backbone.features[-1] if net.arch == "CN" else net.backbone.layer4[-1]
    if not 0 <= int(target) < len(cfg["classes"]):
        raise ValueError("Target di luar rentang kelas.")
    features = []
    handle = layer.register_forward_hook(lambda m, i, out: features.append(out))
    try:
        with torch.inference_mode(False), torch.enable_grad():
            x = prepare_image(image, cfg).to(next(net.parameters()).device).requires_grad_(True)
            z = net.eval()(x)
            a = features[0]
            g = torch.autograd.grad(z[0, int(target)], a)[0].detach().float()
            a = a.detach().float()
        g2 = g.square()
        denominator = 2 * g2 + a.sum((-2, -1), keepdim=True) * g2 * g
        alpha = torch.where(g != 0, g2 / (denominator + 1e-6), 0.)
        weights = (alpha * g.relu()).sum((-2, -1), keepdim=True)
        cam = (a * weights).sum(1, keepdim=True).relu()
        size = cfg["size"]
        return F.interpolate(cam, size=(size, size), mode="bilinear", align_corners=False)[0, 0].cpu().numpy()
    finally:
        handle.remove()
        features.clear()


def _xai_int(name, value, low, high):
    try:
        num = operator.index(value)
    except TypeError as exc:
        raise ValueError(f"{name} harus bilangan bulat.") from exc
    if isinstance(value, (bool, np.bool_)) or not low <= num <= high:
        raise ValueError(f"{name} harus berada di rentang {low}–{high}.")
    return num


def _xai_pixels(image, size):
    if isinstance(image, np.ndarray):
        if image.dtype != np.uint8 or image.ndim != 3 or image.shape[-1] != 3:
            raise ValueError("Array citra harus RGB uint8 berbentuk H × W × 3.")
        if image.shape[0] * image.shape[1] > BATAS_PIKSEL:
            raise ValueError("Dimensi melebihi batas 45 megapiksel.")
        image = Image.fromarray(image)
    if not isinstance(image, Image.Image):
        with Image.open(image) as im:
            return _xai_pixels(im, size)
    if image.width * image.height > BATAS_PIKSEL:
        raise ValueError("Dimensi melebihi batas 45 megapiksel.")
    image = ImageOps.exif_transpose(image).convert("RGB")
    return np.array(image.resize((size, size), Image.Resampling.BILINEAR), dtype=np.uint8)


def _xai_predictor(bundle, batch_size, progres=None):
    net, cfg = bundle
    net.eval()
    device = next(net.parameters()).device
    shape = (cfg["size"], cfg["size"], 3)
    mean = torch.tensor(cfg["mean"], dtype=torch.float32)[None, :, None, None]
    std = torch.tensor(cfg["std"], dtype=torch.float32)[None, :, None, None]

    @torch.inference_mode()
    def predict(images):
        nonlocal batch_size
        arr = np.asarray(images)
        if arr.dtype != np.uint8 or arr.ndim != 4 or arr.shape[1:] != shape or not len(arr):
            raise ValueError("Diperlukan batch RGB uint8 berbentuk N × 224 × 224 × 3.")
        chunks, pos = [], 0
        while pos < len(arr):
            block = np.array(arr[pos:pos + batch_size], copy=True, order="C")
            x = torch.from_numpy(block).permute(0, 3, 1, 2).float() / 255.
            try:
                p = net(((x - mean) / std).to(device)).float().softmax(1).cpu().numpy()
            except torch.cuda.OutOfMemoryError:
                if batch_size == 1:
                    raise
                batch_size = max(1, batch_size // 2)
                torch.cuda.empty_cache()
                continue
            chunks.append(p)
            pos += len(block)
            if progres is not None:
                progres(len(block))
        probs = np.concatenate(chunks)
        if (probs.shape != (len(arr), len(cfg["classes"])) or not np.isfinite(probs).all()
                or not np.allclose(probs.sum(1), 1., atol=1e-5)):
            raise FloatingPointError("Probabilitas XAI tidak valid.")
        return probs

    return predict


def _xai_lime(rgb, predict, target, seed, samples, segments, batch_size):
    from lime.lime_image import LimeImageExplainer
    from skimage.segmentation import slic

    class BatchLIME(LimeImageExplainer):
        def data_labels(self, image, fudged_image, segments, classifier_fn, num_samples, batch_size=10, progress_bar=False):
            switches = self.random_state.randint(0, 2, (num_samples, int(segments.max()) + 1))
            switches[0] = 1
            preds = []
            for i in range(0, num_samples, batch_size):
                visible = switches[i:i + batch_size, segments].astype(bool)
                batch = np.where(visible[..., None], image, fudged_image)
                preds.append(classifier_fn(batch))
            return switches, np.concatenate(preds)

    parts = slic(rgb, n_segments=segments, compactness=10, sigma=1, start_label=0, channel_axis=-1)
    _, ids = np.unique(parts, return_inverse=True)
    parts = ids.reshape(parts.shape)
    n = int(parts.max()) + 1
    local = BatchLIME(random_state=seed, feature_selection="none").explain_instance(
        rgb, predict, labels=(target,), top_labels=None, num_features=n, hide_color=None,
        num_samples=samples, batch_size=batch_size, segmentation_fn=lambda _: parts, random_seed=seed)
    coef = dict(local.local_exp[target])
    values = np.array([coef[i] for i in range(n)])[parts]
    # local.score berupa dict per label pada beberapa versi LIME.
    skor = local.score[target] if isinstance(local.score, dict) else local.score
    return values, {"segments": n, "r2": float(skor), "samples": samples}


def _xai_shap(rgb, predict, target, seed, classes, probability, evals, blur, batch_size):
    import shap

    # PartitionExplainer memakai RNG NumPy untuk prioritas yang sama.
    state = np.random.get_state()
    try:
        np.random.seed(seed)
        mask = shap.maskers.Image(f"blur({blur},{blur})", rgb.shape)
        explainer = shap.Explainer(predict, mask, algorithm="partition", output_names=classes)
        exp = explainer(rgb[None], outputs=[target], max_evals=evals, batch_size=batch_size, silent=True)
    finally:
        np.random.set_state(state)
    values = np.asarray(exp.values).reshape(rgb.shape).sum(axis=-1)
    base = float(np.asarray(exp.base_values).item())
    return values, {"base_value": base, "residual": float(probability - base - values.sum()), "max_evals": evals, "blur": blur}


def explain_image(model, rgb, target, method, *, seed=42, lime_samples=1000, shap_evals=500,
                  segments=100, blur=31, batch_size=16, progres=None):
    """Gunakan hasil load_bundle sebagai model dan ID kelas tetap sebagai target.

    Terima gambar PIL, RGB uint8 HWC, atau berkas lokal. Peta float32 memiliki skala asli. Grad-CAM++ menunjukkan
    aktivasi positif, LIME dan SHAP bertanda. Periksa status sebelum menormalisasi peta untuk tampilan.
    ``progres`` opsional menerima jumlah gambar yang baru selesai dihitung.
    """
    net, cfg = model
    if method not in XAI_METHODS:
        raise ValueError("Pilih Grad-CAM++, LIME, atau SHAP.")
    target = _xai_int("target", target, 0, len(cfg["classes"]) - 1)
    seed = _xai_int("seed", seed, 0, 2**32 - 1)
    batch_size = _xai_int("batch_size", batch_size, 1, 32)
    if method == "LIME":
        lime_samples = _xai_int("lime_samples", lime_samples, 2, 5000)
        segments = _xai_int("segments", segments, 2, 500)
    elif method == "SHAP":
        shap_evals = _xai_int("shap_evals", shap_evals, 4, 2000)
        blur = _xai_int("blur", blur, 3, cfg["size"])
    pixels = _xai_pixels(rgb, cfg["size"])
    with KUNCI:
        started = time.perf_counter()
        predict = _xai_predictor(model, batch_size, progres)
        probability = float(predict(pixels[None])[0, target])
        if method == "Grad-CAM++":
            values = gradcam_pp(Image.fromarray(pixels), model, target)
            details = {"layer": "features[-1]" if net.arch == "CN" else "layer4[-1]"}
        elif method == "LIME":
            values, details = _xai_lime(pixels, predict, target, seed, lime_samples, segments, batch_size)
        else:
            values, details = _xai_shap(pixels, predict, target, seed, cfg["classes"], probability, shap_evals, blur, batch_size)
        seconds = time.perf_counter() - started
    values = np.asarray(values, dtype=np.float32)
    if values.shape != pixels.shape[:2] or not np.isfinite(values).all():
        raise FloatingPointError("Dimensi atau nilai peta atribusi tidak valid.")
    status = "zero" if not np.any(values) else "constant" if np.ptp(values) == 0 else "ok"
    return {"map": values, "status": status, "target": target, "method": method, "signed": method != "Grad-CAM++",
            "probability": probability, "seconds": seconds, "seed": seed, "details": details}


def uji_hapus(model, rgb, info: dict, *, blur: int = 31, kontrol: int = 5, seed: int = 42) -> list[dict]:
    """Uji penghapusan pada satu citra dengan rumus fidelity penelitian (sel 118).

    Piksel dengan atribusi positif tertinggi dikaburkan, lalu penurunan skor dibandingkan dengan rerata
    penurunan pada mask acak seluas sama. Dukungan positif yang kurang dilaporkan sebagai None, bukan nol.
    """
    import cv2

    net, cfg = model
    pixels = _xai_pixels(rgb, cfg["size"])
    a = np.asarray(info["map"]).ravel()
    positif = np.flatnonzero(a > 0)
    rng = np.random.default_rng(seed)
    urut = positif[np.lexsort((rng.random(len(positif)), -a[positif]))]
    kabur = cv2.blur(pixels, (blur, blur)).reshape(-1, 3)
    predict = _xai_predictor(model, 8)
    baris = []
    with KUNCI:
        p0 = float(predict(pixels[None])[0, info["target"]])
        for f in FRAKSI:
            n = math.ceil(f * a.size)
            item = dict(fraksi=f, piksel=n, turun=None, turun_acak=None, gain=None)
            if len(positif) < n or np.ptp(a) == 0:
                baris.append(item)
                continue
            acak = np.random.default_rng(seed + n)
            masks = [urut[:n]] + [acak.choice(a.size, n, replace=False) for _ in range(kontrol)]
            imgs = np.repeat(pixels[None], len(masks), axis=0)
            for img, ids in zip(imgs, masks):
                img.reshape(-1, 3)[ids] = kabur[ids]
            turun = p0 - predict(imgs)[:, info["target"]]
            baris.append(dict(item, turun=float(turun[0]), turun_acak=float(turun[1:].mean()), gain=float(turun[0] - turun[1:].mean())))
    return baris
