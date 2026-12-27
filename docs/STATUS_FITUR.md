# Status fitur

Ada tiga keadaan. **Siap** berarti fitur sudah bekerja dalam paket ini. **Menunggu aset** berarti kodenya selesai dan sudah diuji
dengan bobot tiruan, tetapi hasil penelitian yang asli baru tampil setelah berkas yang disebut dipasang. **Belum ada** berarti
datanya memang tidak pernah dibuat.

## Siap dipakai sekarang

| Fitur | Halaman |
|---|---|
| Beranda dengan logo bergerak dan lapisan kulit 3D yang dapat dipisah | Beranda |
| Alur penelitian 14 tahap, dari sumber data sampai aplikasi | Alur penelitian |
| Data 26.412 citra: sebaran kelas, pembersihan, pembagian, dan kebocoran | Eksplorasi dataset, Kualitas dan pembagian data |
| Penjelasan awam untuk 10 kelas beserta kinerjanya | Kamus 10 kelas |
| Arsitektur, Watermark Guard, delapan konfigurasi, dan kurva pelatihan | Pengembangan model |
| Perbandingan ConvNeXt-Tiny dan ResNet50 lengkap dengan interval | Perbandingan, Bandingkan model |
| Precision, recall, F1, dan matriks konfusi untuk delapan konfigurasi | Kinerja per kelas, Matriks konfusi, Analisis kesalahan |
| Perbandingan Grad-CAM++, LIME, dan SHAP menurut tujuan pemakaian | Menu Explainable AI |
| Unggah satu foto, 2 sampai 10 foto, dan kamera, beserta pemeriksaan berkas dan mutu | Satu foto, Banyak foto, Kamera |
| Penolakan gambar di luar cakupan: "Maaf, gambar tidak diketahui." | Satu foto, Banyak foto, Kamera |
| Delapan gambar contoh berlisensi | Satu foto |
| Ukur jarak dan luas bercak dengan benda acuan | Ukur bercak |
| Bandingkan foto satu bercak dari waktu ke waktu dalam sesi | Jurnal bercak |
| Contoh keputusan benar dan salah, dengan ilustrasi sebagai pengganti citra dataset | Galeri keputusan |
| Riwayat sesi, unduhan CSV dan PDF, serta hapus semua data | Riwayat dan unduhan |
| Latihan tanya jawab dan mode presentasi untuk ujian | Tanya jawab UAP, Mode presentasi UAP |
| Aplikasi online di Streamlit Community Cloud, dapat dibuka tanpa masuk | <https://tegarreskipratama-dermscope-vision-app-kbg7q4.streamlit.app/> |

## Menunggu aset

| Fitur | Berkas yang diperlukan | Perintah |
|---|---|---|
| Prediksi 10 kelas dari kedua model pada satu foto, banyak foto, dan kamera | `deployment/CN/model.pt`, `deployment/RN/model.pt`, dan `config.json` di samping keduanya, semuanya di dalam `01_da4ec591c01c_penuh.zip` | `tools\prepare_assets.py --source "D:\lokasi\01_da4ec591c01c_penuh.zip" --rilis` |
| Izin menampilkan hasil untuk foto bebas | `models/domain/ood_config.json`, dibuat setelah bobot terpasang | `tools\calibrate_ood.py --data-terbuka` |
| Peta Grad-CAM++, LIME, dan SHAP pada foto pengguna | Kedua syarat di atas | Tidak ada perintah tambahan |
| Kurva pelatihan dengan nilai asli pada setiap epoch | `logs/CN-O1.csv` dan tujuh log konfigurasi lain di arsip yang sama | Ikut terpasang oleh `prepare_assets.py` |
| Kurva ROC, diagram kalibrasi, ECE, log loss, dan skor Brier | `evaluation/CN-O2_prob.npz` dan `evaluation/RN-O2_prob.npz` di folder run | `tools\prepare_assets.py --source "D:\lokasi\01_da4ec591c01c" --rilis` |
| Bobot untuk aplikasi online | `01_da4ec591c01c_penuh.zip` di Release `bobot-v1` | Unggah lewat browser, lihat langkah 3 di [Panduan deploy](PANDUAN_DEPLOY.md) |

Sebelum bobot dipasang, halaman foto tetap memeriksa gambar. Gambar asing ditolak, sedangkan foto kulit dijawab bahwa bobot belum
terpasang. Aplikasi tidak menampilkan prediksi contoh sebagai gantinya.

Setelah bobot dipasang tetapi belum dikalibrasi, hasil foto bebas ditahan dengan pesan "Pemeriksaan gambar di luar cakupan belum
tervalidasi."

## Belum ada

| Hal | Alasan | Yang disediakan aplikasi |
|---|---|---|
| Uji eksternal | Penelitian belum menguji model pada data dari sumber lain | Protokol, skema CSV, dan `tools/evaluate_external.py` |
| Precision dan recall detektor watermark | Belum ada label manusia yang jelas pada 160 sampel panel | Status NA beserta penjelasannya |
| Citra uji asli di Galeri keputusan | Hak tampil citra dataset belum dipastikan | Ilustrasi beserta label, prediksi, dan skor aslinya |
| Kelas kulit sehat | Tidak ada di dataset | Penjelasan di halaman Keterbatasan |
| Kinerja menurut tipe kulit | Dataset tidak mencatatnya | Status belum dapat dihitung |

## Yang tidak dilakukan aplikasi

Aplikasi tidak memberi diagnosis, tingkat keparahan, atau saran obat, tidak menyimpan foto pengunjung, dan tidak memantau kamera
terus-menerus. Jurnal bercak hanya bertahan selama sesi. Untuk melanjutkannya di lain hari, unduh berkas jurnal lalu buka lagi.
