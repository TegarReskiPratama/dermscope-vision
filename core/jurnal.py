"""Jurnal bercak: catatan foto dari waktu ke waktu di sesi pengguna, dengan ekspor dan impor berkas JSON.

Berkas impor diperlakukan sebagai data tidak tepercaya. Ukuran, jumlah, tipe, dan isi gambar diperiksa satu per satu.
"""

from __future__ import annotations

import base64
import binascii
import datetime as dt
import json
import math
import secrets
from dataclasses import dataclass
from io import BytesIO

from PIL import Image

from core.praproses import BerkasDitolak, baca

VERSI = "dermscope-jurnal-1"
MAKS_CATATAN = 60
MAKS_IMPOR = 40 * 2**20
SISI = 900
UKURAN_KUNCI = ("panjang_mm", "luas_mm2", "keliling_mm")


@dataclass(slots=True)
class Catatan:
    id: str
    bercak: str
    tanggal: dt.date
    catatan: str = ""
    gambar: Image.Image | None = None
    ukuran: dict | None = None  # milimeter, hanya bila benda acuan ditandai
    hasil: list[dict] | None = None  # model, kelas, skor. Kosong untuk foto yang ditolak


def buat(bercak: str, tanggal: dt.date, catatan: str = "", gambar: Image.Image | None = None, ukuran: dict | None = None, hasil: list[dict] | None = None) -> Catatan:
    nama = " ".join(str(bercak).split())[:60]
    if not nama:
        raise ValueError("Beri nama bercak supaya fotonya dapat dikelompokkan.")
    if gambar is not None:
        gambar = gambar.convert("RGB").copy()
        gambar.thumbnail((SISI, SISI))
        gambar.info.clear()
    return Catatan(secrets.token_hex(4).upper(), nama, tanggal, str(catatan).strip()[:600], gambar, ukuran, hasil)


def ringkas_hasil(h) -> list[dict] | None:
    """Kelas dan skor teratas dari hasil yang diterima. Hasil yang ditolak tidak menyumbang apa pun."""
    out = [dict(model=h.model[a].tag, kelas=h.model[a].peringkat[0]["label"], skor=round(h.model[a].peringkat[0]["probability"], 4)) for a in h.diterima]
    return out or None


def ekspor(isi: list[Catatan], sertakan_foto: bool) -> bytes:
    def gambar(im):
        b = BytesIO()
        im.save(b, "JPEG", quality=88)
        return base64.b64encode(b.getvalue()).decode()

    return json.dumps(dict(versi=VERSI, dibuat=dt.date.today().isoformat(), catatan=[
        dict(bercak=c.bercak, tanggal=c.tanggal.isoformat(), catatan=c.catatan, ukuran=c.ukuran, hasil=c.hasil, foto=gambar(c.gambar) if sertakan_foto and c.gambar else None) for c in isi]),
        ensure_ascii=False, indent=1).encode("utf-8")


def _ukuran(v) -> dict | None:
    if not isinstance(v, dict):
        return None
    out = {k: float(v[k]) for k in UKURAN_KUNCI if isinstance(v.get(k), (int, float)) and not isinstance(v.get(k), bool) and math.isfinite(v[k]) and 0 < v[k] < 1e6}
    return out or None


def _hasil(v) -> list[dict] | None:
    from core.pengaturan import KELAS, TAGS

    if not isinstance(v, list):
        return None
    out = [dict(model=r["model"], kelas=r["kelas"], skor=float(r["skor"])) for r in v[:2]
           if isinstance(r, dict) and r.get("model") in TAGS and r.get("kelas") in KELAS and isinstance(r.get("skor"), (int, float)) and 0 <= r["skor"] <= 1]
    return out or None


def impor(isi: bytes) -> list[Catatan]:
    if len(isi) > MAKS_IMPOR:
        raise ValueError("Berkas jurnal terlalu besar.")
    try:
        d = json.loads(isi.decode("utf-8"))
        if d["versi"] != VERSI or not isinstance(d["catatan"], list):
            raise ValueError
    except (ValueError, KeyError, TypeError, RecursionError):
        raise ValueError("Berkas ini bukan jurnal DermScope Vision.") from None
    if len(d["catatan"]) > MAKS_CATATAN:
        raise ValueError(f"Jurnal memuat lebih dari {MAKS_CATATAN} catatan.")
    out = []
    for i, r in enumerate(d["catatan"], 1):
        try:
            im = baca(base64.b64decode(r["foto"], validate=True)).pratinjau if r.get("foto") else None
            out.append(buat(r["bercak"], dt.date.fromisoformat(r["tanggal"]), r.get("catatan") or "", im, _ukuran(r.get("ukuran")), _hasil(r.get("hasil"))))
        except (KeyError, TypeError, ValueError, AttributeError, BerkasDitolak, binascii.Error):
            raise ValueError(f"Catatan ke-{i} pada berkas ini tidak lengkap atau rusak.") from None
    return out


def kelompok(isi: list[Catatan]) -> dict[str, list[Catatan]]:
    out: dict[str, list[Catatan]] = {}
    for c in sorted(isi, key=lambda c: c.tanggal):
        out.setdefault(c.bercak, []).append(c)
    return out
