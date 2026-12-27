"""Angka penelitian di data/public harus sama dengan notebook, konsisten satu sama lain, dan tidak berubah."""

import json

import numpy as np
import pandas as pd
import pytest

from core import data, narasi
from core.pengaturan import ARSITEKTUR, DATA, KELAS, METODE, PILIHAN, SINGKAT, TAGS

R = data.ringkasan()


def test_checksum_setiap_berkas_cocok_dengan_manifest():
    hasil = data.periksa_integritas()
    assert len(hasil) == 30 and all(hasil.values())
    assert set(hasil) | {"manifest.json"} == {p.name for p in DATA.iterdir()}


def test_identitas_run():
    assert (R["run"], R["protokol"], R["seed"], R["split"], R["kunci_test"]) == ("01_da4ec591c01c", "UAP-2.2-final-1", 42, "6b1cffbe5870", "0833054ea924")


def test_sepuluh_kelas_dan_urutannya():
    k = data.kelas()
    assert list(k.class_id) == list(range(10)) and list(k.kelas) == KELAS and list(k.singkat) == SINGKAT


def test_jumlah_citra_per_bagian():
    k = data.kelas()
    assert (k.arsip.sum(), k.lolos.sum(), k.train.sum(), k.validasi.sum(), k.test.sum()) == (27153, 26412, 18489, 3962, 3961)
    assert (k.train + k.validasi + k.test == k.lolos).all() and (k.arsip - k.lolos == k.dikeluarkan).all()
    assert R["duplikat_eksak"] + R["konflik_label"] == 741 == k.dikeluarkan.sum()


def test_tidak_ada_irisan_antar_bagian():
    assert data.tabel("irisan_split.csv")[["image_id", "sha256", "group_id"]].to_numpy().sum() == 0


def test_bobot_loss_dari_jumlah_data_latih():
    k = data.kelas()
    np.testing.assert_allclose(k.bobot_ce, 18489 / (10 * k.train), atol=5e-4)


def test_delapan_konfigurasi_dan_empat_garis_keturunan():
    d = data.konfigurasi().set_index("tag")
    assert sorted(d.index) == sorted(TAGS) and (d.n == 3961).all()
    turunan = {t: d.induk[t] for t in TAGS if t.endswith("2")}
    assert turunan == {t: t[:-1] + "1" for t in turunan} and len(turunan) == 4


@pytest.mark.parametrize("tag", TAGS)
def test_matriks_konfusi_menghasilkan_metrik_yang_tercetak(tag):
    m, d = data.matriks(tag), data.model(tag)
    benar, aktual, tebak = np.diag(m), m.sum(1), m.sum(0)
    assert m.sum() == 3961 and list(aktual) == list(data.kelas().test)
    recall, precision = benar / aktual, np.divide(benar, tebak, out=np.zeros(10), where=tebak > 0)
    f1 = np.divide(2 * precision * recall, precision + recall, out=np.zeros(10), where=precision + recall > 0)
    np.testing.assert_allclose([benar.sum() / 3961, recall.mean(), precision.mean(), f1.mean(), (f1 * aktual).sum() / 3961],
                               [d.accuracy, d.balanced, d.macro_precision, d.macro_f1, d.weighted_f1], atol=6e-5)
    q = data.per_kelas(tag)
    np.testing.assert_allclose(q[["precision", "recall", "f1"]].to_numpy(), np.c_[precision, recall, f1], atol=1e-6)


def test_metrik_utama_model_pilihan():
    c, r = data.model("CN-O2"), data.model("RN-O2")
    np.testing.assert_allclose([c.accuracy, c.balanced, c.macro_f1, c.top3], [.82681, .76531, .76121, .96996], atol=5e-6)
    np.testing.assert_allclose([r.accuracy, r.balanced, r.macro_f1, r.top3], [.80333, .73219, .73168, .96238], atol=5e-6)
    assert data.konfigurasi().sort_values("f1_validasi").groupby("arsitektur").tail(1).tag.isin(PILIHAN.values()).all()


def test_kontras_bertanda_dan_interval_searah():
    k = data.kontras("RN-O2", "CN-O2")
    np.testing.assert_allclose([k["acc"], k["acc_lo"], k["acc_hi"], k["f1"], k["f1_lo"], k["f1_hi"]], [2.348, 1.072, 3.625, 2.954, 1.188, 4.619], atol=6e-4)
    b = data.kontras("CN-O2", "RN-O2")
    assert b["acc"] == -k["acc"] and (b["acc_lo"], b["acc_hi"]) == (-k["acc_hi"], -k["acc_lo"]) and b["f1_lo"] <= b["f1"] <= b["f1_hi"]
    d, m = data.tabel("kontras.csv"), data.konfigurasi().set_index("tag")
    np.testing.assert_allclose(d.delta_acc_pp, [(m.accuracy[b] - m.accuracy[a]) * 100 for a, b in zip(d.A, d.B)], atol=2e-2)
    assert ((d.acc_lo <= d.delta_acc_pp) & (d.delta_acc_pp <= d.acc_hi) & (d.f1_lo <= d.delta_f1_pp) & (d.delta_f1_pp <= d.f1_hi)).all()


def test_enam_kombinasi_xai_dan_enam_ratus_peta():
    x, c = data.xai(), data.tabel("xai_cakupan.csv")
    assert {(t, m) for t, m in zip(x.tag, x.metode)} == {(t, m) for t in PILIHAN.values() for m in METODE}
    assert c.sah.sum() == 600 and c.gagal.sum() == 0 and len(data.tabel("xai_subset.csv")) == 20
    assert data.pemenang_xai("gain") == {t: "LIME" for t in PILIHAN.values()}
    assert data.pemenang_xai("detik", terbesar=False) == {t: "Grad-CAM++" for t in PILIHAN.values()}


def test_rerata_gain_sama_dengan_rerata_fraksi():
    f, x = data.tabel("xai_fraksi.csv"), data.xai().set_index(["tag", "metode"])
    for (t, m), q in f.groupby(["tag", "metode"]):
        assert abs(q.gain.mean() - x.gain[(t, m)]) < .01, (t, m)


def test_na_tetap_na():
    w = R["watermark"]
    assert w["precision"] is None and w["recall"] is None and w["iou"] is None and w["label_jelas"] == 0
    from core.format import angka
    assert angka(w["precision"], 3) == "NA" and angka(float("nan")) == "NA"


def test_epoch_terbaik_ada_pada_kurva():
    k, d = data.tabel("kurva_pelatihan.csv"), data.konfigurasi().set_index("tag")
    assert d.epoch_dijalankan.sum() == 123
    for t in TAGS:
        v = k[(k.tag == t) & (k.metrik == "macro_f1") & (k.bagian == "validasi")].set_index("epoch").nilai
        assert len(v) == d.epoch_dijalankan[t] and abs(v[d.epoch_terbaik[t]] - d.f1_validasi[t]) < 5e-4 and v.max() - v[d.epoch_terbaik[t]] < 6e-3


def test_narasi_mengikuti_data():
    assert narasi.model_terbaik() and "ConvNeXt-Tiny" in narasi.model_terbaik() and "82,68%" in narasi.model_terbaik()
    assert "+2,348" in narasi.selisih_model() and "LIME" in narasi.xai_terbaik()
    assert set(narasi.unggul()) and data.kelas_menang() == 10


def test_data_publik_tanpa_identitas_atau_jalur_lokal():
    for p in DATA.iterdir():
        t = p.read_text(encoding="utf-8-sig")
        for terlarang in (":\\", "/home/", "C:/", "D:/", "2023103", "@gmail"):
            assert terlarang not in t, (p.name, terlarang)


def test_setiap_berkas_mencatat_asal_sel_dan_jenis():
    for b in data.manifest()["berkas"]:
        assert b["sel"] and b["jenis"] and len(b["sha256"]) == 64, b["berkas"]


def test_tanya_jawab_lengkap():
    t = json.loads((DATA / "tanya_jawab.json").read_text(encoding="utf-8"))
    assert len(t) == 10


def test_semua_tabel_terbaca():
    for p in DATA.glob("*.csv"):
        assert len(pd.read_csv(p)) > 0, p.name
    assert set(ARSITEKTUR) == {"CN", "RN"}
