"""Penyaring domain, skor energi, dan aturan kalibrasi."""

import json

import numpy as np
import pytest
from conftest import CONTOH, ambang, berkas, contoh, derau, tulis_json
from PIL import Image, ImageDraw

from core import bobot, domain_check, narasi
from core.domain_check import energi, kalibrasi_energi, msp, periksa_konfigurasi, terima_energi
from core.pengaturan import KELAS
from core.praproses import baca

DAFTAR = json.loads((CONTOH / "contoh.json").read_text(encoding="utf-8"))
SHA = {"CN": "c" * 64, "RN": "d" * 64}


@pytest.mark.parametrize("berkas_contoh", sorted(p.name for p in CONTOH.glob("*.*") if p.suffix in (".jpg", ".png")))
def test_foto_contoh_sesuai_harapan(berkas_contoh):
    lolos = domain_check.di_dalam_domain(baca(contoh(berkas_contoh)).masukan)
    assert lolos == (berkas_contoh not in ("kucing.jpg", "grafik.png"))


def _dokumen() -> Image.Image:
    im = Image.new("RGB", (800, 1000), "white")
    d = ImageDraw.Draw(im)
    for y in range(60, 940, 34):
        d.rectangle((70, y, 70 + 40 * (y % 16 + 1), y + 12), fill="black")
    return im


@pytest.mark.parametrize("nama, im", [
    ("putih", Image.new("RGB", (400, 400), "white")), ("hitam", Image.new("RGB", (400, 400))), ("derau", derau(400, 400)), ("dokumen", _dokumen()),
    ("warna kulit polos", Image.new("RGB", (400, 400), (224, 172, 140))), ("cokelat tua polos", Image.new("RGB", (400, 400), (92, 58, 40)))])
def test_gambar_bukan_foto_kulit_ditolak(nama, im):
    assert not domain_check.di_dalam_domain(baca(berkas(im)).masukan), nama


def test_berkas_penyaring_yang_berubah_tidak_dipakai(tmp_path, monkeypatch):
    for p in domain_check.DOMAIN.iterdir():
        if p.is_file():
            (tmp_path / p.name).write_bytes(p.read_bytes())
    (tmp_path / "gerbang.npz").write_bytes((tmp_path / "gerbang.npz").read_bytes() + b"x")
    monkeypatch.setattr(domain_check, "DOMAIN", tmp_path)
    domain_check._muat.cache_clear(), domain_check.info_gerbang.cache_clear()
    try:
        with pytest.raises(domain_check.DomainError):
            domain_check.skor_gerbang(derau())
    finally:
        domain_check._muat.cache_clear(), domain_check.info_gerbang.cache_clear()


def test_angka_uji_penyaring_tersimpan_bersama_ambangnya():
    g = domain_check.info_gerbang()
    assert g["ambang"] == pytest.approx(-.351106, abs=1e-6) and set(g["berkas"]) == {"fitur_mobilenet_v3_small.pt", "gerbang.npz"}


def test_energi_sama_dengan_logsumexp_dan_stabil():
    z = np.array([1.5, -2, .3, 4, 0, 0, 0, 1, 2, 3.])
    assert energi(z) == pytest.approx(-np.log(np.exp(z).sum())) and energi(z, 2.) == pytest.approx(-2 * np.log(np.exp(z / 2).sum()))
    assert np.isfinite(energi(z + 5000)) and np.isfinite(energi(z - 5000)) and energi(z * 3) < energi(z)
    assert msp(z) == pytest.approx(-np.exp(z).max() / np.exp(z).sum())


def test_arah_skor():
    k = ambang(SHA, nilai=-3.)["model"]["CN"]
    assert terima_energi(np.r_[8., np.zeros(9)], k) and not terima_energi(np.zeros(10), k)


@pytest.mark.parametrize("ubah", [dict(sha256="e" * 64), dict(n_in=99), dict(ambang=float("inf")), dict(ambang=float("nan")), dict(T=0), dict(skor="lain"), dict(arah="terbalik")])
def test_kalibrasi_yang_tidak_sah_ditolak(ubah):
    c = ambang(SHA)
    assert periksa_konfigurasi(c, "CN", SHA["CN"])["n_in"] == 500
    c["model"]["CN"] |= ubah
    with pytest.raises(ValueError):
        periksa_konfigurasi(c, "CN", SHA["CN"])


def test_kalibrasi_dengan_versi_atau_urutan_kelas_lain_ditolak():
    for ubah in (dict(versi="x"), dict(kelas=KELAS[::-1]), dict(model={})):
        with pytest.raises(ValueError):
            periksa_konfigurasi(ambang(SHA) | ubah, "CN", SHA["CN"])


def test_berkas_kalibrasi_hilang_atau_rusak_berarti_belum_valid(tmp_path):
    p = tmp_path / "ood_config.json"
    assert kalibrasi_energi("CN", SHA["CN"], p) is None
    p.write_text("{rusak", encoding="utf-8")
    assert kalibrasi_energi("CN", SHA["CN"], p) is None
    tulis_json(p, ambang(SHA))
    assert kalibrasi_energi("CN", SHA["CN"], p)["ambang"] == 1e6 and kalibrasi_energi("CN", SHA["RN"], p) is None


def test_daftar_contoh_memuat_lisensi_dan_asal():
    foto = DAFTAR if isinstance(DAFTAR, list) else DAFTAR["foto"]
    assert len(foto) == 12 and all(f.get("lisensi") for f in foto)


def test_ketepatan_luar_hanya_untuk_bobot_yang_sama(luar_terukur):
    d = domain_check.ketepatan_luar()
    assert d["scin"]["CN"]["benar"] == 5 and d["isic"]["RN"]["n"] == 40 and narasi.luar() == d
    p = luar_terukur / "domain" / "ood_config.json"
    c = json.loads(p.read_text(encoding="utf-8"))
    c["model"]["RN"]["sha256"] = "0" * 64
    tulis_json(p, c)
    assert domain_check.ketepatan_luar() == {} and narasi.luar() is None


def test_ketepatan_luar_kosong_sebelum_diukur(dengan_bobot):
    assert domain_check.ketepatan_luar() == {} and narasi.luar() is None


def test_kalimat_luar_mengikuti_hitungan(luar_terukur):
    d = narasi.luar()
    assert "50 foto ponsel" in narasi.kalimat_ponsel(d) and "10,0% untuk ConvNeXt-Tiny dan 16,0% untuk ResNet50" in narasi.kalimat_ponsel(d)
    assert narasi.kalimat_dermoskopi(d) == "Pada 40 citra dermoskopi dari sumber lain, ketepatannya 75,0%."
    d["isic"]["RN"]["benar"] = 20
    assert narasi.kalimat_dermoskopi(d).endswith("ketepatannya 75,0% dan 50,0%.")


def test_sidik_dibaca_tanpa_bobot_dan_tanpa_unduhan(salinan_bobot, monkeypatch):
    sha = json.loads((salinan_bobot / "CN" / "config.json").read_text(encoding="utf-8"))["sha256"]
    (salinan_bobot / "CN" / "model.pt").unlink()
    monkeypatch.setattr(bobot, "_unduh", lambda *a: pytest.fail("Membaca sidik tidak boleh memulai unduhan."))
    assert bobot.sidik("CN") == sha
    (salinan_bobot / "CN" / "config.json").write_text("{rusak", encoding="utf-8")
    assert bobot.sidik("CN") is None
