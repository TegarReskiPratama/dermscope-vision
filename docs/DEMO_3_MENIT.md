# Alur demo tiga menit

Alur ini untuk membuka ujian atau memperkenalkan aplikasi. Untuk paparan lengkap sekitar tujuh menit, pakai halaman **Mode presentasi
UAP**, yang juga menyediakan catatan pembicara.

## Persiapan

- Buka aplikasi 5 menit sebelumnya. Bila memakai versi online, server mungkin perlu bangun dan mengunduh bobot.
- Buka halaman Satu foto dan pastikan ConvNeXt-Tiny dan ResNet50 berstatus **siap**.
- Pakai foto contoh bawaan. Jangan memakai foto orang yang bisa dikenali.
- Matikan **Kurangi gerakan** di kaki halaman bila animasi ingin diperlihatkan.

## Urutan

| Waktu | Halaman | Yang dilakukan | Yang disampaikan |
|---|---|---|---|
| 0.00–0.20 | Beranda | Tekan **Pisahkan lapisan**, lalu tunjuk epidermis dan dermis | "Banyak penyakit kulit tampak mirip. Penelitian ini membandingkan dua arsitektur untuk 10 kelas, lalu memeriksa alasan di balik prediksinya." |
| 0.20–0.45 | Alur penelitian | Pilih tahap 3, 5, dan 10 pada garis waktu | "Dari 27.153 citra, 26.412 lolos pemeriksaan. Data dibagi per grup supaya foto yang mirip tidak bocor ke data uji, dan data uji dikunci sampai checkpoint dipilih." |
| 0.45–1.15 | Perbandingan | Tunjuk kartu jawaban, lalu grafik interval | "ConvNeXt-Tiny mencapai akurasi 82,68% dan macro-F1 0,7612. ResNet50 80,33% dan 0,7317. Intervalnya tidak memuat nol, jadi keunggulannya konsisten." |
| 1.15–1.40 | Perbandingan XAI | Pilih tujuan yang berbeda pada tombol | "LIME paling setia terhadap model, Grad-CAM++ paling cepat, dan SHAP menunjukkan arah kontribusi. Tidak ada satu metode yang menang di semua ukuran." |
| 1.40–2.10 | Satu foto | Pilih **Foto contoh**, buka Psoriasis, tekan **Analisis foto** | "Berkas diperiksa, lalu cakupannya, baru kedua model menghitung skor 10 kelas." |
| 2.10–2.25 | Satu foto | Ganti ke Kucing, tekan **Analisis foto** | "Gambar di luar cakupan dijawab 'Maaf, gambar tidak diketahui.' Nama penyakit dan skor tidak ditampilkan." |
| 2.25–2.45 | Penjelasan prediksi | Buat peta Grad-CAM++ untuk hasil psoriasis | "Peta menunjukkan bagian yang memengaruhi skor, bukan bagian yang pasti sakit." |
| 2.45–3.00 | Keterbatasan | Gulir sampai kesimpulan yang tidak boleh ditarik | "Datanya dari satu sumber, belum ada uji eksternal, dan aplikasi ini tidak menggantikan dokter." |

Bila masih ada waktu, buka **Banyak foto** dengan tiga berkas atau **Kamera** dari ponsel.

## Bila bobot belum terpasang

Langkah 1.40 dan 2.25 berubah. Pada foto psoriasis, aplikasi menunjukkan pemeriksaan berkas, mutu, dan cakupan, lalu menjelaskan bahwa
bobot belum dipasang. Penolakan foto kucing tetap berjalan seperti biasa. Untuk bagian penjelasan, pakai halaman **Eksplorasi XAI** yang
memperagakan cara kerja ketiga metode. Katakan terus terang bahwa prediksi menunggu bobot, dan jangan menunjukkan hasil dari sumber lain.

## Pertanyaan yang sering muncul

- **Mengapa hasilnya 82,68% dan bukan lebih tinggi?** Kelas ruam seperti Atopic Dermatitis dan Eczema memang mirip, dan kelasnya tidak
  seimbang. Lihat halaman Analisis kesalahan.
- **Mengapa Watermark Guard tidak dipakai?** Macro-F1 turun 3,900 poin pada ConvNeXt-Tiny dan 18,047 poin pada ResNet50, sedangkan
  manfaatnya terhadap watermark belum terbukti.
- **Apakah XAI yang terbaik berarti paling akurat?** Tidak. Fidelity gain mengukur kesetiaan peta terhadap model, bukan ketepatan medis.

Jawaban yang lebih lengkap ada di halaman **Tanya jawab UAP**.
