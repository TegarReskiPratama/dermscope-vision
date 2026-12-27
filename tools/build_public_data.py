"""Menyusun data/public/ dari notebook UAP yang sudah dijalankan penuh.

Skrip ini hanya membaca keluaran yang tersimpan di notebook. Tidak ada sel yang
dijalankan ulang dan tidak ada angka yang ditebak. Tabel HTML dibaca langsung,
sedangkan dua jenis figur (matriks konfusi dan kurva pelatihan) memakai berkas
transkripsi di tools/transkripsi/ yang diperiksa ulang terhadap tabel notebook.

Contoh
    python tools/build_public_data.py --notebook "UAP_Klasifikasi_....ipynb"
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import io
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TRANSKRIPSI = ROOT / "tools" / "transkripsi"

TAGS = ["CN-O1", "CN-O2", "CN-G1", "CN-G2", "RN-O1", "RN-O2", "RN-G1", "RN-G2"]
SINGKAT = ["Atopic", "BCC", "BKL", "Eczema", "Nevi", "Melanoma", "Psoriasis", "Seborrheic", "Tinea", "Warts"]
METODE = ["Grad-CAM++", "LIME", "SHAP"]

# Angka kontrol dari dokumen spesifikasi proyek. Builder berhenti bila salah satunya tidak cocok.
KONTROL_JUMLAH = {
    0: (1257, 1149, 805, 172, 172), 1: (3323, 3316, 2322, 497, 497), 2: (2079, 2065, 1445, 310, 310),
    3: (1677, 1526, 1068, 229, 229), 4: (7970, 7967, 5577, 1195, 1195), 5: (3140, 3136, 2196, 470, 470),
    6: (2055, 1948, 1364, 292, 292), 7: (1847, 1824, 1276, 274, 274), 8: (1702, 1631, 1141, 245, 245),
    9: (2103, 1850, 1295, 278, 277),
}
KONTROL_TEST = {
    "CN-O1": (11, .69459, .75940, .68890, .67643, .95203, .96689, 2.62762),
    "CN-O2": (15, .76440, .82681, .76531, .76121, .96996, .97886, 2.27398),
    "CN-G1": (9, .67219, .74703, .65957, .65308, .94294, .96219, 2.38146),
    "CN-G2": (15, .74299, .79601, .72766, .72221, .96011, .97389, 2.42671),
    "RN-O1": (11, .67930, .74375, .66881, .66376, .95203, .96372, 2.63334),
    "RN-O2": (15, .74062, .80333, .73219, .73168, .96238, .97297, 2.65928),
    "RN-G1": (12, .34860, .48826, .40086, .35606, .76117, .88059, 2.44141),
    "RN-G2": (13, .56916, .66852, .55963, .55121, .91214, .94186, 2.45327),
}
KONTROL_XAI = {
    ("CN-O2", "Grad-CAM++"): (.00870, 1.00000, .98993, .01218), ("CN-O2", "LIME"): (.34487, .75213, .82720, 3.88340),
    ("CN-O2", "SHAP"): (.21265, 1.00000, .96282, 2.53885), ("RN-O2", "Grad-CAM++"): (.15864, 1.00000, .99886, .01096),
    ("RN-O2", "LIME"): (.33232, .67154, .75630, 4.07809), ("RN-O2", "SHAP"): (.23716, 1.00000, .92930, 2.63841),
}


class Tabel(HTMLParser):
    """Pembaca tabel HTML pandas yang menangani rowspan dan colspan."""

    def __init__(self) -> None:
        super().__init__()
        self.kepala: list[list] = []
        self.badan: list[list] = []
        self._bagian = self._baris = self._sel = None

    def handle_starttag(self, tag, attrs):
        if tag in ("thead", "tbody"):
            self._bagian = self.kepala if tag == "thead" else self.badan
        elif tag == "tr" and self._bagian is not None:
            self._baris = []
        elif tag in ("td", "th") and self._baris is not None:
            a = dict(attrs)
            self._sel = ["", int(a.get("colspan", 1)), int(a.get("rowspan", 1))]

    def handle_data(self, data):
        if self._sel is not None:
            self._sel[0] += data

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._sel is not None:
            self._baris.append((self._sel[0].strip(), self._sel[1], self._sel[2]))
            self._sel = None
        elif tag == "tr" and self._baris is not None:
            self._bagian.append(self._baris)
            self._baris = None

    @staticmethod
    def rentang(baris: list[list]) -> list[list[str]]:
        hasil, sisa = [], {}
        for b in baris:
            keluar, k, antre = [], 0, list(b)
            while antre or k in sisa:
                if k in sisa:
                    teks, n = sisa[k]
                    keluar.append(teks)
                    if n == 1:
                        del sisa[k]
                    else:
                        sisa[k] = (teks, n - 1)
                    k += 1
                    continue
                teks, cs, rs = antre.pop(0)
                for _ in range(cs):
                    keluar.append(teks)
                    if rs > 1:
                        sisa[k] = (teks, rs - 1)
                    k += 1
            hasil.append(keluar)
        return hasil


class Notebook:
    def __init__(self, jalur: Path) -> None:
        self.bytes = jalur.read_bytes()
        self.nb = json.loads(self.bytes.decode("utf-8"))
        self.sel = self.nb["cells"]

    def keluaran(self, i: int) -> list[dict]:
        return self.sel[i].get("outputs", [])

    @staticmethod
    def _teks(v) -> str:
        return "".join(v) if isinstance(v, list) else v

    def tabel(self, i: int, urutan: int = 0) -> tuple[list[list[str]], list[list[str]]]:
        html = [self._teks(o["data"]["text/html"]) for o in self.keluaran(i) if "text/html" in o.get("data", {})]
        p = Tabel()
        p.feed(html[urutan])
        return p.rentang(p.kepala), p.rentang(p.badan)

    def teks(self, i: int) -> str:
        bagian = []
        for o in self.keluaran(i):
            if o.get("output_type") == "stream" and o.get("name") == "stdout":
                bagian.append(self._teks(o["text"]))
            elif "text/markdown" in o.get("data", {}):
                bagian.append(self._teks(o["data"]["text/markdown"]))
        return "\n".join(bagian)

    def gambar(self, i: int, urutan: int = 0) -> bytes:
        g = [self._teks(o["data"]["image/png"]) for o in self.keluaran(i) if "image/png" in o.get("data", {})]
        return base64.b64decode(g[urutan])


def angka(v: str):
    v = v.strip()
    if v in ("", "NaN", "NA", "nan", "None"):
        return np.nan
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        return v


def bingkai(nb: Notebook, sel: int, urutan: int = 0, kolom: list[str] | None = None, indeks: bool = True) -> pd.DataFrame:
    kepala, badan = nb.tabel(sel, urutan)
    mulai = 1 if indeks else 0
    data = [[angka(x) for x in b[mulai:]] for b in badan]
    return pd.DataFrame(data, columns=kolom or kepala[-1][mulai:])


def metrik_dari_matriks(m: np.ndarray) -> tuple[pd.DataFrame, dict]:
    m = np.asarray(m, float)
    tp, baris, kolom, n = np.diag(m), m.sum(1), m.sum(0), m.sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        p, r = np.where(kolom > 0, tp / kolom, 0.0), tp / baris
        f = np.where(p + r > 0, 2 * p * r / (p + r), 0.0)
    kelas = pd.DataFrame(dict(n=baris.astype(int), tp=tp.astype(int), fp=(kolom - tp).astype(int),
                              fn=(baris - tp).astype(int), tn=(n - baris - kolom + tp).astype(int),
                              precision=p, recall=r, f1=f, fpr=(kolom - tp) / (n - baris)))
    ringkas = dict(accuracy=tp.sum() / n, balanced=r.mean(), macro_precision=p.mean(), macro_recall=r.mean(),
                   macro_f1=f.mean(), weighted_f1=(f * baris).sum() / n)
    return kelas, ringkas


def guard_mask() -> np.ndarray:
    """Gabungan dua persegi panjang dari sel 51 dan 52 pada bidang 224 × 224."""
    m = np.zeros((224, 224), bool)
    m[95:129, 51:173] = True
    m[99:125, 16:208] = True
    return m


class Penulis:
    def __init__(self, tujuan: Path) -> None:
        self.tujuan = tujuan
        self.manifest: list[dict] = []
        tujuan.mkdir(parents=True, exist_ok=True)

    def catat(self, nama: str, isi: bytes, **info) -> None:
        (self.tujuan / nama).write_bytes(isi)
        self.manifest.append(dict(berkas=nama, bytes=len(isi), sha256=hashlib.sha256(isi).hexdigest(), **info))

    def csv(self, nama: str, df: pd.DataFrame, **info) -> None:
        self.catat(nama, df.to_csv(index=False, lineterminator="\n").encode("utf-8"),
                   baris=len(df), kolom=list(df.columns), **info)

    def json(self, nama: str, data, **info) -> None:
        self.catat(nama, json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8"), **info)


def cocok(kondisi: bool, pesan: str) -> None:
    if not kondisi:
        raise SystemExit(f"GAGAL · {pesan}")
    print("cocok ·", pesan)


def bangun(jalur: Path, tujuan: Path) -> None:
    nb = Notebook(jalur)
    cocok(len(nb.sel) == 210, "notebook berisi 210 sel")
    cocok("EKSPERIMEN PENUH" in nb.teks(5), "mode EKSPERIMEN PENUH")
    w = Penulis(tujuan)

    # Kelas, pembersihan, pembagian ------------------------------------------------
    peta = bingkai(nb, 15, kolom=["class_id", "folder", "kelas", "arsip"])
    jumlah = bingkai(nb, 18, kolom=["kelas", "arsip", "diperiksa", "lolos", "dikeluarkan"])
    pisah = bingkai(nb, 26, 1, kolom=["train", "validasi", "test"])
    bobot = bingkai(nb, 69, kolom=["kelas", "n_train", "bobot_ce"])
    kelas = pd.DataFrame(dict(class_id=range(10), kelas=jumlah.kelas, singkat=SINGKAT, folder_dataset=peta.folder,
                              arsip=jumlah.arsip, lolos=jumlah.lolos, dikeluarkan=jumlah.dikeluarkan,
                              train=pisah.train, validasi=pisah.validasi, test=pisah.test, bobot_ce=bobot.bobot_ce,
                              proksi_modalitas=["dermoskopi" if i in (1, 2, 4, 5) else "klinis" for i in range(10)]))
    for i, k in KONTROL_JUMLAH.items():
        assert tuple(int(kelas.loc[i, c]) for c in ("arsip", "lolos", "train", "validasi", "test")) == k, i
    cocok(True, "jumlah citra per kelas dan per split sama dengan data kontrol")
    hitung_ce = 18489 / (10 * kelas.train)
    cocok(np.allclose(hitung_ce, kelas.bobot_ce, atol=6e-5), "bobot loss = N_train / (10 × n_k)")
    w.csv("kelas.csv", kelas, sel=[15, 18, 26, 69], jenis="hasil eksperimen", satuan="citra",
          judul="Kelas, pembersihan, pembagian data, dan bobot loss")

    irisan = bingkai(nb, 26, 0, kolom=["split_a", "split_b", "image_id", "sha256", "group_id"])
    cocok(int(irisan[["image_id", "sha256", "group_id"]].to_numpy().sum()) == 0, "irisan antar split nol")
    w.csv("irisan_split.csv", irisan, sel=[26], jenis="hasil eksperimen", satuan="irisan",
          judul="Pemeriksaan irisan antar split")

    a = re.search(r"'kept': (\d+), 'exact_duplicate': (\d+), 'label_conflict': (\d+)", nb.teks(17))
    g = re.search(r"(\d+) pasangan kandidat · (\d+) grup · terbesar (\d+)", nb.teks(23))
    ringkas = dict(run="01_da4ec591c01c", protokol="UAP-2.2-final-1", seed=42, split="6b1cffbe5870",
                   kunci_test=re.search(r"dikunci (\w+)", nb.teks(124))[1],
                   diperiksa=int(jumlah.diperiksa.sum()), lolos=int(a[1]), duplikat_eksak=int(a[2]), konflik_label=int(a[3]),
                   pasangan_mirip=int(g[1]), grup=int(g[2]), grup_terbesar=int(g[3]), jarak_hamming=4,
                   train=int(kelas.train.sum()), validasi=int(kelas.validasi.sum()), test=int(kelas.test.sum()),
                   modalitas_terverifikasi_test=0, replikasi_bootstrap=int(re.search(r"(\d+)", nb.teks(145))[1]),
                   perangkat="NVIDIA GeForce RTX 4060 Laptop GPU", batch=32,
                   sumber_dataset="https://www.kaggle.com/datasets/ismailpromus/skin-diseases-image-dataset/data")
    cocok((ringkas["diperiksa"], ringkas["lolos"], ringkas["duplikat_eksak"], ringkas["konflik_label"]) == (27153, 26412, 501, 240),
          "27.153 diperiksa, 501 duplikat eksak, 240 konflik label, 26.412 lolos")
    cocok(ringkas["diperiksa"] - ringkas["duplikat_eksak"] - ringkas["konflik_label"] == ringkas["lolos"], "neraca pembersihan seimbang")
    cocok((ringkas["pasangan_mirip"], ringkas["grup"], ringkas["grup_terbesar"]) == (1090, 25615, 79), "1.090 pasangan, 25.615 grup, terbesar 79")
    cocok((ringkas["train"], ringkas["validasi"], ringkas["test"]) == (18489, 3962, 3961), "split 18.489 / 3.962 / 3.961")

    # Konfigurasi, validasi, test ---------------------------------------------------
    val = bingkai(nb, 110, kolom=["tag", "epoch", "macro_f1", "loss"]).set_index("tag")
    kt, bt = nb.tabel(129)
    test = pd.DataFrame([[b[0]] + [angka(x) for x in b[1:]] for b in bt], columns=["tag"] + kt[0][1:]).set_index("tag")
    par = bingkai(nb, 73, kolom=["model", "tahap", "input", "output", "total", "dilatih"]).set_index(["model", "tahap"])
    baris, celah = [], {}
    sel_kurva = dict(zip(TAGS, (87, 90, 93, 96, 99, 102, 105, 108)))
    for t in TAGS:
        c = re.search(r"terpilih ([+-][\d.]+) pp\.\s*\n?Indikasi overfitting dari tren loss tiga epoch terakhir (.+)", nb.teks(sel_kurva[t]))
        celah[t] = (float(c[1]), c[2].strip())
        jalan = re.findall(r"%s · (\d+)/(\d+)" % t, nb.teks(sel_kurva[t] - 1))
        tahap = int(t[4])
        baris.append(dict(tag=t, arsitektur="ConvNeXt-Tiny" if t[:2] == "CN" else "ResNet50", kode=t[:2],
                          kondisi="original" if t[3] == "O" else "guard", tahap=tahap,
                          pelatihan="head-only" if tahap == 1 else "partial fine-tuning",
                          induk="ImageNet" if tahap == 1 else t[:4] + "1", lr=1e-3 if tahap == 1 else 1e-5,
                          epoch_maks=int(jalan[-1][1]), epoch_dijalankan=int(jalan[-1][0]), epoch_terbaik=int(val.loc[t, "epoch"]),
                          param_total=int(par.loc[(t[:2], tahap), "total"]), param_dilatih=int(par.loc[(t[:2], tahap), "dilatih"]),
                          f1_validasi=val.loc[t, "macro_f1"], loss_validasi=val.loc[t, "loss"],
                          celah_f1_pp=celah[t][0], tanda_overfitting=celah[t][1],
                          **{k: test.loc[t, k] for k in ("n", "accuracy", "balanced", "macro_precision", "macro_recall", "macro_f1",
                                                         "weighted_f1", "top3", "auc_ovr_macro", "ms_per_image", "batch")},
                          pilihan_validasi=t in ("CN-O2", "RN-O2")))
        k = KONTROL_TEST[t]
        r = baris[-1]
        assert np.allclose((r["epoch_terbaik"], r["f1_validasi"], r["accuracy"], r["balanced"], r["macro_f1"], r["top3"], r["auc_ovr_macro"], r["ms_per_image"]), k, atol=1e-9), t
        assert r["n"] == 3961
    konfig = pd.DataFrame(baris)
    cocok(True, "8 konfigurasi × metrik validasi dan test sama dengan data kontrol (n = 3.961)")
    for a_ in ("CN", "RN"):
        v = konfig[konfig.kode == a_].sort_values(["f1_validasi", "loss_validasi"], ascending=[False, True])
        assert v.tag.iloc[0] == a_ + "-O2"
    cocok(True, "pilihan validasi CN-O2 dan RN-O2 mengikuti macro-F1 validasi tertinggi")
    w.csv("konfigurasi.csv", konfig, sel=[73, 86, 87, 89, 90, 92, 93, 95, 96, 98, 99, 101, 102, 104, 105, 107, 108, 110, 129],
          jenis="hasil eksperimen", satuan="proporsi 0–1, pp, ms/citra", judul="Delapan konfigurasi, validasi, dan metrik test")

    # Matriks konfusi ---------------------------------------------------------------
    tr = json.loads((TRANSKRIPSI / "matriks_dari_figur.json").read_text(encoding="utf-8"))
    kk, kb = nb.tabel(133, 0)
    acuan = {t: bingkai(nb, 133, i, kolom=["tag", "kelas", "n", "precision", "recall", "f1"]) for i, t in enumerate(("CN-O2", "RN-O2"))}
    tertukar = bingkai(nb, 139, kolom=["tag", "aktual", "prediksi", "jumlah", "proporsi_kelas"])
    pk, cm, selisih = [], [], 0.0
    for t in TAGS:
        m = np.array(tr["matriks"][t])
        assert m.shape == (10, 10) and (m.sum(1) == kelas.test.to_numpy()).all(), t
        d, s = metrik_dari_matriks(m)
        for k, v in s.items():
            selisih = max(selisih, abs(v - test.loc[t, k]))
        d.insert(0, "kelas", SINGKAT), d.insert(0, "class_id", range(10)), d.insert(0, "tag", t)
        pk.append(d)
        if t in acuan:
            for k in ("precision", "recall", "f1"):
                assert np.allclose(d[k], acuan[t][k], atol=5.1e-5), (t, k)
        for i in range(10):
            for j in range(10):
                cm.append(dict(tag=t, aktual_id=i, aktual=SINGKAT[i], prediksi_id=j, prediksi=SINGKAT[j], jumlah=int(m[i, j]), proporsi_kelas=m[i, j] / m[i].sum()))
    cocok(selisih < 5.1e-6, f"8 matriks konfusi mereproduksi akurasi, balanced, P/R/F1 (selisih maks {selisih:.1e})")
    pk, cm = pd.concat(pk, ignore_index=True), pd.DataFrame(cm)
    for r in tertukar.itertuples():
        q = cm[(cm.tag == r.tag) & (cm.aktual == r.aktual) & (cm.prediksi == r.prediksi)].iloc[0]
        assert q.jumlah == r.jumlah and abs(q.proporsi_kelas - r.proporsi_kelas) < 5.1e-5
    cocok(True, "pasangan kelas tertukar sel 139 sama dengan matriks konfusi")
    w.csv("per_kelas.csv", pk.round(6), sel=[133, 136, 138], jenis="analisis tambahan dari matriks konfusi", satuan="proporsi 0–1",
          judul="Precision, recall, F1, TP, FP, FN per kelas untuk 8 konfigurasi")
    w.csv("matriks_konfusi.csv", cm.round(6), sel=[136, 138], jenis="hasil eksperimen (dibaca dari figur, terverifikasi)", satuan="citra",
          judul="Matriks konfusi 8 konfigurasi")

    # Kontras berpasangan -----------------------------------------------------------
    kontras = []
    for i, jenis in enumerate(("arsitektur", "fine-tuning", "guard")):
        d = bingkai(nb, 146, i, kolom=["A", "B", "n", "delta_acc_pp", "acc_lo", "acc_hi", "delta_bal_pp", "delta_f1_pp", "f1_lo", "f1_hi"])
        d.insert(0, "jenis", jenis)
        kontras.append(d)
    kontras = pd.concat(kontras, ignore_index=True)
    r = kontras[(kontras.A == "CN-O2") & (kontras.B == "RN-O2")].iloc[0]
    cocok((-r.delta_acc_pp, -r.acc_hi, -r.acc_lo, -r.delta_f1_pp, -r.f1_hi, -r.f1_lo) == (2.348, 1.072, 3.625, 2.954, 1.188, 4.619),
          "selisih CN-O2 − RN-O2 dan interval bertanda benar")
    w.csv("kontras.csv", kontras, sel=[146], jenis="hasil eksperimen", satuan="poin persentase (B − A)",
          judul="Kontras berpasangan dengan interval bootstrap grup 95%")

    # Kurva pelatihan ---------------------------------------------------------------
    kurva = pd.read_csv(TRANSKRIPSI / "kurva_dari_figur.csv")
    galat = {}
    for t in TAGS:
        for ep, f1, ls in re.findall(r"%s · (\d+)/\d+ · F1 val ([\d.]+) · loss val ([\d.]+)" % t, nb.teks(sel_kurva[t] - 1)):
            for m_, v_ in (("macro_f1", f1), ("loss", ls)):
                q = kurva[(kurva.tag == t) & (kurva.metrik == m_) & (kurva.bagian == "validasi") & (kurva.epoch == int(ep))].iloc[0]
                galat[m_] = max(galat.get(m_, 0), abs(q.nilai - float(v_)))
        assert len(kurva[(kurva.tag == t) & (kurva.metrik == "loss") & (kurva.bagian == "latih")]) == int(konfig.set_index("tag").loc[t, "epoch_dijalankan"])
    cocok(max(galat.values()) <= 6e-5, "kurva cocok dengan seluruh epoch yang tercetak di log")
    w.csv("kurva_pelatihan.csv", kurva, sel=list(sel_kurva.values()) + [v - 1 for v in sel_kurva.values()],
          jenis="tercetak di log atau dibaca dari figur (kolom asal)", satuan="loss, proporsi 0–1",
          judul="Kurva loss, akurasi, dan macro-F1 per epoch",
          catatan="Pembacaan figur diuji pada 114 titik yang juga tercetak. Selisih terbesar 0,0037 untuk loss dan 0,0017 untuk macro-F1.")

    # Watermark dan guard -----------------------------------------------------------
    prev = bingkai(nb, 126, 0, kolom=["class_id", "split", "terdeteksi", "tidak_terdeteksi", "meragukan", "kelas", "n", "terdeteksi_pct"])
    prev["split"] = prev.split.replace("validation", "validasi")
    cocok(int(prev.terdeteksi.sum()) == 5900 and int(prev[prev.split == "test"].terdeteksi.sum()) == 891, "watermark terdeteksi 5.900 dari 26.412, 891 di test")
    w.csv("wm_prevalensi.csv", prev, sel=[126], jenis="hasil eksperimen", satuan="citra, persen", judul="Status deteksi watermark per kelas dan split")
    cak = bingkai(nb, 56, kolom=["split", "terdeteksi", "n_mask", "mask_tercakup", "tercakup_penuh", "n_grup", "menonjol_tercakup", "luas_guard"])
    cak["split"] = cak.split.replace("validation", "validasi")
    w.csv("wm_cakupan.csv", cak, sel=[56], jenis="hasil eksperimen", satuan="proporsi 0–1", judul="Cakupan mask kandidat dan piksel menonjol di dalam guard")
    pro = bingkai(nb, 62, kolom=["arsitektur", "stem", "keluaran", "rf", "langkah", "padding", "fraksi_stem", "fraksi_akhir"])
    w.csv("guard_proyeksi.csv", pro, sel=[62], jenis="hasil eksperimen", satuan="proporsi 0–1", judul="Proyeksi guard ke fitur awal")
    uji = bingkai(nb, 64, kolom=["arsitektur", "sumber", "asli_dalam", "guard_dalam", "guard_luar"])
    w.csv("guard_uji_kontrak.csv", uji, sel=[64], jenis="hasil eksperimen", satuan="perubahan logit maksimum", judul="Uji perubahan piksel di dalam dan luar guard")
    m = guard_mask()
    cocok(abs(m.mean() - .1189) < 5e-5, f"mask guard 224 × 224 menutup {m.mean():.2%} seperti pada sel 51")
    amb = re.search(r"'low': ([\d.]+), 'high': ([\d.]+), 'n': (\d+)", nb.teks(37))
    grp = re.search(r"Template (\d+) · Kalibrasi (\d+) · Penilaian internal (\d+)", nb.teks(32))
    dk = re.search(r"layak (\d+) · Dukungan per template \[(\d+), (\d+)\]", nb.teks(34))
    ringkas["watermark"] = dict(template=int(dk[1]), dukungan_template=[int(dk[2]), int(dk[3])], grup_template=int(grp[1]), grup_kalibrasi=int(grp[2]),
                                grup_internal=int(grp[3]), ambang_rendah=float(amb[1]), ambang_tinggi=float(amb[2]), n_kalibrasi=int(amb[3]),
                                skala=[.72, .86, 1.0, 1.16, 1.35], ocr="nonaktif", terdeteksi=5900, total=26412, terdeteksi_test=891,
                                grup_guard=int(re.search(r"Grup (\d+)", nb.teks(51))[1]), luas_guard=round(float(m.mean()), 6),
                                panel_label=160, label_jelas=0, precision=None, recall=None, iou=None,
                                kotak_guard=[[51, 95, 173, 129], [16, 99, 208, 125]])
    st = nb.tabel(143, 0)
    d = pd.DataFrame([[b[0], int(b[1])] + [angka(x) for x in b[2:]] for b in st[1]], columns=["status", "n"] + st[0][0][2:])
    d["status"] = d.status.map({"detected": "terdeteksi", "not_detected": "tidak terdeteksi", "uncertain": "meragukan"})
    w.csv("akurasi_status.csv", d[["status", "n"] + TAGS], sel=[143], jenis="hasil eksperimen", satuan="akurasi 0–1", judul="Akurasi test menurut status deteksi watermark")
    mo = nb.tabel(143, 1)
    d = pd.DataFrame([[b[0], b[1], int(b[2])] + [angka(x) for x in b[3:]] for b in mo[1]], columns=["sumber", "kelompok", "n"] + mo[0][0][3:])
    d["kelompok"] = d.kelompok.map({"clinical": "klinis", "dermoscopy": "dermoskopi"})
    w.csv("akurasi_modalitas.csv", d[["sumber", "kelompok", "n"] + TAGS], sel=[143], jenis="hasil eksperimen", satuan="akurasi 0–1", judul="Akurasi test menurut proksi modalitas")
    ks = []
    for i, t in enumerate(("CN-O2", "RN-O2")):
        for b in nb.tabel(143, 2 + i)[1]:
            for s_, v in zip(("terdeteksi", "tidak terdeteksi", "meragukan"), b[1:]):
                q = re.match(r"(NA|[\d.]+%) \(n=(\d+)\)", v)
                ks.append(dict(tag=t, kelas=b[0], status=s_, recall_pct=np.nan if q[1] == "NA" else float(q[1][:-1]), n=int(q[2])))
    w.csv("recall_status_kelas.csv", pd.DataFrame(ks), sel=[143], jenis="hasil eksperimen", satuan="persen", judul="Recall per kelas menurut status deteksi")
    iv = bingkai(nb, 155, kolom=["tag", "jenis", "n", "penurunan", "absolut", "absolut_kontrol", "absolut_bersih", "bersih_lo", "bersih_hi", "ganti_label", "ganti_label_kontrol"])
    w.csv("intervensi.csv", iv, sel=[155], jenis="hasil eksperimen", satuan="perubahan probabilitas", judul="Oklusi dan sisipan teks dibanding kontrol")
    eg = bingkai(nb, 156, kolom=["original", "guard", "jenis", "n", "delta_bersih", "delta_lo", "delta_hi"])
    w.csv("efek_guard.csv", eg, sel=[156], jenis="hasil eksperimen", satuan="selisih perubahan probabilitas", judul="Efek guard pada respons terhadap intervensi")
    q = eg[eg.jenis == "geser"].set_index("guard")
    cocok(tuple(q.loc["CN-G2", ["delta_bersih", "delta_lo", "delta_hi"]]) == (.0245, -.0127, .0613)
          and tuple(q.loc["RN-G2", ["delta_bersih", "delta_lo", "delta_hi"]]) == (-.0635, -.1135, -.0161), "efek guard pada sisipan bergeser")

    # XAI ---------------------------------------------------------------------------
    x = bingkai(nb, 168, 0, kolom=["cakupan", "tag", "metode", "gain", "n_gain", "rho_seed", "n_rho_seed", "rho_kecerahan", "n_rho_kecerahan", "detik", "n_detik"])
    for r in x.itertuples():
        assert np.allclose((r.gain, r.rho_seed, r.rho_kecerahan, r.detik), KONTROL_XAI[r.tag, r.metode], atol=1e-9)
    cocok(len(x) == 6, "6 kombinasi model × XAI sama dengan data kontrol")
    w.csv("xai_ringkasan.csv", x.drop(columns="cakupan"), sel=[168], jenis="hasil eksperimen", satuan="gain, Spearman, detik per peta", judul="Fidelity, stabilitas, dan waktu XAI")
    ms = bingkai(nb, 168, 1, kolom=["cakupan", "tag", "metode", "massa", "luas", "kelebihan", "n"])
    w.csv("xai_massa_watermark.csv", ms.drop(columns="cakupan"), sel=[168], jenis="hasil eksperimen", satuan="proporsi 0–1", judul="Massa atribusi di dalam mask watermark otomatis")
    fr = []
    for b in nb.tabel(170)[1]:
        for i, f in enumerate((.1, .2, .3)):
            fr.append(dict(tag=b[0], metode=b[1], fraksi=f, gain=float(b[2 + i]), n=int(float(b[5 + i]))))
    fr = pd.DataFrame(fr)
    cocok(fr.groupby("fraksi").n.unique().map(list).tolist() == [[20], [20], [19]], "n per fraksi 20, 20, 19")
    q = fr[(fr.tag == "CN-O2") & (fr.metode == "Grad-CAM++")].gain.tolist()
    cocok(q == [.03842, -.01295, -.0163], "gain Grad-CAM++ CN-O2 per fraksi")
    w.csv("xai_fraksi.csv", fr, sel=[170], jenis="hasil eksperimen", satuan="fidelity gain", judul="Fidelity gain menurut fraksi piksel yang diburamkan")
    cv = pd.DataFrame([[b[0], b[1]] + [int(v) for v in b[2:]] for b in nb.tabel(166, 0)[1]], columns=["tag", "metode", "citra", "diminta", "sah", "gagal", "degenerat"])
    cocok(int(cv.sah.sum()) == 600 and int(cv.gagal.sum()) == 0, "600 peta dasar sah, 0 gagal")
    w.csv("xai_cakupan.csv", cv, sel=[166], jenis="hasil eksperimen", satuan="peta", judul="Cakupan peta XAI")
    sub = bingkai(nb, 161, kolom=["image_id", "kelas", "status_wm"]).drop(columns="image_id")
    sub["status_wm"] = sub.status_wm.map({"detected": "terdeteksi", "not_detected": "tidak terdeteksi", "uncertain": "meragukan"})
    sub.insert(0, "nomor", range(1, len(sub) + 1))
    w.csv("xai_subset.csv", sub, sel=[161], jenis="hasil eksperimen", satuan="citra", judul="Subset 20 citra untuk evaluasi XAI")
    pil = bingkai(nb, 122, kolom=["tag", "metode", "status", "detik", "fraksi_sah", "galat_probabilitas_maks"])
    w.csv("xai_pilot.csv", pil, sel=[122], jenis="hasil eksperimen", satuan="detik", judul="Uji awal XAI sebelum test dibuka")
    gal = bingkai(nb, 176, kolom=["tag", "label_id", "target_id", "p_target", "benar"])
    gal["benar"] = gal.benar.map({"True": "ya", "False": "tidak"})
    gal.insert(2, "label", gal.label_id.map(lambda i: SINGKAT[int(i)])), gal.insert(4, "target", gal.target_id.map(lambda i: SINGKAT[int(i)]))
    w.csv("xai_galeri.csv", gal, sel=[176], jenis="hasil eksperimen", satuan="probabilitas", judul="Empat keputusan pada galeri XAI")

    # Bukti proses ------------------------------------------------------------------
    rl = bingkai(nb, 195, kolom=["tag", "n", "selisih_maks", "toleransi", "top1_sama", "status_lime", "status_shap", "selisih_cam_maks", "status_cam", "status", "ukuran_mib", "presisi"])
    rl["top1_sama"] = rl.top1_sama.map({"True": "ya", "False": "tidak"})
    cocok((rl.status == "PASS").all() and (rl.n == 32).all(), "muat ulang CPU PASS pada 32 citra per model")
    w.csv("muat_ulang_cpu.csv", rl, sel=[195], jenis="hasil eksperimen", satuan="selisih probabilitas, MiB", judul="Verifikasi muat ulang paket di CPU")
    est = bingkai(nb, 82, kolom=["arsitektur", "tahap", "detik_per_epoch", "epoch_maks", "jam_semua_kondisi"])
    w.csv("estimasi_waktu.csv", est, sel=[82], jenis="hasil eksperimen", satuan="detik, jam", judul="Estimasi waktu pelatihan sebelum mulai")
    awal = bingkai(nb, 13, kolom=["pemeriksaan", "status", "nilai", "tindakan"]).fillna("")
    awal = awal[~awal.pemeriksaan.isin(["ZIP / folder", "Hak tulis"])]
    w.csv("pemeriksaan_awal.csv", awal, sel=[13], jenis="hasil eksperimen", satuan="status", judul="Pemeriksaan lingkungan sebelum eksperimen")
    akhir = bingkai(nb, 206, kolom=["pemeriksaan", "status", "detail"])
    w.csv("pemeriksaan_akhir.csv", akhir, sel=[206], jenis="hasil eksperimen", satuan="status", judul="Pemeriksaan akhir notebook")
    bukti = bingkai(nb, 205, kolom=["tahap", "sel", "berkas", "status"])
    w.csv("matriks_bukti.csv", bukti, sel=[205], jenis="hasil eksperimen", satuan="status", judul="Matriks 35 bukti pada folder run")
    tj, md = [], nb.teks(202)
    for no, t, j in re.findall(r"(\d+)\. \*\*(.+?)\*\*\s*\n\s+(.+?)(?=\n\n\d+\.|\n*$)", md, flags=re.S):
        tj.append(dict(nomor=int(no), pertanyaan=t.strip(), jawaban=re.sub(r"\s+", " ", j.split("\nHasil lokal")[0]).strip()))
    cocok(len(tj) == 10, "10 pertanyaan latihan dari sel 202")
    w.json("tanya_jawab.json", tj, sel=[202], jenis="hasil eksperimen", judul="Sepuluh pertanyaan latihan UAP")
    w.json("ringkasan.json", ringkas, sel=[5, 17, 23, 26, 32, 34, 37, 39, 51, 124, 145], jenis="hasil eksperimen", judul="Ringkasan run dan data")

    manifest = dict(versi=1, dibuat=dt.date.today().isoformat(), run=ringkas["run"], protokol=ringkas["protokol"],
                    sumber=dict(nama="UAP_Klasifikasi_Penyakit_Kulit_ConvNeXtTiny_ResNet50_XAI.ipynb", sel=len(nb.sel), bytes=len(nb.bytes),
                                sha256=hashlib.sha256(nb.bytes).hexdigest(), indeks_sel="mulai 0 seperti nb.cells"),
                    presisi="mengikuti angka yang tercetak di notebook", berkas=w.manifest)
    (tujuan / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(w.manifest)} berkas ditulis ke {tujuan}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--notebook", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "public")
    arg = ap.parse_args()
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    bangun(arg.notebook, arg.out)
