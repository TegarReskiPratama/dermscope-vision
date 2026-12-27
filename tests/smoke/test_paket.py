"""Paket sebagai satu kesatuan: dapat dijalankan, utuh, dan bersih."""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time

import pytest
import requests

from core.pengaturan import AKAR, ARSITEKTUR, DATA, PILIHAN


def _baca(jalur: str) -> str:
    return (AKAR / jalur).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    """`python -m streamlit run app.py` pada port kosong, tanpa bobot."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    log = tmp_path_factory.mktemp("log") / "server.txt"
    env = {k: v for k, v in os.environ.items() if not k.startswith("DERMSCOPE_")} | {"DERMSCOPE_MODELS": str(log.parent / "models")}
    with log.open("wb") as f:
        p = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true", "--server.address", "127.0.0.1", "--server.port", str(port)], cwd=AKAR, env=env, stdout=f, stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                try:
                    if requests.get(f"http://127.0.0.1:{port}/_stcore/health", timeout=2).text == "ok":
                        break
                except requests.ConnectionError:
                    time.sleep(.25)
            else:
                pytest.fail("Server tidak siap dalam 30 detik.\n" + log.read_text(errors="replace")[-800:])
            yield f"http://127.0.0.1:{port}"
        finally:
            p.terminate()
            p.wait(10)


@pytest.mark.lambat
@pytest.mark.parametrize("jalur", ["", "satu-foto", "app/static/js/hero.js", "app/static/js/ui.js", "app/static/fonts/PlusJakartaSans.woff2", "app/static/fonts/JetBrainsMono.woff2"])
def test_server_menyajikan_halaman_dan_berkas_statis(server, jalur):
    r = requests.get(f"{server}/{jalur}", timeout=10)
    assert r.status_code == 200 and len(r.content) > 500
    if jalur.endswith(".js"):
        assert r.content == (AKAR / jalur.removeprefix("app/")).read_bytes()


def test_pemeriksa_proyek_tidak_menemukan_kegagalan(capsys):
    import verify_project

    kode = verify_project.main([])
    assert kode == 0, capsys.readouterr().out


def test_semua_versi_dipin():
    baris = [b.split("#")[0].strip() for b in _baca("requirements.txt").splitlines()]
    longgar = [b for b in baris if b and not re.search(r"==| @ https://download\.pytorch\.org/", b)]
    assert longgar == ["requests>=2.32"]


@pytest.mark.parametrize("python", ["3.12", "3.13", "3.14"])
@pytest.mark.parametrize("sistem", [("linux", "x86_64"), ("linux", "aarch64"), ("win32", "AMD64"), ("darwin", "arm64")])
def test_setiap_lingkungan_mendapat_satu_versi_per_paket(python, sistem):
    """Streamlit Community Cloud dapat memilih Python terbaru, jadi pilihan versinya harus lengkap dan tidak bertabrakan."""
    from packaging.requirements import Requirement

    env = dict(python_version=python, sys_platform=sistem[0], platform_machine=sistem[1])
    baris = [Requirement(b) for b in _baca("requirements.txt").splitlines() if b and not b.startswith("#")]
    dipakai = [r for r in baris if r.marker is None or r.marker.evaluate(env)]
    nama = [r.name for r in dipakai]
    assert sorted(nama) == sorted({r.name for r in baris}), "Ada paket yang hilang atau tercatat dua kali"
    assert all(f"-cp{python.replace('.', '')}-" in r.url for r in dipakai if r.url)


def test_git_mengabaikan_bobot_dan_rahasia(tmp_path):
    git = shutil.which("git")
    if not git:
        pytest.skip("git tidak terpasang")
    subprocess.run([git, "init", "-q", str(tmp_path)], check=True)
    shutil.copy(AKAR / ".gitignore", tmp_path)
    diabaikan = ["models/CN/model.pt", "models/RN/model.pt", "rilis/CN-O2.pt", ".streamlit/secrets.toml", ".env", ".cache/x.pt", "data/private/a.jpg", "hasil_eksternal/prediksi.csv", "UAP.ipynb", ".venv/x"]
    disimpan = ["models/sumber.json", "models/CN/config.json", "models/CN/berkas.json", "models/domain/ood_config.json", "models/domain/fitur_mobilenet_v3_small.pt", "data/public/roc.csv", ".streamlit/config.toml", ".streamlit/secrets.toml.example"]
    r = subprocess.run([git, "-C", str(tmp_path), "check-ignore", "--no-index", *diabaikan, *disimpan], capture_output=True, text=True)
    assert r.stdout.split() == diabaikan


def test_contoh_rahasia_tidak_berisi_nilai_asli():
    import tomllib

    c = tomllib.loads(_baca(".streamlit/secrets.toml.example"))
    assert c == {"bobot": {"repo": "nama-akun/nama-repositori", "tag": "bobot-v1", "CN": "CN-O2.pt", "RN": "RN-O2.pt"}}


def test_asal_bobot_bawaan_hanya_menyebut_release():
    """models/sumber.json dibaca siapa pun yang membuka repositori, jadi tidak boleh memuat token atau alamat bebas."""
    c = json.loads(_baca("models/sumber.json"))
    assert set(c) == {"repo", "tag", "CN", "RN", "arsip"} and re.fullmatch(r"[\w.-]+/[\w.-]+", c["repo"])
    assert all(re.fullmatch(r"[\w.-]+", c[k]) for k in ("tag", "CN", "RN", "arsip"))


def test_config_dan_ambang_menunjuk_bobot_yang_sama():
    """Sidik di config.json, berkas.json, dan ambang penolakan harus sama. Bila tidak, bobot yang diunduh tidak dapat dipakai."""
    from core.bobot import BATAS_UNDUH
    from core.domain_check import periksa_konfigurasi

    kal = json.loads(_baca("models/domain/ood_config.json"))
    for a in ARSITEKTUR:
        c, b = (json.loads(_baca(f"models/{a}/{n}.json")) for n in ("config", "berkas"))
        assert c["sha256"] == b["sha256"] and c["tag"] == b["tag"] == PILIHAN[a] and 0 < b["byte"] <= BATAS_UNDUH
        assert periksa_konfigurasi(kal, a, c["sha256"])["laporan"]["luar"].keys() == {"isic", "scin"}


def test_galat_teknis_tidak_ditampilkan_ke_pengunjung():
    import tomllib

    c = tomllib.loads(_baca(".streamlit/config.toml"))
    assert c["client"]["showErrorDetails"] == "none" and c["server"]["enableStaticServing"] and not c["browser"]["gatherUsageStats"]


def test_halaman_tidak_memuat_sumber_daya_dari_luar():
    """Huruf, skrip, dan gambar disajikan dari proyek sendiri, sehingga kunjungan tidak tercatat di layanan lain."""
    pola = re.compile(r"""(?:src|href)=["']https?://[^"']+\.(?:js|css|woff2?|png|jpe?g|svg)|@import|url\(["']?https?://""")
    berkas = [p for d in ("ui", "views", "static/js", ".streamlit") for p in (AKAR / d).rglob("*") if p.suffix in (".py", ".css", ".js", ".toml")]
    assert len(berkas) > 40 and not [p.name for p in berkas if pola.search(p.read_text(encoding="utf-8"))]


def test_kode_tidak_menjalankan_isi_dari_pengunjung():
    """Tidak ada eval, exec, pickle, os.system, atau torch.load tanpa weights_only di kode aplikasi."""
    pola = re.compile(r"(?<![\w.])(?:eval|exec)\(|\bpickle\b|os\.system|shell=True|allow_pickle=True")
    for d in ("core", "ui", "views"):
        for p in (AKAR / d).rglob("*.py"):
            s = p.read_text(encoding="utf-8")
            assert not pola.search(s), p.name
            assert s.count("torch.load(") == len(re.findall(r"torch\.load\([^\n]*weights_only=True", s)), p.name


def test_setiap_berkas_data_tercatat_di_manifest():
    m = {b["berkas"]: b for b in json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))["berkas"]}
    assert {p.name for p in DATA.iterdir()} - {"manifest.json"} == set(m)
    assert all(b.get("judul") and b.get("jenis") for b in m.values())


def test_lisensi_pihak_ketiga_disertakan():
    nama = {p.name for p in (AKAR / "docs/lisensi").iterdir()}
    assert {"JetBrainsMono-OFL.txt", "PlusJakartaSans-OFL.txt", "threejs-MIT.txt"} <= nama
    contoh = json.loads(_baca("assets/contoh/contoh.json"))
    teks = _baca("assets/contoh/LISENSI.md")
    assert all(c["berkas"] in teks for c in contoh)


def test_tautan_di_dokumen_menunjuk_ke_berkas_yang_ada():
    """Tautan relatif di setiap dokumen Markdown. Tautan yang putus membuat panduan tidak dapat diikuti."""
    putus = []
    for md in [p for p in AKAR.rglob("*.md") if not {".venv", "node_modules", ".cache"} & set(p.relative_to(AKAR).parts)]:
        for tujuan in re.findall(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)", md.read_text(encoding="utf-8")):
            if not (md.parent / tujuan.split("#")[0]).exists():
                putus.append(f"{md.relative_to(AKAR)}: {tujuan}")
    assert not putus, putus


def test_berkas_windows_memakai_akhir_baris_windows():
    for n in ("jalankan.bat", "pasang_bobot.bat"):
        isi = (AKAR / n).read_bytes()
        assert isi.isascii() and isi.count(b"\n") == isi.count(b"\r\n") > 10, n
