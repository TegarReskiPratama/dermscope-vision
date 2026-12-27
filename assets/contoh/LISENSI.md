# Sumber dan lisensi foto contoh

Dua belas gambar di folder ini dipakai di halaman Satu foto untuk memperlihatkan alur aplikasi. Tidak satu pun berasal dari dataset
penelitian. Rincian yang sama dalam bentuk data ada di `contoh.json`.

## Foto kondisi kulit

Sumber: **Skin Condition Image Network (SCIN)**, Google LLC, <https://github.com/google-research-datasets/scin>.
Lisensi: **SCIN Data Use License**, [teks lengkap](../../docs/lisensi/SCIN-Data-Use-License.txt) dan
[halaman aslinya](https://github.com/google-research-datasets/scin/blob/main/LICENSE). Lisensi itu juga memuat penafian jaminan.

| Berkas | Label dokter kulit di sumber | Perubahan |
|---|---|---|
| `psoriasis.jpg` | Psoriasis | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |
| `eksim-1.jpg` | Eczema | Diperkecil dan dipotong, disimpan ulang sebagai JPEG tanpa metadata |
| `eksim-2.jpg` | Eczema | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |
| `tinea.jpg` | Tinea | Diperkecil dan dipotong, disimpan ulang sebagai JPEG tanpa metadata |
| `kutil.jpg` | Verruca vulgaris | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |
| `moluskum.jpg` | Molluscum contagiosum | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |

Siapa pun yang membagikan ulang foto ini harus menyertakan sumber, tautan, lisensi, dan keterangan perubahan di atas. Lisensinya
melarang upaya apa pun untuk mengenali atau mengaitkan kembali foto dengan orangnya. Google tidak mendukung atau terhubung dengan
proyek ini.

## Dermoskopi

Sumber: **ISIC 2018 Challenge, Task 3**, data validasi dan uji, <https://challenge.isic-archive.com/data/#2018>.
Lisensi: **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)**, hanya untuk pemakaian nonkomersial.
Atribusi: HAM10000 Dataset, © ViDIR Group, Department of Dermatology, Medical University of Vienna, doi:10.1038/sdata.2018.161.
MSK Dataset, © Anonymous, arXiv:1710.05006 dan arXiv:1902.03368.

| Berkas | Nomor di ISIC | Label di sumber | Perubahan |
|---|---|---|---|
| `nevus.jpg` | ISIC_0034800 | Melanocytic nevus | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |
| `keratosis.jpg` | ISIC_0035340 | Benign keratosis-like lesion | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |
| `bcc.jpg` | ISIC_0035594 | Basal cell carcinoma | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |
| `melanoma.jpg` | ISIC_0034998 | Melanoma | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |

Untuk setiap kelas dipilih citra pertama pada `tools/gerbang/daftar_kalibrasi.csv`, bukan citra yang jawabannya benar.

## Gambar di luar cakupan

| Berkas | Sumber | Lisensi | Perubahan |
|---|---|---|---|
| `kucing.jpg` | [thatredhead4 di Flickr](https://www.flickr.com/photos/40850489@N03/4697468468), lewat Open Images V7 | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | Diperkecil, disimpan ulang sebagai JPEG tanpa metadata |
| `grafik.png` | Dibuat proyek ini dari data penelitian | Bagian dari proyek ini | Tidak ada |
