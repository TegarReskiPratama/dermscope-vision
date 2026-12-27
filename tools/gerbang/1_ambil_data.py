"""Unduh gambar terbuka untuk melatih penyaring foto. Hasilnya sekitar 13.600 gambar dengan sisi terpendek 384 piksel.

    python tools/gerbang/1_ambil_data.py --out kerja

Sumber: SCIN (foto kondisi kulit), ISIC 2018 Task 3 (dermoskopi), COCO val2017, contoh ImageNet, Open Images, dan TF
Flowers. Baca lisensi tiap sumber sebelum memakainya. Tidak satu pun berasal dari dataset penelitian.
"""

from __future__ import annotations

import argparse
import collections
import csv
import io
import json
import random
import tarfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sumber import ISIC, OPEN_IMAGES, SCIN, ambil, rgb, sesi, simpan

SEED = 42
ANOTASI = "https://storage.googleapis.com/openimages/"
TUBUH = {f"Human {b}" for b in ("hand", "arm", "leg", "foot", "face", "ear", "nose", "mouth", "eye", "forehead")}
ARSIP = {
    "coco": "https://s3.amazonaws.com/images.cocodataset.org/zips/val2017.zip",
    "imagenet": "https://github.com/EliSchwartz/imagenet-sample-images/archive/refs/heads/master.zip",
    "flowers": "https://storage.googleapis.com/download.tensorflow.org/example_images/flower_photos.tgz",
}


def unduh_besar(url: str, p: Path) -> Path:
    if not p.is_file():
        p.parent.mkdir(parents=True, exist_ok=True)
        with sesi().get(url, timeout=120, stream=True) as r, p.with_suffix(".part").open("wb") as f:
            r.raise_for_status()
            for b in r.iter_content(2**20):
                f.write(b)
        p.with_suffix(".part").replace(p)
    return p


def baca_csv(isi: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(isi.decode("utf-8-sig"))))


def banyak(tugas: list[tuple], judul: str) -> None:
    """Unduh serentak. Gambar yang gagal dilewati dan jumlahnya dilaporkan."""
    def satu(t):
        url, p, kotak, sisi_min = t
        if p.exists():
            return True
        try:
            isi = ambil(url)
            if sisi_min and min(rgb(isi, kotak, None).size) < sisi_min:
                return False
            simpan(rgb(isi, kotak), p)
            return True
        except (OSError, ValueError):
            return False

    with ThreadPoolExecutor(24) as ex:
        print(judul, sum(ex.map(satu, tugas)), "dari", len(tugas))


def pilih_scin(rnd: random.Random) -> list[tuple]:
    """Kasus yang dinyatakan layak dinilai oleh dokter kulit. Tiap kasus keempat menyumbang semua fotonya."""
    kasus, label = baca_csv(ambil(SCIN + "dataset/scin_cases.csv")), {r["case_id"]: r for r in baca_csv(ambil(SCIN + "dataset/scin_labels.csv"))}
    kasus = sorted((c for c in kasus if label.get(c["case_id"], {}).get("dermatologist_gradable_for_skin_condition_1", "").startswith("DEFAULT_YES")), key=lambda c: c["case_id"])
    rnd.shuffle(kasus)
    return [(c["case_id"], i, c[f"image_{i}_path"], c[f"image_{i}_shot_type"]) for k, c in enumerate(kasus) for i in (1, 2, 3) if c[f"image_{i}_path"] and (i == 1 or k % 4 == 0)][:3600]


def pilih_open_images(rnd: random.Random) -> tuple[list[tuple], list[str]]:
    """Potongan bagian tubuh tanpa label penyakit, dan gambar umum yang tidak dipakai untuk potongan itu."""
    kelas = {r[0]: r[1] for r in csv.reader(io.StringIO(ambil(ANOTASI + "v5/class-descriptions-boxable.csv").decode("utf-8")))}
    gambar = sorted({r["ImageID"] for r in baca_csv(ambil(ANOTASI + "2018_04/validation/validation-images-with-rotation.csv"))})
    rnd.shuffle(gambar)
    kotak = []
    for r in baca_csv(ambil(ANOTASI + "v5/validation-annotations-bbox.csv")):
        n = kelas.get(r["LabelName"])
        x0, x1, y0, y1 = (float(r[k]) for k in ("XMin", "XMax", "YMin", "YMax"))
        if n in TUBUH and r["IsDepiction"] != "1" and r["IsGroupOf"] != "1" and (x1 - x0) * (y1 - y0) > .06:
            kotak.append((r["ImageID"], n, x0, x1, y0, y1))
    rnd.shuffle(kotak)
    per, tubuh = collections.Counter(), []
    for b in kotak:
        if per[b[1]] < 260:
            per[b[1]] += 1
            tubuh.append(b)
    dipakai = {b[0] for b in tubuh}
    return tubuh, [i for i in gambar if i not in dipakai][:2200]


def dari_zip(z: zipfile.ZipFile, anggota: list[str], tujuan: Path) -> None:
    for m in anggota:
        p = tujuan / (Path(m).stem + ".jpg")
        if not p.exists():
            simpan(rgb(z.read(m)), p)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    kerja = ap.parse_args().out
    gambar, arsip = kerja / "gambar", kerja / "arsip"
    scin = pilih_scin(random.Random(SEED))
    banyak([(SCIN + j, gambar / "scin" / f"{k}_{i}_{s}.jpg", None, 0) for k, i, j, s in scin], "SCIN")
    tubuh, umum = pilih_open_images(random.Random(SEED))
    kerja.mkdir(parents=True, exist_ok=True)
    (kerja / "pilihan.json").write_text(json.dumps(dict(scin=scin, tubuh=tubuh, umum=umum)), encoding="utf-8")
    banyak([(f"{OPEN_IMAGES}{i}.jpg", gambar / "openimages" / f"{i}.jpg", None, 0) for i in umum], "Open Images")
    banyak([(f"{OPEN_IMAGES}{b[0]}.jpg", gambar / "body" / f"{n:04d}_{b[1].replace(' ', '-')}_{b[0]}.jpg", b[2:], 90) for n, b in enumerate(tubuh)], "Bagian tubuh")
    rnd = random.Random(SEED)
    for bagian_ in ("Test", "Validation"):
        with zipfile.ZipFile(unduh_besar(f"{ISIC}ISIC2018_Task3_{bagian_}_Input.zip", arsip / f"isic_{bagian_}.zip")) as z:
            dari_zip(z, [m for m in z.namelist() if m.lower().endswith(".jpg")], gambar / "isic")
    with zipfile.ZipFile(unduh_besar(ARSIP["coco"], arsip / "coco.zip")) as z:
        nama = [m for m in z.namelist() if m.endswith(".jpg")]
        rnd.shuffle(nama)
        dari_zip(z, nama[:3200], gambar / "coco")
    with zipfile.ZipFile(unduh_besar(ARSIP["imagenet"], arsip / "imagenet.zip")) as z:
        dari_zip(z, [m for m in z.namelist() if m.lower().endswith((".jpeg", ".jpg"))], gambar / "imagenet")
    with tarfile.open(unduh_besar(ARSIP["flowers"], arsip / "flowers.tgz")) as t:
        nama = [m for m in t.getmembers() if m.name.endswith(".jpg")]
        rnd.shuffle(nama)
        for m in nama[:600]:
            simpan(rgb(t.extractfile(m).read()), gambar / "flowers" / f"{Path(m.name).parent.name}_{Path(m.name).name}")
    print({d.name: sum(1 for _ in d.iterdir()) for d in sorted(gambar.iterdir())})


if __name__ == "__main__":
    main()
