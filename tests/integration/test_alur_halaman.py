"""Alur nyata lewat halaman aplikasi: persetujuan, unggah, analisis, penjelasan, riwayat, dan penghapusan."""

import pytest
from conftest import contoh, sah, teks
from PIL import Image

from core.analisis import Hasil
from core.pengaturan import KELAS, PERINGATAN, PESAN_BELUM_VALID, PESAN_TOLAK
from core.praproses import Citra
from core.sesi import ISI_SESI


def pilih_awal(at):
    """AppTest tidak mengenal format_func pada selectbox, jadi pilihan bawaannya dinyatakan lewat label yang tampil."""
    for s in at.selectbox:
        if s.value is not None:
            s.set_value(s.options[s.proto.default])
    return at


def unggah(at, slug: str, kunci: str, isi):
    sah(at.checkbox(key=f"setuju_{slug}").check().run())
    return sah(at.file_uploader(key=kunci).set_value(isi).run())


def satu(buka, nama="psoriasis.jpg", isi=None):
    at = unggah(sah(buka("satu-foto")), "satu_foto", "unggah_satu_0", (nama, isi or contoh(nama), "image/jpeg"))
    return at


def test_unggahan_terkunci_sebelum_persetujuan(buka, dengan_bobot):
    at = sah(buka("satu-foto"))
    assert at.file_uploader(key="unggah_satu_0").disabled and "memori sesi" in teks(at)
    assert not sah(at.checkbox(key="setuju_satu_foto").check().run()).file_uploader(key="unggah_satu_0").disabled


def test_satu_foto_sampai_hasil(buka, dengan_bobot):
    at = satu(buka)
    assert "riwayat" not in at.session_state or not at.session_state["riwayat"], "Analisis tidak boleh berjalan sebelum tombol ditekan."
    sah(at.button(key="mulai_satu_foto").click().run())
    h = at.session_state["riwayat"][0]
    t = teks(at)
    assert h.status == "diterima" and h.model["CN"].peringkat[0]["label"] in t and h.model["RN"].peringkat[0]["label"] in t
    assert "UJI TEKNIS" in t and PERINGATAN in t and len(at.get("plotly_chart")) == 1


def test_perubahan_pilihan_menahan_hasil_lama(buka, dengan_bobot):
    at = satu(buka)
    sah(at.button(key="mulai_satu_foto").click().run())
    kelas = at.session_state["riwayat"][0].model["CN"].peringkat[0]["label"]
    sah(at.segmented_control(key="model_satu_foto").set_value("ResNet50").run())
    assert "sudah berubah" in teks(at) and f"<h3>{kelas}</h3>" not in teks(at)
    sah(at.button(key="mulai_satu_foto").click().run())
    assert list(at.session_state["riwayat"][-1].model) == ["RN"]


LUAR = "nama ini sering keliru"


def test_ketepatan_luar_tampil_di_dekat_nama_kelas(buka, luar_terukur):
    at = satu(buka)
    sah(at.button(key="mulai_satu_foto").click().run())
    t = teks(at)
    assert LUAR in t and "10,0% untuk ConvNeXt-Tiny dan 16,0% untuk ResNet50" in t
    at = satu(buka, "kucing.jpg")
    sah(at.button(key="mulai_satu_foto").click().run())
    assert PESAN_TOLAK in teks(at) and LUAR not in teks(at)


def test_ketepatan_luar_tampil_pada_banyak_foto(buka, luar_terukur):
    for nama, tampil in ((("psoriasis.jpg", "tinea.jpg"), True), (("kucing.jpg", "grafik.png"), False)):
        at = unggah(sah(buka("banyak-foto")), "banyak", "unggah_banyak_0", [(n, contoh(n), "image/jpeg") for n in nama])
        sah(at.button(key="mulai_banyak").click().run())
        assert (LUAR in teks(at)) == tampil


def test_ketepatan_luar_tidak_dikarang_sebelum_diukur(buka, dengan_bobot):
    at = satu(buka)
    sah(at.button(key="mulai_satu_foto").click().run())
    assert LUAR not in teks(at) and "belum dilakukan" in teks(sah(buka("uji-eksternal"))).lower()


@pytest.mark.parametrize("slug, kalimat", [("uji-eksternal", "Pemeriksaan awal pada 90 foto dari sumber lain"), ("keterbatasan", "Sering keliru pada foto ponsel"), ("temuan", "Pada 50 foto ponsel dari luar dataset")])
def test_halaman_riset_memuat_ketepatan_luar(buka, luar_terukur, slug, kalimat):
    t = teks(sah(buka(slug)))
    assert kalimat in t and "belum diuji pada data eksternal" not in t


@pytest.mark.parametrize("nama", ["kucing.jpg", "grafik.png"])
def test_gambar_luar_cakupan_hanya_menampilkan_penolakan(buka, dengan_bobot, nama):
    at = satu(buka, nama)
    sah(at.button(key="mulai_satu_foto").click().run())
    t = teks(at)
    assert PESAN_TOLAK in t and not any(k in t for k in KELAS) and not at.get("plotly_chart") and "Jelaskan prediksi" not in t


def test_berkas_rusak_tidak_memunculkan_tombol_analisis(buka, dengan_bobot):
    at = satu(buka, "foto.jpg", b"ini bukan foto")
    assert "tidak dapat dibaca" in at.error[0].value and "mulai_satu_foto" not in [b.key for b in at.button]


def test_tanpa_bobot_menjelaskan_yang_kurang(buka, tanpa_bobot):
    at = satu(buka)
    sah(at.button(key="mulai_satu_foto").click().run())
    t = teks(at)
    assert at.session_state["riwayat"][0].status == "tanpa_bobot" and "bobot belum dipasang" in t and not any(f"<h3>{k}</h3>" in t for k in KELAS)


def test_banyak_foto_campuran(buka, dengan_bobot):
    isi = [(n, contoh(n), "image/jpeg") for n in ("psoriasis.jpg", "kucing.jpg", "tinea.jpg")] + [("rusak.jpg", b"x" * 50, "image/jpeg")]
    at = unggah(sah(buka("banyak-foto")), "banyak", "unggah_banyak_0", isi)
    sah(at.button(key="mulai_banyak").click().run())
    assert [h.status for h in at.session_state["riwayat"]] == ["diterima", "ditolak", "diterima", "berkas"]
    assert "2 diterima, 1 tidak diketahui, dan 1 perlu tindakan" in teks(at)
    sah(at.segmented_control(key="saring_banyak").set_value("Tidak diketahui").run())
    assert len([b for b in at.button if str(b.key).startswith("rinci_")]) == 1


@pytest.mark.parametrize("jumlah, pesan", [(1, "paling sedikit 2"), (11, "paling banyak 10")])
def test_jumlah_foto_dibatasi(buka, dengan_bobot, jumlah, pesan):
    at = unggah(sah(buka("banyak-foto")), "banyak", "unggah_banyak_0", [(f"{i}.jpg", contoh("kutil.jpg"), "image/jpeg") for i in range(jumlah)])
    assert pesan in at.warning[0].value and at.button(key="mulai_banyak").disabled


def test_kamera(buka, dengan_bobot):
    at = sah(buka("kamera"))
    assert not at.get("camera_input") and at.toggle(key="kamera_nyala_0").disabled
    sah(at.checkbox(key="setuju_kamera").check().run())
    sah(at.toggle(key="kamera_nyala_0").set_value(True).run())
    sah(at.get("camera_input")[0].set_value(("camera.jpg", contoh("moluskum.jpg"), "image/jpeg")).run())
    sah(at.button(key="mulai_kamera").click().run())
    assert at.session_state["riwayat"][0].sumber == "kamera"


def test_penjelasan_grad_cam_dua_model(buka, dengan_bobot):
    at = satu(buka)
    sah(at.button(key="mulai_satu_foto").click().run())
    b = pilih_awal(sah(buka("penjelasan-prediksi", riwayat=at.session_state["riwayat"], terpilih=at.session_state["terpilih"])))
    sah(b.button(key="buat_xai").click().run())
    peta = b.session_state["peta"]
    assert {(k[1], k[2]) for k in peta} == {("CN", "Grad-CAM++"), ("RN", "Grad-CAM++")} and all(v["map"].shape == (224, 224) for v in peta.values())
    sah(pilih_awal(b).run())
    assert b.button(key="buat_xai").disabled


def test_penjelasan_tidak_tersedia_untuk_foto_yang_ditolak(buka, dengan_bobot):
    at = satu(buka, "kucing.jpg")
    sah(at.button(key="mulai_satu_foto").click().run())
    b = sah(buka("penjelasan-prediksi", riwayat=at.session_state["riwayat"], terpilih=at.session_state["terpilih"]))
    assert "Belum ada foto yang diterima" in teks(b) and "buat_xai" not in [x.key for x in b.button]


def _memuat_foto(v, dalam=0) -> bool:
    if isinstance(v, (Citra, Hasil, Image.Image, bytes, bytearray)) or type(v).__name__ in ("UploadedFile", "ndarray"):
        return True
    if dalam > 4:
        return False
    if isinstance(v, dict):
        return any(_memuat_foto(x, dalam + 1) for x in v.values())
    return isinstance(v, (list, tuple, set)) and any(_memuat_foto(x, dalam + 1) for x in v)


def test_hapus_satu_lalu_hapus_semua(buka, dengan_bobot):
    at = satu(buka)
    for _ in range(2):
        sah(at.button(key="mulai_satu_foto").click().run())
    r = sah(buka("riwayat", **{k: at.session_state[k] for k in ("riwayat", "terpilih", "foto_aktif", "bacaan")}))
    id_ = r.session_state["riwayat"][0].id
    sah(r.button(key=f"r_hapus_{id_}").click().run())
    assert len(r.session_state["riwayat"]) == 1 and id_ not in [h.id for h in r.session_state["riwayat"]]
    sah(r.button(key="hapus_semua").click().run())
    sah(r.button(key="ya_hapus").click().run())
    sisa = r.session_state.to_dict()
    assert not any(_memuat_foto(v) for v in sisa.values()) and not any(sisa.get(k) for k in ISI_SESI) and sisa["versi_widget"] == 1
    assert "Belum ada hasil" in teks(r)


def test_dua_pengunjung_tidak_berbagi_hasil(buka, dengan_bobot):
    a = satu(buka)
    sah(a.button(key="mulai_satu_foto").click().run())
    b = sah(buka("riwayat"))
    assert len(a.session_state["riwayat"]) == 1 and not b.session_state["riwayat"]


def test_kegagalan_satu_metode_tidak_menghapus_metode_lain(buka, dengan_bobot, monkeypatch):
    from core import explain

    at = satu(buka)
    sah(at.button(key="mulai_satu_foto").click().run())
    asli = explain.explain_image
    monkeypatch.setattr(explain, "explain_image", lambda model, rgb, target, m, **k: asli(model, rgb, target, m, **k) if m != "LIME" else (_ for _ in ()).throw(MemoryError()))
    b = pilih_awal(sah(buka("penjelasan-prediksi", riwayat=at.session_state["riwayat"], terpilih=at.session_state["terpilih"], xai_metode=["Grad-CAM++", "LIME"])))
    sah(b.button(key="buat_xai").click().run())
    assert {k[2] for k in b.session_state["peta"]} == {"Grad-CAM++"} and sum("LIME" in w.value for w in b.warning) == 2


# ── Mode demonstrasi terbatas ───────────────────────────────────────────────────────────────────────────────
@pytest.fixture
def contoh_riset(tmp_path, monkeypatch, salinan_bobot):
    """Contoh berlabel milik pengelola, pada aplikasi yang ambang penolakannya belum dikalibrasi."""
    from core import demo

    (salinan_bobot / "domain" / "ood_config.json").unlink()
    f = tmp_path / "contoh"
    f.mkdir()
    (f / "a.jpg").write_bytes(contoh("psoriasis.jpg"))
    (tmp_path / "luar.jpg").write_bytes(contoh("tinea.jpg"))
    (f / "daftar.csv").write_text("berkas,class_id,izin\na.jpg,6,dicatat pengelola\na.jpg,6,\na.jpg,12,ada\n../luar.jpg,8,ada\nhilang.jpg,1,ada\n", encoding="utf-8")
    monkeypatch.setattr(demo, "FOLDER", f)
    monkeypatch.delenv("DERMSCOPE_DEMO", raising=False)
    return f


def test_mode_demonstrasi_mati_secara_bawaan(buka, contoh_riset):
    at = sah(buka("satu-foto"))
    assert "Contoh riset" not in at.segmented_control(key="asal_foto").options


def test_mode_demonstrasi_hanya_untuk_contoh_berlabel(buka, contoh_riset, monkeypatch):
    from core import demo

    monkeypatch.setenv("DERMSCOPE_DEMO", "1")
    assert [(d["jalur"].name, d["class_id"]) for d in demo.daftar()] == [("a.jpg", 6)]
    at = sah(buka("satu-foto", asal_foto="Contoh riset"))
    assert "Mode demonstrasi terbatas" in teks(at)
    sah(at.button(key="mulai_riset").click().run())
    assert at.session_state["riwayat"][0].status == "diterima" and len(at.get("plotly_chart")) == 1


def test_foto_bebas_ditahan_sebelum_kalibrasi(buka, contoh_riset, monkeypatch):
    monkeypatch.setenv("DERMSCOPE_DEMO", "1")
    at = satu(buka)
    sah(at.button(key="mulai_satu_foto").click().run())
    t = teks(at)
    assert PESAN_BELUM_VALID in t and not at.get("plotly_chart") and not any(f"<h3>{k}</h3>" in t for k in KELAS)
