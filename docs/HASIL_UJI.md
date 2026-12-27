# Hasil uji

Diuji pada 27 Desember 2026 di Ubuntu 24.04 dengan Python 3.12 dan 3.14, 4 inti CPU, tanpa GPU. Browser: Chrome for Testing 159 lewat
Playwright.
Status yang dipakai hanya LULUS, GAGAL, dan BELUM DIUJI.

**Ringkasan.** 397 uji otomatis LULUS dan tidak ada yang GAGAL. Prediksi dan peta XAI dengan bobot hasil pelatihan **BELUM DIUJI**, karena
arsip `01_da4ec591c01c_penuh.zip` tidak termasuk berkas yang diterima. Aplikasi yang online di Streamlit Community Cloud sudah diperiksa
sebagai pengunjung. Pemakaian di Windows **BELUM DIUJI**.

## Bobot tiruan dan bobot asli

Uji alur prediksi memakai arsitektur asli dengan bobot acak, yang dibuat di folder sementara dan ditandai "UJI TEKNIS". Uji ini
membuktikan bahwa alurnya benar, bukan bahwa prediksinya tepat. Bobot itu tidak ada di paket ini, dan aplikasi menolaknya pada
pemakaian biasa. Kualitas penolakan gambar diuji terpisah dengan foto sungguhan, lihat bagian di bawah.

## Uji otomatis

| Perintah | Status | Hasil |
|---|---|---|
| `python -m pytest` | LULUS | 397 uji di Python 3.12 dan 3.14, 0 gagal, 0 dilewati, sekitar 2 menit |
| `python tools/verify_project.py` | LULUS | Struktur, dependensi, data, penyaring, dan kebersihan berkas. Bobot dan ambang penolakan berstatus BELUM |
| `python -m pip install -r requirements.txt` di lingkungan baru | LULUS | Python 3.12, 3.13, dan 3.14. 18 sampai 29 detik dengan pip dan 7 detik dengan uv, sekitar 1,8 GB. `pip check` tanpa konflik |
| Kompilasi semua berkas Python | LULUS | 100 berkas |

| Berkas uji | Jumlah | Cakupan |
|---|---:|---|
| `tests/unit/test_data_riset.py` | 26 | Checksum, 10 kelas, 8 konfigurasi, 4 garis keturunan, jumlah per bagian, metrik dari matriks konfusi, interval, 600 peta, NA tetap NA, tanpa identitas |
| `tests/unit/test_praproses.py` | 28 | Berkas kosong, ekstensi palsu, terpotong, bergerak, terlalu besar, terlalu kecil, EXIF, transparan, masukan sama dengan notebook |
| `tests/unit/test_model.py` | 25 | Jumlah parameter, Watermark Guard, kontrak config.json, kelas tertukar, mode uji, checksum |
| `tests/unit/test_penyaring.py` | 28 | Keputusan pada foto contoh, gambar asing buatan, berkas penyaring yang berubah, kalibrasi yang tidak sah |
| `tests/unit/test_ekspor.py` | 16 | CSV, PDF, dan PNG tanpa kelas atau skor yang ditolak, tanpa EXIF, dan aman dari formula |
| `tests/unit/test_format_dan_ukur.py` | 26 | Format angka Indonesia, ukuran dalam milimeter, ekspor dan impor jurnal |
| `tests/integration/test_bobot.py` | 41 | Bobot hilang, checksum salah, folder tertukar, unduhan gagal, percobaan ulang, token, batas ukuran, arsip utuh di Release, unduhan di latar |
| `tests/integration/test_analisis.py` | 19 | Satu dan dua model, penolakan, abstain, kegagalan teknis, foto polos, batch campuran |
| `tests/integration/test_paritas_xai.py` | 31 | Probabilitas dan tiga jenis peta dibandingkan dengan kode inferensi notebook |
| `tests/integration/test_alur_halaman.py` | 19 | Persetujuan, unggah satu dan banyak, kamera, ganti pilihan, penjelasan, hapus, dua sesi, mode demonstrasi |
| `tests/integration/test_alat.py` | 25 | Pemasangan bobot, arsip berbahaya, kalibrasi, uji eksternal, dan metrik dibanding scikit-learn |
| `tests/smoke/test_halaman.py` | 83 | 40 halaman dibuka dengan dan tanpa bobot |
| `tests/smoke/test_paket.py` | 30 | Server menyala, berkas statis, .gitignore, versi dipin, lisensi, tautan dokumen, asal bobot, kebersihan paket |

## Uji penerimaan

### Instalasi dan navigasi

| Pemeriksaan | Status | Hasil |
|---|---|---|
| Instalasi di lingkungan bersih, Linux CPU | LULUS | pip dan uv |
| Server menyala tanpa bobot | LULUS | `/_stcore/health` dan berkas statis menjawab 200 |
| Pemakaian pertama di komputer baru | LULUS | Diuji dengan folder pengguna kosong. Browser terbuka tanpa menunggu isian email |
| 40 halaman terbuka tanpa galat | LULUS | Lewat AppTest dan browser, dengan dan tanpa bobot |
| Tidak ada pemuatan berulang | LULUS | 12 halaman. Satu kali jalan di desktop, dua kali di ponsel karena lebar layar dikenali lebih dahulu |
| Alamat bertingkat, seperti di Streamlit Community Cloud | LULUS | Dijalankan di `/lapis/+/`. Halaman, huruf, dan adegan 3D termuat |
| Galat teknis tidak tampil ke pengunjung | LULUS | `showErrorDetails = "none"` |
| Instalasi dan pemakaian di Windows | BELUM DIUJI | Tautan paket PyTorch untuk Windows sudah dipastikan aktif. `jalankan.bat` dan `pasang_bobot.bat` belum pernah dijalankan |

### Data penelitian

| Pemeriksaan | Status | Hasil |
|---|---|---|
| 10 kelas, 8 konfigurasi, 4 garis keturunan, 3.961 citra uji | LULUS | Sama dengan keluaran notebook |
| Metrik dihitung ulang dari matriks konfusi | LULUS | 8 konfigurasi, selisih di bawah pembulatan |
| Interval bertanda benar dan searah | LULUS | Semua kontras |
| 6 kombinasi XAI dan 600 peta | LULUS | 600 peta sah |
| NA tetap NA, dan satuan konsisten | LULUS | pp, persen, detik, dan milidetik |

### Tampilan

| Pemeriksaan | Status | Hasil |
|---|---|---|
| Lebar 1440, 768, dan 390 piksel | LULUS | 40 halaman, tanpa gulir mendatar dan tanpa galat konsol |
| Papan ketik | LULUS | Fokus terlihat pada 16 perhentian pertama di Beranda |
| Kontras dan struktur, axe-core WCAG A dan AA | LULUS | 40 halaman ditambah hasil, penjelasan, dan riwayat. Label kontrol nonaktif dikecualikan sesuai WCAG |
| Tanpa WebGL | LULUS | Gambar SVG pengganti tampil, tombolnya bekerja |
| Gerak dikurangi | LULUS | Lewat pengaturan sistem dan lewat sakelar di aplikasi |
| Unduhan CSV, PDF, dan PNG | LULUS | Diunduh di browser lalu diperiksa. PDF dua halaman, tanpa EXIF |

### Foto dan sesi

| Pemeriksaan | Status | Hasil |
|---|---|---|
| Berkas kosong, palsu, rusak, bergerak, terlalu besar, orientasi EXIF | LULUS | Ditolak atau diperbaiki dengan pesan yang sesuai |
| Batch campuran, 2 sampai 10 foto | LULUS | Satu berkas rusak tidak menghentikan foto lain |
| Kamera dengan perangkat tiruan browser | LULUS | 1280 × 720, potret diproses sampai keputusan |
| Izin kamera ditolak | LULUS | Muncul keterangan dan tautan ke unggah foto |
| Kamera sungguhan di laptop atau ponsel | BELUM DIUJI | Tidak ada perangkat kamera di lingkungan uji |
| Hapus satu dan hapus semua | LULUS | Tidak ada foto yang tertinggal di memori sesi |
| Dua pengunjung | LULUS | Hasil tidak terlihat di sesi lain |

### Bobot dan prediksi

| Pemeriksaan | Status | Hasil |
|---|---|---|
| Bobot hilang, checksum salah, folder tertukar, urutan kelas salah, mode uji | LULUS | Semua ditolak dengan alasan |
| Unduhan bobot dari GitHub Release | LULUS | Server tiruan dan satu Release publik sungguhan. Checksum, ukuran, atau tag yang salah ditolak |
| Unduhan arsip hasil pelatihan yang utuh, di latar | LULUS | Server HTTPS tiruan dan arsip 196 MiB berbobot tiruan. Halaman lain tetap terbuka selama unduhan, lalu kedua model siap dari satu unduhan |
| Unduhan dari repositori privat dengan token asli | BELUM DIUJI | Baru diuji dengan server tiruan |
| Satu model, dua model, dan pergantian foto | LULUS | Hasil lama disembunyikan saat masukan berubah |
| Penolakan "Maaf, gambar tidak diketahui." | LULUS | Teks tepat. Nama kelas, skor, dan peta tidak ada di halaman, CSV, PDF, dan riwayat |
| Paritas probabilitas dan peta dengan kode notebook | LULUS | Bobot tiruan yang sama menghasilkan angka yang sama untuk Grad-CAM++, LIME, dan SHAP pada kedua arsitektur |
| Hasil di Python 3.12 dan 3.14 | LULUS | Bobot tiruan yang sama memberi probabilitas dan peta Grad-CAM++, LIME, serta SHAP yang identik pada kedua arsitektur |
| Prediksi, XAI, dan paritas dengan bobot CN-O2 dan RN-O2 asli | BELUM DIUJI | Menunggu arsip bobot |
| Kurva ROC, kalibrasi, dan ECE dari probabilitas asli | BELUM DIUJI | Menunggu folder run. Perhitungannya diuji dengan data tiruan |
| Ambang penolakan untuk CN-O2 dan RN-O2 | BELUM DIUJI | `calibrate_ood.py --data-terbuka` berjalan penuh dengan bobot tiruan, 76 detik |
| Uji eksternal | BELUM DIUJI | Belum ada data. Alatnya diuji dengan data tiruan |

### Paket dan penerbitan

| Pemeriksaan | Status | Hasil |
|---|---|---|
| ZIP dapat diekstrak dan dijalankan dari folder lain | LULUS | Diperiksa dengan `verify_project.py --zip`, lalu dijalankan dari folder yang namanya memakai spasi. Unggahan satu foto dan lima foto dicoba di browser |
| Tidak ada token, foto privat, dataset, bobot, atau cache di paket | LULUS | Pemindaian nama dan isi berkas |
| Git tidak mengubah isi berkas dan tidak memuat bobot | LULUS | Diuji dengan pengaturan akhir baris Windows |
| Repositori GitHub | LULUS | Klon baru sama dengan proyek, aplikasinya terbuka, dan uji unit serta smoke lulus dari klon itu |
| Streamlit Community Cloud | LULUS | <https://tegarreskipratama-dermscope-vision-app-kbg7q4.streamlit.app/> dengan Python 3.14. 40 halaman terbuka tanpa galat, umumnya 3 sampai 9 detik. Satu pembukaan pertama perlu 38 detik dan tidak terulang |
| Foto di aplikasi online | LULUS | Satu foto, empat foto campuran, kamera tiruan, PDF, dan lebar ponsel. Kucing dan grafik ditolak, foto kulit lolos pemeriksaan |

## Kualitas penolakan gambar pada foto sungguhan

Penyaring diuji pada 4.879 gambar yang tidak dipakai untuk melatih atau memilih ambangnya.

| Ukuran | Hasil |
|---|---|
| AUROC | 0,9987 |
| Foto kulit dan dermoskopi yang diterima | 98,2% dari 1.333 |
| Gambar asing yang masih lolos | 2,03% dari 3.546 |
| Foto bagian tubuh tanpa keluhan yang masih lolos | 11,5% dari 296 |

Hasil lengkap per sumber dan per tipe kulit ada di [BATASAN.md](BATASAN.md). Penolakan 100% tidak dijamin.

## Beban CPU dan RAM

Dua utas CPU, arsitektur asli dengan bobot tiruan. Waktu tidak bergantung pada nilai bobot.

| Pekerjaan | ConvNeXt-Tiny | ResNet50 |
|---|---:|---:|
| Memuat bobot | 0,46 detik | 0,33 detik |
| Satu prediksi | 64 ms | 66 ms |
| Grad-CAM++ | 0,16 detik | 0,15 detik |
| LIME, mode Cepat | 4,45 detik | 2,81 detik |
| SHAP, mode Cepat | 10,19 detik | 2,64 detik |
| LIME, mode Standar | 59,61 detik | 60,88 detik |
| SHAP, mode Standar | 32,37 detik | 32,65 detik |

Pada mode Cepat, angka ConvNeXt-Tiny lebih besar karena memuat pustaka LIME dan SHAP untuk pertama kali. RAM tertinggi 1.310 MB.

## Masalah yang ditemukan dan diperbaiki

| Masalah | Perbaikan |
|---|---|
| Pemasangan di Streamlit Community Cloud gagal, karena aplikasi baru memakai Python 3.14 sedangkan daftar pustaka hanya cocok untuk 3.12 | Versi pustaka dipilih menurut versi Python, dan setiap versi diuji |
| Pemakaian pertama di komputer baru berhenti menunggu alamat email di terminal | `showEmailPrompt = false` di konfigurasi |
| Folder bobot dan folder ambang dapat berbeda bila lokasinya diatur lewat variabel lingkungan | Keduanya dibaca dari satu fungsi |
| Kegagalan unduhan bobot tidak menuliskan sebabnya di log | Log memuat kode HTTP dan nama server, tanpa token |
| Catatan peta yang gagal tertinggal setelah pengguna menghapus semua data | Ikut dihapus |
| Memasang bobot FP16 memuat berkas yang sama berulang kali | Dimuat sekali, waktu uji turun dari 24 menjadi 7 detik |
| Contoh perintah di halaman memakai warna dengan kontras rendah | Pewarnaan sintaks dimatikan |
| Satu ilustrasi tidak memiliki teks alternatif | Ditambahkan |
| Urutan batang pada grafik Atribusi watermark terbalik terhadap legenda | Disamakan |
| Batas interval dipisah koma, sama dengan tanda desimalnya | Memakai titik koma, misalnya [+1,072; +3,625] |

## Yang perlu diuji setelah bobot dipasang

1. Jalankan `tools/prepare_assets.py`, `tools/calibrate_ood.py --data-terbuka`, lalu `tools/verify_project.py`. Semua baris harus LULUS.
2. Analisis beberapa citra uji berlabel dan bandingkan dengan keluaran notebook.
3. Buat peta Grad-CAM++, LIME, dan SHAP pada kedua model.
4. Coba kamera dari ponsel lewat URL publik, karena kamera hanya bekerja di HTTPS atau localhost.
5. Catat hasilnya di berkas ini.
