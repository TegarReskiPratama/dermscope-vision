"""Unduhan hasil: CSV batch, PDF satu foto, PNG dan CSV peta. Semua dibuat di memori.

Yang tidak pernah ikut: nama berkas asli, EXIF, jalur, token, dan skor kelas dari gambar yang ditolak.
"""

from __future__ import annotations

import csv
from io import BytesIO, StringIO

import numpy as np
from PIL import Image

from core import narasi
from core.analisis import LABEL_STATUS, Hasil
from core.format import angka, detik, persen
from core.pengaturan import AKAR, JUDUL, KELAS, NAMA, PERINGATAN, PILIHAN

ARTI_SKOR = ("Skor softmax adalah bobot relatif di antara 10 kelas dan berjumlah 100%. "
             "Skor tinggi bukan peluang seseorang menderita penyakit tersebut.")


def aman(v):
    """Netralkan formula injection. Sel yang diawali karakter pemicu diberi tanda petik tunggal."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r", "\n"):
        return "'" + v
    return v


def csv_teks(baris: list[dict]) -> bytes:
    b = StringIO()
    if baris:
        w = csv.DictWriter(b, fieldnames=list(baris[0]), lineterminator="\r\n")
        w.writeheader()
        w.writerows({k: aman(v) for k, v in r.items()} for r in baris)
    return b.getvalue().encode("utf-8-sig")


def baris_hasil(hasil: list[Hasil]) -> list[dict]:
    """Satu baris per foto dan model. Kolom kelas dan skor hanya terisi untuk hasil yang diterima."""
    out = []
    for h in hasil:
        model = list(h.model.values()) or [None]
        for m in model:
            ok = m is not None and m.status == "diterima"
            r = dict(id=h.id, foto=h.nama, waktu=h.waktu.strftime("%Y-%m-%d %H:%M:%S %Z"), sumber=h.sumber, status=LABEL_STATUS[h.status],
                     pesan=h.pesan if m is None or ok or h.status != "diterima" else m.pesan, model=m.tag if m else "",
                     mutu={"baik": "baik", "perhatian": "perlu perhatian", "tidak_layak": "tidak layak"}.get(h.mutu.status, "") if h.mutu else "",
                     catatan=h.catatan)
            for k in range(3):
                r[f"kelas_{k + 1}"] = m.peringkat[k]["label"] if ok else ""
                r[f"skor_{k + 1}"] = round(m.peringkat[k]["probability"], 6) if ok else ""
            r["detik"] = round(m.detik, 4) if ok else ""
            r["uji_teknis"] = "ya" if h.uji else ""
            out.append(r)
    return out


def png(arr: np.ndarray | Image.Image) -> bytes:
    im = arr if isinstance(arr, Image.Image) else Image.fromarray(arr)
    b = BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def csv_peta(info: dict) -> bytes:
    """Nilai atribusi asli 224 × 224 tanpa normalisasi."""
    b = BytesIO()
    np.savetxt(b, info["map"], delimiter=",", fmt="%.8g")
    return b.getvalue()


def _huruf() -> tuple[str, str]:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    if "Jakarta" not in pdfmetrics.getRegisteredFontNames():
        for n, f in (("Jakarta", "Regular"), ("Jakarta-Tebal", "Bold")):
            pdfmetrics.registerFont(TTFont(n, str(AKAR / "assets" / "fonts" / f"PlusJakartaSans-{f}.ttf")))
        pdfmetrics.registerFontFamily("Jakarta", normal="Jakarta", bold="Jakarta-Tebal", italic="Jakarta", boldItalic="Jakarta-Tebal")
    return "Jakarta", "Jakarta-Tebal"


def pdf(h: Hasil, peta: list[tuple[str, dict, np.ndarray]] | None = None, sertakan_foto: bool = False) -> bytes:
    """Laporan satu foto. ``peta`` berisi (tag, info XAI, gambar overlay) dan hanya disertakan bila diminta."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Image as Gambar
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    biasa, tebal = _huruf()
    tinta, redup, biru, garis = colors.HexColor("#13233B"), colors.HexColor("#465877"), colors.HexColor("#2156CE"), colors.HexColor("#D5E0F0")
    S = lambda n, **k: ParagraphStyle(n, fontName=k.pop("f", biasa), textColor=k.pop("c", tinta), **k)  # noqa: E731
    judul, sub = S("judul", f=tebal, fontSize=18, leading=23), S("sub", f=tebal, fontSize=12, leading=16, spaceBefore=12, spaceAfter=5)
    isi, kecil = S("isi", fontSize=9.6, leading=14.4), S("kecil", c=redup, fontSize=8.2, leading=11.8)
    besar = S("besar", f=tebal, fontSize=15, leading=20)

    def gambar(im, lebar):
        im = im if isinstance(im, Image.Image) else Image.fromarray(im)
        b = BytesIO()
        im.convert("RGB").save(b, "JPEG", quality=90)
        b.seek(0)
        return Gambar(b, width=lebar, height=lebar * im.height / im.width)

    def tabel(data, lebar, kepala=True):
        t = Table(data, colWidths=lebar, hAlign="LEFT")
        t.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), biasa), ("FONTSIZE", (0, 0), (-1, -1), 9), ("TEXTCOLOR", (0, 0), (-1, -1), tinta),
                               ("LINEBELOW", (0, 0), (-1, -1), .5, garis), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 5)] + ([("FONTNAME", (0, 0), (-1, 0), tebal), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF3FC"))] if kepala else [])))
        return t

    ok, luar = h.status == "diterima", narasi.luar()
    e = [Paragraph(NAMA, S("nama", f=tebal, c=biru, fontSize=10, leading=14)), Paragraph("Laporan analisis satu foto", judul), Spacer(1, 3 * mm),
         Paragraph(f"<b>{PERINGATAN}</b>", isi), Spacer(1, 3 * mm)]
    if h.uji:
        e += [Paragraph("<b>UJI TEKNIS. Paket model ini adalah fixture pengujian, bukan bobot penelitian. Jangan gunakan sebagai hasil.</b>", isi), Spacer(1, 3 * mm)]
    e.append(tabel([["ID hasil", h.id], ["Waktu", h.waktu.strftime("%d-%m-%Y %H:%M:%S %Z")], ["Asal foto", dict(unggah="Unggah satu foto", banyak="Unggah banyak foto", kamera="Kamera", contoh="Foto contoh berlisensi terbuka", riset="Contoh riset berlabel")[h.sumber]],
                    ["Status", LABEL_STATUS[h.status]], ["Model", ", ".join(f"{m.nama} ({m.tag})" for m in h.model.values()) or "Tidak dijalankan"]], [38 * mm, 128 * mm], False))
    if not ok:
        e += [Spacer(1, 6 * mm), Paragraph(h.pesan, besar), Spacer(1, 2 * mm), Paragraph(h.alasan, isi)]
        if h.status == "ditolak":
            e.append(Paragraph("Penolakan tidak berarti kulit sehat. Periksakan keluhan kulit kepada dokter.", isi))
    if sertakan_foto and h.citra is not None:
        e += [Paragraph("Foto yang dianalisis", sub), gambar(h.citra.masukan, 52 * mm), Paragraph("Masukan model, RGB 224 × 224 piksel.", kecil)]
    for m in h.model.values():
        if m.status == "diterima":
            data = [["Peringkat", "Kelas", "Skor softmax"]] + [[str(i), r["label"], persen(r["probability"], 2)] for i, r in enumerate(m.peringkat, 1)]
            e.append(KeepTogether([Paragraph(f"{m.nama} ({m.tag})", sub), tabel(data, [24 * mm, 102 * mm, 40 * mm]), Spacer(1, 1.5 * mm),
                                   Paragraph(f"Waktu inferensi pada server {detik(m.detik)}. Urutan ini mencakup seluruh 10 kelas.", kecil)]))
        elif ok:
            e += [Paragraph(f"{m.nama} ({m.tag})", sub), Paragraph(m.pesan, isi)]
    if ok:
        e += [Paragraph("Cara membaca skor", sub), Paragraph(ARTI_SKOR + " Kelas kulit sehat tidak tersedia, dan penyakit di luar 10 kelas tidak dapat dikenali.", isi)]
    for tag, info, im in (peta or []) if ok else []:
        d = info["details"]
        rinci = {"Grad-CAM++": "Kuning terang menunjukkan aktivasi positif yang lebih kuat.",
                 "LIME": f"Merah mendukung kelas target, biru menurunkan skornya. {d.get('samples')} sampel, {d.get('segments')} segmen, R² {angka(d.get('r2'), 3)}.",
                 "SHAP": f"Merah mendukung kelas target, biru menurunkan skornya. Nilai dasar {angka(d.get('base_value'), 4)}, residu {angka(d.get('residual'), 4)}, hingga {d.get('max_evals')} evaluasi."}[info["method"]]
        e.append(KeepTogether([Paragraph(f"Peta penjelasan {info['method']} · {tag}", sub), gambar(im, 62 * mm),
                               Paragraph(f"Target {KELAS[info['target']]}, skor {persen(info['probability'], 2)}, waktu {detik(info['seconds'])}, seed {info['seed']}. {rinci}", kecil)]))
    e += [Paragraph("Batas model", sub), Paragraph(
        "Model dilatih pada satu dataset publik dengan satu seed. " + (narasi.kalimat_ponsel(luar) if luar else "Model belum diuji pada dataset eksternal.") + " Perbedaan kamera, pencahayaan, warna kulit, dan "
        "watermark dapat memengaruhi hasil. Area terang pada peta bukan batas lesi dan tidak membuktikan sebab medis.", isi),
        Spacer(1, 3 * mm), Paragraph(f"Penelitian: {JUDUL}. Checkpoint pilihan {PILIHAN['CN']} dan {PILIHAN['RN']}.", kecil)]

    def kaki(k, d):
        k.saveState()
        k.setFont(biasa, 7.6)
        k.setFillColor(redup)
        k.drawString(22 * mm, 11 * mm, PERINGATAN)
        k.drawRightString(A4[0] - 22 * mm, 11 * mm, f"Halaman {d.page}")
        k.restoreState()

    b = BytesIO()
    SimpleDocTemplate(b, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title=f"Laporan {NAMA}", author=NAMA, subject="Demonstrasi akademik").build(e, onFirstPage=kaki, onLaterPages=kaki)
    return b.getvalue()
