# DermScope Vision

**Beyond Skin. Beyond Prediction**

Portal riset dan aplikasi analisis citra kulit untuk penelitian *Klasifikasi Penyakit Kulit Menggunakan Arsitektur
ConvNeXt-Tiny dan ResNet50 dengan Explainable Artificial Intelligence*. Dibuat dengan Streamlit untuk UAP Praktikum Machine
Learning, Informatika, Universitas Muhammadiyah Malang.

- Aplikasi online: <https://tegarreskipratama-dermscope-vision-app-kbg7q4.streamlit.app/>
- Kode sumber: <https://github.com/TegarReskiPratama/dermscope-vision>

> Demonstrasi akademik. Hasil model tidak menggantikan diagnosis dokter.

Aplikasi memiliki 40 halaman dalam enam menu. Lima menu menjelaskan penelitian dari data mentah sampai kesimpulan. Menu
**Analisis foto** menerima satu foto, 2 sampai 10 foto sekaligus, atau potret kamera, lalu menghitung prediksi kedua model
dan peta penjelasannya. Gambar yang bukan foto kondisi kulit dijawab dengan "Maaf, gambar tidak diketahui."

## Status paket ini

| Versi | Status | Keterangan |
|---|---|---|
| Lokal | Siap dipakai | Semua halaman terbuka tanpa bobot. Pemeriksaan foto dan penolakan gambar sudah aktif. |
| Prediksi penyakit | Menunggu bobot | Bobot hasil pelatihan belum tersedia di sini. Pasang dari `01_da4ec591c01c_penuh.zip` dengan langkah di bawah. |
| Siap deploy | Siap | Kode ada di repositori [TegarReskiPratama/dermscope-vision](https://github.com/TegarReskiPratama/dermscope-vision), branch `main`. |
| Online | Berjalan | Alamat di atas sudah diperiksa sebagai pengunjung pada 27 Desember 2026. Setiap push ke `main` langsung diterapkan. Nama penyakit baru muncul setelah bobot dipasang. |

Daftar fitur beserta aset yang masih diperlukan ada di [docs/STATUS_FITUR.md](docs/STATUS_FITUR.md).

## Menjalankan di Windows

Perlu Python 3.12, sekitar 2 GB ruang disk, dan koneksi internet untuk pemasangan pertama. Python 3.13 dan 3.14 juga didukung, dengan
versi pustaka yang sedikit lebih baru daripada lingkungan penelitian.

Ekstrak ZIP lebih dahulu ke folder pendek seperti `D:\DermScope`. Jangan menjalankannya dari dalam ZIP.

**Cara cepat.** Klik dua kali `jalankan.bat`. Berkas ini menyiapkan lingkungan Python, memasang pustaka, lalu membuka aplikasi
di browser.

**Lewat PowerShell**, dari folder proyek:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Browser terbuka di `http://localhost:8501`. Hentikan aplikasi dengan `Ctrl+C` di jendela perintah.

## Menjalankan di Linux atau macOS

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## Memasang bobot model

Bobot CN-O2 (106,3 MiB) dan RN-O2 (90,1 MiB) ada di arsip `01_da4ec591c01c_penuh.zip`, yang dibuat sel 208 notebook di folder
`hasil_uap\penuh`. Aplikasi tidak pernah menggantinya dengan bobot ImageNet atau bobot acak.

**Cara cepat di Windows.** Seret arsip itu ke ikon `pasang_bobot.bat`.

**Lewat perintah:**

```powershell
# 1. Periksa arsip tanpa mengubah apa pun
.\.venv\Scripts\python.exe tools\prepare_assets.py --source "D:\lokasi\01_da4ec591c01c_penuh.zip" --verify-only

# 2. Pasang bobot dan log pelatihan, serta siapkan salinan untuk GitHub Release di folder rilis
.\.venv\Scripts\python.exe tools\prepare_assets.py --source "D:\lokasi\01_da4ec591c01c_penuh.zip" --rilis

# 3. Kalibrasi ambang penolakan untuk bobot tersebut (mengunduh sekitar 450 MB foto berlisensi terbuka)
.\.venv\Scripts\python.exe tools\calibrate_ood.py --data-terbuka

# 4. Pastikan semuanya cocok
.\.venv\Scripts\python.exe tools\verify_project.py
```

Di Linux, ganti awal setiap perintah menjadi `.venv/bin/python`.

Yang dilakukan setiap langkah:

- **prepare_assets** mencocokkan urutan 10 kelas, metrik delapan konfigurasi, SHA-256, dan jumlah parameter dengan notebook.
  Kode Python di dalam arsip tidak pernah dijalankan. Bila angkanya berasal dari eksperimen lain, pemasangan dihentikan.
- Bila `--source` diarahkan ke folder run `01_da4ec591c01c` (bukan ZIP), berkas `evaluation/*_prob.npz` ikut dibaca. Kurva ROC,
  diagram kalibrasi, ECE, log loss, dan skor Brier lalu tampil di halaman ROC dan kalibrasi.
- **calibrate_ood** menentukan kapan sebuah model harus menahan jawabannya. Tanpa langkah ini, hasil foto bebas ditahan dengan
  pesan "Pemeriksaan gambar di luar cakupan belum tervalidasi."

## Memeriksa dan menguji

```powershell
.\.venv\Scripts\python.exe tools\verify_project.py          # data, bobot, penyaring, dan kebersihan berkas
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest                        # seluruh uji otomatis
```

Hasil pengujian yang sudah dijalankan, termasuk yang belum diuji, ada di [docs/HASIL_UJI.md](docs/HASIL_UJI.md).

## Menerbitkan ke Streamlit Community Cloud

1. Pasang bobot dan kalibrasi seperti langkah di atas, lalu unggah `config.json` dan `ood_config.json` yang dihasilkan ke GitHub.
   `.gitignore` sudah mengecualikan bobot, rahasia, dan cache.
2. Unggah arsip `01_da4ec591c01c_penuh.zip`, atau `CN-O2.pt` dan `RN-O2.pt` dari folder `rilis`, ke GitHub Release dengan tag `bobot-v1`.
   Aplikasi mengunduhnya sendiri sesuai `models/sumber.json`.
3. Buka [formulir Deploy yang sudah terisi](https://share.streamlit.io/deploy?repository=TegarReskiPratama/dermscope-vision&branch=main&mainModule=app.py),
   lalu tekan **Deploy**. Python 3.12, 3.13, dan 3.14 sama-sama didukung, dan repositori publik tidak memerlukan Secrets.
4. Setelah selesai, periksa log dan buka URL-nya dari jendela penyamaran.

Rincian setiap langkah, termasuk repositori privat, Secrets, dan batas RAM, ada di [docs/PANDUAN_DEPLOY.md](docs/PANDUAN_DEPLOY.md).

## Masalah yang sering muncul

| Gejala | Yang perlu dilakukan |
|---|---|
| `ModuleNotFoundError` | Perintah dijalankan dengan Python lain. Pakai `.\.venv\Scripts\python.exe -m ...`, lalu ulangi pemasangan `requirements.txt`. |
| `torch` dan `torchvision` bentrok | Di Python 3.12, keduanya harus 2.8.0 dan 0.23.0 versi CPU. Hapus folder `.venv`, buat lagi, dan pasang hanya dari `requirements.txt`. Jangan memasangnya di lingkungan CUDA milik notebook. |
| Pemasangan gagal dengan `No such file or directory` pada nama berkas yang panjang | Windows membatasi panjang jalur. Pindahkan proyek ke folder pendek seperti `D:\DermScope`, lalu ulangi. |
| Pemasangan gagal karena versi Python | Gunakan Python 3.12, 3.13, atau 3.14. Periksa dengan `py -0`. |
| Aplikasi online lambat saat pertama dibuka | Aplikasi yang tidur harus menyala dan mengunduh bobot lagi. Tunggu sampai status kedua model menjadi siap. |
| Aplikasi online berhenti karena RAM | Tekan **Reboot app**. Pakai mode Cepat untuk peta penjelasan. Pasang ulang bobot dengan `--ringkas` untuk memperkecil unduhan. |
| GitHub menolak berkas besar | GitHub menolak berkas di atas 100 MiB. Jangan memasukkan `model.pt` ke Git, unggah lewat Release. |
| Kamera tidak muncul | Izinkan kamera di ikon gembok pada bilah alamat. Kamera hanya bekerja di `localhost` atau HTTPS. Unggah foto sebagai gantinya. |
| Peta penjelasan gagal dibuat | Pakai mode Cepat atau satu metode saja, lalu coba lagi. Metode lain yang sudah selesai tetap tampil. |
| Status bobot "gagal diunduh" | Lihat log aplikasi. `HTTP 404` berarti Release `bobot-v1` belum berisi bobot, nama di `models/sumber.json` salah, atau repositorinya privat tanpa token. |

## Susunan folder

```text
app.py                  pintu masuk aplikasi
views/                  satu berkas untuk setiap halaman
core/                   data, praproses, inferensi, penyaring, XAI, ekspor, dan sesi
ui/                     tema, grafik, navigasi, dan komponen beranimasi
static/                 logo, huruf, dan skrip 3D yang disajikan ke browser
assets/                 foto contoh berlisensi, figur notebook, dan sumber skrip 3D
data/public/            30 berkas ringkasan penelitian beserta manifest dan checksum
models/CN, models/RN    tempat bobot (kosong sampai dipasang)
models/sumber.json      GitHub Release tempat aplikasi mengunduh bobot
models/domain/          penyaring foto di luar cakupan
tools/                  pemasangan bobot, kalibrasi, uji eksternal, dan pemeriksaan proyek
tests/                  uji unit, integrasi, dan smoke
docs/                   sumber data, hasil uji, panduan deploy, batasan, dan catatan desain
```

## Dokumen lain

- [Ringkasan temuan model dan XAI](docs/RINGKASAN_TEMUAN.md)
- [Sumber data dan cara angka diperoleh](docs/SUMBER_DATA.md)
- [Batasan penelitian dan aplikasi](docs/BATASAN.md)
- [Alur demo tiga menit](docs/DEMO_3_MENIT.md)
- [Keputusan desain dari enam referensi](docs/CATATAN_DESAIN.md)

## Privasi

Foto diproses di memori sesi dan hilang saat dihapus atau saat sesi berakhir. Aplikasi tidak menulis foto, EXIF, nama berkas,
atau prediksi ke disk, dan tidak mengirimkannya ke layanan lain. Laporan hanya memuat foto bila pengguna memintanya.

## Lisensi pihak ketiga

Huruf Plus Jakarta Sans dan JetBrains Mono memakai SIL OFL 1.1, three.js memakai MIT, dan bobot fitur penyaring berasal dari
torchvision (BSD 3-Clause). Teks lisensinya ada di [docs/lisensi](docs/lisensi). Sumber dan lisensi foto contoh ada di
[assets/contoh/LISENSI.md](assets/contoh/LISENSI.md). Kode proyek ini belum diberi lisensi. Pemiliknya dapat menambahkan berkas
`LICENSE` bila ingin mengizinkan pemakaian ulang.
