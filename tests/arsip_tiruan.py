"""Run dan arsip tiruan dengan susunan berkas yang sama seperti keluaran notebook.

Bobotnya acak dan probabilitasnya dibangkitkan supaya matriks konfusinya cocok dengan tabel notebook. Isinya hanya hidup di
folder sementara selama pengujian dan tidak pernah dipasang ke folder models/ milik aplikasi.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from conftest import config

from core.pengaturan import DATA, KELAS, PILIHAN, TAGS
from core.skin_model import SkinModel

KUNCI = "0833054ea924" + "0" * 52


def _csv(p: Path, d: pd.DataFrame) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(p, index=False, encoding="utf-8-sig")


def buat_run(akar: Path) -> Path:
    """Folder run lengkap: deployment, logs, metadata, dan evaluation."""
    run = akar / "01_da4ec591c01c"
    for i, (a, t) in enumerate(PILIHAN.items()):
        f = run / "deployment" / a
        f.mkdir(parents=True)
        torch.manual_seed(7 + i)
        torch.save(SkinModel(a).state_dict(), f / "model.pt")
        c = config(a, hashlib.sha256((f / "model.pt").read_bytes()).hexdigest(), mode="EKSPERIMEN PENUH", note="bobot acak untuk pengujian")
        (f / "config.json").write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
        (f / "inference.py").write_text("raise SystemExit('kode di dalam arsip tidak boleh dijalankan')", encoding="utf-8")

    k = pd.read_csv(DATA / "kelas.csv")
    _csv(run / "metadata/kelas.csv", pd.DataFrame(dict(class_id=k.class_id, folder=k.folder_dataset, class_name=k.kelas, jumlah=k.arsip)))
    d = pd.read_csv(DATA / "konfigurasi.csv")
    _csv(run / "evaluation/metrik.csv", d[["tag", "n", "accuracy", "balanced", "macro_f1", "top3", "auc_ovr_macro"]])

    kurva, d = pd.read_csv(DATA / "kurva_pelatihan.csv"), d.set_index("tag")
    for t in TAGS:
        c = kurva[kurva.tag == t]
        nama = c.bagian.map({"latih": "train", "validasi": "val"}) + "_" + c.metrik.replace({"akurasi": "accuracy"})
        w = c.assign(kolom=nama).pivot(index="epoch", columns="kolom", values="nilai").reset_index()
        w.loc[w.epoch == d.epoch_terbaik[t], "val_macro_f1"] = d.f1_validasi[t]
        w.insert(0, "tag", t)
        _csv(run / f"logs/{t}.csv", w)

    m, acak = pd.read_csv(DATA / "matriks_konfusi.csv"), np.random.default_rng(0)
    for t in TAGS:
        q = m[m.tag == t].pivot(index="aktual_id", columns="prediksi_id", values="jumlah").to_numpy()
        y, g = np.repeat(np.arange(10), q.sum(1)), np.concatenate([np.repeat(np.arange(10), b) for b in q])
        p = acak.dirichlet(np.full(10, .35), len(y))
        i, atas = np.arange(len(y)), p.argmax(1)
        p[i, atas], p[i, g] = p[i, g], p[i, atas]
        np.savez_compressed(run / f"evaluation/{t}_prob.npz", ids=np.array([f"citra{j:05d}" for j in i]), y=y, probs=p.astype("float32"), key=KUNCI, tag=t)
    return run


def buat_arsip(run: Path, tujuan: Path, *, awalan: str = "", bobot: bool = True, balik: str | None = None, tambah=()) -> Path:
    """Arsip *_penuh.zip. `balik` mengubah satu bit pada berkas itu setelah checksumnya dicatat."""
    catatan = io.StringIO()
    w = csv.writer(catatan)
    w.writerow(["file", "bytes", "sha256"])
    with zipfile.ZipFile(tujuan, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for p in sorted(run.rglob("*")):
            n = p.relative_to(run).as_posix()
            if not p.is_file() or n.endswith("_prob.npz") or not bobot and n.startswith("deployment/"):
                continue
            isi = p.read_bytes()
            w.writerow([n, len(isi), hashlib.sha256(isi).hexdigest()])
            if n == balik:
                isi = isi[:-1] + bytes([isi[-1] ^ 1])
            z.writestr(awalan + n, isi, zipfile.ZIP_STORED if p.suffix == ".pt" else None)
        z.writestr(awalan + "daftar_berkas.csv", catatan.getvalue().encode("utf-8-sig"))
        for n, isi in tambah:
            z.writestr(n, isi)
    return tujuan


def buat_manifest(run: Path, baris: list[dict]) -> None:
    """splits/manifest.csv, berkas yang hanya ada di folder run asli."""
    _csv(run / "splits/manifest.csv", pd.DataFrame(baris))


__all__ = ["KELAS", "buat_arsip", "buat_manifest", "buat_run"]
