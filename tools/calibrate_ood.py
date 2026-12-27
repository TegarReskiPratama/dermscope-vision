"""Menentukan ambang penolakan untuk setiap checkpoint, terikat pada SHA-256 bobotnya.

Lapisan pertama aplikasi menolak gambar yang bukan foto kulit. Skrip ini mengisi lapisan kedua, yaitu skor dari sepuluh
logit model. Skor dan ambang dipilih dari separuh data (kalibrasi), lalu hasilnya dilaporkan pada separuh lain yang tidak
dipakai memilih. Data uji penelitian tidak pernah dipakai.

Pilih salah satu sumber foto kulit
    python tools/calibrate_ood.py --data-terbuka
    python tools/calibrate_ood.py --run "<folder run>" --dataset "<folder atau ZIP dataset>"
    python tools/calibrate_ood.py --terima "<folder foto kulit>" --tolak "<folder gambar lain>"

--data-terbuka mengunduh sekitar 450 MB foto berlisensi terbuka dari penyedianya (SCIN, ISIC 2018, Open Images). Pilihan
--run memakai data validasi yang sama dengan penelitian, sehingga lebih dekat dengan data latih. Bila --tolak tidak diisi,
gambar pembandingnya tetap diambil dari daftar terbuka.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import sys
import threading
import zipfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from bantuan import AKAR, siapkan_konsol, tulis_json

sys.path.insert(0, str(AKAR / "tools" / "gerbang"))

from sumber import ambil, buatan, buka_zip, rgb  # noqa: E402

from core import domain_check as dc  # noqa: E402
from core.pengaturan import KELAS, PILIHAN, UKURAN, folder_model  # noqa: E402

DAFTAR = AKAR / "tools" / "gerbang" / "daftar_kalibrasi.csv"
EKSTENSI = {".jpg", ".jpeg", ".png", ".webp"}
TARGET = .95
MIN_IN = 100
LUAR = ("isic", "scin")  # sumber berlabel yang bukan bagian dari dataset penelitian
RUMPUN_EKSIM = (KELAS.index("Eczema"), KELAS.index("Atopic Dermatitis"))
NAMA_SUMBER = {
    "scin": "Foto kondisi kulit (SCIN)", "isic": "Dermoskopi (ISIC 2018 Task 3)", "body": "Bagian tubuh tanpa keluhan (Open Images)",
    "openimages": "Objek dan pemandangan (Open Images)", "buatan": "Dokumen, grafik, dan bidang polos buatan", "validasi": "Data validasi penelitian",
    "folder": "Folder pengelola",
}
_lokal = threading.local()


@dataclass(frozen=True, slots=True)
class Contoh:
    peran: str  # in: termasuk 10 kelas, dekat: penyakit kulit di luar 10 kelas, out: bukan foto kondisi kulit
    sumber: str
    kelompok: str
    kelas: int | None
    isi: Callable[[], bytes] | None
    kotak: tuple[float, ...] | None = None


def cocok_sha(isi: bytes, sidik: str) -> bytes:
    if hashlib.sha256(isi).hexdigest() != sidik:
        raise ValueError("checksum berbeda")
    return isi


def dari_daftar(simpanan: Path, peran: set[str]) -> list[Contoh]:
    """Daftar tetap gambar terbuka. Semuanya berasal dari bagian yang tidak dipakai saat melatih penyaring pertama."""
    def pengambil(b: dict) -> Callable[[], bytes]:
        def baca() -> bytes:
            p = simpanan / b["sha256"]
            if p.is_file():
                return cocok_sha(p.read_bytes(), b["sha256"])
            if b["anggota"]:
                arsip = _lokal.__dict__.setdefault("arsip", {})
                if b["alamat"] not in arsip:
                    arsip[b["alamat"]] = buka_zip(b["alamat"])
                isi = arsip[b["alamat"]].read(b["anggota"])
            else:
                isi = ambil(b["alamat"])
            simpanan.mkdir(parents=True, exist_ok=True)
            p.write_bytes(cocok_sha(isi, b["sha256"]))
            return isi
        return baca

    with DAFTAR.open(encoding="utf-8", newline="") as f:
        return [Contoh(b["peran"], b["sumber"], b["kelompok"], int(b["kelas"]) if b["kelas"] else None, None if b["sumber"] == "buatan" else pengambil(b),
                       tuple(map(float, b["kotak"].split())) if b["kotak"] else None) for b in csv.DictReader(f) if b["peran"] in peran]


def manifest_run(run: Path) -> list[dict]:
    p = run / "splits" / "manifest.csv"
    if not p.is_file():
        raise SystemExit("Folder run tidak memuat splits/manifest.csv. Berkas itu tidak ada di arsip ZIP, jadi arahkan --run ke folder aslinya.")
    with p.open(encoding="utf-8-sig", newline="") as f:
        baris = list(csv.DictReader(f))
    if not {"path", "sha256", "class_id", "group_id", "split"} <= set(baris[0]):
        raise SystemExit("Kolom splits/manifest.csv tidak dikenali.")
    return baris


def dari_run(run: Path, dataset: Path, per_kelas: int) -> list[Contoh]:
    """Citra validasi penelitian, paling banyak per_kelas citra untuk tiap kelas. SHA-256 dicocokkan saat dibaca."""
    arsip = zipfile.ZipFile(dataset) if dataset.is_file() else None
    kunci = threading.Lock()

    def baca(b: dict) -> bytes:
        nama = b["path"].replace("\\", "/")
        if arsip:
            with kunci:
                return cocok_sha(arsip.read(nama), b["sha256"])
        p = (dataset / nama).resolve()
        if not p.is_relative_to(dataset.resolve()):
            raise ValueError("jalur di luar folder dataset")
        return cocok_sha(p.read_bytes(), b["sha256"])

    hasil, jumlah = [], {}
    for b in sorted((b for b in manifest_run(run) if b["split"] == "validation"), key=lambda b: hashlib.sha256(b["sha256"].encode()).hexdigest()):
        k = int(b["class_id"])
        if jumlah.get(k, 0) < per_kelas:
            jumlah[k] = jumlah.get(k, 0) + 1
            hasil.append(Contoh("in", "validasi", b["group_id"], k, lambda b=b: baca(b)))
    return hasil


def dari_folder(folder: Path, peran: str, larang: set[str]) -> list[Contoh]:
    """Semua gambar di folder. Citra yang SHA-256-nya termasuk data uji penelitian dilewati."""
    berkas = [p for p in sorted(folder.rglob("*")) if p.suffix.lower() in EKSTENSI and p.is_file() and not p.is_symlink()]
    if not berkas:
        raise SystemExit(f"Tidak ada gambar JPG, PNG, atau WebP di {folder}.")

    def baca(p: Path) -> bytes:
        isi = p.read_bytes()
        if hashlib.sha256(isi).hexdigest() in larang:
            raise ValueError("termasuk data uji")
        return isi

    return [Contoh(peran, "folder", p.relative_to(folder).as_posix(), None, lambda p=p: baca(p)) for p in berkas]


def bagian(kelompok: str) -> str:
    """Separuh untuk memilih ambang, separuh untuk laporan. Foto dari kasus yang sama selalu berada di bagian yang sama."""
    return "kalibrasi" if hashlib.sha256(("kalibrasi" + kelompok).encode()).digest()[0] < 128 else "laporan"


def hitung(contoh: list[Contoh], arsitektur: list[str]) -> list[dict]:
    """Skor penyaring pertama dan logit tiap model untuk semua contoh."""
    from PIL import Image

    from core.inference import load_bundle, logits_image

    model = {a: load_bundle(folder_model() / a) for a in arsitektur}

    def siapkan(c: Contoh):
        try:
            im = buatan(c.kelompok) if c.isi is None else rgb(c.isi(), c.kotak, None)
            return im.resize((UKURAN, UKURAN), Image.Resampling.BILINEAR)
        except Exception as e:  # noqa: BLE001 — satu gambar gagal tidak menghentikan kalibrasi, jumlahnya dilaporkan
            return e

    baris, gagal = [], []
    with ThreadPoolExecutor(8) as ex:
        for n, (c, im) in enumerate(zip(contoh, ex.map(siapkan, contoh)), 1):
            if isinstance(im, Exception):
                gagal.append(f"{c.sumber}: {type(im).__name__} {im}")
            else:
                baris.append(dict(peran=c.peran, sumber=c.sumber, kelas=c.kelas, bagian=bagian(c.kelompok), gerbang=dc.skor_gerbang(im),
                                  **{a: logits_image(im, b).numpy() for a, b in model.items()}))
            if n % 100 == 0 or n == len(contoh):
                print(f"  {n} dari {len(contoh)} gambar diproses", flush=True)
    if gagal:
        print(f"  {len(gagal)} gambar dilewati. Contoh: {gagal[0][:120]}")
    return baris


def porsi(ya: list[bool]) -> dict:
    return dict(n=len(ya), diterima=int(sum(ya)), proporsi=round(float(np.mean(ya)), 4) if ya else None)


def ketepatan_luar(baris: list[dict], arch: str) -> dict[str, dict]:
    """Jawaban benar pada semua foto berlabel dari luar dataset, sebelum penolakan. Pemilihan ambang tidak memengaruhi angka ini."""
    hasil = {}
    for s in LUAR:
        xs = [x for x in baris if x["sumber"] == s and x["peran"] == "in" and x["kelas"] is not None]
        if xs:
            y = np.array([x["kelas"] for x in xs])
            urut = np.argsort(-np.stack([x[arch] for x in xs]), axis=1, kind="stable")
            yakin = np.stack([np.exp(x[arch] - np.logaddexp.reduce(x[arch])).max() for x in xs]) >= .9
            eksim = lambda v: np.where(np.isin(v, RUMPUN_EKSIM), RUMPUN_EKSIM[0], v)
            hasil[s] = dict(nama=NAMA_SUMBER[s], n=len(xs), benar=int((urut[:, 0] == y).sum()), benar_tiga=int((urut[:, :3] == y[:, None]).any(1).sum()),
                            benar_rumpun=int((eksim(urut[:, 0]) == eksim(y)).sum()), n_eksim=int(np.isin(y, RUMPUN_EKSIM).sum()), n_yakin=int(yakin.sum()), benar_yakin=int(((urut[:, 0] == y) & yakin).sum()))
    return hasil


def kalibrasi(baris: list[dict], arch: str, target: float = TARGET) -> dict:
    """Pilih skor dan ambang pada bagian kalibrasi, lalu ukur pada bagian laporan."""
    from sklearn.metrics import roc_auc_score

    def ambil_(b: str, peran: str) -> list[dict]:
        return [x for x in baris if x["bagian"] == b and x["peran"] == peran]

    kal_in, kal_out = ambil_("kalibrasi", "in"), ambil_("kalibrasi", "out")
    if len(kal_in) < MIN_IN or not kal_out:
        raise SystemExit(f"Kalibrasi memerlukan sedikitnya {MIN_IN} foto kulit dan beberapa gambar lain di bagian kalibrasi. Tersedia {len(kal_in)} dan {len(kal_out)}.")

    def auroc(f, a: list[dict], b: list[dict]) -> float:
        s = [f(x[arch]) for x in a + b]
        return float(roc_auc_score([0] * len(a) + [1] * len(b), s))

    calon = {n: round(auroc(f, kal_in, kal_out), 4) for n, f in dc.SKOR.items()}
    skor = max(calon, key=calon.get)
    f = dc.SKOR[skor]
    ambang = float(np.quantile([f(x[arch]) for x in kal_in], target, method="higher"))
    gerbang = dc.info_gerbang()["ambang"]
    lolos_skor = lambda x: f(x[arch]) <= ambang
    lolos = lambda x: x["gerbang"] >= gerbang and lolos_skor(x)
    lap = {p: ambil_("laporan", p) for p in ("in", "dekat", "out")}
    berlabel = [x for x in lap["in"] if x["kelas"] is not None]
    diterima = [x for x in berlabel if lolos(x)]
    benar = lambda xs: round(float(np.mean([int(np.argmax(x[arch])) == x["kelas"] for x in xs])), 4) if xs else None
    return dict(
        skor=skor, T=1.0, ambang=round(ambang, 6), arah=dc.ARAH, target_terima=target, n_in=len(kal_in), n_out=len(kal_out), auroc_kalibrasi=calon,
        laporan=dict(
            auroc=round(auroc(f, lap["in"], lap["out"]), 4), skor_saja={p: porsi([lolos_skor(x) for x in v]) for p, v in lap.items()}, gabungan={p: porsi([lolos(x) for x in v]) for p, v in lap.items()},
            per_sumber={s: dict(nama=NAMA_SUMBER[s], peran=p, **porsi([lolos(x) for x in v if x["sumber"] == s])) for p, v in lap.items() for s in dict.fromkeys(x["sumber"] for x in v) if p != "dekat"},
            berlabel=dict(n=len(berlabel), cakupan=round(len(diterima) / len(berlabel), 4) if berlabel else None, akurasi_semua=benar(berlabel), akurasi_diterima=benar(diterima)), luar=ketepatan_luar(baris, arch)))


def simpan(hasil: dict[str, dict], sumber: list[str], catatan: str) -> Path:
    """Gabungkan dengan ambang model lain yang bobotnya belum berubah."""
    import json

    p = dc.berkas_energi()
    lama = {}
    if p.is_file():
        try:
            lama = json.loads(p.read_text(encoding="utf-8")).get("model", {})
        except ValueError:
            pass
    tulis_json(p, dict(versi=dc.VERSI_ENERGI, kelas=KELAS, model={**lama, **{a: dict(h, tag=PILIHAN[a], tanggal=dt.date.today().isoformat(), sumber=sumber, catatan=catatan) for a, h in hasil.items()}}))
    return p


def cetak(arch: str, h: dict) -> None:
    lap, g, n = h["laporan"], h["laporan"]["gabungan"], h["laporan"]["berlabel"]
    persen = lambda v: "NA" if v is None else f"{v * 100:.1f}%"
    print(f"\n{PILIHAN[arch]}: skor {h['skor']}, ambang {h['ambang']:.4f}, dipilih dari {h['n_in']} foto kulit dan {h['n_out']} gambar lain")
    print(f"  Bagian laporan, AUROC {lap['auroc']:.4f}")
    print(f"  Foto dalam 10 kelas yang diterima       {persen(g['in']['proporsi'])} dari {g['in']['n']}")
    print(f"  Gambar bukan kondisi kulit yang lolos   {persen(g['out']['proporsi'])} dari {g['out']['n']}")
    if g["dekat"]["n"]:
        print(f"  Penyakit kulit di luar 10 kelas, lolos  {persen(g['dekat']['proporsi'])} dari {g['dekat']['n']}")
    if n["n"]:
        print(f"  Akurasi pada foto berlabel              {persen(n['akurasi_semua'])}, dan {persen(n['akurasi_diterima'])} pada yang diterima (cakupan {persen(n['cakupan'])})")
    for v in lap["luar"].values():
        print(f"  Urutan pertama benar, {v['nama']:<33} {v['benar']} dari {v['n']}")


def main(argv: list[str] | None = None) -> int:
    siapkan_konsol()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-terbuka", action="store_true", help="pakai daftar foto berlisensi terbuka")
    ap.add_argument("--run", type=Path, help="folder run asli yang memuat splits/manifest.csv")
    ap.add_argument("--dataset", type=Path, help="folder atau ZIP dataset penelitian")
    ap.add_argument("--terima", type=Path, help="folder foto kulit yang termasuk 10 kelas")
    ap.add_argument("--tolak", type=Path, help="folder gambar yang harus ditolak")
    ap.add_argument("--per-kelas", type=int, default=100, help="jumlah citra validasi per kelas untuk --run")
    ap.add_argument("--target", type=float, default=TARGET, help="porsi foto kulit kalibrasi yang harus diterima")
    ap.add_argument("--simpanan", type=Path, default=AKAR / ".cache" / "kalibrasi", help="tempat menyimpan unduhan")
    a = ap.parse_args(argv)
    if sum((a.data_terbuka, bool(a.run and a.dataset), bool(a.terima))) != 1:
        ap.error("pilih satu sumber foto kulit: --data-terbuka, --run bersama --dataset, atau --terima")
    if not .5 < a.target < 1:
        ap.error("--target harus di antara 0,5 dan 1")

    from core.inference import KontrakError, periksa_config, sha256

    arsitektur, sidik = [], {}
    for x in PILIHAN:
        f = folder_model() / x
        if not (f / "model.pt").is_file():
            continue
        import json

        try:
            cfg = periksa_config(json.loads((f / "config.json").read_text(encoding="utf-8")), x)
            if sha256(f / "model.pt") != cfg["sha256"]:
                raise KontrakError("Checksum bobot tidak cocok.")
        except (OSError, ValueError) as e:
            print(f"{PILIHAN[x]} dilewati. {e}")
            continue
        arsitektur.append(x)
        sidik[x] = cfg["sha256"]
    if not arsitektur:
        print("Bobot belum terpasang. Jalankan tools/prepare_assets.py lebih dahulu.")
        return 2

    if a.data_terbuka:
        contoh, catatan = dari_daftar(a.simpanan, {"in", "dekat"}), "Foto kulit dari sumber terbuka, bukan dari dataset penelitian. Labelnya dipetakan ke 10 kelas."
    elif a.run:
        contoh, catatan = dari_run(a.run, a.dataset, a.per_kelas), "Foto kulit dari data validasi yang juga dipakai memilih checkpoint, jadi hasilnya cenderung optimistis."
    else:
        larang = {b["sha256"] for b in manifest_run(a.run) if b["split"] == "test"} if a.run else set()
        contoh, catatan = dari_folder(a.terima, "in", larang), "Foto kulit dari folder yang dipilih pengelola."
    contoh += dari_folder(a.tolak, "out", set()) if a.tolak else dari_daftar(a.simpanan, {"out"})
    print(f"Mengkalibrasi {', '.join(PILIHAN[x] for x in arsitektur)} dengan {len(contoh)} gambar")
    baris = hitung(contoh, arsitektur)
    hasil = {x: dict(sha256=sidik[x], **kalibrasi(baris, x, a.target)) for x in arsitektur}
    p = simpan(hasil, [NAMA_SUMBER[s] for s in dict.fromkeys(b["sumber"] for b in baris)], catatan)
    for x, h in hasil.items():
        cetak(x, h)
    print(f"\nAmbang tersimpan di {p.relative_to(AKAR) if p.is_relative_to(AKAR) else p.name}. Penolakan 100% tidak dijamin.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
