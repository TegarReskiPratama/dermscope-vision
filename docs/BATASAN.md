# Batasan penelitian dan aplikasi

Demonstrasi akademik. Hasil model tidak menggantikan diagnosis dokter.

## Penelitian

| Bagian | Batas | Akibatnya |
|---|---|---|
| Sumber data | Data latih, validasi, dan uji berasal dari satu kumpulan Kaggle | Kinerja pada kamera, klinik, atau populasi lain belum diketahui |
| Label | Diambil dari nama folder dan tidak diperiksa ulang oleh dokter | Label yang keliru mungkin masih ada. Yang bertentangan sudah dikeluarkan, sebanyak 240 citra |
| Pasien | Dataset tidak mencatat ID pasien | Foto lain dari pasien yang sama mungkin ada di data latih dan data uji. Pengelompokan hanya memakai kemiripan tampilan |
| Jumlah per kelas | Data latih berkisar dari 805 sampai 5.577 citra | Kelas kecil lebih sulit dikenali |
| Jenis citra | Empat kelas berisi dermoskopi, enam kelas berisi foto klinis | Model bisa memanfaatkan jenis citra, bukan hanya ciri penyakitnya |
| Pelatihan | Satu seed untuk setiap konfigurasi | Interval mencakup variasi citra uji, bukan variasi antar pelatihan |
| Arsitektur | Hanya ConvNeXt-Tiny dan ResNet50, dengan tahap terakhir dilatih ulang | Kesimpulan tidak berlaku untuk keluarga arsitektur yang lebih luas |
| Watermark | Detektor belum divalidasi manusia. Percobaan memakai 60 dan 100 citra | Pengaruh watermark terlihat, tetapi besarnya belum pasti |
| XAI | 20 citra, dua per kelas, tanpa interval | Urutan metode dapat berubah pada sampel lain |
| Warna kulit | Tidak tercatat di dataset | Kinerja menurut warna kulit belum dapat diperiksa |

## Prediksi pada foto pengguna

- **Selalu memilih satu dari 10 kelas.** Softmax membagi 100% ke 10 kelas. Penyakit lain yang lolos penyaring tetap mendapat salah satu
  nama itu.
- **Tidak mengenal kulit sehat.** Foto kulit tanpa keluhan dapat menghasilkan nama penyakit. Sebaliknya, foto yang ditolak tidak
  berarti kulitnya sehat.
- **Melanoma masih terlewat.** Pada data uji, ConvNeXt-Tiny melewatkan 23 dari 470 citra melanoma. Hasil yang tampak aman tidak boleh
  menunda pemeriksaan dokter.
- **Skor bukan peluang diagnosis.** Kalibrasinya belum dihitung selama probabilitas uji dari folder run belum dipasang.
- **Watermark dan tulisan dapat mengubah hasil.** Pakai foto tanpa tulisan, stempel, atau bingkai.

## Penolakan gambar di luar cakupan

Penyaring diuji pada 4.879 gambar dari sumber terbuka yang tidak dipakai untuk melatihnya.

| Jenis gambar | Jumlah | Diterima | Proporsi diterima (interval 95%) |
|---|---:|---:|---|
| Foto kondisi kulit (SCIN) | 911 | 887 | 97,4% (96,1% sampai 98,2%) |
| Dermoskopi (ISIC 2018 Task 3, validasi dan uji) | 422 | 422 | 100,0% (99,1% sampai 100,0%) |
| Bagian tubuh tanpa label penyakit (Open Images) | 296 | 34 | 11,5% (8,3% sampai 15,6%) |
| Objek dan pemandangan, sumber baru (Open Images) | 2.200 | 26 | 1,2% (0,8% sampai 1,7%) |
| Bunga, sumber baru (TF Flowers) | 600 | 12 | 2,0% (1,1% sampai 3,5%) |
| Dokumen, grafik, dan tangkapan layar buatan | 300 | 0 | 0,0% (0,0% sampai 1,3%) |
| Bidang polos, gradien, dan derau buatan | 150 | 0 | 0,0% (0,0% sampai 2,5%) |

- **Penolakan 100% tidak dijamin.** Secara keseluruhan, 2,0% gambar asing masih lolos. Yang paling sering lolos adalah foto bagian tubuh tanpa
  keluhan, 34 dari 296 foto.
- **Foto kulit yang sah kadang ditolak.** Sekitar 1,8% foto kulit dan dermoskopi ditolak pada pengujian yang sama.
- **Tipe kulit.** Penerimaan berkisar dari 92,3% sampai 98,6% pada tipe Fitzpatrick I sampai VI. Tipe VI hanya diwakili 13 foto, jadi angkanya
  belum dapat diandalkan. Penyaring tidak memakai ambang warna kulit.
- **Belum diuji pada foto dari dataset penelitian.** Citra dataset itu tidak termasuk berkas yang diterima.
- **Lapis kedua belum aktif.** Ambang skor untuk CN-O2 dan RN-O2 baru dapat dihitung setelah bobot dipasang. Sampai saat itu, hasil foto
  bebas ditahan.

## Peta penjelasan

Peta menunjukkan bagian foto yang memengaruhi skor model, bukan bagian yang sakit. Grad-CAM++, LIME, dan SHAP dapat menunjuk tempat yang
berbeda karena masing-masing menjawab pertanyaan yang berbeda. Mode Cepat memakai lebih sedikit sampel daripada penelitian, sehingga
petanya lebih kasar dan tidak dapat dibandingkan langsung dengan angka evaluasi.

## Ukur bercak dan jurnal bercak

Ketelitian ukuran bergantung pada letak benda acuan, sudut kamera, dan lengkung kulit. Perubahan beberapa milimeter bisa berasal dari
cara memotret. Jurnal hanya hidup selama sesi dan hilang bila tidak diunduh. Keduanya tidak menilai apakah bercak berbahaya.

## Server gratis

Aplikasi di Streamlit Community Cloud berbagi CPU dan RAM, tidur bila lama tidak dibuka, dan harus mengunduh bobot lagi setelah bangun.
LIME dan SHAP dapat berjalan jauh lebih lama daripada di komputer sendiri. Foto dikirim ke server untuk dihitung, jadi jangan mengunggah
foto yang memuat wajah, nama, atau identitas lain.

## Kesimpulan yang tidak boleh ditarik

Hasil penelitian ini tidak menunjukkan bahwa aplikasi dapat mendiagnosis pasien, setara dengan dokter, aman untuk skrining melanoma, atau
bekerja sama baiknya pada semua warna kulit. Belum ada validasi klinis.
