"""Memasang artefak eksperimen asli ke dalam aplikasi DermScope Vision.

Sumber boleh berupa arsip 01_da4ec591c01c_penuh.zip, folder run 01_da4ec591c01c, atau folder di atasnya. Kode Python di
dalam arsip tidak pernah dijalankan. Skrip hanya membaca berkas yang dikenal, memeriksanya terhadap tabel notebook, lalu
menulis bobot, log pelatihan, dan ringkasan probabilitas ke folder aplikasi.

Contoh
    python tools/prepare_assets.py --source "lokasi/01_da4ec591c01c_penuh.zip"
    python tools/prepare_assets.py --source "lokasi/hasil_uap/penuh" --verify-only
    python tools/prepare_assets.py --source "lokasi/01_da4ec591c01c" --rilis
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

import numpy as np
import pandas as pd
from bantuan import AKAR, Laporan, perbarui_manifest, sha256, siapkan_konsol, tulis, tulis_json

from core.pengaturan import KELAS, PILIHAN, TAGS

DITERIMA, DITOLAK, BELUM = "DITERIMA", "DITOLAK", "BELUM ADA"
KUNCI_UJI = "0833054ea924"
JANGKAR = ("deployment/CN/config.json", "deployment/RN/config.json", "evaluation/metrik.csv", "metadata/kelas.csv", "logs/CN-O2.csv")
FOLDER_DIBACA = ("deployment", "evaluation", "logs", "metadata", "splits")
MIB = 2**20
BATAS_TEKS, BATAS_NPZ, BATAS_BOBOT, BATAS_TOTAL, BATAS_ENTRI = 32 * MIB, 32 * MIB, 160 * MIB, 4096 * MIB, 200_000
METRIK_LOG = {"loss": "loss", "accuracy": "akurasi", "macro_f1": "macro_f1"}


class SumberError(ValueError):
    """Sumber tidak dapat dipakai. Pesannya ditujukan kepada pengelola."""


# ── Sumber: ZIP atau folder ─────────────────────────────────────────────────────────────────────────────────
def nama_aman(nama: str) -> str | None:
    """Nama relatif bergaya POSIX, atau None untuk jalur absolut, huruf drive, dan '..'."""
    n = nama.replace("\\", "/")
    bagian = PurePosixPath(n).parts
    if not bagian or "\0" in n or n.startswith("/") or re.match(r"[A-Za-z]:", n) or ".." in bagian:
        return None
    return "/".join(bagian)


class SumberZip:
    """Arsip dibaca langsung tanpa diekstrak, sehingga nama di dalam arsip tidak pernah menjadi jalur tulis."""

    def __init__(self, jalur: Path, lap: Laporan) -> None:
        try:
            self.z = zipfile.ZipFile(jalur)
        except zipfile.BadZipFile:
            raise SumberError("Berkas ini bukan ZIP yang utuh. Unduh atau salin ulang arsipnya.") from None
        entri = [i for i in self.z.infolist() if not i.is_dir()]
        if len(entri) > BATAS_ENTRI or sum(i.file_size for i in entri) > BATAS_TOTAL:
            raise SumberError("Jumlah atau total ukuran isi arsip melewati batas.")
        self.isi: dict[str, zipfile.ZipInfo] = {}
        terlihat: dict[str, zipfile.ZipInfo] = {}
        bentrok = set()
        for i in entri:
            n = nama_aman(i.filename)
            alasan = ("jalur keluar dari folder tujuan" if n is None else "tautan simbolik" if stat.S_ISLNK(i.external_attr >> 16)
                      else "terenkripsi" if i.flag_bits & 1 else "rasio kompresi tidak wajar" if i.file_size > 1000 * max(1, i.compress_size) else "")
            if alasan:
                lap.tambah(DITOLAK, repr(i.filename)[1:-1][:52], alasan)
                continue
            lama = terlihat.get(n.casefold())
            if lama is None:
                terlihat[n.casefold()], self.isi[n] = i, i
            elif (lama.CRC, lama.file_size) != (i.CRC, i.file_size):
                bentrok.add(n.casefold())
        for n in [n for n in self.isi if n.casefold() in bentrok]:
            del self.isi[n]
            lap.tambah(DITOLAK, n[:52], "nama ganda dengan isi berbeda")
        self._pangkas(cari_awalan(self.isi))

    def _pangkas(self, awalan: str) -> None:
        self.isi = {n[len(awalan):]: i for n, i in self.isi.items() if n.startswith(awalan)}

    def ada(self, nama: str) -> bool:
        return nama in self.isi

    def ukuran(self, nama: str) -> int:
        return self.isi[nama].file_size

    def buka(self, nama: str):
        return self.z.open(self.isi[nama])


class SumberFolder:
    """Folder run. Tautan simbolik tidak diikuti dan hanya subfolder yang diperlukan yang dibaca."""

    def __init__(self, akar: Path, lap: Laporan) -> None:
        self.isi: dict[str, Path] = {}
        for sub in FOLDER_DIBACA:
            for d, folder, berkas in os.walk(akar / sub):
                folder[:] = [f for f in folder if not os.path.islink(os.path.join(d, f)) and f != "__pycache__"]
                for b in berkas:
                    p = Path(d, b)
                    n = p.relative_to(akar).as_posix()
                    if p.is_symlink():
                        lap.tambah(DITOLAK, n[:52], "tautan simbolik")
                    else:
                        self.isi[n] = p
        if (akar / "daftar_berkas.csv").is_file():
            self.isi["daftar_berkas.csv"] = akar / "daftar_berkas.csv"

    def ada(self, nama: str) -> bool:
        return nama in self.isi

    def ukuran(self, nama: str) -> int:
        return self.isi[nama].stat().st_size

    def buka(self, nama: str):
        return self.isi[nama].open("rb")


def cari_awalan(nama) -> str:
    """Folder pembungkus yang memuat jangkar terbanyak. Arsip asli tidak punya pembungkus, hasil ZIP ulang biasanya punya."""
    nilai: dict[str, int] = {}
    for n in nama:
        for j in JANGKAR:
            if n == j or n.endswith("/" + j):
                nilai[n[:-len(j)]] = nilai.get(n[:-len(j)], 0) + 1
    if not nilai:
        raise SumberError("Sumber tidak memuat hasil eksperimen. Pilih arsip *_penuh.zip atau folder run yang berisi deployment dan evaluation.")
    return max(nilai, key=lambda a: (nilai[a], -len(a)))


def cari_folder_run(akar: Path) -> Path | None:
    """Cari folder run sampai empat tingkat di bawah lokasi yang diberikan."""
    antre = [(akar, 0)]
    while antre:
        d, tingkat = antre.pop(0)
        if sum((d / j).is_file() for j in JANGKAR) >= 2:
            return d
        if tingkat < 4:
            antre += [(p, tingkat + 1) for p in sorted(d.iterdir()) if p.is_dir() and not p.is_symlink() and p.name not in ("checkpoints", "xai", ".git", ".venv")]
    return None


def buka_sumber(jalur: Path, lap: Laporan):
    if not jalur.exists():
        raise SumberError(f"Lokasi tidak ditemukan: {jalur}")
    if jalur.is_file():
        return SumberZip(jalur, lap), jalur.name
    run = cari_folder_run(jalur)
    if run:
        return SumberFolder(run, lap), run.name
    arsip = sorted(jalur.glob("*_penuh.zip"))
    if len(arsip) == 1:
        return SumberZip(arsip[0], lap), arsip[0].name
    raise SumberError("Folder ini tidak memuat hasil eksperimen. Pilih arsip *_penuh.zip atau folder run yang berisi deployment dan evaluation.")


def baca(s, nama: str, batas: int) -> bytes:
    if s.ukuran(nama) > batas:
        raise ValueError(f"ukuran melewati {batas // MIB} MiB")
    with s.buka(nama) as f:
        isi = f.read(batas + 1)
    if len(isi) > batas:
        raise ValueError(f"ukuran melewati {batas // MIB} MiB")
    return isi


def tabel(s, nama: str, kolom: tuple[str, ...]) -> pd.DataFrame:
    """CSV dengan atau tanpa BOM, dengan pemeriksaan nama kolom."""
    d = pd.read_csv(io.BytesIO(baca(s, nama, BATAS_TEKS)), encoding="utf-8-sig")
    kurang = [k for k in kolom if k not in d.columns]
    if kurang:
        raise ValueError("kolom tidak ada: " + ", ".join(kurang))
    return d


# ── Pemeriksaan ─────────────────────────────────────────────────────────────────────────────────────────────
def periksa_checksum(s, lap: Laporan) -> set[str]:
    """Cocokkan semua berkas dengan daftar_berkas.csv. Mengembalikan nama berkas yang berubah."""
    import hashlib

    if not s.ada("daftar_berkas.csv"):
        lap.tambah(BELUM, "daftar_berkas.csv", "wajar untuk folder run, bobot tetap diperiksa lewat config.json")
        return set()
    d = pd.read_csv(io.BytesIO(baca(s, "daftar_berkas.csv", BATAS_TEKS)), encoding="utf-8-sig")
    kol = "file" if "file" in d.columns else "berkas"
    if kol not in d.columns or "sha256" not in d.columns:
        lap.tambah(DITOLAK, "daftar_berkas.csv", "kolom berkas atau sha256 tidak ada")
        return set()
    berubah, cocok, hilang = set(), 0, []
    for n, sidik in zip(d[kol].astype(str), d.sha256.astype(str)):
        n = nama_aman(n)
        if n is None or not s.ada(n):
            hilang.append(n)
            continue
        h = hashlib.sha256()
        with s.buka(n) as f:
            for b in iter(lambda: f.read(MIB), b""):
                h.update(b)
        if h.hexdigest() == sidik.lower():
            cocok += 1
        else:
            berubah.add(n)
            lap.tambah(DITOLAK, n[:52], "checksum berbeda dari daftar_berkas.csv")
    lap.tambah(DITERIMA, "daftar_berkas.csv", f"{cocok} dari {len(d)} checksum cocok" + (f", {len(hilang)} berkas tidak ada" if hilang else ""))
    return berubah


def periksa_tabel(s, data: Path, lap: Laporan) -> bool:
    """Pastikan sumber berasal dari run yang sama dengan notebook. Bila angkanya berbeda, pemasangan dihentikan."""
    if s.ada("metadata/kelas.csv"):
        d = tabel(s, "metadata/kelas.csv", ("class_id", "class_name", "jumlah")).sort_values("class_id")
        ref = pd.read_csv(data / "kelas.csv").sort_values("class_id")
        if d.class_name.tolist() != KELAS or d.jumlah.tolist() != ref.arsip.tolist():
            lap.tambah(DITOLAK, "metadata/kelas.csv", "urutan kelas atau jumlah citra berbeda dari notebook")
            return False
        lap.tambah(DITERIMA, "metadata/kelas.csv", "urutan dan jumlah 10 kelas cocok")
    if s.ada("evaluation/metrik.csv"):
        kol = ["accuracy", "balanced", "macro_f1", "top3", "auc_ovr_macro"]
        d = tabel(s, "evaluation/metrik.csv", ("tag", *kol)).set_index("tag")
        ref = pd.read_csv(data / "konfigurasi.csv").set_index("tag")
        if set(d.index) != set(TAGS) or (np.abs(d.loc[TAGS, kol].to_numpy(float) - ref.loc[TAGS, kol].to_numpy(float)) > 1e-5).any():
            lap.tambah(DITOLAK, "evaluation/metrik.csv", "hasil 8 konfigurasi berbeda dari notebook")
            return False
        lap.tambah(DITERIMA, "evaluation/metrik.csv", "5 metrik pada 8 konfigurasi cocok dengan notebook")
    return True


def ambil_bobot(s, arch: str, kerja: Path, data: Path, berubah: set[str], lap: Laporan) -> tuple[Path, dict] | None:
    """Salin bobot ke folder kerja, cocokkan checksum dan kontrak, lalu coba satu kali forward."""
    import torch

    from core.inference import KontrakError, load_bundle, periksa_config

    nama_cfg, nama = f"deployment/{arch}/config.json", f"deployment/{arch}/model.pt"
    if not (s.ada(nama_cfg) and s.ada(nama)):
        lap.tambah(BELUM, nama, "bobot dan config.json harus ada bersama")
        return None
    if {nama, nama_cfg} & berubah:
        return None
    try:
        cfg = periksa_config(json.loads(baca(s, nama_cfg, MIB).decode("utf-8-sig")), arch)
        if s.ukuran(nama) > BATAS_BOBOT:
            raise KontrakError(f"Ukuran bobot melewati {BATAS_BOBOT // MIB} MiB.")
        tujuan = kerja / arch
        tujuan.mkdir()
        with s.buka(nama) as f, (tujuan / "model.pt").open("wb") as g:
            shutil.copyfileobj(f, g, MIB)
        tulis_json(tujuan / "config.json", cfg)
        net, _ = load_bundle(tujuan)
        with torch.inference_mode():
            z = net(torch.zeros(1, 3, 224, 224))
        jumlah = sum(p.numel() for p in net.parameters())
        ref = pd.read_csv(data / "konfigurasi.csv").set_index("tag").param_total[cfg["tag"]]
        if z.shape != (1, 10) or not torch.isfinite(z).all() or jumlah != ref:
            raise KontrakError("Jumlah parameter atau keluaran model berbeda dari penelitian.")
    except (KontrakError, ValueError, RuntimeError, OSError) as e:
        lap.tambah(DITOLAK, nama, str(e).splitlines()[0][:110])
        return None
    lap.tambah(DITERIMA, nama, f"{cfg['tag']}, {cfg['storage']}, {(tujuan / 'model.pt').stat().st_size / MIB:.1f} MiB, SHA-256 cocok")
    return tujuan, cfg


def ambil_log(s, data: Path, berubah: set[str], lap: Laporan) -> pd.DataFrame | None:
    """Gabungkan delapan log epoch menjadi satu tabel panjang bila semuanya cocok dengan notebook."""
    kol = [f"{b}_{m}" for b in ("train", "val") for m in METRIK_LOG]
    ref, tercetak = pd.read_csv(data / "konfigurasi.csv").set_index("tag"), pd.read_csv(data / "kurva_pelatihan.csv")
    tercetak = tercetak[tercetak.asal == "tercetak"]
    hasil = []
    for t in TAGS:
        nama = f"logs/{t}.csv"
        if not s.ada(nama):
            lap.tambah(BELUM, nama, "log epoch")
            continue
        if nama in berubah:
            continue
        try:
            d = tabel(s, nama, ("tag", "epoch", *kol)).sort_values("epoch").reset_index(drop=True)
            if set(d.tag) != {t} or d.epoch.tolist() != list(range(1, int(ref.epoch_dijalankan[t]) + 1)) or not np.isfinite(d[kol].to_numpy(float)).all():
                raise ValueError("urutan epoch atau isinya tidak lengkap")
            if abs(d.val_macro_f1[int(ref.epoch_terbaik[t]) - 1] - ref.f1_validasi[t]) > 1e-5:
                raise ValueError("macro-F1 validasi terbaik berbeda dari notebook")
            p = d.melt(id_vars="epoch", value_vars=kol, value_name="nilai")
            nama_kolom = p.variable.str.split("_", n=1)
            p["bagian"], p["metrik"] = nama_kolom.str[0].map({"train": "latih", "val": "validasi"}), nama_kolom.str[1].map(METRIK_LOG)
            q = p.merge(tercetak[tercetak.tag == t], on=["metrik", "bagian", "epoch"], suffixes=("", "_ref"))
            if len(q) and (q.nilai - q.nilai_ref).abs().max() > 1e-4:
                raise ValueError("nilai tercetak di notebook tidak cocok")
        except ValueError as e:
            lap.tambah(DITOLAK, nama, str(e)[:110])
            continue
        hasil.append(p.assign(tag=t))
        lap.tambah(DITERIMA, nama, f"{len(d)} epoch")
    if len(hasil) < len(TAGS):
        return None
    d = pd.concat(hasil, ignore_index=True)
    urut = {"metrik": list(METRIK_LOG.values()), "bagian": ["latih", "validasi"], "tag": TAGS}
    for k, v in urut.items():
        d[k] = pd.Categorical(d[k], v, ordered=True)
    d = d.sort_values(["tag", "metrik", "bagian", "epoch"])
    return d.assign(nilai=d.nilai.round(6), asal="log asli", terhalang=False)[["tag", "metrik", "bagian", "epoch", "nilai", "asal", "terhalang"]]


def ambil_probabilitas(s, data: Path, berubah: set[str], lap: Laporan) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Probabilitas uji per konfigurasi. Hanya dipakai di memori untuk menghitung ringkasan."""
    ref = pd.read_csv(data / "matriks_konfusi.csv")
    hasil, id_acuan = {}, None
    for t in TAGS:
        nama = f"evaluation/{t}_prob.npz"
        if not s.ada(nama):
            lap.tambah(BELUM, nama, "probabilitas uji, hanya ada di folder run")
            continue
        if nama in berubah:
            continue
        try:
            with np.load(io.BytesIO(baca(s, nama, BATAS_NPZ)), allow_pickle=False) as z:
                kurang = {"ids", "y", "probs", "key", "tag"} - set(z.files)
                if kurang:
                    raise ValueError("kunci tidak ada: " + ", ".join(sorted(kurang)))
                ids, y, p, kunci, tag = z["ids"], z["y"].astype(int), z["probs"].astype(np.float64), str(z["key"].item()), str(z["tag"].item())
            if tag != t or not kunci.startswith(KUNCI_UJI):
                raise ValueError("tag atau kunci uji berbeda dari run ini")
            if p.shape != (len(y), 10) or not np.isfinite(p).all() or (p < 0).any() or np.abs(p.sum(1) - 1).max() > 1e-4 or len(set(ids.tolist())) != len(y):
                raise ValueError("bentuk, jumlah, atau ID probabilitas tidak valid")
            if id_acuan is None:
                id_acuan = ids
            elif not np.array_equal(id_acuan, ids):
                raise ValueError("urutan citra berbeda antar konfigurasi")
            m = np.zeros((10, 10), int)
            np.add.at(m, (y, p.argmax(1)), 1)
            acuan = ref[ref.tag == t].pivot(index="aktual_id", columns="prediksi_id", values="jumlah").to_numpy()
            if not np.array_equal(m, acuan):
                raise ValueError("matriks konfusi berbeda dari notebook")
        except (ValueError, OSError, KeyError, zipfile.BadZipFile) as e:
            lap.tambah(DITOLAK, nama, str(e)[:110])
            continue
        hasil[t] = (y, p)
        lap.tambah(DITERIMA, nama, f"{len(y)} citra, matriks konfusi cocok")
    return hasil


# ── Analisis tambahan dari probabilitas ─────────────────────────────────────────────────────────────────────
def hitung_roc(prob: dict, titik: int = 160) -> pd.DataFrame:
    """Kurva ROC one-vs-rest. AUC memakai semua ambang, sedangkan kurva yang disimpan ditipiskan."""
    from sklearn.metrics import roc_auc_score, roc_curve

    baris = []
    for t, (y, p) in prob.items():
        for k in range(10):
            fpr, tpr, _ = roc_curve(y == k, p[:, k])
            i = np.unique(np.linspace(0, len(fpr) - 1, min(titik, len(fpr))).round().astype(int))
            auc = roc_auc_score(y == k, p[:, k])
            baris += [dict(tag=t, class_id=k, fpr=round(float(a), 5), tpr=round(float(b), 5), auc=round(float(auc), 5)) for a, b in zip(fpr[i], tpr[i])]
    return pd.DataFrame(baris)


def hitung_kalibrasi(prob: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reliabilitas Top-1 pada 10 bin sama lebar, ECE berbobot, log loss, dan skor Brier multikelas."""
    from sklearn.metrics import roc_auc_score

    bin_, ringkas = [], []
    for t, (y, p) in prob.items():
        yakin, benar = p.max(1), p.argmax(1) == y
        # Bin (a, b], sehingga keyakinan 1 masuk ke bin terakhir.
        b = np.clip(np.ceil(yakin * 10).astype(int) - 1, 0, 9)
        ece = 0.0
        for i in range(10):
            m = b == i
            n = int(m.sum())
            bin_.append(dict(tag=t, bin=i + 1, n=n, keyakinan=round(float(yakin[m].mean()), 5) if n else np.nan, akurasi=round(float(benar[m].mean()), 5) if n else np.nan))
            ece += n / len(y) * abs(yakin[m].mean() - benar[m].mean()) if n else 0
        satu = np.eye(10)[y]
        ringkas.append(dict(tag=t, auc_macro=roc_auc_score(y, p / p.sum(1, keepdims=True), multi_class="ovr", average="macro"), ece=ece,
                            log_loss=float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-15, 1)).mean()), brier=float(((p - satu) ** 2).sum(1).mean()),
                            keyakinan=float(yakin.mean()), accuracy=float(benar.mean())))
    return pd.DataFrame(bin_), pd.DataFrame(ringkas).round(5)


def ringkaskan_bobot(folder: Path, cfg: dict) -> tuple[dict, float, bool]:
    """Ubah bobot ke FP16 hanya bila skor pada citra pemeriksaan tetap sama. Mengembalikan config baru, selisih, dan hasil uji."""
    import torch
    from PIL import Image

    from core.inference import load_bundle, logits_image

    contoh = [Image.open(p).convert("RGB") for p in sorted((AKAR / "assets" / "contoh").glob("*.jpg"))]
    acak = np.random.default_rng(42)
    contoh += [Image.fromarray(acak.integers(0, 256, (n, n, 3), dtype=np.uint8)).resize((224, 224), Image.Resampling.BICUBIC) for n in (4, 7, 14, 28, 56, 224) for _ in range(3)]
    asli = load_bundle(folder)
    a = torch.stack([logits_image(x, asli).softmax(0) for x in contoh])
    with tempfile.TemporaryDirectory() as td:
        k = Path(td)
        torch.save({n: v.half() if v.is_floating_point() else v for n, v in asli[0].state_dict().items()}, k / "model.pt")
        baru = {**cfg, "storage": "FP16", "sha256": sha256(k / "model.pt"), "sha256_asal": cfg["sha256"]}
        tulis_json(k / "config.json", baru)
        ringkas = load_bundle(k)
        b = torch.stack([logits_image(x, ringkas).softmax(0) for x in contoh])
        beda, lulus = float((a - b).abs().max()), bool(torch.equal(a.argmax(1), b.argmax(1)))
        lulus &= beda <= 1e-3
        if lulus:
            shutil.copyfile(k / "model.pt", folder / "model.pt")
            tulis_json(folder / "config.json", baru)
    return baru if lulus else cfg, beda, lulus


# ── Alur utama ──────────────────────────────────────────────────────────────────────────────────────────────
def csv_bytes(d: pd.DataFrame) -> bytes:
    return d.to_csv(index=False, lineterminator="\n").encode("utf-8")


def pasang(sumber: Path, keluar: Path = AKAR, *, hanya_periksa: bool = False, rilis: bool = False, ringkas: bool = False) -> tuple[Laporan, dict]:
    lap, terpasang = Laporan(), {"bobot": [], "log": False, "probabilitas": 0}
    s, nama = buka_sumber(sumber, lap)
    data = keluar / "data" / "public"
    if not (data / "manifest.json").is_file():
        if hanya_periksa or keluar == AKAR:
            data = AKAR / "data" / "public"
        else:
            shutil.copytree(AKAR / "data" / "public", data)
    print(f"Sumber: {nama}")
    berubah = periksa_checksum(s, lap)
    if not periksa_tabel(s, data, lap):
        raise SumberError("Sumber ini berasal dari eksperimen lain, jadi tidak ada yang dipasang. " + lap.baris[-1][2].capitalize() + ".")
    with tempfile.TemporaryDirectory() as td:
        kerja = Path(td)
        for arch in PILIHAN:
            b = ambil_bobot(s, arch, kerja, data, berubah, lap)
            if b is None:
                continue
            folder, cfg = b
            if ringkas:
                cfg, beda, lulus = ringkaskan_bobot(folder, cfg)
                lap.tambah(DITERIMA if lulus else DITOLAK, f"{cfg['tag']} FP16", f"selisih skor terbesar {beda:.2e}" + ("" if lulus else ", bobot FP32 tetap dipakai"))
            terpasang["bobot"].append(arch)
            if hanya_periksa:
                continue
            tujuan = keluar / "models" / arch
            tujuan.mkdir(parents=True, exist_ok=True)
            tmp = tujuan / "model.pt.sementara"
            shutil.copyfile(folder / "model.pt", tmp)
            os.replace(tmp, tujuan / "model.pt")
            tulis_json(tujuan / "config.json", cfg)
            tulis_json(tujuan / "berkas.json", {"tag": cfg["tag"], "byte": (tujuan / "model.pt").stat().st_size, "sha256": cfg["sha256"], "storage": cfg["storage"]})
            if rilis:
                (keluar / "rilis").mkdir(exist_ok=True)
                shutil.copyfile(tujuan / "model.pt", keluar / "rilis" / f"{cfg['tag']}.pt")
    log = ambil_log(s, data, berubah, lap)
    prob = ambil_probabilitas(s, data, berubah, lap)
    terpasang.update(log=log is not None, probabilitas=len(prob))
    if hanya_periksa:
        return lap, terpasang
    if log is not None:
        tulis(data / "kurva_pelatihan.csv", csv_bytes(log))
        perbarui_manifest(data, "kurva_pelatihan.csv", jenis="hasil eksperimen", judul="Kurva pelatihan per epoch dari log asli")
    if prob:
        kal, rp = hitung_kalibrasi(prob)
        for n, d, judul, satuan in (("roc.csv", hitung_roc(prob), "Kurva ROC one-vs-rest", "proporsi 0–1"), ("kalibrasi.csv", kal, "Reliabilitas Top-1 pada 10 bin", "proporsi 0–1"),
                                    ("probabilitas_ringkasan.csv", rp, "AUC, ECE, log loss, dan skor Brier", "skor")):
            tulis(data / n, csv_bytes(d))
            perbarui_manifest(data, n, sel=[128], jenis="analisis tambahan", satuan=satuan, judul=judul)
    return lap, terpasang


def main(argv: list[str] | None = None) -> int:
    siapkan_konsol()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, required=True, help="arsip *_penuh.zip, folder run, atau folder di atasnya")
    ap.add_argument("--out", type=Path, default=AKAR, help="folder aplikasi yang diisi, default folder proyek ini")
    ap.add_argument("--verify-only", action="store_true", help="periksa saja tanpa menulis apa pun")
    ap.add_argument("--rilis", action="store_true", help="siapkan salinan CN-O2.pt dan RN-O2.pt di folder rilis untuk GitHub Release")
    ap.add_argument("--ringkas", action="store_true", help="simpan bobot sebagai FP16 bila skornya terbukti sama")
    a = ap.parse_args(argv)
    try:
        lap, t = pasang(a.source.expanduser(), a.out.expanduser().resolve(), hanya_periksa=a.verify_only, rilis=a.rilis, ringkas=a.ringkas)
    except SumberError as e:
        print(f"Pemasangan dihentikan. {e}")
        return 2
    lap.cetak()
    print()
    kata = "lolos pemeriksaan" if a.verify_only else "terpasang"
    print(f"Bobot {kata}: {', '.join(PILIHAN[x] for x in t['bobot']) or 'tidak ada'}")
    print(f"Log pelatihan asli {kata}: {'ya' if t['log'] else 'belum'}. Probabilitas uji: {t['probabilitas']} dari {len(TAGS)} konfigurasi.")
    if t["probabilitas"] < len(TAGS):
        print("Kurva ROC dan kalibrasi memerlukan evaluation/*_prob.npz. Berkas itu ada di folder run, bukan di arsip ZIP.")
    if a.rilis and not a.verify_only and t["bobot"]:
        print("Folder rilis berisi bobot yang siap diunggah ke GitHub Release. Lihat docs/PANDUAN_DEPLOY.md.")
    if t["bobot"] and not a.verify_only:
        print("Langkah berikutnya: python tools/calibrate_ood.py --data-terbuka")
    return 1 if lap.jumlah()[DITOLAK] else 0


if __name__ == "__main__":
    sys.exit(main())
