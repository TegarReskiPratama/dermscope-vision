"""Bobot hilang, rusak, tertukar, mode uji, dan unduhan dari release pengelola."""

import hashlib
import json

import pytest
import requests
import streamlit as st
from conftest import bersihkan_cache, config, tulis_json

from core import bobot

ISI = b"bobot-tiruan" * 1000
SHA = hashlib.sha256(ISI).hexdigest()


def test_tanpa_folder_model(tanpa_bobot):
    s = bobot.status("CN")
    assert (s.kode, s.siap) == ("tidak_ada", False) and "belum dipasang" in s.pesan
    with pytest.raises(RuntimeError):
        bobot.muat("CN")


def test_paket_uji_ditolak_di_mode_biasa(salinan_bobot, monkeypatch):
    monkeypatch.delenv("DERMSCOPE_IZINKAN_UJI")
    s = bobot.status("CN")
    assert s.kode == "config" and "eksperimen penuh" in s.pesan


def test_checksum_salah(salinan_bobot):
    p = salinan_bobot / "CN" / "model.pt"
    p.unlink()
    p.write_bytes(b"isi lain")
    assert bobot.status("CN").kode == "rusak" and bobot.status("RN").siap


def test_paket_tertukar(salinan_bobot):
    a, b = (salinan_bobot / x / "config.json" for x in ("CN", "RN"))
    isi_a, isi_b = a.read_bytes(), b.read_bytes()
    a.write_bytes(isi_b), b.write_bytes(isi_a)
    assert {bobot.status(x).kode for x in ("CN", "RN")} == {"config"}


def test_urutan_kelas_tertukar(salinan_bobot):
    p = salinan_bobot / "RN" / "config.json"
    c = json.loads(p.read_text(encoding="utf-8"))
    c["classes"][0], c["classes"][1] = c["classes"][1], c["classes"][0]
    tulis_json(p, c)
    s = bobot.status("RN")
    assert s.kode == "config" and "kelas" in s.pesan


def test_config_rusak(salinan_bobot):
    (salinan_bobot / "CN" / "config.json").write_text("{", encoding="utf-8")
    assert bobot.status("CN").kode == "config"


def test_penggantian_bobot_terdeteksi_tanpa_memulai_ulang(salinan_bobot):
    assert bobot.status("CN").siap
    (salinan_bobot / "CN" / "model.pt").unlink()
    assert bobot.status("CN").kode == "tidak_ada"


class Jawaban:
    """Pengganti requests.Response secukupnya."""

    def __init__(self, isi=ISI, url="https://objects.githubusercontent.com/x", status=200, panjang=None, data=None):
        self.isi, self.url, self.status_code, self.data = isi, url, status, data
        self.headers = {"Content-Length": str(len(isi) if panjang is None else panjang)}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code), response=self)

    def iter_content(self, n):
        yield from (self.isi[i:i + n] for i in range(0, len(self.isi), n))

    def json(self):
        return self.data


@pytest.fixture
def unduhan(tmp_path, monkeypatch):
    """Config terpasang tanpa model.pt, Secrets berisi release, dan jaringan tiruan."""
    monkeypatch.setenv("DERMSCOPE_MODELS", str(tmp_path / "models"))
    monkeypatch.delenv("DERMSCOPE_IZINKAN_UJI", raising=False)
    monkeypatch.setattr(bobot, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(bobot.time, "sleep", lambda _: None)
    tulis_json(tmp_path / "models" / "CN" / "config.json", config("CN", SHA, mode="EKSPERIMEN PENUH"))
    tulis_json(tmp_path / "models" / "CN" / "berkas.json", dict(byte=len(ISI)))
    rahasia = dict(repo="akun/proyek", tag="bobot-v1", CN="CN-O2.pt", RN="RN-O2.pt")
    monkeypatch.setattr(bobot, "_rahasia", lambda: rahasia)
    panggilan, jawaban = [], []

    def ambil(url, headers=None, timeout=None, stream=False):
        assert timeout
        panggilan.append((url, dict(headers or {})))
        j = jawaban.pop(0) if len(jawaban) > 1 else jawaban[0]
        if isinstance(j, Exception):
            raise j
        return j

    monkeypatch.setattr(requests, "get", ambil)
    bersihkan_cache()
    yield dict(rahasia=rahasia, panggilan=panggilan, jawaban=jawaban, cache=tmp_path / "cache")
    bersihkan_cache()


def test_unduhan_berhasil_lalu_memakai_cache(unduhan):
    unduhan["jawaban"].append(Jawaban())
    s = bobot.status("CN")
    assert s.siap and (unduhan["cache"] / f"{SHA}.pt").read_bytes() == ISI
    assert unduhan["panggilan"][0][0] == "https://github.com/akun/proyek/releases/download/bobot-v1/CN-O2.pt" and not unduhan["panggilan"][0][1]
    bersihkan_cache()
    assert bobot.status("CN").siap and len(unduhan["panggilan"]) == 1


def test_repositori_privat_memakai_token_hanya_ke_api_github(unduhan):
    unduhan["rahasia"]["token"] = "rahasia-uji"
    unduhan["jawaban"] += [Jawaban(data=dict(assets=[dict(name="CN-O2.pt", id=77)])), Jawaban()]
    assert bobot.status("CN").siap
    assert [u for u, _ in unduhan["panggilan"]] == ["https://api.github.com/repos/akun/proyek/releases/tags/bobot-v1", "https://api.github.com/repos/akun/proyek/releases/assets/77"]
    assert all("rahasia-uji" in h["Authorization"] and "rahasia-uji" not in u for u, h in unduhan["panggilan"])


def test_jaringan_gagal_dicoba_ulang_lalu_menyerah_dengan_pesan_aman(unduhan):
    unduhan["jawaban"].append(requests.ConnectionError("https://github.com/rahasia"))
    s = bobot.status("CN")
    assert s.kode == "unduh" and len(unduhan["panggilan"]) == bobot.PERCOBAAN and "rahasia" not in s.pesan and "http" not in s.pesan


def test_jaringan_pulih_pada_percobaan_kedua(unduhan):
    unduhan["jawaban"] += [requests.Timeout("lambat"), Jawaban()]
    assert bobot.status("CN").siap and len(unduhan["panggilan"]) == 2


def test_release_tidak_ditemukan_menulis_penyebab_di_log(unduhan, caplog):
    unduhan["rahasia"]["token"] = "rahasia-uji"
    unduhan["jawaban"].append(Jawaban(status=404, url="https://api.github.com/repos/akun/proyek"))
    assert bobot.status("CN").kode == "unduh"
    assert "CN-O2 gagal: HTTP 404 dari api.github.com" in caplog.text and "rahasia-uji" not in caplog.text and "akun/proyek" not in caplog.text


@pytest.mark.parametrize("jawaban", [Jawaban(isi=ISI[:-1] + b"X"), Jawaban(panjang=5), Jawaban(panjang=2**40), Jawaban(url="http://contoh.com/x")])
def test_unduhan_yang_tidak_cocok_ditolak_dan_tidak_disimpan(unduhan, jawaban):
    unduhan["jawaban"].append(jawaban)
    assert bobot.status("CN").kode == "rusak"
    assert not unduhan["cache"].exists() or not list(unduhan["cache"].iterdir())


@pytest.mark.parametrize("ubah", [dict(repo="akun/proyek/../lain"), dict(repo="https://jahat.com/a"), dict(CN="../../x"), dict(tag="a b"), dict(url_CN="http://contoh.com/x.pt"), dict(url_CN="https://u:p@contoh.com/x.pt")])
def test_isian_secrets_yang_tidak_sah(unduhan, ubah):
    unduhan["rahasia"].update(ubah)
    unduhan["jawaban"].append(Jawaban())
    assert bobot.status("CN").kode == "rusak" and not unduhan["panggilan"]


def test_unduhan_melewati_batas_dihentikan(tmp_path):
    with pytest.raises(ValueError, match="batas"):
        bobot._tulis_atomik(iter([b"x" * 10, b"y" * 10]), tmp_path / "a.pt", SHA, maks=15)
    assert not list(tmp_path.iterdir())


def test_tanpa_secrets_tidak_ada_unduhan(unduhan, monkeypatch):
    monkeypatch.setattr(bobot, "_rahasia", dict)
    assert bobot.status("CN").kode == "tidak_ada" and not unduhan["panggilan"] and st.secrets is not None
