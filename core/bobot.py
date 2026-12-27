"""Mencari atau mengunduh bobot model, lalu memuatnya satu kali per checkpoint.

Urutan sumber: models/<ARCH>/model.pt, cache lokal, lalu aset yang ditetapkan pengelola di Secrets. Pengunjung
tidak dapat menentukan alamat unduhan. Bobot tidak pernah diganti dengan bobot ImageNet atau bobot acak, dan
checksum selalu dicocokkan dengan config.json di repositori.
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
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

from core.pengaturan import ARSITEKTUR, CACHE, PILIHAN, folder_model

_KUNCI = threading.Lock()
_LOG = logging.getLogger("dermscope.bobot")
BATAS_UNDUH = 160 * 2**20
PERCOBAAN = 3
WAKTU = (10, 60)


@dataclass(frozen=True, slots=True)
class Status:
    arch: str
    kode: str  # siap | tidak_ada | config | rusak | unduh
    pesan: str
    berkas: str | None = None
    sha256: str | None = None
    byte: int | None = None
    storage: str | None = None
    uji: bool = False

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


def _alamat(arch: str, r: dict) -> tuple[str, dict] | None:
    """Alamat unduhan dari Secrets pengelola. Hanya HTTPS, dan token hanya dikirim ke api.github.com."""
    import requests

    if r.get(f"url_{arch}"):
        url = str(r[f"url_{arch}"])
        if urlparse(url).scheme != "https" or urlparse(url).username:
            raise ValueError("Alamat bobot di Secrets harus HTTPS tanpa kredensial di dalam URL.")
        return url, {}
    if not (r.get("repo") and r.get("tag")):
        return None
    repo, tag, nama = str(r["repo"]), str(r["tag"]), str(r.get(arch, f"{PILIHAN[arch]}.pt"))
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch(r"[\w.-]+", tag) or not re.fullmatch(r"[\w.-]+", nama):
        raise ValueError("Nama repositori, tag, atau berkas bobot di Secrets tidak valid.")
    if not r.get("token"):
        return f"https://github.com/{repo}/releases/download/{tag}/{nama}", {}
    kepala = {"Authorization": f"Bearer {r['token']}", "X-GitHub-Api-Version": "2022-11-28"}
    j = requests.get(f"https://api.github.com/repos/{repo}/releases/tags/{tag}", headers=kepala, timeout=WAKTU)
    j.raise_for_status()
    aset = next((a for a in j.json().get("assets", []) if a["name"] == nama), None)
    if aset is None:
        raise ValueError("Berkas bobot tidak ada pada release yang ditetapkan.")
    return f"https://api.github.com/repos/{repo}/releases/assets/{int(aset['id'])}", {**kepala, "Accept": "application/octet-stream"}


def _unduh(arch: str, sha: str, byte: int | None) -> Path | None:
    import requests

    r = _rahasia()
    if not r:
        return None
    galat: Exception | None = None
    for ke in range(PERCOBAAN):
        try:
            tujuan = _alamat(arch, r)
            if tujuan is None:
                return None
            url, kepala = tujuan
            with requests.get(url, headers=kepala, timeout=WAKTU, stream=True) as j:
                j.raise_for_status()
                if urlparse(j.url).scheme != "https":
                    raise ValueError("Pengalihan unduhan bukan HTTPS.")
                panjang = int(j.headers.get("Content-Length") or 0)
                if panjang > BATAS_UNDUH or byte and panjang and panjang != byte:
                    raise ValueError("Ukuran bobot tidak sesuai.")
                return _tulis_atomik(j.iter_content(2**20), CACHE / f"{sha}.pt", sha)
        except ValueError:
            raise
        except (requests.RequestException, OSError) as e:
            galat = e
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


def config_terpasang(arch: str) -> bool:
    return (folder(arch) / "config.json").is_file()


def _cap(arch: str) -> tuple:
    f = folder(arch)
    return tuple((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in (f / "config.json", f / "model.pt") if p.is_file())


@st.cache_resource(max_entries=8, show_spinner=False, ttl=3600)
def _periksa(arch: str, cap: tuple, uji: bool) -> Status:
    f = folder(arch)
    if not (f / "config.json").is_file():
        return Status(arch, "tidak_ada", f"Bobot {ARSITEKTUR[arch]} belum dipasang.")
    try:
        cfg = _config(arch)
    except (ValueError, OSError) as e:
        return Status(arch, "config", f"Konfigurasi {ARSITEKTUR[arch]} tidak cocok. {e}" if isinstance(e, ValueError) else "Konfigurasi tidak terbaca.")
    sha, info = cfg["sha256"], {}
    try:
        info = json.loads((f / "berkas.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    with _KUNCI:
        try:
            p = f / "model.pt"
            if p.is_file():
                if _hash(p) != sha:
                    return Status(arch, "rusak", f"Checksum bobot {ARSITEKTUR[arch]} tidak cocok. Pasang ulang dari arsip asli.")
            else:
                p = CACHE / f"{sha}.pt"
                if not (p.is_file() and _hash(p) == sha):
                    p = _unduh(arch, sha, info.get("byte"))
        except ValueError as e:
            return Status(arch, "rusak", f"Bobot {ARSITEKTUR[arch]} ditolak. {e}")
        except Exception as e:  # noqa: BLE001 — pengunjung mendapat pesan umum, penyebabnya masuk log server
            _LOG.warning("Unduhan bobot %s gagal: %s", PILIHAN[arch], _sebab(e))
            return Status(arch, "unduh", f"Unduhan bobot {ARSITEKTUR[arch]} gagal. Coba lagi beberapa saat.")
    if p is None:
        return Status(arch, "tidak_ada", f"Bobot {ARSITEKTUR[arch]} belum dipasang.")
    return Status(arch, "siap", "Checksum cocok.", str(p), sha, p.stat().st_size, cfg["storage"], cfg["mode"] != "EKSPERIMEN PENUH")


def status(arch: str) -> Status:
    return _periksa(arch, _cap(arch), izinkan_uji())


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
