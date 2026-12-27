"""Format angka Indonesia, pengukuran dengan benda acuan, dan jurnal bercak."""

import datetime as dt
import json

import pytest
from conftest import derau

from core import jurnal, ukur
from core.format import angka, detik, gabung, persen, pp, selang, ukuran, wilson


@pytest.mark.parametrize("nilai, desimal, tanda, teks", [
    (26412, 0, False, "26.412"), (.76121, 4, False, "0,7612"), (-3.9, 3, True, "−3,900"), (2.348, 3, True, "+2,348"), (-.0001, 2, True, "0,00"), (0, 1, True, "0,0"),
    (1234567.891, 2, False, "1.234.567,89"), (None, 2, False, "NA"), (float("nan"), 0, True, "NA")])
def test_angka(nilai, desimal, tanda, teks):
    assert angka(nilai, desimal, tanda) == teks


def test_interval_wilson():
    a, b = wilson(12, 156)
    assert (round(a, 3), round(b, 3)) == (.045, .130)
    assert wilson(0, 20)[0] == 0 and wilson(20, 20)[1] == 1 and wilson(0, 20)[1] > .1


def test_titik_yang_berimpit_tetap_terlihat():
    from ui import grafik

    f = grafik.berpasangan([dict(nama="sama", CN=.61, RN=.61), dict(nama="beda", CN=.077, RN=.128)], "Akurasi")
    t = {x.name: x for x in f.data if x.name}
    assert list(t["ResNet50"].y) == ["beda", "sama"] and list(t["ResNet50"].marker.size) == [14, 24] and list(t["ConvNeXt-Tiny"].marker.size) == [14, 14]
    assert t["ResNet50"].textposition[1] != t["ConvNeXt-Tiny"].textposition[1] and t["ResNet50"].marker.opacity == 1


def test_format_lain():
    assert persen(.82681) == "82,68%" and persen(None) == "NA" and pp(-1.5) == "−1,50 pp"
    assert selang(1.072, 3.625, 3, True) == "[+1,072; +3,625]" and selang(None, 1) == "NA"
    assert detik(.012) == "12,0 ms" and detik(3.884) == "3,88 detik"
    assert ukuran(12 * 2**20) == "12 MiB" and ukuran(1536) == "2 KiB"
    assert gabung(["a"]) == "a" and gabung(["a", "b"]) == "a dan b" and gabung("abc") == "a, b, dan c"


def test_ukur_persegi_dengan_koin():
    t = dict(acuan=[[0, 0], [241, 0]], garis=[[0, 0], [30, 40]], area=[[0, 0], [100, 0], [100, 50], [0, 50]])
    r = ukur.ringkas(t, 24.1)
    assert r["skala"] == pytest.approx(.1) and r["garis"][0]["mm"] == pytest.approx(5)
    a = r["area"]
    assert (a["luas_mm2"], a["keliling_mm"], a["diameter_mm"]) == pytest.approx((50, 30, 11.1803), abs=1e-3) and a["pusat"] == (50, 25)


def test_ukur_tanpa_acuan_tidak_mengarang_milimeter():
    r = ukur.ringkas(dict(garis=[[0, 0], [3, 4]], area=[[0, 0], [1, 0], [0, 1]]), 24.1)
    assert r["skala"] is None and r["garis"][0]["px"] == 5 and r["garis"][0]["mm"] is None and r["area"]["luas_mm2"] is None
    with pytest.raises(ValueError):
        ukur.skala(0, 10)


def test_jurnal_ekspor_impor_dengan_dan_tanpa_foto():
    c = jurnal.buat("  Lengan   kiri ", dt.date(2026, 1, 5), "agak gatal", derau(1200, 900), dict(panjang_mm=6.2), [dict(model="CN-O2", kelas="Eczema", skor=.5)])
    assert c.bercak == "Lengan kiri" and max(c.gambar.size) == 900
    polos, lengkap = jurnal.ekspor([c], False), jurnal.ekspor([c], True)
    assert json.loads(polos)["catatan"][0]["foto"] is None and len(lengkap) > 10 * len(polos)
    b = jurnal.impor(lengkap)[0]
    assert (b.bercak, b.tanggal, b.catatan, b.ukuran, b.hasil) == (c.bercak, c.tanggal, c.catatan, c.ukuran, c.hasil) and b.gambar.size == c.gambar.size and b.id != c.id


@pytest.mark.parametrize("isi", [b"", b"bukan json", b"[]", b"{}", b'{"versi":"lain","catatan":[]}', b"\xff\xfe", b'{"versi":"dermscope-jurnal-1","catatan":[{"bercak":"x"}]}',
                                 b'{"versi":"dermscope-jurnal-1","catatan":[{"bercak":"x","tanggal":"2026-01-01","foto":"@@@"}]}', b"[" * 100000])
def test_jurnal_menolak_berkas_rusak(isi):
    with pytest.raises(ValueError):
        jurnal.impor(isi)


def test_jurnal_membuang_isian_yang_tidak_dikenal():
    d = dict(versi=jurnal.VERSI, catatan=[dict(bercak="<b>x</b>", tanggal="2026-01-01", ukuran=dict(panjang_mm=-1, luas_mm2="9", keliling_mm=12), hasil=[dict(model="XX", kelas="Kanker", skor=2), dict(model="RN-O2", kelas="Melanoma", skor=.4)])])
    c = jurnal.impor(json.dumps(d).encode())[0]
    assert c.ukuran == dict(keliling_mm=12.0) and c.hasil == [dict(model="RN-O2", kelas="Melanoma", skor=.4)]


def test_jurnal_dibatasi_enam_puluh_catatan():
    d = dict(versi=jurnal.VERSI, catatan=[dict(bercak="a", tanggal="2026-01-01")] * 61)
    with pytest.raises(ValueError, match="60"):
        jurnal.impor(json.dumps(d).encode())


def test_jurnal_urut_tanggal_per_bercak():
    c = [jurnal.buat(n, dt.date(2026, 1, h)) for n, h in (("A", 9), ("B", 2), ("A", 1))]
    assert {n: [x.tanggal.day for x in v] for n, v in jurnal.kelompok(c).items()} == {"A": [1, 9], "B": [2]}


def test_jurnal_mewajibkan_nama_bercak():
    with pytest.raises(ValueError, match="nama"):
        jurnal.buat("   ", dt.date(2026, 1, 1))
