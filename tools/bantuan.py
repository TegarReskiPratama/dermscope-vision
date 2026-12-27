"""Fungsi kecil yang dipakai bersama oleh skrip di folder tools."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
if str(AKAR) not in sys.path:
    sys.path.insert(0, str(AKAR))


def siapkan_konsol() -> None:
    """Konsol Windows kadang bukan UTF-8. Karakter yang tidak didukung diganti, bukan menghentikan skrip."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
    return h.hexdigest()


def tulis(p: Path, isi: bytes) -> None:
    """Tulis lewat berkas sementara supaya berkas lama tidak pernah tertinggal separuh."""
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, nama = tempfile.mkstemp(dir=p.parent, suffix=".sementara")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(isi)
        os.replace(nama, p)
    finally:
        if os.path.exists(nama):
            os.unlink(nama)


def tulis_json(p: Path, isi) -> None:
    tulis(p, (json.dumps(isi, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))


def perbarui_manifest(folder: Path, nama: str, **keterangan) -> None:
    """Catat ukuran, checksum, dan asal satu berkas data publik. Keterangan lama dipertahankan bila tidak diganti."""
    p = folder / nama
    m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    baris = next((b for b in m["berkas"] if b["berkas"] == nama), None)
    if baris is None:
        baris = {"berkas": nama}
        m["berkas"].append(baris)
    baris.update(bytes=p.stat().st_size, sha256=sha256(p))
    if p.suffix == ".csv":
        with p.open(encoding="utf-8-sig", newline="") as f:
            r = csv.reader(f)
            baris["kolom"] = next(r)
            baris["baris"] = sum(1 for _ in r)
    baris.update(keterangan)
    tulis_json(folder / "manifest.json", m)


class Laporan:
    """Daftar status yang dicetak sebagai tabel di akhir skrip."""

    def __init__(self) -> None:
        self.baris: list[tuple[str, str, str]] = []

    def tambah(self, status: str, nama: str, keterangan: str = "") -> None:
        self.baris.append((status, nama, keterangan))

    def jumlah(self) -> Counter:
        return Counter(s for s, *_ in self.baris)

    def cetak(self) -> None:
        if not self.baris:
            return
        a, b = max(len(s) for s, *_ in self.baris), min(52, max(len(n) for _, n, _ in self.baris))
        for s, n, k in self.baris:
            print(f"  {s:<{a}}  {n:<{b}}  {k}".rstrip())
        print("  " + ", ".join(f"{v} {k.lower()}" for k, v in self.jumlah().items()))
