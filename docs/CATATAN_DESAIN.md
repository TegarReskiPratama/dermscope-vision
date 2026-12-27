# Catatan desain

DermScope Vision memakai nama dan tagline "Beyond Skin. Beyond Prediction". Enam halaman MotionSites dan satu aplikasi App Store menjadi
acuan suasana dan fungsi. Tidak ada kode, gambar, video, logo, atau teks dari sumber itu yang dipakai. Semua ilustrasi, skrip 3D, ikon
merek, dan animasi dibuat untuk proyek ini.

**Batas akses.** Dari lingkungan pengerjaan, halaman MotionSites hanya terbaca sebagai ringkasan teks. Animasi aslinya tidak dapat
diputar, jadi kesesuaian visual dinilai dari ringkasan itu dan dari uraian dalam dokumen spesifikasi, bukan dari perbandingan
berdampingan.

## Keputusan adaptasi enam referensi

| Referensi | Yang diambil | Penerapan di aplikasi | Yang tidak dipakai |
|---|---|---|---|
| [Geno Trace](https://motionsites.ai/design/geno-trace) | Latar gelap, tulisan putih tebal, cahaya jingga, dan untaian yang mengalir | Kepala setiap halaman memakai pita kolagen tiga serat. Di Alur penelitian, pita yang sama menyambungkan 14 tahap | Untai DNA diganti kolagen, karena kolagen adalah bagian kulit |
| [Mind-body healing](https://motionsites.ai/design/mind-body-healing) | Lavender, merah muda, dan lapisan jaringan yang lembut | Penampang kulit di Eksplorasi dataset dan Privasi dan panduan, untuk membedakan foto klinis dari dermoskopi | Janji penyembuhan |
| [Bio-active](https://motionsites.ai/design/bio-active) | Aliran biru yang berputar | Pusaran saat foto dianalisis atau peta dihitung | Pusaran tidak dipakai sebagai hiasan tanpa pekerjaan nyata |
| [Cardia-3D](https://motionsites.ai/design/cardia-3d) | Objek 3D tembus pandang dengan label anatomi | Beranda menampilkan lensa dermoskop, epidermis, dermis, dan hipodermis. Lapisannya dapat dipisah, disatukan, dan dihentikan | Organ jantung diganti kulit |
| [Heart-health dashboard](https://motionsites.ai/design/heart-health-dashboard) | Susunan kartu dari jawaban ke rincian | Angka utama di atas, lalu grafik, lalu tabel. Dipakai di perbandingan model, kelas, dan XAI | Angka kesehatan pengguna, karena aplikasi tidak memilikinya |
| [DNA helix](https://motionsites.ai/design/dna-helix) | Detail mikroskopis, angka, dan garis yang bergerak | Rangkaian citra, fitur, probabilitas, dan peta di Beranda. Animasi cara kerja Grad-CAM++, LIME, dan SHAP di Eksplorasi XAI | Gen dan mutasi, karena penelitian ini memakai citra |

## Fitur dari DermScope di App Store

| Gagasan | Fitur di aplikasi ini |
|---|---|
| Pengambilan foto yang konsisten | Kamera 720p, pemeriksaan mutu, alat potong, dan panduan memotret |
| Mengukur lesi dengan kalibrasi | Ukur bercak dengan koin Rupiah, penggaris, atau ukuran sendiri sebagai acuan |
| Linimasa satu bercak | Jurnal bercak dengan geser banding, grafik ukuran, dan berkas yang dapat dibuka lagi |
| Privasi | Foto hanya di memori sesi, dengan tombol hapus semua |
| Ringkasan yang dapat dibagikan | Laporan PDF, CSV, dan PNG peta |

Aplikasi di App Store itu bernama mirip, tetapi tidak terhubung dengan proyek ini. Bila aplikasi akan dipakai di luar tugas akademik,
pemiliknya perlu memeriksa ketersediaan nama lebih dahulu.

## Logo

Lambang berupa lensa dermoskop dengan tiga lapisan kulit di dalamnya dan satu titik cahaya jingga. Lapisan bergerak pelan seperti
napas, lalu cahaya melintas di tepi lensa. Tersedia versi terang, gelap, ringkas, diam, dan bergerak di `static/brand`. Ukuran kecil di
bilah atas tetap terbaca karena lambangnya hanya memakai tiga bentuk.

## Warna dan huruf

| Peran | Warna | Pemakaian |
|---|---|---|
| Biru tua | `#08162B` | Kepala halaman, latar adegan 3D |
| Biru utama | `#2156CE` | Tombol, tautan, dan ConvNeXt-Tiny |
| Jingga | `#D9602B` | ResNet50 dan aksen pilihan |
| Toska, magenta, ungu | `#0B8FA3`, `#D23F77`, `#6D4BD8` | Grad-CAM++, LIME, dan SHAP |

Satu warna selalu mewakili hal yang sama di semua grafik. Setiap seri juga dibedakan dengan bentuk penanda atau label, sehingga tetap
terbaca tanpa warna. Kombinasi warna diperiksa dengan simulasi buta warna. Huruf memakai Plus Jakarta Sans, dan angka teknis memakai
JetBrains Mono. Keduanya disimpan di dalam proyek.

Peta LIME dan SHAP memakai merah untuk bagian yang mendukung skor dan biru untuk bagian yang menurunkannya, sama seperti di notebook.
Grad-CAM++ hanya memiliki satu arah, jadi memakai merah sampai kuning.

## Animasi

- Gerak dipakai untuk menjelaskan urutan, struktur, atau pekerjaan yang sedang berjalan.
- Semua animasi berhenti atau menjadi diam bila sistem pengguna meminta gerak dikurangi, atau bila sakelar **Kurangi gerakan** di kaki
  halaman dinyalakan.
- Animasi berhenti dihitung saat tidak terlihat di layar.
- Bila WebGL tidak tersedia, adegan 3D diganti gambar SVG dengan label dan tombol yang sama.
- Isi penting tidak pernah hanya ada di dalam animasi.

## Ponsel

Menu berubah menjadi laci, kisi menjadi satu atau dua kolom, dan matriks 10 × 10 tetap dapat digeser serta dibuka sebagai tabel. Label
grafik dipersingkat pada layar sempit. Seluruh 40 halaman diperiksa pada lebar 390, 768, dan 1440 piksel.

## Skrip 3D dan animasi

Sumbernya ada di `assets/sumber-js` dan hasil bangunnya di `static/js`. Untuk mengubahnya, perlu Node.js:

```bash
cd assets/sumber-js
npm install
npm run build
```

Setelah itu, mulai ulang server Streamlit supaya versi baru dimuat.
