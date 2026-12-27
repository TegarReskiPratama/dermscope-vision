"""Latih gerbang domain "foto kulit bergejala atau bukan" dari fitur MobileNetV3-Small.

Pemilihan model dan ambang hanya memakai pembagian latih dan kalibrasi. Pembagian uji dibaca satu kali di akhir.
Contoh: python tools/gerbang/3_latih.py --fitur kerja/fitur --backbone mobilenet_v3_small.pth --out models/domain
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

SEED = 42
TOLAK_IN = 0.02  # paling banyak 2% foto in-domain kalibrasi boleh tertolak
SUMBER = {
    "scin": ("Foto kondisi kulit (SCIN)", "in", "SCIN Data Use License, Google LLC"),
    "isic": ("Dermoskopi (ISIC 2018 Task 3, validasi dan uji)", "in", "CC BY-NC 4.0"),
    "coco": ("Objek dan pemandangan umum (COCO val2017)", "out", "Ketentuan Flickr, anotasi CC BY 4.0"),
    "imagenet": ("Objek umum (contoh ImageNet)", "out", "Ketentuan ImageNet, riset nonkomersial"),
    "body": ("Bagian tubuh tanpa label penyakit (Open Images)", "out", "CC BY 2.0"),
    "openimages": ("Objek dan pemandangan, sumber baru (Open Images)", "out", "CC BY 2.0"),
    "flowers": ("Bunga, sumber baru (TF Flowers)", "out", "CC BY"),
    "doc": ("Dokumen, grafik, dan tangkapan layar buatan", "out", "Dibuat oleh skrip proyek"),
    "flat": ("Bidang polos, gradien, dan derau buatan", "out", "Dibuat oleh skrip proyek"),
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    p, d = k / n, 1 + z * z / n
    c, r = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0., c - r), 4), round(min(1., c + r), 4)]


def kepala(seed: int) -> torch.nn.Sequential:
    torch.manual_seed(seed)
    n = torch.nn
    return n.Sequential(n.Dropout(.3), n.Linear(576, 64), n.ReLU(), n.Dropout(.3), n.Linear(64, 1))


def latih_mlp(z, y, w, seed):
    net = kepala(seed)
    opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=5e-2)
    z, y, w = torch.tensor(z), torch.tensor(y).float(), torch.tensor(w).float()
    net.train()
    for _ in range(10):
        for i in torch.randperm(len(z)).split(256):
            rugi = torch.nn.functional.binary_cross_entropy_with_logits(net(z[i])[:, 0], y[i] * .98 + .01, reduction="none")
            opt.zero_grad()
            (rugi * w[i]).mean().backward()
            opt.step()
    return net.eval()


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--fitur", type=Path, required=True)
    a.add_argument("--backbone", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--label-scin", type=Path, help="scin_labels.csv, untuk memeriksa penerimaan menurut tipe kulit Fitzpatrick")
    a = a.parse_args()
    torch.set_num_threads(4)
    x = np.load(a.fitur / "x.npy")
    meta = json.loads((a.fitur / "meta.json").read_text())
    y, src, sp, view = (np.array([m[i] for m in meta]) for i in (1, 2, 3, 5))
    latih, kal, uji = sp == "train", sp == "cal", sp == "test"
    mu, sd = x[latih].mean(0), x[latih].std(0) + 1e-6
    z = ((x - mu) / sd).astype("float32")
    w = np.zeros(len(y))
    for s in set(src[latih]):
        m = latih & (src == s)
        w[m] = 1 / math.sqrt(m.sum())
    for g in (0, 1):
        m = latih & (y == g)
        w[m] /= w[m].sum()
    w *= latih.sum() / 2

    calon = {}
    for c in (.001, .003, .01, .03):
        calon[f"regresi logistik C={c}"] = LogisticRegression(C=c, max_iter=400).fit(z[latih], y[latih], sample_weight=w[latih]).decision_function(z)
    kepala_mlp = [latih_mlp(z[latih], y[latih], w[latih], s) for s in range(3)]
    with torch.inference_mode():
        calon["rerata 3 kepala MLP 576-64-1"] = np.mean([n(torch.tensor(z))[:, 0].numpy() for n in kepala_mlp], 0)
    nilai = {}
    for nama, s in calon.items():
        t = float(np.quantile(s[kal & (y == 1)], TOLAK_IN))
        nilai[nama] = dict(auroc_kalibrasi=round(float(roc_auc_score(y[kal], s[kal])), 5), ood_lolos_kalibrasi=round(float((s[kal & (y == 0)] >= t).mean()), 4))
        print(nama, nilai[nama])
    pilih = max(nilai, key=lambda k: nilai[k]["auroc_kalibrasi"])
    print("dipilih dari kalibrasi:", pilih)
    if not pilih.startswith("rerata"):
        raise SystemExit("Kepala linear menang pada kalibrasi. Sesuaikan format ekspor sebelum menyimpan.")
    s = calon[pilih]
    ambang = float(np.quantile(s[kal & (y == 1)], TOLAK_IN))

    asli = uji & (view == 0)
    per = {}
    for k in SUMBER:
        m = asli & (src == k)
        if m.any():
            n, terima = int(m.sum()), int((s[m] >= ambang).sum())
            per[k] = dict(nama=SUMBER[k][0], peran=SUMBER[k][1], n=n, diterima=terima, proporsi_diterima=round(terima / n, 4), ik95=wilson(terima, n))
    di, lu = asli & (y == 1), asli & (y == 0)
    warna = {}
    if a.label_scin:
        tipe = {r["case_id"]: r["dermatologist_fitzpatrick_skin_type_label_1"] for r in csv.DictReader(a.label_scin.open(encoding="utf-8"))}
        kasus = np.array([tipe.get(Path(m[0]).stem.split("_")[0], "") if m[2] == "scin" else "" for m in meta])
        for k in ("FST1", "FST2", "FST3", "FST4", "FST5", "FST6"):
            m = asli & (kasus == k)
            if m.any():
                n, terima = int(m.sum()), int((s[m] >= ambang).sum())
                warna[k] = dict(n=n, diterima=terima, proporsi_diterima=round(terima / n, 4), ik95=wilson(terima, n))
    a.out.mkdir(parents=True, exist_ok=True)
    penuh = torch.load(a.backbone, map_location="cpu", weights_only=True)
    torch.save({k: v.clone() for k, v in penuh.items() if k.startswith("features.")}, a.out / "fitur_mobilenet_v3_small.pt")
    np.savez(a.out / "gerbang.npz", mu=mu.astype("float32"), sd=sd.astype("float32"),
             w1=np.stack([n[1].weight.detach().numpy() for n in kepala_mlp]), b1=np.stack([n[1].bias.detach().numpy() for n in kepala_mlp]),
             w2=np.stack([n[4].weight.detach().numpy() for n in kepala_mlp]), b2=np.stack([n[4].bias.detach().numpy() for n in kepala_mlp]))
    cfg = dict(
        versi="gerbang-1", tanggal=dt.date.today().isoformat(), tugas="1 = foto kondisi kulit atau dermoskopi, 0 = selain itu",
        praproses="EXIF, RGB, PIL bilinear 224 x 224, /255, normalisasi ImageNet", fitur="torchvision mobilenet_v3_small, avgpool 576 dimensi",
        model=pilih, arah="skor lebih besar berarti lebih mirip foto kulit", ambang=round(ambang, 6),
        aturan_ambang=f"kuantil {TOLAK_IN:.0%} skor in-domain pada pembagian kalibrasi", calon=nilai,
        berkas={n: sha(a.out / n) for n in ("fitur_mobilenet_v3_small.pt", "gerbang.npz")},
        jumlah={k: {p: int(((src == k) & (sp == p) & (view == 0)).sum()) for p in ("train", "cal", "test")} for k in SUMBER},
        lisensi={k: v[2] for k, v in SUMBER.items()},
        uji=dict(kelas_positif="foto kulit (in-domain)", auroc=round(float(roc_auc_score(y[asli], s[asli])), 4), n_in=int(di.sum()), n_ood=int(lu.sum()),
                 penerimaan_in=round(float((s[di] >= ambang).mean()), 4), ik_in=wilson(int((s[di] >= ambang).sum()), int(di.sum())),
                 ood_lolos=round(float((s[lu] >= ambang).mean()), 4), ik_ood=wilson(int((s[lu] >= ambang).sum()), int(lu.sum())), per_sumber=per, per_tipe_kulit=warna),
        batas=["Bagian tubuh tanpa keluhan masih dapat lolos.", "Penyakit kulit di luar 10 kelas tetap terlihat sebagai foto kulit bagi gerbang ini.",
               "Diuji pada sumber terbuka, bukan pada foto dari klinik atau dataset pelatihan.", "Penolakan 100% tidak dijamin."])
    (a.out / "gerbang.json").write_text(json.dumps(cfg, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(cfg["uji"], indent=1, ensure_ascii=False), collections.Counter(sp))


if __name__ == "__main__":
    main()
