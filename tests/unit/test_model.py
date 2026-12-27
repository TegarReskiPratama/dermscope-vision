"""Arsitektur, guard, praproses, dan kontrak paket harus sama dengan notebook."""

import json

import numpy as np
import pytest
import torch
from conftest import config, derau
from PIL import Image

from core import data
from core.inference import KontrakError, load_bundle, periksa_config, prepare_image, ranking
from core.pengaturan import KELAS
from core.skin_model import SkinModel

SHA = "a" * 64


@pytest.mark.parametrize("arch, total, tahap1, tahap2, kepala, akhir", [
    ("CN", 27_827_818, 9_226, 14_298_634, "classifier", "features.7"), ("RN", 23_528_522, 20_490, 14_985_226, "fc", "layer4")])
def test_jumlah_parameter(arch, total, tahap1, tahap2, kepala, akhir):
    net = SkinModel(arch).backbone
    n = lambda *awal: sum(p.numel() for k, p in net.named_parameters() if k.startswith(awal))  # noqa: E731
    assert (n(""), n(kepala), n(kepala, akhir)) == (total, tahap1, tahap2)
    d = data.konfigurasi().set_index("tag")
    assert (d.param_total[f"{arch}-O1"], d.param_dilatih[f"{arch}-O1"], d.param_dilatih[f"{arch}-O2"]) == (total, tahap1, tahap2)


@pytest.mark.parametrize("arch", ["CN", "RN"])
def test_guard_menutup_fraksi_yang_tercatat(arch):
    m = SkinModel(arch, data.mask_guard())
    q = data.tabel("guard_proyeksi.csv").set_index("arsitektur")
    assert m.guard_pool.float().mean().item() == pytest.approx(q.fraksi_akhir[arch], abs=1e-6) and m.guarded
    assert data.mask_guard().mean() == pytest.approx(data.ringkasan()["watermark"]["luas_guard"], abs=1e-6)


@pytest.mark.parametrize("arch", ["CN", "RN"])
def test_guard_menolkan_fitur_awal(arch):
    torch.manual_seed(0)
    m, fitur = SkinModel(arch, data.mask_guard()).eval(), []
    kait = (m.backbone.features[1] if arch == "CN" else m.backbone.layer1).register_forward_pre_hook(lambda _, x: fitur.append(x[0]))
    with torch.inference_mode():
        z = m(torch.randn(1, 3, 224, 224))
    kait.remove()
    tutup = m.guard_pool[0, 0]
    assert z.shape == (1, 10) and fitur[0][0][:, tutup].abs().max() == 0 and fitur[0][0][:, ~tutup].abs().max() > 0


def test_guard_dan_arsitektur_tidak_sah_ditolak():
    with pytest.raises(ValueError):
        SkinModel("VGG")
    with pytest.raises(ValueError):
        SkinModel("CN", np.zeros((224, 224), bool))


def test_praproses_mengikuti_rumus():
    im = derau(500, 300)
    x = prepare_image(im, config("CN", SHA))
    a = np.asarray(im.resize((224, 224), Image.Resampling.BILINEAR), dtype=np.float32) / 255
    a = (a - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
    assert x.shape == (1, 3, 224, 224)
    np.testing.assert_allclose(x[0].permute(1, 2, 0).numpy(), a, atol=1e-6)


def test_peringkat_terurut_dan_berjumlah_satu():
    r = ranking(torch.tensor([0., 3, 1, 2, -1, 0, 0, 0, 0, 0]), config("CN", SHA))
    assert [q["class_id"] for q in r[:3]] == [1, 3, 2] and r[0]["label"] == KELAS[1] and sum(q["probability"] for q in r) == pytest.approx(1)
    with pytest.raises(FloatingPointError):
        ranking(torch.full((10,), float("nan")), config("CN", SHA))


@pytest.mark.parametrize("ubah, pesan", [
    (dict(classes=KELAS[::-1]), "kelas"), (dict(classes=KELAS[:9]), "kelas"), (dict(tag="CN-G2"), "Tag"), (dict(tag="CN-O1"), "Tag"), (dict(arch="RN"), "Arsitektur"), (dict(arch="VGG"), "Arsitektur"),
    (dict(size=256), "normalisasi"), (dict(mean=[.5, .5, .5]), "normalisasi"), (dict(version="UAP-1"), "protokol"), (dict(storage="INT8"), "FP32"), (dict(guarded=True), "guard"), (dict(sha256="abc"), "Checksum"),
    (dict(mode="UJI TEKNIS"), "eksperimen penuh"), (dict(mode="ImageNet"), "eksperimen penuh")])
def test_kontrak_menolak_konfigurasi_lain(ubah, pesan):
    sah = config("CN", SHA, mode="EKSPERIMEN PENUH")
    assert periksa_config(sah, "CN") == sah
    with pytest.raises(KontrakError, match=pesan):
        periksa_config(sah | ubah, "CN")


def test_kontrak_menolak_kolom_hilang_dan_folder_tertukar():
    sah = config("CN", SHA, mode="EKSPERIMEN PENUH")
    with pytest.raises(KontrakError, match="folder"):
        periksa_config(sah, "RN")
    with pytest.raises(KontrakError, match="sha256"):
        periksa_config({k: v for k, v in sah.items() if k != "sha256"}, "CN")


def test_paket_dengan_checksum_salah_tidak_dibuka(tmp_path):
    (tmp_path / "model.pt").write_bytes(b"bukan bobot")
    (tmp_path / "config.json").write_text(json.dumps(config("CN", SHA)), encoding="utf-8")
    with pytest.raises(KontrakError, match="Checksum"):
        load_bundle(tmp_path, izinkan_uji=True)
