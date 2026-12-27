"""Memeriksa kelengkapan proyek, data penelitian, penyaring foto, bobot, dan kebersihan berkas.

    python tools/verify_project.py
    python tools/verify_project.py --zip DermScope_Vision_Streamlit.zip

LULUS berarti sudah diperiksa dan cocok. BELUM berarti asetnya belum dipasang, dan aplikasi tetap berjalan tanpa aset itu.
Skrip berakhir dengan kode 1 hanya bila ada baris GAGAL.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import stat
import sys
import tempfile
import zipfile
from collections.abc import Callable
from importlib import metadata
from pathlib import Path

import numpy as np
import pandas as pd
from bantuan import AKAR, Laporan, sha256, siapkan_konsol

LULUS, GAGAL, BELUM = "LULUS", "GAGAL", "BELUM"
WAJIB = ("app.py", "requirements.txt", "README.md", ".gitignore", ".gitattributes", ".streamlit/config.toml", ".streamlit/secrets.toml.example", "core/inference.py", "core/explain.py", "core/domain_check.py",
         "ui/tema.py", "views/beranda.py", "data/public/manifest.json", "models/domain/gerbang.json", "static/js/hero.js", "static/js/ui.js", "static/brand/mark.svg", "assets/contoh/contoh.json",
         "tools/prepare_assets.py", "tools/calibrate_ood.py", "tools/evaluate_external.py", "tools/verify_project.py", "jalankan.bat", "pasang_bobot.bat", "models/README.md", "models/sumber.json",
         *(f"docs/{n}.md" for n in ("BATASAN", "CATATAN_DESAIN", "DEMO_3_MENIT", "HASIL_UJI", "PANDUAN_DEPLOY", "RINGKASAN_TEMUAN", "STATUS_FITUR", "SUMBER_DATA")), "tests")
LEWATI = {".git", ".venv", "venv", ".cache", "__pycache__", ".pytest_cache", "rilis", "hasil_eksternal", "node_modules"}
TEKS = {".py", ".md", ".toml", ".txt", ".csv", ".json", ".css", ".js", ".html", ".svg", ".yml", ".yaml", ".bat", ".example", ".ini"}
TERLARANG = {  # Berkas yang tidak boleh ikut dibagikan.
    "rahasia": re.compile(r"(^|/)(\.env(\..+)?|secrets\.toml|.*\.pem|id_rsa.*)$"), "data privat": re.compile(r"(^|/)data/private/"),
    "notebook mentah": re.compile(r"\.ipynb$"), "cache": re.compile(r"(^|/)(__pycache__|\.pytest_cache|\.cache)/|\.pyc$"), "bobot penelitian": re.compile(r"(^|/)(models/(CN|RN)|rilis)/.*\.pt$"),
}
POLA = {
    "token GitHub": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}"), "kunci privat": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "kunci AWS atau Google": re.compile(r"\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{35}\b"), "jalur komputer pribadi": re.compile(r"[A-Za-z]:\\{1,2}(Users|UAP)[^\s\"']*|/home/[a-z][\w-]*/|/Users/[A-Za-z][\w-]*/"),
    "nomor induk 15 digit": re.compile(r"(?<![\d.])20\d{13}(?!\d)"), "alamat email": re.compile(r"\b[\w.+-]+@(?:gmail|yahoo|outlook|hotmail|webmail)\.[a-z.]+\b"),
}
PYTHON = ((3, 12), (3, 13), (3, 14))
KONTROL = {"CN-O2": (.82681, .76531, .76121, .96996), "RN-O2": (.80333, .73219, .73168, .96238)}


def coba(lap: Laporan, nama: str, f: Callable[[], str]) -> None:
    try:
        lap.tambah(LULUS, nama, f())
    except Exception as e:  # noqa: BLE001 — setiap pemeriksaan harus menghasilkan satu baris
        lap.tambah(GAGAL, nama, f"{type(e).__name__}: {str(e).splitlines()[0][:110] if str(e) else ''}")


def harus(syarat: bool, pesan: str) -> None:
    if not syarat:
        raise ValueError(pesan)


def daftar_berkas(akar: Path) -> list[Path]:
    return [p for p in sorted(akar.rglob("*")) if p.is_file() and not LEWATI & set(p.relative_to(akar).parts)]


def temuan_pribadi(nama: str, isi: bytes) -> list[str]:
    """Nama pola yang ditemukan, tanpa menampilkan isinya."""
    if Path(nama).suffix.lower() not in TEKS and Path(nama).name != ".gitignore":
        return []
    teks = isi.decode("utf-8", "replace")
    return [k for k, p in POLA.items() if p.search(teks)]


# ── Pemeriksaan proyek ──────────────────────────────────────────────────────────────────────────────────────
def struktur() -> str:
    kurang = [w for w in WAJIB if not (AKAR / w).exists()]
    harus(not kurang, "tidak ada " + ", ".join(kurang))
    return f"{len(WAJIB)} berkas dan folder utama ada"


def python() -> str:
    harus(sys.version_info[:2] in PYTHON, f"memakai Python {sys.version.split()[0]}, proyek ini diuji pada " + " dan ".join(f"{a}.{b}" for a, b in PYTHON))
    return sys.version.split()[0]


def dependensi() -> str:
    """Bandingkan paket terpasang dengan baris requirements.txt yang berlaku untuk Python dan sistem operasi ini."""
    from packaging.requirements import Requirement

    beda, n = [], 0
    for b in (AKAR / "requirements.txt").read_text(encoding="utf-8").splitlines():
        if not b.strip() or b.startswith("#"):
            continue
        r = Requirement(b)
        versi = re.search(r"/\w+-([\d.]+)", r.url)[1] if r.url else next((x.version for x in r.specifier if x.operator == "=="), None)
        if versi is None or r.marker and not r.marker.evaluate():
            continue
        n += 1
        try:
            v = metadata.version(r.name)
        except metadata.PackageNotFoundError:
            v = "belum terpasang"
        if v.split("+")[0] != versi:
            beda.append(f"{r.name} {v}, seharusnya {versi}")
    harus(n > 0 and not beda, "; ".join(beda) or "requirements.txt kosong")
    return f"{n} paket sesuai requirements.txt"


def kompilasi() -> str:
    py = [p for p in daftar_berkas(AKAR) if p.suffix == ".py"]
    for p in py:
        compile(p.read_text(encoding="utf-8"), str(p.relative_to(AKAR)), "exec")
    return f"{len(py)} berkas Python"


def data_publik() -> str:
    d = AKAR / "data" / "public"
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))["berkas"]
    salah = [b["berkas"] for b in m if sha256(d / b["berkas"]) != b["sha256"]]
    harus(not salah, "checksum berubah: " + ", ".join(salah))
    return f"{len(m)} checksum cocok"


def angka_riset() -> str:
    from core.pengaturan import KELAS, TAGS

    d = AKAR / "data" / "public"
    k, m, x, c = (pd.read_csv(d / f"{n}.csv") for n in ("konfigurasi", "matriks_konfusi", "xai_ringkasan", "xai_cakupan"))
    harus(k.tag.tolist() == TAGS and set(k.n) == {3961}, "8 konfigurasi atau jumlah citra uji berbeda")
    harus(pd.read_csv(d / "kelas.csv").kelas.tolist() == KELAS, "urutan kelas berbeda")
    harus((m.groupby("tag").jumlah.sum() == 3961).all(), "jumlah matriks konfusi berbeda")
    for t, v in KONTROL.items():
        harus(np.allclose(k.set_index("tag").loc[t, ["accuracy", "balanced", "macro_f1", "top3"]].to_numpy(float), v, atol=1e-6), f"metrik {t} berbeda dari notebook")
        q = m[m.tag == t].pivot(index="aktual_id", columns="prediksi_id", values="jumlah").to_numpy()
        harus(abs(q.trace() / q.sum() - v[0]) < 1e-5, f"akurasi {t} tidak sama dengan matriks konfusinya")
    harus(len(x) == 6 and int(c.sah.sum()) == 600, "6 kombinasi XAI atau 600 peta tidak lengkap")
    return "8 konfigurasi, 10 kelas, 3.961 citra uji, 600 peta XAI"


def penyaring() -> str:
    from core import domain_check as dc
    from core.praproses import baca

    f = AKAR / "assets" / "contoh"
    contoh = json.loads((f / "contoh.json").read_text(encoding="utf-8"))
    salah = [c["berkas"] for c in contoh if dc.di_dalam_domain(baca((f / c["berkas"]).read_bytes()).masukan) != (c["cakupan"] == "dalam")]
    harus(not salah, "keputusan pada contoh berubah: " + ", ".join(salah))
    return f"checksum cocok, {len(contoh)} contoh diputuskan dengan benar"


def bobot_model(lap: Laporan) -> None:
    from core import bobot, domain_check
    from core.pengaturan import ARSITEKTUR, PILIHAN

    for a, n in ARSITEKTUR.items():
        s = bobot.status(a)
        lap.tambah(LULUS if s.siap else BELUM if s.kode == "tidak_ada" else GAGAL, f"Bobot {n}", f"{PILIHAN[a]}, {s.storage}, SHA-256 cocok" if s.siap else s.pesan)
        kal = s.siap and domain_check.kalibrasi_energi(a, s.sha256)
        lap.tambah(LULUS if kal else BELUM, f"Ambang penolakan {n}", f"skor {kal['skor']}, {kal['n_in']} foto kalibrasi" if kal else "Jalankan tools/calibrate_ood.py setelah bobot terpasang.")


def kebersihan() -> str:
    berkas = [p for p in daftar_berkas(AKAR) if not re.search(r"(^|/)(models/(CN|RN)|data/private)/|secrets\.toml$", p.relative_to(AKAR).as_posix())]
    masalah = []
    for p in berkas:
        n = p.relative_to(AKAR).as_posix()
        masalah += [f"{n} ({k})" for k, q in TERLARANG.items() if q.search(n)] + [f"{n} ({k})" for k in temuan_pribadi(n, p.read_bytes())]
        if p.stat().st_size > 100 * 2**20:
            masalah.append(f"{n} (lebih dari 100 MiB)")
    harus(not masalah, "; ".join(masalah[:4]))
    return f"{len(berkas)} berkas tanpa token, jalur komputer, atau identitas"


# ── Pemeriksaan ZIP ─────────────────────────────────────────────────────────────────────────────────────────
def periksa_zip(jalur: Path, lap: Laporan) -> None:
    def terbuka() -> str:
        with zipfile.ZipFile(jalur) as z:
            harus(z.testzip() is None, "ada isi yang rusak")
            nama = z.namelist()
            harus(len(set(n.casefold() for n in nama)) == len(nama), "ada nama ganda")
            harus(not any(n.startswith("/") or ".." in Path(n).parts or "\\" in n or stat.S_ISLNK(z.getinfo(n).external_attr >> 16) for n in nama), "ada jalur yang tidak aman")
            return f"{len(nama)} berkas, {jalur.stat().st_size / 2**20:.1f} MiB"

    def isi() -> str:
        with zipfile.ZipFile(jalur) as z:
            nama = [n for n in z.namelist() if not n.endswith("/")]
            awal = nama[0].split("/")[0] + "/"
            harus(all(n.startswith(awal) for n in nama), "isi ZIP harus berada di satu folder")
            kurang = [w for w in WAJIB if not any(n == awal + w or n.startswith(awal + w + "/") for n in nama)]
            harus(not kurang, "tidak ada " + ", ".join(kurang))
            masalah = [f"{n} ({k})" for n in nama for k, q in TERLARANG.items() if q.search(n)]
            masalah += [f"{n} ({k})" for n in nama for k in temuan_pribadi(n, z.read(n))]
            harus(not masalah, "; ".join(masalah[:4]))
            return "lengkap, tanpa bobot, foto privat, rahasia, atau cache"

    def ekstrak() -> str:
        with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(jalur) as z:
            z.extractall(td)
            akar = next(p for p in Path(td).iterdir() if p.is_dir())
            m = json.loads((akar / "data/public/manifest.json").read_text(encoding="utf-8"))["berkas"]
            harus(all(sha256(akar / "data/public" / b["berkas"]) == b["sha256"] for b in m), "checksum data berubah setelah diekstrak")
            py = list(akar.rglob("*.py"))
            for p in py:
                compile(p.read_text(encoding="utf-8"), p.name, "exec")
            return f"{len(py)} berkas Python dan {len(m)} berkas data utuh"

    for n, f in (("ZIP dapat dibuka", terbuka), ("Isi ZIP", isi), ("Hasil ekstraksi", ekstrak)):
        coba(lap, n, f)


def main(argv: list[str] | None = None) -> int:
    siapkan_konsol()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", type=Path, help="periksa paket ZIP, bukan folder ini")
    a = ap.parse_args(argv)
    lap = Laporan()
    if a.zip:
        periksa_zip(a.zip, lap)
    else:
        for n, f in (("Struktur proyek", struktur), ("Python", python), ("Dependensi", dependensi), ("Kode Python", kompilasi), ("Data publik", data_publik), ("Angka penelitian", angka_riset),
                     ("Penyaring foto", penyaring), ("Kebersihan berkas", kebersihan)):
            coba(lap, n, f)
        import contextlib

        with contextlib.redirect_stderr(io.StringIO()):
            bobot_model(lap)
    lap.cetak()
    return 1 if lap.jumlah()[GAGAL] else 0


if __name__ == "__main__":
    sys.exit(main())
