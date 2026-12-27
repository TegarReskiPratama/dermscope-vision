"""Mencari atau mengunduh bobot model, lalu memuatnya satu kali per checkpoint.

Urutan sumber: models/<ARCH>/model.pt, cache lokal, lalu GitHub Release yang ditetapkan pengelola di models/sumber.json
atau di Secrets. Release boleh memuat CN-O2.pt dan RN-O2.pt, atau arsip hasil pelatihan yang utuh. Pengunjung tidak dapat
menentukan alamat unduhan. Bobot tidak pernah diganti dengan bobot ImageNet atau bobot acak, dan checksum selalu
dicocokkan dengan config.json di repositori.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import tempfile
import threading
import time
import zipfile
import zlib
from collections.abc import Iterable
from contextlib import suppress
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

from core.pengaturan import ARSITEKTUR, CACHE, PILIHAN, folder_model

_KUNCI, _KUNCI_LATAR = threading.Lock(), threading.Lock()
_LOG = logging.getLogger("dermscope.bobot")
_latar: threading.Thread | None = None
BATAS_UNDUH, BATAS_ARSIP = 160 * 2**20, 320 * 2**20
PERCOBAAN = 3
WAKTU = (10, 60)
JEDA_ULANG = 120  # detik sebelum unduhan yang gagal dicoba lagi


@dataclass(frozen=True, slots=True)
class Status:
    arch: str
    kode: str  # siap | menunggu | tidak_ada | config | rusak | unduh
    pesan: str
    berkas: str | None = None
    sha256: str | None = None
    byte: int | None = None
    storage: str | None = None
    uji: bool = False
    waktu: float = field(default_factory=time.monotonic, compare=False)

    @property
    def siap(self) -> bool:
        return self.kode == "siap"


def folder(arch: str) -> Path:
    return folder_model() / arch


def izinkan_uji() -> bool:
    """Hanya pengujian otomatis yang mengaktifkan paket fixture. Antarmuka menandainya sebagai uji teknis."""
    return os.environ.get("DERMSCOPE_IZINKAN_UJI") == "1"


def _rahasia() -> dict:
    try:
        return dict(st.secrets.get("bobot", {}))
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        return {}


def _sumber() -> dict:
    """Asal unduhan yang ditetapkan pengelola. Secrets yang menyebut asalnya sendiri menggantikan models/sumber.json."""
    r = _rahasia()
    if any(r.get(k) for k in ("repo", "url_CN", "url_RN")):
        return r
    try:
        j = json.loads((folder_model() / "sumber.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {**j, "token": r.get("token")}


@lru_cache(maxsize=1)
def folder_cache() -> Path:
    """Folder unduhan. Bila folder proyek hanya boleh dibaca, folder sementara sistem yang dipakai."""
    for d in (CACHE, Path(tempfile.gettempdir()) / "dermscope-vision"):
        try:
            d.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryFile(dir=d):
                return d
        except OSError:
            continue
    raise OSError("Tidak ada folder yang dapat ditulisi untuk bobot.")


def _hash(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(2**20), b""):
            h.update(b)
    return h.hexdigest()


def _tulis_atomik(sumber, tujuan: Path, sha: str, maks: int = BATAS_UNDUH) -> Path:
    """Tulis potongan bytes ke berkas sementara, cocokkan SHA-256, baru pindahkan ke nama akhir."""
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    fd, nama = tempfile.mkstemp(dir=tujuan.parent, suffix=".sementara")
    h, n = hashlib.sha256(), 0
    try:
        with os.fdopen(fd, "wb") as f:
            for blok in sumber:
                n += len(blok)
                if n > maks:
                    raise ValueError("Ukuran bobot melewati batas.")
                h.update(blok)
                f.write(blok)
        if h.hexdigest() != sha:
            raise ValueError("Checksum bobot tidak cocok.")
        os.replace(nama, tujuan)
        return tujuan
    finally:
        if os.path.exists(nama):
            os.unlink(nama)


def _alamat(arch: str, r: dict) -> list[tuple[str, dict, bool]]:
    """Alamat unduhan yang dicoba berurutan, berisi (url, header, arsip). Berkas satu model didahulukan dari arsip utuh.

    Hanya HTTPS yang diterima, dan token hanya dikirim ke api.github.com.
    """
    import requests

    if r.get(f"url_{arch}"):
        url = str(r[f"url_{arch}"])
        if urlparse(url).scheme != "https" or urlparse(url).username:
            raise ValueError("Alamat bobot di Secrets harus HTTPS tanpa kredensial di dalam URL.")
        return [(url, {}, False)]
    if not (r.get("repo") and r.get("tag")):
        return []
    repo, tag, nama = str(r["repo"]), str(r["tag"]), {str(r.get(arch) or f"{PILIHAN[arch]}.pt"): False}
    if r.get("arsip"):
        nama[str(r["arsip"])] = True
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch(r"[\w.-]+", tag) or not all(re.fullmatch(r"[\w.-]+", n) for n in nama):
        raise ValueError("Nama repositori, tag, atau berkas bobot tidak valid.")
    if not r.get("token"):
        return [(f"https://github.com/{repo}/releases/download/{tag}/{n}", {}, arsip) for n, arsip in nama.items()]
    kepala = {"Authorization": f"Bearer {r['token']}", "X-GitHub-Api-Version": "2022-11-28"}
    j = requests.get(f"https://api.github.com/repos/{repo}/releases/tags/{tag}", headers=kepala, timeout=WAKTU)
    j.raise_for_status()
    aset = {a["name"]: int(a["id"]) for a in j.json().get("assets", [])}
    ada = [(f"https://api.github.com/repos/{repo}/releases/assets/{aset[n]}", {**kepala, "Accept": "application/octet-stream"}, arsip) for n, arsip in nama.items() if n in aset]
    if not ada:
        raise ValueError("Berkas bobot tidak ada pada release yang ditetapkan.")
    return ada


def _salin_dari_arsip(z: zipfile.ZipFile, arch: str, sha: str) -> Path:
    akhir = f"deployment/{arch}/model.pt"
    nama = [i for i in z.infolist() if i.filename == akhir or i.filename.endswith("/" + akhir)]
    if len(nama) != 1:
        raise ValueError("Arsip tidak memuat bobot yang diperlukan.")
    with z.open(nama[0]) as g:
        return _tulis_atomik(iter(lambda: g.read(2**20), b""), folder_cache() / f"{sha}.pt", sha)


def _dari_arsip(potongan: Iterable[bytes], arch: str, sha: str) -> Path:
    """Ambil model.pt dari arsip hasil pelatihan. Entri lain, termasuk kode Python di dalamnya, tidak pernah dibuka."""
    with tempfile.TemporaryFile(dir=folder_cache()) as f:
        n = 0
        for blok in potongan:
            n += len(blok)
            if n > BATAS_ARSIP:
                raise ValueError("Ukuran arsip melewati batas.")
            f.write(blok)
        f.seek(0)
        try:
            with zipfile.ZipFile(f) as z:
                hasil = _salin_dari_arsip(z, arch, sha)
                for lain in ARSITEKTUR.keys() - {arch}:
                    # Model kedua ikut disimpan supaya arsip tidak diunduh dua kali. Masalahnya dilaporkan saat model itu diminta.
                    with suppress(ValueError, OSError):
                        _salin_dari_arsip(z, lain, _config(lain)["sha256"])
                return hasil
        except (zipfile.BadZipFile, zlib.error, EOFError, RuntimeError) as e:
            raise ValueError("Arsip bobot rusak atau terkunci.") from e


def _ambil(arch: str, sha: str, byte: int | None, r: dict) -> Path | None:
    """Satu putaran unduhan. Aset yang tidak ditemukan dilewati selama masih ada aset lain yang dapat dicoba."""
    import requests

    hilang = None
    for url, kepala, arsip in _alamat(arch, r):
        with requests.get(url, headers=kepala, timeout=WAKTU, stream=True) as j:
            if j.status_code == 404:
                hilang = requests.HTTPError("404", response=j)
                continue
            j.raise_for_status()
            if urlparse(j.url).scheme != "https":
                raise ValueError("Pengalihan unduhan bukan HTTPS.")
            panjang = int(j.headers.get("Content-Length") or 0)
            if panjang > (BATAS_ARSIP if arsip else BATAS_UNDUH) or not arsip and byte and panjang and panjang != byte:
                raise ValueError("Ukuran bobot tidak sesuai.")
            potongan = j.iter_content(2**20)
            return _dari_arsip(potongan, arch, sha) if arsip else _tulis_atomik(potongan, folder_cache() / f"{sha}.pt", sha)
    if hilang is not None:
        raise hilang
    return None


def _unduh(arch: str, sha: str, byte: int | None) -> Path | None:
    import requests

    r = _sumber()
    if not r:
        return None
    galat: Exception | None = None
    for ke in range(PERCOBAAN):
        try:
            return _ambil(arch, sha, byte, r)
        except (requests.RequestException, OSError) as e:
            galat = e
            if getattr(getattr(e, "response", None), "status_code", None) in (401, 404):
                break  # Mengulang tidak akan mengubah jawabannya.
            time.sleep(1.5 * (ke + 1))
    raise ConnectionError("Unduhan bobot gagal.") from galat


def _sebab(e: BaseException) -> str:
    """Penyebab untuk log pengelola, tanpa token dan tanpa alamat lengkap."""
    asal = e.__cause__ or e
    j = getattr(asal, "response", None)
    return f"HTTP {j.status_code} dari {urlparse(j.url).hostname}" if j is not None else type(asal).__name__


def _config(arch: str) -> dict:
    from core.inference import periksa_config

    return periksa_config(json.loads((folder(arch) / "config.json").read_text(encoding="utf-8")), arch, izinkan_uji())


def sidik(arch: str) -> str | None:
    """SHA-256 bobot menurut config.json yang sah, tanpa menunggu unduhan bobotnya."""
    try:
        return _config(arch)["sha256"]
    except (OSError, ValueError):
        return None


def config_terpasang(arch: str) -> bool:
    return (folder(arch) / "config.json").is_file()


def _cap(arch: str) -> tuple:
    f = folder(arch)
    return tuple((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in (f / "config.json", f / "model.pt") if p.is_file())


def _berkas(arch: str, sha: str) -> Path | None:
    """Jalur bobot yang checksumnya cocok. Diunduh bila belum ada, dan None bila asalnya belum ditetapkan."""
    f, byte = folder(arch), None
    try:
        byte = json.loads((f / "berkas.json").read_text(encoding="utf-8")).get("byte")
    except (OSError, ValueError):
        pass
    with _KUNCI:
        if (f / "model.pt").is_file():
            if _hash(f / "model.pt") != sha:
                raise ValueError("Checksum tidak cocok. Pasang ulang dari arsip asli.")
            return f / "model.pt"
        p = folder_cache() / f"{sha}.pt"
        return p if p.is_file() and _hash(p) == sha else _unduh(arch, sha, byte)


def _belum_lokal() -> list[str]:
    """Arsitektur yang config.json-nya ada, tetapi berkas bobotnya masih harus diunduh."""
    hasil = []
    for a in ARSITEKTUR:
        if config_terpasang(a) and not (folder(a) / "model.pt").is_file():
            try:
                if not (folder_cache() / f"{_config(a)['sha256']}.pt").is_file():
                    hasil.append(a)
            except (ValueError, OSError):
                continue
    return hasil


def _unduh_di_latar() -> None:
    for a in _belum_lokal():
        try:
            _berkas(a, _config(a)["sha256"])
        except Exception as e:  # noqa: BLE001 — halaman foto mencoba lagi dan menampilkan pesannya
            _LOG.warning("Unduhan latar bobot %s gagal: %s", PILIHAN[a], _sebab(e))


def siapkan() -> None:
    """Mulai unduhan satu kali per proses, supaya halaman yang tidak memakai model tidak ikut menunggu."""
    global _latar
    if _latar is None:
        with _KUNCI_LATAR:
            if _latar is None and _sumber() and _belum_lokal():
                _latar = threading.Thread(target=_unduh_di_latar, name="unduh-bobot", daemon=True)
                _latar.start()


def sedang_diunduh() -> bool:
    return _latar is not None and _latar.is_alive()


@st.cache_resource(max_entries=8, show_spinner=False, ttl=3600)
def _periksa(arch: str, cap: tuple, uji: bool) -> Status:
    f = folder(arch)
    if not (f / "config.json").is_file():
        return Status(arch, "tidak_ada", f"Bobot {ARSITEKTUR[arch]} belum dipasang.")
    try:
        cfg = _config(arch)
    except (ValueError, OSError) as e:
        return Status(arch, "config", f"Konfigurasi {ARSITEKTUR[arch]} tidak cocok. {e}" if isinstance(e, ValueError) else "Konfigurasi tidak terbaca.")
    sha = cfg["sha256"]
    try:
        p = _berkas(arch, sha)
    except ValueError as e:
        return Status(arch, "rusak", f"Bobot {ARSITEKTUR[arch]} ditolak. {e}")
    except Exception as e:  # noqa: BLE001 — pengunjung mendapat pesan umum, penyebabnya masuk log server
        _LOG.warning("Unduhan bobot %s gagal: %s", PILIHAN[arch], _sebab(e))
        return Status(arch, "unduh", f"Unduhan bobot {ARSITEKTUR[arch]} gagal. Coba lagi beberapa saat.")
    if p is None:
        return Status(arch, "tidak_ada", f"Bobot {ARSITEKTUR[arch]} belum dipasang.")
    return Status(arch, "siap", "Checksum cocok.", str(p), sha, p.stat().st_size, cfg["storage"], cfg["mode"] != "EKSPERIMEN PENUH")


def status(arch: str, tunggu: bool = True) -> Status:
    """Keadaan bobot saat ini. ``tunggu=False`` langsung kembali selama unduhan di latar belum selesai."""
    if not tunggu and sedang_diunduh():
        return Status(arch, "menunggu", f"Bobot {ARSITEKTUR[arch]} sedang diunduh.")
    kunci = (arch, _cap(arch), izinkan_uji())
    s = _periksa(*kunci)
    if s.kode == "unduh" and time.monotonic() - s.waktu > JEDA_ULANG:
        _periksa.clear(*kunci)
        s = _periksa(*kunci)
    return s


def coba_lagi() -> None:
    _periksa.clear()


@st.cache_resource(max_entries=2, show_spinner=False)
def _muat(arch: str, sha: str, berkas: str, uji: bool):
    import torch

    from core.inference import KUNCI, load_bundle
    from core.pengaturan import UKURAN

    torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
    with KUNCI:
        net, cfg = load_bundle(folder(arch), "cpu", berkas=Path(berkas), izinkan_uji=uji)
        # Pemanasan satu kali, supaya waktu yang ditampilkan tidak memuat penyiapan awal seperti pada notebook.
        with torch.inference_mode():
            net(torch.zeros(1, 3, UKURAN, UKURAN))
        return net, cfg


def muat(arch: str):
    """Pasangan (model, cfg) yang siap dipakai. Memunculkan RuntimeError bila bobot belum siap."""
    s = status(arch)
    if not s.siap:
        raise RuntimeError(s.pesan)
    return _muat(arch, s.sha256, s.berkas, izinkan_uji())
