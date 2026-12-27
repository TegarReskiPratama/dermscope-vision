# Ringkasan temuan model dan XAI

Semua angka berasal dari run `01_da4ec591c01c` pada 3.961 citra uji yang sama. Bukti lengkap, grafik, dan batasnya ada di
aplikasi.

## Model mana yang lebih baik?

**ConvNeXt-Tiny (CN-O2)**, tanpa Watermark Guard dan dengan tahap terakhir dilatih ulang. Model ini lebih tinggi dari ResNet50 (RN-O2)
pada delapan dari delapan ukuran, dan pada 10 dari 10 kelas menurut F1.

| Ukuran | ConvNeXt-Tiny (CN-O2) | ResNet50 (RN-O2) |
|---|---:|---:|
| Akurasi | 0,82681 | 0,80333 |
| Balanced accuracy | 0,76531 | 0,73219 |
| Macro precision | 0,75992 | 0,73266 |
| Macro recall | 0,76531 | 0,73219 |
| Macro-F1 | 0,76121 | 0,73168 |
| Weighted F1 | 0,82775 | 0,80260 |
| Top-3 accuracy | 0,96996 | 0,96238 |
| Macro AUC one-vs-rest | 0,97886 | 0,97297 |
| Parameter | 27.827.818 | 23.528.522 |
| Ukuran bobot FP32 | 106,3 MiB | 90,1 MiB |
| Waktu per citra di RTX 4060 Laptop, batch 32 | 2,27 ms | 2,66 ms |

**Seberapa pasti selisihnya?** Akurasi ConvNeXt-Tiny lebih tinggi 2,348 poin persentase dengan interval 95% [1,072; 3,625].
Macro-F1 lebih tinggi 2,954 poin dengan interval [1,188; 4,619]. Interval dihitung dari 2.000 bootstrap berpasangan per grup citra. Keduanya
tidak memuat nol, jadi keunggulannya konsisten pada citra uji ini.

**Mengapa macro-F1 penting?** Kelas terbesar punya 7.967 citra dan kelas terkecil 1.149. Akurasi mudah terangkat oleh kelas besar, sedangkan
macro-F1 memberi bobot yang sama pada setiap kelas.

**Kapan ResNet50 masih layak dipertimbangkan?** Saat ukuran berkas penting, karena bobotnya lebih kecil. ResNet50 juga lebih tinggi pada
recall Tinea (0,7184 dibanding 0,6980) dan sedikit lebih jarang melewatkan BCC (53 dibanding 55 dari 497).

**Yang perlu diwaspadai**

- ConvNeXt-Tiny masih melewatkan 23 dari 470 citra melanoma, dan ResNet50 melewatkan 50. Angka ini terlalu besar untuk keputusan medis.
- Kelas tersulit adalah Atopic Dermatitis dengan F1 0,5895, sedangkan yang termudah Melanoma dengan F1 0,9541.
- Pada epoch terbaik, macro-F1 latih lebih tinggi 17,29 poin dari validasi untuk ConvNeXt-Tiny dan 23,64 poin untuk ResNet50. Ini tanda overfitting.
- Setiap konfigurasi hanya dilatih dengan satu seed, dan belum ada uji pada data dari sumber lain.

## Apa pengaruh fine-tuning dan Watermark Guard?

- Membuka tahap terakhir menaikkan macro-F1 sebesar 8,479 poin pada ConvNeXt-Tiny dan 6,792 poin pada ResNet50.
- Watermark Guard menurunkan macro-F1 sebesar 3,900 poin pada ConvNeXt-Tiny dan 18,047 poin pada ResNet50. Karena itu kedua model terpilih tidak memakainya.
- Menutup watermark mengganti prediksi pada 45% citra ConvNeXt-Tiny dan 42% citra ResNet50 (n = 60). Model ikut memperhatikan watermark, jadi
  hasil pada foto tanpa watermark bisa berbeda.

## XAI mana yang terbaik?

Jawabannya bergantung pada tujuan. Tidak ada metode yang menang di semua ukuran, dan ketiga ukuran sengaja tidak digabung menjadi
satu skor.

| Model | Metode | Fidelity gain | Stabil antar-seed | Stabil terhadap kecerahan | Detik per peta (GPU) |
|---|---|---:|---:|---:|---:|
| CN-O2 | Grad-CAM++ | +0,00870 | 1,00000 | 0,98993 | 0,01218 |
| CN-O2 | LIME | +0,34487 | 0,75213 | 0,82720 | 3,88340 |
| CN-O2 | SHAP | +0,21265 | 1,00000 | 0,96282 | 2,53885 |
| RN-O2 | Grad-CAM++ | +0,15864 | 1,00000 | 0,99886 | 0,01096 |
| RN-O2 | LIME | +0,33232 | 0,67154 | 0,75630 | 4,07809 |
| RN-O2 | SHAP | +0,23716 | 1,00000 | 0,92930 | 2,63841 |

- **LIME untuk menjelaskan satu keputusan dengan teliti.** Fidelity gain-nya tertinggi pada kedua model. Artinya, mengaburkan piksel yang
  ditunjuk LIME paling banyak menurunkan skor dibanding mengaburkan piksel acak seluas sama. Kelemahannya lambat dan petanya
  berubah bila seed diganti.
- **Grad-CAM++ untuk pratinjau cepat.** Selesai sekitar 0,01 detik dan paling tahan terhadap perubahan kecerahan. Pada ConvNeXt-Tiny
  gain-nya hampir nol, dan menjadi negatif (−0,01295 dan −0,01630) ketika 20% dan 30% piksel dikaburkan.
- **SHAP untuk melihat bagian yang mendukung dan menurunkan skor.** Hasilnya sama setiap kali diulang, dengan gain dan waktu di antara
  dua metode lain.

Evaluasi ini memakai 20 citra, dua per kelas, dengan lima seed dan 600 peta. Jumlahnya kecil dan belum dinilai dokter, jadi urutan metode
dapat berubah pada sampel lain. Fidelity gain mengukur kesetiaan peta terhadap model, bukan ketepatan medis.

## Kesimpulan

Pada dataset dan protokol ini, ConvNeXt-Tiny dengan fine-tuning sebagian adalah model terbaik, dan LIME memberi penjelasan paling setia.
Kedua model masih peka terhadap watermark dan belum diuji pada data luar, sehingga aplikasi ini adalah demonstrasi akademik dan tidak
menggantikan diagnosis dokter.
