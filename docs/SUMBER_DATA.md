# Sumber data

Dokumen ini menjelaskan dari mana setiap angka di aplikasi berasal, bagaimana diperiksa, dan apa yang belum tersedia.

## Berkas yang diterima

| Berkas | Status | Isi yang dipakai |
|---|---|---|
| `UAP_Klasifikasi_Penyakit_Kulit_ConvNeXtTiny_ResNet50_XAI.ipynb` | Diterima, 16,8 MB, 210 sel | Semua hasil penelitian di aplikasi |
| Dokumen spesifikasi proyek (Master Prompt) | Diterima | Kebutuhan aplikasi dan angka kontrol |
| `01_da4ec591c01c_penuh.zip` (sekitar 199,3 MiB) | **Belum diterima** | Bobot CN-O2 dan RN-O2, log epoch lengkap |
| Folder run `01_da4ec591c01c` | **Belum diterima** | Probabilitas per citra (`evaluation/*_prob.npz`) dan `splits/manifest.csv` |
| `DermaLens_Bukti_UAP.zip` | **Belum diterima** | Tidak diperlukan lagi, tabel dan figurnya dibaca langsung dari notebook |

SHA-256 notebook: `9ba3dcbd4fc2be7a0eabc483adc5a6b6cd13e0c39eab52732ffa955053d60d8c`. Nomor sel dihitung mulai 0 seperti `nb.cells`. Notebook hanya dibaca, dan tidak
ada sel yang dijalankan ulang.

Identitas eksperimen: run `01_da4ec591c01c`, protokol `UAP-2.2-final-1`, seed 42, sidik pembagian data `6b1cffbe5870`, kunci uji
`0833054ea924`.

## Urutan kepercayaan

1. Data asli dengan presisi penuh dari folder run atau arsip, bila sudah dipasang dan cocok dengan run ini.
2. Keluaran yang tercetak di notebook.
3. Figur notebook yang dibaca nilainya, hanya bila tabelnya tidak tercetak.

Angka kontrol pada dokumen spesifikasi dipakai untuk memeriksa, bukan sebagai sumber. `tools/build_public_data.py` berhenti bila ada
yang tidak cocok. Seluruh 24 pemeriksaannya cocok, sehingga tidak ada bagian yang dikarantina.

## Tiga jenis data di aplikasi

- **Hasil eksperimen** adalah angka yang dicetak notebook.
- **Analisis tambahan** dihitung dari hasil itu, misalnya precision dan recall per kelas dari matriks konfusi, atau kurva ROC dari
  probabilitas uji setelah folder run dipasang.
- **Demonstrasi foto** adalah hasil dari foto yang diunggah saat aplikasi dipakai. Hasil ini tidak pernah dicampur dengan metrik
  penelitian.

Label asal, satuan, dan jumlah sampel ditulis di bawah setiap grafik.

## Berkas di `data/public`

Semua halaman membaca data dari satu tempat, `core/data.py`. Checksum setiap berkas ada di `manifest.json`.

| Berkas | Isi | Sel notebook | Asal | Satuan |
|---|---|---|---|---|
| `kelas.csv` | Kelas, pembersihan, pembagian data, dan bobot loss | 15, 18, 26, 69 | Hasil eksperimen | citra |
| `irisan_split.csv` | Pemeriksaan irisan antar split | 26 | Hasil eksperimen | irisan |
| `konfigurasi.csv` | Delapan konfigurasi, validasi, dan metrik test | 73, 86–87, 89–90, 92–93, 95–96, 98–99, 101–102, 104–105, 107–108, 110, 129 | Hasil eksperimen | proporsi 0–1, pp, ms/citra |
| `per_kelas.csv` | Precision, recall, F1, TP, FP, FN per kelas untuk 8 konfigurasi | 133, 136, 138 | Analisis tambahan dari matriks konfusi | proporsi 0–1 |
| `matriks_konfusi.csv` | Matriks konfusi 8 konfigurasi | 136, 138 | Hasil eksperimen (dibaca dari figur, terverifikasi) | citra |
| `kontras.csv` | Kontras berpasangan dengan interval bootstrap grup 95% | 146 | Hasil eksperimen | poin persentase (B − A) |
| `kurva_pelatihan.csv` | Kurva loss, akurasi, dan macro-F1 per epoch | 86–87, 89–90, 92–93, 95–96, 98–99, 101–102, 104–105, 107–108 | Tercetak di log atau dibaca dari figur, lihat kolom `asal` | loss, proporsi 0–1 |
| `wm_prevalensi.csv` | Status deteksi watermark per kelas dan split | 126 | Hasil eksperimen | citra, persen |
| `wm_cakupan.csv` | Cakupan mask kandidat dan piksel menonjol di dalam guard | 56 | Hasil eksperimen | proporsi 0–1 |
| `guard_proyeksi.csv` | Proyeksi guard ke fitur awal | 62 | Hasil eksperimen | proporsi 0–1 |
| `guard_uji_kontrak.csv` | Uji perubahan piksel di dalam dan luar guard | 64 | Hasil eksperimen | perubahan logit maksimum |
| `akurasi_status.csv` | Akurasi test menurut status deteksi watermark | 143 | Hasil eksperimen | akurasi 0–1 |
| `akurasi_modalitas.csv` | Akurasi test menurut proksi modalitas | 143 | Hasil eksperimen | akurasi 0–1 |
| `recall_status_kelas.csv` | Recall per kelas menurut status deteksi | 143 | Hasil eksperimen | persen |
| `intervensi.csv` | Oklusi dan sisipan teks dibanding kontrol | 155 | Hasil eksperimen | perubahan probabilitas |
| `efek_guard.csv` | Efek guard pada respons terhadap intervensi | 156 | Hasil eksperimen | selisih perubahan probabilitas |
| `xai_ringkasan.csv` | Fidelity, stabilitas, dan waktu XAI | 168 | Hasil eksperimen | gain, Spearman, detik per peta |
| `xai_massa_watermark.csv` | Massa atribusi di dalam mask watermark otomatis | 168 | Hasil eksperimen | proporsi 0–1 |
| `xai_fraksi.csv` | Fidelity gain menurut fraksi piksel yang diburamkan | 170 | Hasil eksperimen | fidelity gain |
| `xai_cakupan.csv` | Cakupan peta XAI | 166 | Hasil eksperimen | peta |
| `xai_subset.csv` | Subset 20 citra untuk evaluasi XAI | 161 | Hasil eksperimen | citra |
| `xai_pilot.csv` | Uji awal XAI sebelum test dibuka | 122 | Hasil eksperimen | detik |
| `xai_galeri.csv` | Empat keputusan pada galeri XAI | 176 | Hasil eksperimen | probabilitas |
| `muat_ulang_cpu.csv` | Verifikasi muat ulang paket di CPU | 195 | Hasil eksperimen | selisih probabilitas, MiB |
| `estimasi_waktu.csv` | Estimasi waktu pelatihan sebelum mulai | 82 | Hasil eksperimen | detik, jam |
| `pemeriksaan_awal.csv` | Pemeriksaan lingkungan sebelum eksperimen | 13 | Hasil eksperimen | status |
| `pemeriksaan_akhir.csv` | Pemeriksaan akhir notebook | 206 | Hasil eksperimen | status |
| `matriks_bukti.csv` | Matriks 35 bukti pada folder run | 205 | Hasil eksperimen | status |
| `tanya_jawab.json` | Sepuluh pertanyaan latihan UAP | 202 | Hasil eksperimen | – |
| `ringkasan.json` | Ringkasan run dan data | 5, 17, 23, 26, 32, 34, 37, 39, 51, 124, 145 | Hasil eksperimen | – |

## Angka yang dibaca dari figur

**Matriks konfusi.** Notebook menampilkan delapan matriks sebagai gambar di sel 136 dan 138. Ke-800 angkanya dibaca satu per satu,
lalu diperiksa dengan tiga cara: jumlah setiap baris sama dengan jumlah citra uji per kelas, metrik yang dihitung ulang sama
dengan tabel notebook sampai lima desimal, dan pasangan kelas yang tertukar sama dengan sel 139.

**Kurva pelatihan.** Log notebook mencetak loss dan macro-F1 hanya pada sebagian epoch dan tidak mencetak akurasi. Titik lainnya
dibaca dari gambar kurva dan ditandai di kolom `asal`. Pembacaan ini diuji pada 114 titik yang juga tercetak. Selisih terbesarnya 0,0037 untuk loss dan 0,0017 untuk
macro-F1. Gambar aslinya tetap dapat dilihat di halaman Riwayat pelatihan. Setelah arsip run dipasang, seluruh titik diganti
dengan log asli.

## Yang tidak ditampilkan

- Foto pasien atau citra dataset, karena izin tampilnya belum dipastikan. Dua belas figur notebook yang memuat foto tidak
  disertakan. Halaman terkait memakai ilustrasi yang dibuat untuk aplikasi ini dan diberi keterangan.
- Nama penulis, NIM, tautan pribadi, dan jalur komputer yang ada di notebook.
- Nilai yang di notebook memang kosong. Precision, recall, dan IoU detektor watermark tetap **NA** karena tidak ada label manual
  yang jelas dari 160 sampel.

## Data untuk penyaring foto

Penyaring gambar di luar cakupan dibuat khusus untuk aplikasi ini, bukan bagian dari penelitian. Kepala klasifikasinya dilatih
pada fitur MobileNetV3-Small dari gambar terbuka berikut. Gambarnya tidak disertakan di paket.

| Sumber | Peran | Latih | Kalibrasi | Uji | Lisensi |
|---|---|---|---|---|---|
| Foto kondisi kulit (SCIN) | Dalam cakupan | 2.111 | 577 | 911 | SCIN Data Use License, Google LLC |
| Dermoskopi (ISIC 2018 Task 3) | Dalam cakupan | 1.051 | 232 | 422 | CC BY-NC 4.0 |
| Objek sehari-hari (COCO 2017) | Di luar cakupan | 2.704 | 496 | 0 | Ketentuan Flickr, anotasi CC BY 4.0 |
| Objek (contoh ImageNet) | Di luar cakupan | 869 | 131 | 0 | Ketentuan ImageNet, riset nonkomersial |
| Bagian tubuh tanpa label penyakit (Open Images) | Di luar cakupan | 778 | 203 | 296 | CC BY 2.0 |
| Objek dan pemandangan (Open Images) | Di luar cakupan | 0 | 0 | 2.200 | CC BY 2.0 |
| Bunga (TF Flowers) | Di luar cakupan | 0 | 0 | 600 | CC BY |
| Dokumen dan grafik buatan | Di luar cakupan | 560 | 140 | 300 | Dibuat oleh skrip proyek |
| Bidang polos dan derau buatan | Di luar cakupan | 240 | 60 | 150 | Dibuat oleh skrip proyek |

ISIC memakai lisensi nonkomersial, jadi penyaring ini ditujukan untuk pemakaian akademik.

Catatan kejujuran: pilihan model dan ambang hanya memakai bagian kalibrasi. Selama percobaan, skrip juga mencetak hasil bagian uji
sebelum pilihan akhir ditetapkan, sehingga angka uji penyaring mungkin sedikit optimistis. Melatih ulang kepala penyaring dapat
memberi bobot yang sedikit berbeda karena perbedaan pustaka dan komputer.

Daftar 752 gambar untuk mengkalibrasi ambang kedua model ada di `tools/gerbang/daftar_kalibrasi.csv`, lengkap dengan alamat dan
SHA-256. Gambar itu diambil dari bagian yang tidak dipakai melatih penyaring.

## Membuat ulang

```powershell
.\.venv\Scripts\python.exe tools\build_public_data.py --notebook "D:\lokasi\UAP_Klasifikasi_Penyakit_Kulit_ConvNeXtTiny_ResNet50_XAI.ipynb"
```

Rujukan ilmiah dan tautan dataset ada di halaman Metode dan referensi.
