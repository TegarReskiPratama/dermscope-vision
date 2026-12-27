"""Kalimat hasil yang disusun dari lapisan data, sehingga angka tidak pernah diketik ulang di halaman."""

from __future__ import annotations

from core import data, domain_check
from core.format import angka, gabung, persen, pp, selang
from core.pengaturan import ARSITEKTUR, PILIHAN

A, B = PILIHAN["CN"], PILIHAN["RN"]


def nama(tag: str) -> str:
    return f"{ARSITEKTUR[tag[:2]]} ({tag})"


def unggul() -> dict:
    """Ringkasan perbandingan dua checkpoint pilihan. Selisih positif berarti ConvNeXt-Tiny lebih tinggi."""
    a, b, k = data.model(A), data.model(B), data.kontras(B, A)
    menang = "CN" if a.macro_f1 > b.macro_f1 else "RN"
    return dict(a=a, b=b, k=k, menang=menang, model=ARSITEKTUR[menang], kelas=data.kelas_menang())


def model_terbaik() -> str:
    u = unggul()
    return (f"{u['model']} dengan partial fine-tuning memberi hasil terbaik. Pada {angka(u['a'].n)} citra uji yang sama, akurasinya {persen(u['a'].accuracy)} "
            f"dibanding {persen(u['b'].accuracy)} pada ResNet50, dengan macro-F1 {angka(u['a'].macro_f1, 4)} dibanding {angka(u['b'].macro_f1, 4)}.")


def selisih_model() -> str:
    k = unggul()["k"]
    return (f"Selisih akurasinya {pp(k['acc'], 3)} dengan interval kepercayaan 95% {selang(k['acc_lo'], k['acc_hi'], 3, True)}, dan selisih macro-F1 {pp(k['f1'], 3)} "
            f"dengan interval {selang(k['f1_lo'], k['f1_hi'], 3, True)}. Kedua interval tidak memuat nol.")


def xai_ringkas() -> dict:
    """Metode dengan fidelity, kecepatan, dan stabilitas kecerahan tertinggi pada tiap checkpoint."""
    f, w, s = data.pemenang_xai("gain"), data.pemenang_xai("detik", False), data.pemenang_xai("rho_kecerahan")
    lama = data.pemenang_xai("detik")
    return dict(fidelity=f, cepat=w, stabil=s, lama=lama, sama=len(set(f.values())) == 1)


def xai_terbaik() -> str:
    r, d = xai_ringkas(), data.xai().set_index(["tag", "metode"])
    m = r["fidelity"][A]
    return (f"{m} paling setia menunjukkan piksel yang memengaruhi prediksi. Fidelity gain-nya {angka(d.gain[A, m], 3, True)} pada ConvNeXt-Tiny dan {angka(d.gain[B, m], 3, True)} pada ResNet50. "
            f"{r['cepat'][A]} paling cepat, sekitar {angka(d.detik[A, r['cepat'][A]], 3)} detik per peta, dan paling tahan terhadap perubahan kecerahan kecil.")


def dampak_tahap(arch: str) -> dict:
    return data.kontras(f"{arch}-O1", f"{arch}-O2")


def daftar_salah(tag: str, n: int = 3) -> str:
    d = data.salah_terbanyak(tag, n)
    return gabung(f"{r.aktual} → {r.prediksi} ({r.jumlah} kasus)" for r in d.itertuples())


def luar() -> dict[str, dict] | None:
    """Ketepatan kedua model pada dermoskopi dan foto ponsel dari luar dataset, atau None bila salah satunya belum diukur."""
    d = domain_check.ketepatan_luar()
    return d if set(d) == {"isic", "scin"} else None


def kalimat_ponsel(d: dict[str, dict]) -> str:
    a, b = d["scin"]["CN"], d["scin"]["RN"]
    return (f"Pada {angka(a['n'])} foto ponsel dari luar dataset, kelas di urutan pertama hanya benar {persen(a['benar'] / a['n'], 1)} untuk {ARSITEKTUR['CN']} "
            f"dan {persen(b['benar'] / b['n'], 1)} untuk {ARSITEKTUR['RN']}.")


def kalimat_dermoskopi(d: dict[str, dict]) -> str:
    a, b = d["isic"]["CN"], d["isic"]["RN"]
    x, y = persen(a["benar"] / a["n"], 1), persen(b["benar"] / b["n"], 1)
    return f"Pada {angka(a['n'])} citra dermoskopi dari sumber lain, ketepatannya {x if x == y else f'{x} dan {y}'}."
