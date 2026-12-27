"""Menguji CN-O2 dan RN-O2 pada dataset berlabel dari sumber lain, tanpa mengubah checkpoint atau ambang.

    python tools/evaluate_external.py --data "<folder gambar>" --csv daftar.csv
    python tools/evaluate_external.py --data "<folder gambar>" --csv daftar.csv --run "<folder run>" --tampilkan

Kolom CSV: berkas, kelas, modalitas, kelompok, sumber, lisensi. Templatnya dapat diunduh di halaman Uji eksternal. Hasil per
citra ditulis ke folder hasil_eksternal dan tidak masuk Git. --tampilkan hanya menaruh ringkasannya di aplikasi. Dengan
--run, citra yang sama atau mirip dengan data penelitian dikeluarkan lebih dahulu.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from bantuan import AKAR, perbarui_manifest, siapkan_konsol, tulis, tulis_json

from core.eksternal import KOLOM, MODALITAS, RINGKASAN
from core.pengaturan import KELAS, PILIHAN, folder_model

BOOTSTRAP, SEED, RADIUS_PHASH = 2000, 42, 4


def baca_daftar(p: Path, data: Path) -> list[dict]:
    """Periksa skema dan jalur. Semua kesalahan dikumpulkan supaya dapat diperbaiki sekaligus."""
    with p.open(encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        kurang = [k for k in KOLOM if k not in (r.fieldnames or [])]
        if kurang:
            raise SystemExit("Kolom CSV belum lengkap: " + ", ".join(kurang))
        baris = [{k: (b[k] or "").strip() for k in KOLOM} for b in r]
    if not baris:
        raise SystemExit("CSV tidak berisi baris data.")
    salah, akar = [], data.resolve()
    for i, b in enumerate(baris, 2):
        jalur = (data / b["berkas"].replace("\\", "/")).resolve()
        masalah = ("kelas tidak dikenali" if b["kelas"] not in KELAS else "modalitas harus klinis atau dermoskopi" if b["modalitas"] not in MODALITAS
                   else "kelompok, sumber, dan lisensi wajib diisi" if not (b["kelompok"] and b["sumber"] and b["lisensi"])
                   else "jalur di luar folder data" if not jalur.is_relative_to(akar) else "berkas tidak ditemukan" if not jalur.is_file() else "")
        if masalah:
            salah.append(f"  baris {i}: {masalah}")
        b["jalur"], b["y"] = jalur, KELAS.index(b["kelas"]) if b["kelas"] in KELAS else -1
    if salah:
        raise SystemExit(f"{len(salah)} baris bermasalah.\n" + "\n".join(salah[:15]))
    return baris


def phash(im) -> int:
    """pHash 64 bit dengan langkah yang sama seperti ImageHash, yang dipakai notebook."""
    from PIL import Image
    from scipy.fftpack import dct

    a = np.asarray(im.convert("L").resize((32, 32), Image.Resampling.LANCZOS), dtype=float)
    d = dct(dct(a, axis=0), axis=1)[:8, :8]
    return int("".join("1" if x else "0" for x in (d > np.median(d)).ravel()), 2)


def tumpang_tindih(run: Path) -> tuple[set[str], np.ndarray]:
    p = run / "splits" / "manifest.csv"
    if not p.is_file():
        raise SystemExit("Folder run tidak memuat splits/manifest.csv.")
    with p.open(encoding="utf-8-sig", newline="") as f:
        baris = list(csv.DictReader(f))
    return {b["sha256"] for b in baris}, np.array([int(b["phash"], 16) for b in baris], dtype=np.uint64)


def ukuran(y: np.ndarray, p: np.ndarray, kelas: list[int]) -> dict:
    """Metrik pada kelas yang ada di data. Prediksi tetap boleh jatuh ke 10 kelas."""
    g = p.argmax(1)
    recall = [float((g[y == k] == k).mean()) for k in kelas]
    f1 = [2 * int(((g == k) & (y == k)).sum()) / max(1, int((g == k).sum() + (y == k).sum())) for k in kelas]
    tiga = np.argsort(-p, axis=1, kind="stable")[:, :3]
    return dict(accuracy=float((g == y).mean()), balanced=float(np.mean(recall)), macro_f1=float(np.mean(f1)), top3=float((tiga == y[:, None]).any(1).mean()))


def interval(benar: np.ndarray, kelompok: np.ndarray) -> tuple[float, float]:
    """Interval 95% akurasi dengan mengambil ulang kelompok pasien atau lesi, bukan citra satu per satu."""
    _, id_ = np.unique(kelompok, return_inverse=True)
    n = id_.max() + 1
    jumlah, total = np.bincount(id_, benar, n), np.bincount(id_, minlength=n)
    acak = np.random.default_rng(SEED)
    s = [jumlah[i].sum() / total[i].sum() for i in (acak.integers(0, n, n) for _ in range(BOOTSTRAP))]
    return tuple(float(v) for v in np.percentile(s, [2.5, 97.5]))


def jalankan(baris: list[dict], arsitektur: list[str], run: Path | None) -> tuple[list[dict], Counter]:
    """Prediksi per citra dengan praproses aplikasi. Citra rusak, ganda, atau tumpang tindih dikeluarkan dan dihitung."""
    from core import domain_check as dc
    from core.inference import load_bundle, logits_image
    from core.praproses import BerkasDitolak, baca

    model = {a: load_bundle(folder_model() / a) for a in arsitektur}
    kal = {a: dc.kalibrasi_energi(a, m[1]["sha256"]) for a, m in model.items()}
    sha_latih, ph_latih = tumpang_tindih(run) if run else (set(), None)
    hasil, keluar, terlihat = [], Counter(), set()
    for n, b in enumerate(baris, 1):
        isi = b["jalur"].read_bytes()
        sidik = hashlib.sha256(isi).hexdigest()
        try:
            c = baca(isi)
        except BerkasDitolak:
            keluar["tidak dapat dibaca"] += 1
            continue
        if sidik in terlihat:
            keluar["berkas ganda"] += 1
        elif sidik in sha_latih:
            keluar["sama dengan data penelitian"] += 1
        elif ph_latih is not None and int(np.bitwise_count(ph_latih ^ np.uint64(phash(c.pratinjau))).min()) <= RADIUS_PHASH:
            keluar["mirip dengan data penelitian"] += 1
        else:
            terlihat.add(sidik)
            gerbang = dc.di_dalam_domain(c.masukan)
            h = {k: b[k] for k in KOLOM} | {"y": b["y"], "gerbang": gerbang}
            for a, m in model.items():
                z = logits_image(c.masukan, m)
                h[a] = z.softmax(0).numpy()
                h[f"lolos_{a}"] = None if kal[a] is None else bool(gerbang and dc.terima_energi(z.numpy(), kal[a]))
            hasil.append(h)
        if n % 100 == 0 or n == len(baris):
            print(f"  {n} dari {len(baris)} citra", flush=True)
    return hasil, keluar


def ringkas(hasil: list[dict], arsitektur: list[str], catatan: str) -> dict:
    y, kelompok = np.array([h["y"] for h in hasil]), np.array([h["sumber"] + "/" + h["kelompok"] for h in hasil])
    kelas = sorted(set(y.tolist()))
    model = {}
    for a in arsitektur:
        p = np.stack([h[a] for h in hasil])
        benar = p.argmax(1) == y
        lo, hi = interval(benar, kelompok)
        lolos = np.array([h[f"lolos_{a}"] is True for h in hasil])
        ada = hasil[0][f"lolos_{a}"] is not None
        model[PILIHAN[a]] = {k: round(v, 5) for k, v in ukuran(y, p, kelas).items()} | dict(
            acc_lo=round(lo, 5), acc_hi=round(hi, 5), cakupan=round(float(lolos.mean()), 5) if ada else None, accuracy_lolos=round(float(benar[lolos].mean()), 5) if ada and lolos.any() else None,
            recall={KELAS[k]: round(float(benar[y == k].mean()), 5) for k in kelas},
            per_modalitas={m: dict(n=int(q.sum()), accuracy=round(float(benar[q].mean()), 5)) for m in MODALITAS if (q := np.array([h["modalitas"] == m for h in hasil])).any()})
    return dict(n=len(hasil), kelompok=len(set(kelompok.tolist())), nama=", ".join(sorted({h["sumber"] for h in hasil})), lisensi=", ".join(sorted({h["lisensi"] for h in hasil})),
                kelas=[KELAS[k] for k in kelas], jumlah_kelas={KELAS[k]: int((y == k).sum()) for k in kelas}, tanggal=dt.date.today().isoformat(), catatan=catatan, model=model)


def main(argv: list[str] | None = None) -> int:
    siapkan_konsol()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True, help="folder gambar")
    ap.add_argument("--csv", type=Path, required=True, help="daftar citra sesuai templat")
    ap.add_argument("--run", type=Path, help="folder run asli, untuk memeriksa tumpang tindih dengan data penelitian")
    ap.add_argument("--out", type=Path, default=AKAR / "hasil_eksternal", help="folder hasil per citra")
    ap.add_argument("--tampilkan", action="store_true", help="taruh ringkasan agregat di halaman Uji eksternal")
    a = ap.parse_args(argv)
    arsitektur = [x for x in PILIHAN if (folder_model() / x / "model.pt").is_file()]
    if not arsitektur:
        print("Bobot belum terpasang. Jalankan tools/prepare_assets.py lebih dahulu.")
        return 2
    baris = baca_daftar(a.csv, a.data)
    print(f"Menguji {', '.join(PILIHAN[x] for x in arsitektur)} pada {len(baris)} citra")
    hasil, keluar = jalankan(baris, arsitektur, a.run)
    if not hasil:
        print("Tidak ada citra yang dapat diuji.")
        return 1
    catatan = (f"{sum(keluar.values())} citra dikeluarkan ({', '.join(f'{v} {k}' for k, v in keluar.items())}). " if keluar else "") + (
        "Tumpang tindih dengan data penelitian sudah diperiksa." if a.run else "Tumpang tindih dengan data penelitian belum diperiksa.")
    r = ringkas(hasil, arsitektur, catatan)
    a.out.mkdir(parents=True, exist_ok=True)
    with (a.out / "prediksi.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([*KOLOM, "lolos_penyaring", *(f"{PILIHAN[x]}_{k}" for x in arsitektur for k in ("prediksi", "skor", "diterima"))])
        for h in hasil:
            w.writerow([*(h[k] for k in KOLOM), h["gerbang"], *(v for x in arsitektur for v in (KELAS[int(h[x].argmax())], f"{h[x].max():.5f}", h[f"lolos_{x}"]))])
    tulis_json(a.out / RINGKASAN, r)
    for t, m in r["model"].items():
        print(f"{t}: akurasi {m['accuracy']:.4f} [{m['acc_lo']:.4f}, {m['acc_hi']:.4f}], balanced {m['balanced']:.4f}, macro-F1 {m['macro_f1']:.4f}, top-3 {m['top3']:.4f}, "
              + (f"lolos penyaring {m['cakupan']:.4f}" if m["cakupan"] is not None else "ambang penolakan belum dikalibrasi"))
    print(catatan)
    print(f"Hasil per citra ada di {a.out.name}/prediksi.csv")
    if a.tampilkan:
        publik = AKAR / "data" / "public"
        tulis(publik / RINGKASAN, json.dumps(r, ensure_ascii=False, indent=1).encode("utf-8"))
        perbarui_manifest(publik, RINGKASAN, jenis="uji eksternal", satuan="proporsi 0–1", judul="Ringkasan uji eksternal", sel=[])
        print("Ringkasannya sekarang tampil di halaman Uji eksternal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
