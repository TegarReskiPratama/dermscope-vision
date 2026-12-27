"""Alat bantu bersama. Paket model di sini adalah fixture berbobot acak bertanda UJI TEKNIS, bukan hasil penelitian."""

from __future__ import annotations

import hashlib
import json
import os
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from core.pengaturan import AKAR, ARSITEKTUR, KELAS, PILIHAN, PROTOKOL, RATA2, SIMPANGAN

CONTOH = AKAR / "assets" / "contoh"


def config(arch: str, sha: str, **ubah) -> dict:
    """config.json dengan bentuk yang sama seperti keluaran notebook."""
    return dict(arch=arch, tag=PILIHAN[arch], condition="original", guarded=False, classes=KELAS, mean=RATA2, std=SIMPANGAN, size=224, version=PROTOKOL,
                training="fixture", mode="UJI TEKNIS · bukan hasil penelitian", storage="FP32", compute="FP32", sha256=sha,
                guard_buffers=["guard", "guard_stem", "guard_pool"]) | ubah


def ambang(sha: dict[str, str], nilai: float = 1e6, n: int = 500) -> dict:
    from core.domain_check import ARAH, VERSI_ENERGI

    return dict(versi=VERSI_ENERGI, kelas=KELAS, model={a: dict(sha256=s, skor="energy", T=1.0, ambang=nilai, arah=ARAH, n_in=n) for a, s in sha.items()})


def dengan_luar(cfg: dict) -> dict:
    """Tambahkan laporan ketepatan luar dataset ke kalibrasi fixture. Angkanya karangan pengujian dan mudah dikenali."""
    for a, (x, y) in {"CN": (30, 5), "RN": (30, 8)}.items():
        baris = lambda nama, n, benar: dict(nama=nama, n=n, benar=benar, benar_tiga=benar + 1, benar_rumpun=benar, n_eksim=2, n_yakin=9, benar_yakin=3)
        porsi = dict(n=10, diterima=9, proporsi=.9)
        cfg["model"][a] |= dict(n_out=100, catatan="Fixture.", laporan=dict(
            auroc=.9, gabungan={"in": porsi, "dekat": porsi, "out": porsi}, berlabel=dict(n=10, cakupan=.9, akurasi_semua=.5, akurasi_diterima=.5),
            luar=dict(isic=baris("Dermoskopi", 40, x), scin=baris("Foto ponsel", 50, y))))
    return cfg


def tulis_json(p: Path, isi) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(isi, ensure_ascii=False), encoding="utf-8")


@pytest.fixture(scope="session")
def paket_uji(tmp_path_factory) -> Path:
    """Folder models/ berisi dua arsitektur asli dengan bobot acak, config, dan ambang longgar."""
    import torch

    from core.skin_model import SkinModel

    akar, sidik = tmp_path_factory.mktemp("models"), {}
    for i, a in enumerate(ARSITEKTUR):
        torch.manual_seed(7 + i)
        p = akar / a / "model.pt"
        p.parent.mkdir()
        torch.save(SkinModel(a).state_dict(), p)
        sidik[a] = hashlib.sha256(p.read_bytes()).hexdigest()
        tulis_json(p.with_name("config.json"), config(a, sidik[a]))
    tulis_json(akar / "domain" / "ood_config.json", ambang(sidik))
    return akar


def bersihkan_cache() -> None:
    from core import bobot

    bobot._periksa.clear()
    bobot._muat.clear()
    bobot.folder_cache.cache_clear()


@pytest.fixture
def tanpa_bobot(tmp_path, monkeypatch) -> Path:
    """Aplikasi tanpa bobot, apa pun isi folder models/ di komputer ini."""
    monkeypatch.setenv("DERMSCOPE_MODELS", str(tmp_path / "models"))
    monkeypatch.delenv("DERMSCOPE_IZINKAN_UJI", raising=False)
    bersihkan_cache()
    yield tmp_path / "models"
    bersihkan_cache()


@pytest.fixture
def dengan_bobot(paket_uji, monkeypatch) -> Path:
    """Aplikasi dengan paket fixture dalam mode uji teknis."""
    monkeypatch.setenv("DERMSCOPE_MODELS", str(paket_uji))
    monkeypatch.setenv("DERMSCOPE_IZINKAN_UJI", "1")
    from core import bobot

    bobot._periksa.clear()
    yield paket_uji
    bobot._periksa.clear()


@pytest.fixture
def salinan_bobot(paket_uji, tmp_path, monkeypatch) -> Path:
    """Salinan paket fixture yang boleh dirusak. Bobotnya ditautkan supaya cepat."""
    akar = tmp_path / "models"
    for p in paket_uji.rglob("*"):
        if p.is_file():
            t = akar / p.relative_to(paket_uji)
            t.parent.mkdir(parents=True, exist_ok=True)
            os.link(p, t) if p.suffix == ".pt" else t.write_bytes(p.read_bytes())
    monkeypatch.setenv("DERMSCOPE_MODELS", str(akar))
    monkeypatch.setenv("DERMSCOPE_IZINKAN_UJI", "1")
    bersihkan_cache()
    yield akar
    bersihkan_cache()


def contoh(nama: str) -> bytes:
    return (CONTOH / nama).read_bytes()


def berkas(im: Image.Image, fmt: str = "PNG", **k) -> bytes:
    b = BytesIO()
    im.save(b, fmt, **k)
    return b.getvalue()


def derau(lebar: int = 320, tinggi: int = 240, benih: int = 0) -> Image.Image:
    return Image.fromarray(np.random.default_rng(benih).integers(0, 256, (tinggi, lebar, 3), dtype=np.uint8))


def teks(at) -> str:
    """Semua teks yang tampil di halaman, termasuk isi yang dikirim ke komponen sendiri."""
    jenis = ("markdown", "caption", "html", "error", "warning", "info", "subheader", "button", "download_button", "expander")
    out = []
    for j in jenis:
        for e in at.get(j):
            out += [str(getattr(e, k, "") or "") for k in ("value", "label", "body")]
            p = getattr(e, "proto", None)
            out.append(str(getattr(p, "body", "") or "") if p is not None else "")
    for e in at.get("bidi_component"):
        out += [e.proto.html_content, json.dumps(json.loads(e.proto.json or "null"), ensure_ascii=False)]
    return "\n".join(out)


def sah(at):
    assert not at.exception, [e.value for e in at.exception]
    return at


@pytest.fixture
def luar_terukur(salinan_bobot) -> Path:
    """Aplikasi yang kalibrasinya memuat ketepatan di luar dataset."""
    p = salinan_bobot / "domain" / "ood_config.json"
    tulis_json(p, dengan_luar(json.loads(p.read_text(encoding="utf-8"))))
    return salinan_bobot


@pytest.fixture
def buka(monkeypatch):
    """Jalankan app.py asli dengan halaman tertentu sebagai halaman awal."""
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    from ui import navigasi

    def _buka(slug: str, **sesi):
        monkeypatch.setattr(navigasi, "halaman_streamlit", lambda: {g: [
            st.Page(navigasi.berkas(h.slug), title=h.judul, icon=f":material/{h.ikon}:", url_path=None if h.slug == slug else h.slug, default=h.slug == slug)
            for h in isi] for g, (_, isi) in navigasi.GRUP.items()})
        at = AppTest.from_file(str(AKAR / "app.py"), default_timeout=90)
        for k, v in sesi.items():
            at.session_state[k] = v
        return at.run()

    return _buka
