"""Kode aplikasi harus memberi angka yang sama dengan inference.py yang ditulis notebook, memakai bobot fixture yang sama."""

import importlib.util

import numpy as np
import pytest
from conftest import AKAR, contoh

from core import explain
from core.inference import load_bundle, predict_image
from core.praproses import baca

ANGGARAN = {"Grad-CAM++": {}, "LIME": dict(lime_samples=40, segments=20, batch_size=8), "SHAP": dict(shap_evals=24, batch_size=8)}


@pytest.fixture(scope="module")
def notebook():
    spek = importlib.util.spec_from_file_location("inference_notebook", AKAR / "tests" / "acuan" / "inference_notebook.py")
    m = importlib.util.module_from_spec(spek)
    spek.loader.exec_module(m)
    return m


@pytest.fixture(scope="module", params=["CN", "RN"])
def pasangan(request, paket_uji, notebook):
    """Bobot yang sama dimuat oleh kode notebook dan oleh kode aplikasi."""
    f = paket_uji / request.param
    return notebook.load_bundle(f), load_bundle(f, izinkan_uji=True)


@pytest.fixture(scope="module")
def foto():
    return baca(contoh("psoriasis.jpg")).masukan


def test_probabilitas_sama(notebook, pasangan, foto):
    a, b = notebook.predict_image(foto, pasangan[0]), predict_image(foto, pasangan[1])
    assert [r["class_id"] for r in a] == [r["class_id"] for r in b] and [r["label"] for r in a] == [r["label"] for r in b]
    np.testing.assert_allclose([r["probability"] for r in a], [r["probability"] for r in b], atol=1e-6)


@pytest.mark.parametrize("metode", list(ANGGARAN))
def test_peta_sama(notebook, pasangan, foto, metode):
    a = notebook.explain_image(pasangan[0], foto, 6, metode, **ANGGARAN[metode])
    b = explain.explain_image(pasangan[1], foto, 6, metode, **ANGGARAN[metode])
    skala = max(np.abs(a["map"]).max(), 1e-12)
    np.testing.assert_allclose(a["map"] / skala, b["map"] / skala, atol=1e-4)
    assert (a["signed"], a["status"], a["target"]) == (b["signed"], b["status"], b["target"]) and b["map"].shape == (224, 224)
    assert b["probability"] == pytest.approx(a["probability"], abs=1e-6)


def test_grad_cam_tanpa_nilai_negatif_dan_tidak_menyisakan_kait(pasangan, foto):
    net = pasangan[1][0]
    b = explain.explain_image(pasangan[1], foto, 3, "Grad-CAM++")
    lapis = net.backbone.features[-1] if net.arch == "CN" else net.backbone.layer4[-1]
    assert b["map"].min() >= 0 and not b["signed"] and not lapis._forward_hooks and not any(p.grad is not None for p in net.parameters())


def test_shap_hampir_menjumlah_ke_probabilitas(pasangan, foto):
    b = explain.explain_image(pasangan[1], foto, 6, "SHAP", shap_evals=64, batch_size=8)
    d = b["details"]
    assert d["base_value"] + b["map"].sum() + d["residual"] == pytest.approx(b["probability"], abs=1e-4)


@pytest.mark.parametrize("ubah", [dict(target=10), dict(target=-1), dict(target=True), dict(target=1.5), dict(method="CAM"), dict(lime_samples=1), dict(lime_samples=10**6), dict(batch_size=0)])
def test_isian_di_luar_batas_ditolak(pasangan, foto, ubah):
    k = dict(target=1, method="LIME") | ubah
    with pytest.raises(ValueError):
        explain.explain_image(pasangan[1], foto, k.pop("target"), k.pop("method"), **k)


def test_uji_hapus_membandingkan_dengan_piksel_acak(pasangan, foto):
    peta = np.linspace(-1, 1, 224 * 224, dtype="float32").reshape(224, 224)
    r = explain.uji_hapus(pasangan[1], foto, dict(map=peta, target=6))
    assert [x["fraksi"] for x in r] == [.1, .2, .3] and all(x["gain"] == pytest.approx(x["turun"] - x["turun_acak"]) for x in r)
    kurang = np.zeros((224, 224), "float32")
    kurang[:10] = 1
    assert all(x["gain"] is None for x in explain.uji_hapus(pasangan[1], foto, dict(map=kurang, target=6)))


def test_anggaran_standar_sama_dengan_penelitian():
    assert explain.ANGGARAN["Standar"] == dict(lime_samples=1000, shap_evals=500, segments=100, batch_size=16)
    assert tuple(explain.FRAKSI) == (.1, .2, .3)
