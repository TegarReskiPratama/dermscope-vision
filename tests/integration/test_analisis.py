"""Alur analisis lengkap dengan paket fixture: satu foto, banyak foto, penolakan, dan kegagalan teknis."""

import json
from io import BytesIO

import numpy as np
import pytest
from conftest import ambang, berkas, contoh, derau, tulis_json
from PIL import Image

from core import analisis, bobot, domain_check, ekspor
from core.analisis import analisis_banyak, analisis_berkas, analisis_citra
from core.pengaturan import KELAS, PESAN_BELUM_VALID, PESAN_TOLAK
from core.praproses import baca

DUA = ("CN", "RN")


def tanpa_bocor(h) -> None:
    """Hasil yang tidak diterima tidak boleh memuat kelas atau skor di mana pun."""
    assert h.status != "diterima" and not h.diterima
    for m in h.model.values():
        assert m.peringkat is None and m.detik is None
    teks = " ".join([h.pesan, h.alasan, *(m.pesan for m in h.model.values())]) + ekspor.csv_teks(ekspor.baris_hasil([h])).decode()
    assert not any(k in teks for k in KELAS) and "%" not in teks


def test_satu_foto_kedua_model(dengan_bobot):
    h = analisis_berkas(contoh("psoriasis.jpg"), DUA)
    assert h.status == "diterima" and h.lengkap and h.uji and h.diterima == ["CN", "RN"]
    for m in h.model.values():
        assert sorted(r["class_id"] for r in m.peringkat) == list(range(10))
        assert sum(r["probability"] for r in m.peringkat) == pytest.approx(1, abs=1e-5) and m.detik > 0 and len(m.peringkat) == 10
        assert [r["probability"] for r in m.peringkat] == sorted((r["probability"] for r in m.peringkat), reverse=True)


def test_satu_model_saja(dengan_bobot):
    h = analisis_berkas(contoh("tinea.jpg"), ["RN"])
    assert h.status == "diterima" and list(h.model) == ["RN"] and h.lengkap


def test_hasil_sama_bila_diulang(dengan_bobot):
    a, b = (analisis_berkas(contoh("kutil.jpg"), ["CN"]).model["CN"].peringkat for _ in range(2))
    assert a == b


@pytest.mark.parametrize("nama", ["kucing.jpg", "grafik.png"])
def test_gambar_luar_cakupan_memblokir_kedua_model(dengan_bobot, monkeypatch, nama):
    monkeypatch.setattr(bobot, "muat", lambda a: pytest.fail("Model tidak boleh dijalankan untuk gambar yang ditolak penyaring."))
    h = analisis_berkas(contoh(nama), DUA)
    assert (h.status, h.pesan, h.model) == ("ditolak", PESAN_TOLAK, {})
    tanpa_bocor(h)


def test_kedua_model_abstain(salinan_bobot):
    sidik = {a: json.loads((salinan_bobot / a / "config.json").read_text())["sha256"] for a in DUA}
    tulis_json(salinan_bobot / "domain" / "ood_config.json", ambang(sidik, nilai=-1e6))
    h = analisis_berkas(contoh("psoriasis.jpg"), DUA)
    assert h.status == "ditolak" and h.pesan == PESAN_TOLAK and {m.pesan for m in h.model.values()} == {PESAN_TOLAK}
    tanpa_bocor(h)


def test_satu_model_abstain_tidak_menghapus_model_lain(salinan_bobot):
    sidik = {a: json.loads((salinan_bobot / a / "config.json").read_text())["sha256"] for a in DUA}
    c = ambang(sidik)
    c["model"]["RN"]["ambang"] = -1e6
    tulis_json(salinan_bobot / "domain" / "ood_config.json", c)
    h = analisis_berkas(contoh("psoriasis.jpg"), DUA)
    assert h.status == "diterima" and h.diterima == ["CN"] and not h.lengkap and h.model["RN"].status == "abstain" and h.model["RN"].peringkat is None
    r = ekspor.baris_hasil([h])
    assert r[0]["kelas_1"] in KELAS and r[1]["kelas_1"] == "" and r[1]["skor_1"] == ""


@pytest.mark.parametrize("cara", ["hilang", "hash lain", "sampel sedikit"])
def test_tanpa_kalibrasi_hasil_ditahan(salinan_bobot, cara):
    p = salinan_bobot / "domain" / "ood_config.json"
    if cara == "hilang":
        p.unlink()
    else:
        c = json.loads(p.read_text())
        for m in c["model"].values():
            m |= dict(sha256="0" * 64) if cara == "hash lain" else dict(n_in=20)
        tulis_json(p, c)
    h = analisis_berkas(contoh("psoriasis.jpg"), DUA)
    assert h.status == "belum_valid" and h.pesan == PESAN_BELUM_VALID and {m.pesan for m in h.model.values()} == {PESAN_BELUM_VALID}
    tanpa_bocor(h)


def test_tanpa_bobot_tetap_memeriksa_dan_menolak(tanpa_bobot):
    kulit, kucing = analisis_berkas(contoh("psoriasis.jpg"), DUA), analisis_berkas(contoh("kucing.jpg"), DUA)
    assert kulit.status == "tanpa_bobot" and kucing.status == "ditolak"
    tanpa_bocor(kulit), tanpa_bocor(kucing)


def test_kegagalan_teknis_bukan_penolakan(dengan_bobot, monkeypatch):
    monkeypatch.setattr(bobot, "muat", lambda a: (_ for _ in ()).throw(RuntimeError("/rahasia/jalur")))
    h = analisis_berkas(contoh("psoriasis.jpg"), DUA)
    assert h.status == "gagal" and PESAN_TOLAK not in (h.pesan, h.alasan) and "/rahasia" not in h.alasan + "".join(m.pesan for m in h.model.values())
    tanpa_bocor(h)


def test_satu_model_gagal_model_lain_tetap_memberi_hasil(dengan_bobot, monkeypatch):
    asli = bobot.muat
    monkeypatch.setattr(bobot, "muat", lambda a: asli(a) if a == "CN" else (_ for _ in ()).throw(MemoryError()))
    h = analisis_berkas(contoh("psoriasis.jpg"), DUA)
    assert h.status == "diterima" and h.model["RN"].status == "gagal" and not h.lengkap


def test_penyaring_gagal_menahan_hasil(dengan_bobot, monkeypatch):
    monkeypatch.setattr(domain_check, "di_dalam_domain", lambda _: (_ for _ in ()).throw(OSError("x")))
    h = analisis_berkas(contoh("psoriasis.jpg"), DUA)
    assert h.status == "gagal"
    tanpa_bocor(h)


def test_foto_polos_atau_gelap_dibedakan_dari_penolakan(dengan_bobot):
    h = analisis_berkas(berkas(Image.new("RGB", (400, 400), (4, 4, 4))), DUA)
    assert h.status == "mutu" and h.pesan != PESAN_TOLAK
    tanpa_bocor(h)


def test_batch_campuran(dengan_bobot):
    langkah = []
    isi = [contoh("psoriasis.jpg"), b"rusak", contoh("kucing.jpg"), contoh("psoriasis.jpg"), b"", contoh("moluskum.jpg")]
    h = analisis_banyak(isi, DUA, lambda i, n, x: langkah.append((i, n, x.status)))
    assert [x.status for x in h] == ["diterima", "berkas", "ditolak", "diterima", "berkas", h[5].status] and langkah[-1][:2] == (6, 6)
    assert "Foto 1" in h[3].catatan and len({x.id for x in h}) == 6
    for x in h[1:3]:
        tanpa_bocor(x)


def test_contoh_riset_berlabel_tidak_melewati_penyaring(salinan_bobot, monkeypatch):
    (salinan_bobot / "domain" / "ood_config.json").unlink()
    monkeypatch.setattr(domain_check, "di_dalam_domain", lambda _: pytest.fail("Penyaring tidak dipakai untuk contoh berlabel."))
    h = analisis_citra(baca(contoh("psoriasis.jpg")), DUA, sumber="riset", contoh=True)
    assert h.status == "diterima" and h.contoh


def test_pilihan_model_kosong_ditolak():
    with pytest.raises(ValueError):
        analisis_citra(baca(berkas(derau())), [])


def test_riwayat_memperkecil_pratinjau_tanpa_mengubah_masukan(dengan_bobot):
    besar = Image.open(BytesIO(contoh("psoriasis.jpg"))).resize((1500, 1500))
    h = analisis_berkas(berkas(besar, "JPEG"), ["CN"])
    r = analisis.ringkas_citra(h)
    assert max(r.citra.pratinjau.size) == 640 and np.array_equal(np.asarray(r.citra.masukan), np.asarray(h.citra.masukan))
