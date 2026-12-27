"""Hitung fitur MobileNetV3-Small untuk gambar dari 1_ambil_data.py. Berjalan sekitar 15 menit di CPU 4 inti.

    python tools/gerbang/2_ekstrak_fitur.py --kerja kerja --backbone mobilenet_v3_small.pth

Bobot backbone adalah mobilenet_v3_small-047dcff4.pth dari download.pytorch.org. Open Images umum, TF Flowers, dan
gambar buatan gaya b hanya dipakai untuk uji, sehingga hasil uji mengukur sumber yang belum pernah dilihat.
"""

from __future__ import annotations

import argparse
import io
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from sumber import bagian, buatan, huruf
from torchvision.models import mobilenet_v3_small

RATA2, SIMPANGAN = torch.tensor([.485, .456, .406])[:, None, None], torch.tensor([.229, .224, .225])[:, None, None]
TULISAN = ["Sample", "example.com", "Atlas", "Library", "www.skin", "Copyright"]


def variasi(im: Image.Image, r: random.Random, kulit: bool) -> Image.Image:
    """Potongan, putaran, cahaya, blur, tulisan, dan kompresi acak. Tulisan lebih sering pada foto kulit supaya watermark tidak menjadi jalan pintas."""
    w, h = im.size
    if r.random() < .75:
        s, a = r.uniform(.35 if kulit else .5, 1.), r.uniform(.75, 1.33)
        cw, ch = min(w, int((w * h * s * a) ** .5)), min(h, int((w * h * s / a) ** .5))
        x, y = r.randint(0, w - cw), r.randint(0, h - ch)
        if kulit:
            x, y = int((w - cw) * min(1, max(0, r.gauss(.5, .18)))), int((h - ch) * min(1, max(0, r.gauss(.5, .18))))
        im = im.crop((x, y, x + cw, y + ch))
    im = im.resize((224, 224), Image.Resampling.BILINEAR)
    if r.random() < .5:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if r.random() < .3:
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if r.random() < .3:
        im = im.rotate(r.choice([90, 270]))
    if r.random() < .6:
        im = ImageEnhance.Brightness(im).enhance(r.uniform(.7, 1.3))
        im = ImageEnhance.Contrast(im).enhance(r.uniform(.75, 1.25))
        im = ImageEnhance.Color(im).enhance(r.uniform(.7, 1.3))
    if r.random() < .2:
        im = im.filter(ImageFilter.GaussianBlur(r.uniform(.4, 1.8)))
    if r.random() < (.4 if kulit else .15) and huruf():
        d, f = ImageDraw.Draw(im, "RGBA"), ImageFont.truetype(r.choice(huruf()), r.randint(12, 26))
        d.text((r.randint(0, 110), r.randint(60, 150)), r.choice(TULISAN), fill=(r.choice([255, 30]),) * 3 + (r.randint(80, 190),), font=f)
    if r.random() < .3:
        b = io.BytesIO()
        im.save(b, "JPEG", quality=r.randint(35, 80))
        im = Image.open(b).convert("RGB")
    return im


def daftar(gambar: Path) -> list[tuple]:
    """(lokasi, 1 bila foto kulit, sumber, bagian, keterangan) untuk semua gambar."""
    isi = lambda s: sorted((gambar / s).glob("*.jpg"))
    dua = lambda k: "cal" if bagian(k) == "cal" else "train"
    d = [(p, 1, "scin", bagian(p.stem.split("_")[0]), p.stem.split("_", 2)[2]) for p in isi("scin")]
    d += [(p, 1, "isic", bagian(p.stem), "") for p in isi("isic")]
    d += [(p, 0, s, dua(p.stem), "") for s in ("coco", "imagenet") for p in isi(s)]
    d += [(p, 0, "body", bagian(p.stem.split("_")[-1]), p.stem.split("_")[1]) for p in isi("body")]
    d += [(p, 0, s, "test", "") for s in ("openimages", "flowers") for p in isi(s)]
    d += [(f"doc:a:{i}", 0, "doc", "train" if i < 560 else "cal", "") for i in range(700)] + [(f"doc:b:{i}", 0, "doc", "test", "") for i in range(300)]
    return d + [(f"flat:a:{i}", 0, "flat", "train" if i < 240 else "cal", "") for i in range(300)] + [(f"flat:b:{i}", 0, "flat", "test", "") for i in range(150)]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kerja", type=Path, required=True)
    ap.add_argument("--backbone", type=Path, required=True)
    ap.add_argument("--variasi", type=int, default=3, help="jumlah variasi per gambar latih")
    a = ap.parse_args()
    torch.set_num_threads(4)
    net = mobilenet_v3_small(weights=None)
    net.load_state_dict(torch.load(a.backbone, weights_only=True))
    net.eval()
    fitur, meta, antre, t0 = [], [], [], time.time()

    def kosongkan() -> None:
        x = torch.stack([torch.from_numpy(np.array(b, dtype=np.uint8)).permute(2, 0, 1).float() / 255 for b in antre])
        with torch.inference_mode():
            fitur.append(net.avgpool(net.features((x - RATA2) / SIMPANGAN)).flatten(1).numpy().astype("float32"))
        antre.clear()

    isi = daftar(a.kerja / "gambar")
    for n, (p, y, s, b, ket) in enumerate(isi):
        if isinstance(p, Path):
            nama, r = p.relative_to(a.kerja).as_posix(), random.Random(f"{s}/{p.name}")
            with Image.open(p) as f:
                im = f.convert("RGB")
        else:
            nama, im = p, buatan(p)
            r = random.Random(p + ":variasi")
        jumlah = a.variasi if b == "train" else y
        lihat = [im.resize((224, 224), Image.Resampling.BILINEAR)] + [variasi(im, r, y == 1) for _ in range(jumlah)]
        for k, v in enumerate(lihat):
            antre.append(v)
            meta.append((nama, y, s, b, ket, k))
        if len(antre) >= 64:
            kosongkan()
        if n % 2000 == 0:
            print(n, "dari", len(isi), round(time.time() - t0), "detik", flush=True)
    if antre:
        kosongkan()
    keluar = a.kerja / "fitur"
    keluar.mkdir(exist_ok=True)
    np.save(keluar / "x.npy", np.concatenate(fitur))
    (keluar / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


if __name__ == "__main__":
    main()
