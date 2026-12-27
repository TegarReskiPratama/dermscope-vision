"""Teks ilustrasi tiga metode XAI. Dipakai halaman eksplorasi dan halaman penjelasan prediksi."""

from core.pengaturan import METODE
from ui.grafik import WARNA_XAI

RINGKAS = {
    "Grad-CAM++": ("cam", "Membaca aktivasi pada lapisan konvolusi terakhir, lalu memperbesar peta 7 × 7 menjadi 224 × 224.",
                   [("Arti warna", "Terang berarti aktivasi positif lebih kuat"), ("Pada penelitian", "features[-1] dan layer4[-1]"), ("Lama", "Satu kali maju dan mundur")]),
    "LIME": ("lime", "Menutup potongan gambar secara acak ratusan kali, lalu mencari potongan yang paling mengubah skor.",
             [("Arti warna", "Merah mendukung, biru menurunkan"), ("Pada penelitian", "1.000 sampel, sekitar 100 segmen"), ("Lama", "Ratusan sampai ribuan prediksi")]),
    "SHAP": ("shap", "Membagi gambar menjadi blok bertingkat dan menghitung andil tiap blok terhadap skor.",
             [("Arti warna", "Merah mendukung, biru menurunkan"), ("Pada penelitian", "Partition, sampai 500 evaluasi, blur 31"), ("Lama", "Ratusan prediksi")]),
}


def isi_konsep() -> list[dict]:
    return [dict(g=RINGKAS[m][0], judul=m, warna=WARNA_XAI[m], teks=RINGKAS[m][1], butir=RINGKAS[m][2]) for m in METODE]
