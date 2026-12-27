"""Bobot hasil pelatihan. Dilewati bila belum terpasang, dan tidak pernah memulai unduhan 200 MB dari Release."""

import importlib.util

import numpy as np
import pytest
from conftest import AKAR, bersihkan_cache, contoh

from core import bobot, explain
from core.analisis import analisis_berkas
from core.inference import predict_image
from core.pengaturan import KELAS, PESAN_TOLAK
from core.praproses import baca

DUA = ("CN", "RN")
# Jawaban urutan pertama CN-O2 dan RN-O2 pada contoh dermoskopi, termasuk melanoma yang luput dari CN-O2.
JAWABAN = {"nevus.jpg": (4, 4), "keratosis.jpg": (2, 2), "bcc.jpg": (1, 1), "melanoma.jpg": (2, 5)}


@pytest.fixture(autouse=True)
def asli(monkeypatch):
    if not all((AKAR / "models" / a / "model.pt").is_file() for a in DUA):
        pytest.skip("Bobot hasil pelatihan belum terpasang di models/.")
    monkeypatch.delenv("DERMSCOPE_MODELS", raising=False)
    monkeypatch.delenv("DERMSCOPE_IZINKAN_UJI", raising=False)
    monkeypatch.setattr(bobot, "_unduh", lambda *a: pytest.fail("Pengujian tidak boleh mengunduh bobot."))
    bobot._periksa.clear()
    yield
    bersihkan_cache()


@pytest.fixture(scope="module")
def notebook():
    spek = importlib.util.spec_from_file_location("inference_notebook", AKAR / "tests" / "acuan" / "inference_notebook.py")
    m = importlib.util.module_from_spec(spek)
    spek.loader.exec_module(m)
    return m


@pytest.mark.parametrize("arch", DUA)
def test_prediksi_dan_grad_cam_sama_dengan_kode_notebook(notebook, arch):
    asal, app = notebook.load_bundle(AKAR / "models" / arch), bobot.muat(arch)
    for n in JAWABAN:
        im = baca(contoh(n)).masukan
        a, b = notebook.predict_image(im, asal), predict_image(im, app)
        assert [r["class_id"] for r in a][:3] == [r["class_id"] for r in b][:3]
        np.testing.assert_allclose([r["probability"] for r in a], [r["probability"] for r in b], atol=1e-5)
        x, y = notebook.explain_image(asal, im, a[0]["class_id"], "Grad-CAM++"), explain.explain_image(app, im, a[0]["class_id"], "Grad-CAM++")
        np.testing.assert_allclose(x["map"], y["map"], rtol=1e-3, atol=1e-3 * max(x["map"].max(), 1e-6))


@pytest.mark.parametrize("nama", JAWABAN)
def test_contoh_dermoskopi_mendapat_jawaban_yang_tercatat(nama):
    h = analisis_berkas(contoh(nama), DUA)
    assert h.status == "diterima" and not h.uji and h.diterima == list(DUA)
    assert tuple(h.model[a].peringkat[0]["class_id"] for a in DUA) == JAWABAN[nama]


@pytest.mark.parametrize("nama", ["kucing.jpg", "grafik.png"])
def test_gambar_asing_tetap_ditolak(nama):
    h = analisis_berkas(contoh(nama), DUA)
    assert (h.status, h.pesan, h.model) == ("ditolak", PESAN_TOLAK, {})


def test_foto_ponsel_tidak_gagal_secara_teknis():
    """Jawabannya boleh keliru, tetapi setiap foto kulit harus mendapat peringkat atau pesan penolakan."""
    for n in ("psoriasis.jpg", "eksim-1.jpg", "eksim-2.jpg", "tinea.jpg", "kutil.jpg", "moluskum.jpg"):
        h = analisis_berkas(contoh(n), DUA)
        assert h.status == "diterima" and all(m.status in ("diterima", "abstain") for m in h.model.values())
        for m in h.model.values():
            assert (m.peringkat is None) == (m.status == "abstain") and (m.peringkat is None or {r["label"] for r in m.peringkat} == set(KELAS))
