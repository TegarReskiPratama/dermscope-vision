"""Alat pengelola: pemasangan arsip, kalibrasi penolakan, dan uji eksternal."""

import csv
import hashlib
import json
import shutil
import stat
import zipfile

import calibrate_ood as kal
import evaluate_external as eks
import numpy as np
import pandas as pd
import prepare_assets as pas
import pytest
from arsip_tiruan import buat_arsip, buat_manifest, buat_run
from bantuan import sha256
from conftest import CONTOH, bersihkan_cache, derau, tulis_json
from PIL import Image

from core import bobot, domain_check
from core.pengaturan import AKAR, DATA, KELAS, PILIHAN, TAGS

KULIT = [CONTOH / f"{n}.jpg" for n in ("psoriasis", "tinea", "kutil", "moluskum")]


@pytest.fixture(scope="module")
def run_tiruan(tmp_path_factory):
    return buat_run(tmp_path_factory.mktemp("run"))


@pytest.fixture(scope="module")
def terpasang(run_tiruan, tmp_path_factory):
    """Aplikasi sementara yang asetnya dipasang dari folder run tiruan."""
    keluar = tmp_path_factory.mktemp("aplikasi")
    lap, ringkasan = pas.pasang(run_tiruan, keluar)
    return keluar, lap, ringkasan


@pytest.fixture
def model_terpasang(terpasang, monkeypatch):
    """Folder models/ dari aplikasi sementara, tanpa ambang penolakan dari uji lain."""
    akar = terpasang[0] / "models"
    monkeypatch.setenv("DERMSCOPE_MODELS", str(akar))
    monkeypatch.delenv("DERMSCOPE_IZINKAN_UJI", raising=False)
    (akar / "domain" / "ood_config.json").unlink(missing_ok=True)
    bersihkan_cache()
    yield akar
    bersihkan_cache()


def status(lap, nama: str) -> list[tuple[str, str]]:
    return [(s, k) for s, n, k in lap.baris if n == nama]


def manifest_cocok(folder) -> bool:
    return all(sha256(folder / b["berkas"]) == b["sha256"] for b in json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["berkas"])


# ── prepare_assets ──────────────────────────────────────────────────────────────────────────────────────────
def test_arsip_lengkap(run_tiruan, tmp_path, monkeypatch):
    arsip, keluar = buat_arsip(run_tiruan, tmp_path / "01_da4ec591c01c_penuh.zip"), tmp_path / "aplikasi"
    assert pas.main(["--source", str(arsip), "--out", str(keluar), "--rilis"]) == 0
    monkeypatch.setenv("DERMSCOPE_MODELS", str(keluar / "models"))
    monkeypatch.delenv("DERMSCOPE_IZINKAN_UJI", raising=False)
    bersihkan_cache()
    for a, t in PILIHAN.items():
        asal = sha256(run_tiruan / f"deployment/{a}/model.pt")
        s = bobot.status(a)
        assert s.siap and s.sha256 == asal == sha256(keluar / f"rilis/{t}.pt")
    d = pd.read_csv(keluar / "data/public/kurva_pelatihan.csv")
    epoch = pd.read_csv(DATA / "konfigurasi.csv").epoch_dijalankan.sum()
    assert set(d.asal) == {"log asli"} and len(d) == 6 * epoch and set(d.tag) == set(TAGS)
    assert manifest_cocok(keluar / "data/public") and manifest_cocok(DATA)
    assert not list(keluar.rglob("inference.py")), "Kode dari arsip tidak boleh ikut terpasang."


def test_folder_run_menghasilkan_roc_dan_kalibrasi(run_tiruan, terpasang):
    from sklearn.metrics import roc_auc_score

    keluar, lap, r = terpasang
    d = keluar / "data/public"
    assert r["probabilitas"] == 8 and r["log"] and lap.jumlah()["DITOLAK"] == 0 and manifest_cocok(d)
    roc, kalib, ring = pd.read_csv(d / "roc.csv"), pd.read_csv(d / "kalibrasi.csv"), pd.read_csv(d / "probabilitas_ringkasan.csv").set_index("tag")
    with np.load(run_tiruan / "evaluation/RN-O2_prob.npz") as z:
        y, p = z["y"], z["probs"].astype(float)
    for k in range(10):
        assert roc[(roc.tag == "RN-O2") & (roc.class_id == k)].auc.iloc[0] == pytest.approx(roc_auc_score(y == k, p[:, k]), abs=1e-5)
    assert (kalib.groupby("tag").n.sum() == 3961).all()
    acuan = pd.read_csv(DATA / "konfigurasi.csv").set_index("tag").accuracy
    assert np.allclose(ring.accuracy, acuan[ring.index], atol=1e-5)
    yakin, benar = p.max(1), p.argmax(1) == y
    bin_ = np.minimum(np.ceil(yakin * 10).astype(int), 10)
    ece = sum((bin_ == b).mean() * abs(yakin[bin_ == b].mean() - benar[bin_ == b].mean()) for b in set(bin_.tolist()))
    assert ring.ece["RN-O2"] == pytest.approx(ece, abs=1e-5)


def test_verifikasi_tidak_menulis_apa_pun(run_tiruan, tmp_path):
    assert pas.main(["--source", str(run_tiruan), "--out", str(tmp_path / "aplikasi"), "--verify-only"]) == 0
    assert not (tmp_path / "aplikasi").exists()


def test_bobot_rusak_tidak_dipasang(run_tiruan, tmp_path):
    arsip = buat_arsip(run_tiruan, tmp_path / "a.zip", balik="deployment/RN/model.pt")
    keluar = tmp_path / "aplikasi"
    assert pas.main(["--source", str(arsip), "--out", str(keluar)]) == 1
    assert (keluar / "models/CN/model.pt").is_file() and not (keluar / "models/RN").exists()


def test_bobot_ringkas_menjaga_skor(run_tiruan, tmp_path):
    keluar = tmp_path / "aplikasi"
    pas.pasang(run_tiruan, keluar, ringkas=True)
    for a in PILIHAN:
        c = json.loads((keluar / f"models/{a}/config.json").read_text(encoding="utf-8"))
        asal, baru = run_tiruan / f"deployment/{a}/model.pt", keluar / f"models/{a}/model.pt"
        assert c["storage"] == "FP16" and c["sha256_asal"] == sha256(asal) and c["sha256"] == sha256(baru) and baru.stat().st_size < .55 * asal.stat().st_size


def test_eksperimen_lain_dihentikan(run_tiruan, tmp_path):
    salinan = tmp_path / "run"
    shutil.copytree(run_tiruan, salinan, ignore=shutil.ignore_patterns("*.pt", "*.npz"))
    d = pd.read_csv(salinan / "evaluation/metrik.csv")
    d.loc[0, "accuracy"] += .01
    d.to_csv(salinan / "evaluation/metrik.csv", index=False)
    assert pas.main(["--source", str(salinan), "--out", str(tmp_path / "aplikasi")]) == 2 and not (tmp_path / "aplikasi" / "models").exists()


def test_entri_berbahaya_ditolak(run_tiruan, tmp_path):
    tautan = zipfile.ZipInfo("logs/tautan.csv")
    tautan.external_attr = (stat.S_IFLNK | 0o777) << 16
    arsip = buat_arsip(run_tiruan, tmp_path / "a.zip", bobot=False, tambah=[("../../keluar.txt", b"x"), ("C:\\Windows\\x.txt", b"x"), ("/etc/x", b"x"), (tautan, b"/etc/passwd"), ("LOGS/CN-O1.csv", b"lain")])
    lap, _ = pas.pasang(arsip, tmp_path / "dalam" / "aplikasi")
    alasan = [k for s, _, k in lap.baris if s == "DITOLAK"]
    assert sum("jalur keluar" in k for k in alasan) == 3 and sum("tautan simbolik" in k for k in alasan) == 1 and sum("nama ganda" in k for k in alasan) == 1
    assert not (tmp_path / "keluar.txt").exists() and {p.name for p in tmp_path.iterdir()} == {"a.zip", "dalam"}


def test_arsip_dengan_folder_pembungkus(run_tiruan, tmp_path):
    lap, r = pas.pasang(buat_arsip(run_tiruan, tmp_path / "a.zip", awalan="folder luar/01_da4ec591c01c/", bobot=False), tmp_path / "aplikasi")
    assert r["log"] and status(lap, "metadata/kelas.csv")[0][0] == "DITERIMA"


@pytest.mark.parametrize("siapkan", [lambda p: p.write_bytes(b"bukan zip"), lambda p: p.mkdir(), lambda p: None])
def test_sumber_tidak_dikenali(tmp_path, siapkan, capsys):
    p = tmp_path / "sumber"
    siapkan(p)
    assert pas.main(["--source", str(p), "--out", str(tmp_path / "aplikasi")]) == 2 and "Pemasangan dihentikan" in capsys.readouterr().out


# ── calibrate_ood ───────────────────────────────────────────────────────────────────────────────────────────
def _baris(n: int, peran: str, geser: float, acak, bagian: str) -> list[dict]:
    return [dict(peran=peran, sumber="folder", kelas=int(i % 10) if peran == "in" else None, bagian=bagian, gerbang=5.0, CN=acak.normal(0, 1, 10) + np.eye(10)[i % 10] * geser) for i in range(n)]


def test_ambang_hanya_dari_bagian_kalibrasi():
    r = np.random.default_rng(1)
    kalibrasi = _baris(400, "in", 9, r, "kalibrasi") + _baris(300, "out", 2, r, "kalibrasi")
    a = kal.kalibrasi(kalibrasi + _baris(200, "in", 9, r, "laporan") + _baris(200, "out", 2, r, "laporan"), "CN")
    b = kal.kalibrasi(kalibrasi + _baris(200, "in", 0, r, "laporan") + _baris(200, "out", 30, r, "laporan"), "CN")
    assert (a["ambang"], a["skor"]) == (b["ambang"], b["skor"]) and a["laporan"] != b["laporan"]
    f = domain_check.SKOR[a["skor"]]
    assert np.mean([f(x["CN"]) <= a["ambang"] for x in kalibrasi if x["peran"] == "in"]) >= .95
    assert a["laporan"]["auroc"] > .95 and a["n_in"] == 400 and domain_check.periksa_konfigurasi(
        dict(versi=domain_check.VERSI_ENERGI, kelas=KELAS, model={"CN": dict(a, sha256="s")}), "CN", "s")


def test_ketepatan_luar_menghitung_foto_berlabel_saja():
    """Tiga foto ponsel: satu benar, satu eksim yang dijawab Atopic Dermatitis, satu keliru. Foto tanpa label tidak dihitung."""
    def foto(kelas, jawab, sumber="scin", peran="in", kuat=9.):
        return dict(peran=peran, sumber=sumber, kelas=kelas, bagian="laporan", gerbang=5., CN=np.eye(10)[jawab] * kuat)

    d = kal.ketepatan_luar([foto(6, 6), foto(3, 0), foto(8, 1, kuat=.5), foto(None, 2, peran="dekat"), foto(None, 4, "body", "out")], "CN")
    assert set(d) == {"scin"} and {k: d["scin"][k] for k in ("n", "benar", "benar_rumpun", "n_eksim", "n_yakin", "benar_yakin")} == dict(n=3, benar=1, benar_rumpun=2, n_eksim=1, n_yakin=2, benar_yakin=1)
    assert d["scin"]["benar_tiga"] == 1 + sum(k in np.argsort(-np.eye(10)[j], kind="stable")[:3] for k, j in ((3, 0), (8, 1)))


def test_kalibrasi_menolak_sampel_terlalu_sedikit():
    r = np.random.default_rng(1)
    with pytest.raises(SystemExit, match="100 foto kulit"):
        kal.kalibrasi(_baris(99, "in", 9, r, "kalibrasi") + _baris(50, "out", 2, r, "kalibrasi"), "CN")


def _folder_gambar(akar, nama: str, sumber, n: int):
    """Potongan berbeda dari beberapa gambar, cukup untuk menjalankan alatnya."""
    f = akar / nama
    f.mkdir()
    r = np.random.default_rng(0)
    for i in range(n):
        im = sumber(i)
        x, y = (int(r.integers(0, max(1, s // 4))) for s in im.size)
        im.crop((x, y, im.width - x // 2, im.height - y // 2)).resize((256, 256)).save(f / f"{i:03d}.png")
    return f


def test_kalibrasi_dari_folder_pengelola(model_terpasang, tmp_path, monkeypatch, capsys):
    kulit = _folder_gambar(tmp_path, "kulit", lambda i: Image.open(KULIT[i % 4]).convert("RGB"), 16)
    lain = _folder_gambar(tmp_path, "lain", lambda i: derau(benih=i), 8)
    monkeypatch.setattr(kal, "MIN_IN", 3)
    assert kal.main(["--terima", str(kulit), "--tolak", str(lain)]) == 0
    c = json.loads((model_terpasang / "domain/ood_config.json").read_text(encoding="utf-8"))
    assert set(c["model"]) == set(PILIHAN) and "100% tidak dijamin" in capsys.readouterr().out
    for a in PILIHAN:
        assert c["model"][a]["sha256"] == sha256(model_terpasang / a / "model.pt")
        assert domain_check.kalibrasi_energi(a, c["model"][a]["sha256"]) is None, "Ambang dari kurang dari 100 foto tidak boleh dipakai aplikasi."


@pytest.fixture
def data_tiruan(tmp_path):
    """Dataset kecil beserta manifest split: tiga citra validasi dan satu citra uji untuk setiap kelas."""
    run, data, baris = tmp_path / "run", tmp_path / "data", []
    for k in range(10):
        for i, split in enumerate(["validation"] * 3 + ["test"]):
            nama = f"kelas {k}/{i}.png"
            (data / nama).parent.mkdir(parents=True, exist_ok=True)
            derau(64, 64, 100 * k + i).save(data / nama)
            isi = (data / nama).read_bytes()
            baris.append(dict(path=nama.replace("/", "\\"), sha256=hashlib.sha256(isi).hexdigest(), class_id=k, group_id=f"g{k}-{i}", split=split, phash=f"{eks.phash(Image.open(data / nama)):016x}"))
    buat_manifest(run, baris)
    return run, data, baris


def test_kalibrasi_dari_run_hanya_memakai_validasi(data_tiruan, tmp_path):
    run, data, baris = data_tiruan
    sah = {b["sha256"]: b for b in baris if b["split"] == "validation"}
    c = kal.dari_run(run, data, 2)
    sidik = [hashlib.sha256(x.isi()).hexdigest() for x in c]
    assert len(c) == 20 and all(s in sah and sah[s]["class_id"] == x.kelas for s, x in zip(sidik, c))
    arsip = tmp_path / "data.zip"
    with zipfile.ZipFile(arsip, "w") as z:
        for p in data.rglob("*.png"):
            z.write(p, p.relative_to(data).as_posix())
    assert [x.isi() for x in kal.dari_run(run, arsip, 2)] == [x.isi() for x in c]


def test_kalibrasi_dari_run_menolak_citra_yang_berubah(data_tiruan):
    run, data, _ = data_tiruan
    for p in data.rglob("*.png"):
        p.write_bytes(p.read_bytes() + b"x")
    with pytest.raises(ValueError, match="checksum"):
        kal.dari_run(run, data, 1)[0].isi()


def test_citra_uji_penelitian_tidak_dipakai_kalibrasi(data_tiruan):
    run, data, baris = data_tiruan
    larang = {b["sha256"] for b in kal.manifest_run(run) if b["split"] == "test"}
    ditolak = 0
    for c in kal.dari_folder(data, "in", larang):
        try:
            c.isi()
        except ValueError:
            ditolak += 1
    assert ditolak == 10


def test_daftar_kalibrasi_terpisah_dari_data_latih_penyaring():
    """Foto kulit, dermoskopi, dan bagian tubuh harus berasal dari bagian uji penyaring. Open Images umum tidak pernah dipakai melatihnya."""
    import sumber

    with kal.DAFTAR.open(encoding="utf-8", newline="") as f:
        baris = list(csv.DictReader(f))
    assert all(sumber.bagian(b["kelompok"]) == "test" for b in baris if b["sumber"] in ("scin", "isic", "body"))
    assert all(":b:" in b["kelompok"] for b in baris if b["sumber"] == "buatan")
    assert len({(b["sha256"] or b["kelompok"], b["kotak"]) for b in baris}) == len(baris) and {kal.bagian(b["kelompok"]) for b in baris} == {"kalibrasi", "laporan"}


# ── evaluate_external ───────────────────────────────────────────────────────────────────────────────────────
def _daftar(p, baris):
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(eks.KOLOM)
        w.writerows(baris)
    return p


def test_daftar_eksternal_melaporkan_semua_kesalahan(tmp_path):
    shutil.copy(KULIT[0], tmp_path / "a.jpg")
    baris = [["../luar.jpg", KELAS[0], "klinis", "p1", "S", "CC BY"], ["a.jpg", "Kudis", "klinis", "p1", "S", "CC BY"], ["tidak-ada.jpg", KELAS[0], "klinis", "p1", "S", "CC BY"], ["a.jpg", KELAS[0], "foto", "p1", "S", "CC BY"],
             ["a.jpg", KELAS[0], "klinis", "", "S", "CC BY"]]
    with pytest.raises(SystemExit) as e:
        eks.baca_daftar(_daftar(tmp_path / "d.csv", baris), tmp_path)
    assert all(k in str(e.value) for k in ("5 baris bermasalah", "di luar folder", "kelas tidak dikenali", "tidak ditemukan", "modalitas", "wajib diisi"))


def test_uji_eksternal_mengeluarkan_ganda_dan_tumpang_tindih(model_terpasang, tmp_path, monkeypatch, capsys):
    data, run = tmp_path / "gambar", tmp_path / "run"
    data.mkdir()
    for i, p in enumerate(KULIT):
        shutil.copy(p, data / f"{i}.jpg")
    shutil.copy(data / "0.jpg", data / "ganda.jpg")
    (data / "rusak.jpg").write_bytes(b"x" * 300)
    asal = Image.open(KULIT[3]).convert("RGB")
    buat_manifest(run, [dict(path="x", sha256=sha256(KULIT[2]), class_id=9, group_id="a", split="train", phash="0" * 16),
                        dict(path="y", sha256="0" * 64, class_id=9, group_id="b", split="train", phash=f"{eks.phash(asal.resize((asal.width // 2, asal.height // 2))):016x}")])
    kelas = [KELAS[6], KELAS[8], KELAS[9], KELAS[9]]
    baris = [[f"{i}.jpg", kelas[i], "klinis", f"p{i}", "Uji", "CC BY"] for i in range(4)] + [["ganda.jpg", kelas[0], "klinis", "p0", "Uji", "CC BY"], ["rusak.jpg", kelas[0], "klinis", "p9", "Uji", "CC BY"]]
    salinan = tmp_path / "aplikasi"
    shutil.copytree(DATA, salinan / "data/public")
    monkeypatch.setattr(eks, "AKAR", salinan)
    assert eks.main(["--data", str(data), "--csv", str(_daftar(tmp_path / "d.csv", baris)), "--run", str(run), "--out", str(tmp_path / "hasil"), "--tampilkan"]) == 0
    r = json.loads((salinan / "data/public" / eks.RINGKASAN).read_text(encoding="utf-8"))
    assert r["n"] == 2 and all(k in r["catatan"] for k in ("1 berkas ganda", "1 sama dengan data penelitian", "1 mirip dengan data penelitian", "1 tidak dapat dibaca", "sudah diperiksa"))
    assert set(r["model"]) == set(PILIHAN.values()) and r["model"]["CN-O2"]["cakupan"] is None and "belum dikalibrasi" in capsys.readouterr().out
    assert manifest_cocok(salinan / "data/public") and manifest_cocok(DATA)
    with (tmp_path / "hasil/prediksi.csv").open(encoding="utf-8-sig") as f:
        assert [b["berkas"] for b in csv.DictReader(f)] == ["0.jpg", "1.jpg"]


def test_metrik_eksternal_sama_dengan_sklearn():
    from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, top_k_accuracy_score

    r = np.random.default_rng(3)
    y, p = r.integers(0, 10, 400), r.dirichlet(np.ones(10) * .3, 400)
    h = eks.ukuran(y, p, list(range(10)))
    assert h["accuracy"] == pytest.approx(accuracy_score(y, p.argmax(1))) and h["balanced"] == pytest.approx(balanced_accuracy_score(y, p.argmax(1)))
    assert h["macro_f1"] == pytest.approx(f1_score(y, p.argmax(1), average="macro")) and h["top3"] == pytest.approx(top_k_accuracy_score(y, p, k=3))


def test_interval_mengambil_ulang_per_kelompok():
    benar = np.repeat([1, 0], 50)
    per_citra, per_pasien = eks.interval(benar, np.arange(100)), eks.interval(benar, np.repeat(np.arange(4), 25))
    assert per_pasien[1] - per_pasien[0] > 2 * (per_citra[1] - per_citra[0])


def test_mengukur_tanpa_bobot_memberi_petunjuk(tanpa_bobot, tmp_path, capsys):
    assert kal.main(["--data-terbuka"]) == 2 and eks.main(["--data", str(tmp_path), "--csv", str(tmp_path / "x.csv")]) == 2
    assert capsys.readouterr().out.count("prepare_assets") == 2


def test_paket_uji_teknis_tidak_dapat_dikalibrasi(salinan_bobot, capsys):
    assert kal.main(["--data-terbuka"]) == 2 and "eksperimen penuh" in capsys.readouterr().out


def test_folder_models_proyek_tidak_berubah():
    """Semua uji di atas bekerja di folder sementara, jadi folder proyek tidak pernah memuat paket fixture."""
    for p in (AKAR / "models").glob("*/config.json"):
        c = json.loads(p.read_text(encoding="utf-8"))
        assert c["mode"] == "EKSPERIMEN PENUH" and c["training"] != "fixture", p
