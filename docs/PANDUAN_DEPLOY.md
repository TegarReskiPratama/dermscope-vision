# Panduan deploy ke Streamlit Community Cloud

Panduan ini membawa proyek dari komputer sendiri sampai mendapat URL publik. Belum ada URL aktif yang disertakan, karena
aplikasi baru online setelah pemiliknya menyelesaikan langkah 1 sampai 5.

Kebutuhan: akun GitHub, akun Streamlit Community Cloud yang terhubung ke GitHub itu, dan izin **admin** pada repositorinya.

## 1. Siapkan bobot di komputer sendiri

```powershell
.\.venv\Scripts\python.exe tools\prepare_assets.py --source "D:\lokasi\01_da4ec591c01c_penuh.zip" --rilis
.\.venv\Scripts\python.exe tools\calibrate_ood.py --data-terbuka
.\.venv\Scripts\python.exe tools\verify_project.py
```

Atau seret arsipnya ke `pasang_bobot.bat`. Setelah selesai, berkas berikut berubah atau bertambah:

| Berkas | Masuk Git? | Kegunaan |
|---|---|---|
| `models/CN/config.json`, `models/RN/config.json` | Ya | Urutan kelas, praproses, dan SHA-256 bobot |
| `models/CN/berkas.json`, `models/RN/berkas.json` | Ya | Ukuran berkas yang diharapkan |
| `models/domain/ood_config.json` | Ya | Ambang penolakan yang terikat pada SHA-256 bobot |
| `data/public/*.csv`, `data/public/manifest.json` | Ya | Log pelatihan asli dan ringkasan probabilitas |
| `models/CN/model.pt`, `models/RN/model.pt` | Tidak | Bobot. GitHub menolak berkas Git di atas 100 MiB |
| `rilis/CN-O2.pt`, `rilis/RN-O2.pt` | Tidak | Salinan bobot untuk GitHub Release |

Aplikasi tetap dapat diterbitkan tanpa bobot. Semua halaman penelitian terbuka, sedangkan prediksi menunggu bobot dipasang.

## 2. Unggah kode ke GitHub

Buat repositori kosong di GitHub, lalu jalankan dari folder proyek:

```powershell
git init
git add .
git status            # pastikan tidak ada model.pt, secrets.toml, atau .venv di daftar
git commit -m "DermScope Vision"
git branch -M main
git remote add origin https://github.com/<akun>/<repositori>.git
git push -u origin main
```

Tombol **Publish to GitHub** di panel Source Control VS Code memberi hasil yang sama. `app.py` harus berada di tingkat teratas
repositori.

**Publik atau privat?** Repositori publik lebih sederhana, dan aplikasinya langsung dapat dibuka siapa saja. Repositori privat
memerlukan izin tambahan di Streamlit serta token untuk mengunduh bobot, dan aplikasinya mula-mula hanya terlihat oleh pemilik
sampai dibuka lewat **Share**. Akun gratis hanya boleh memiliki satu aplikasi privat pada satu waktu.

## 3. Unggah bobot ke GitHub Release

1. Di halaman repositori, buka **Releases**, lalu **Create a new release**.
2. Buat tag `bobot-v1`.
3. Seret `rilis/CN-O2.pt` dan `rilis/RN-O2.pt` ke kotak aset, tunggu sampai terunggah penuh, lalu tekan **Publish release**.

Batas aset Release adalah 2 GiB per berkas. Saat bobot dilatih ulang, pakai tag baru seperti `bobot-v2` supaya versi lama tidak
tertimpa.

Pada repositori publik, siapa pun dapat mengunduh bobot ini. Pilih repositori privat bila itu tidak diinginkan.

## 4. Buat aplikasi

1. Masuk ke <https://share.streamlit.io/> lalu tekan **Create app** di kanan atas.
2. Jawab **Yup, I have an app**.
3. Isi **Repository**, **Branch** (`main`), dan **Main file path** (`app.py`). Bila mau, pilih subdomain di **App URL**.
4. Buka **Advanced settings**. Pilih **Python version** 3.12 dan tempel Secrets di bawah dengan nama repositori sendiri.
5. Tekan **Save**, lalu **Deploy**.

Langkah 1 sampai 3 dapat dilewati dengan tautan berikut. Ganti nama akun dan repositorinya, lalu buka di browser. Formulirnya langsung
terisi, dan yang tersisa hanya **Advanced settings**.

```text
https://share.streamlit.io/deploy?repository=<akun>/<repositori>&branch=main&mainModule=app.py
```

Secrets berikut diperlukan bila bobot sudah diunggah ke Release. Tanpa bobot, kotak Secrets boleh dikosongkan.

```toml
[bobot]
repo = "nama-akun/nama-repositori"
tag = "bobot-v1"
CN = "CN-O2.pt"
RN = "RN-O2.pt"
# token = "..."   # hanya untuk repositori privat
```

Repositori privat perlu dua langkah tambahan. Pertama, izinkan Streamlit membacanya lewat **Settings**, **Linked accounts**, lalu
**Connect here** di bagian Source control. Kedua, buat *fine-grained personal access token* di GitHub yang hanya berlaku untuk repositori ini dengan izin
**Contents: Read-only**. Token hanya dikirim ke `api.github.com`. Jangan menaruhnya di kode, README, atau tangkapan layar.

Pemasangan pertama memakan beberapa menit. PyTorch diambil sebagai versi CPU langsung dari pytorch.org, sehingga pustaka CUDA
berukuran sekitar 3 GB tidak ikut terpasang.

## 5. Periksa hasilnya

Log tampil di sisi kanan saat aplikasi disiapkan. Sesudahnya, log dapat dibuka lewat **Manage app** di kanan bawah.

Buka URL-nya dari jendela penyamaran, supaya terlihat sama seperti bagi pengunjung, lalu periksa:

- [ ] Beranda, Perbandingan, dan Perbandingan XAI terbuka tanpa galat.
- [ ] Halaman Satu foto menampilkan **siap** untuk ConvNeXt-Tiny dan ResNet50.
- [ ] Foto contoh psoriasis menghasilkan peringkat 10 kelas dari kedua model.
- [ ] Foto contoh kucing dijawab "Maaf, gambar tidak diketahui." tanpa nama penyakit atau skor.
- [ ] Unggahan dua foto atau lebih menampilkan status untuk setiap foto.
- [ ] Kamera meminta izin dan dapat memotret, sebaiknya dicoba dari ponsel.
- [ ] Grad-CAM++ selesai pada satu foto, lalu laporan PDF dapat diunduh.
- [ ] Riwayat kosong ketika URL dibuka dari browser lain.

Aplikasi baru boleh disebut online setelah pemeriksaan ini selesai dari luar akun pemilik.

## Mengaktifkan mode foto bebas

Foto bebas adalah foto yang diunggah pengunjung dan label sebenarnya tidak diketahui. Hasilnya hanya ditampilkan bila ketiga
syarat ini terpenuhi:

1. Bobot asli terpasang dan SHA-256-nya cocok dengan `config.json`.
2. `models/domain/ood_config.json` memuat ambang untuk SHA-256 bobot yang sama, dari sedikitnya 100 foto kulit.
3. Hasil kalibrasi sudah dibaca. Angkanya tampil di halaman Uji eksternal, termasuk berapa gambar asing yang masih lolos.

Tiga pilihan sumber kalibrasi:

```powershell
# Foto berlisensi terbuka (SCIN, ISIC 2018, Open Images)
.\.venv\Scripts\python.exe tools\calibrate_ood.py --data-terbuka

# Data validasi penelitian, paling dekat dengan data latih
.\.venv\Scripts\python.exe tools\calibrate_ood.py --run "D:\lokasi\01_da4ec591c01c" --dataset "D:\lokasi\dataset"

# Folder foto milik sendiri
.\.venv\Scripts\python.exe tools\calibrate_ood.py --terima "D:\foto\kulit" --tolak "D:\foto\lain"
```

Data uji penelitian tidak pernah dipakai untuk memilih ambang. Bila bobot diganti, kalibrasi lama otomatis tidak berlaku dan
hasil foto bebas ditahan lagi sampai kalibrasi diulang.

## Mode demonstrasi terbatas

Mode ini hanya untuk contoh riset berlabel milik pengelola, misalnya saat ujian sebelum kalibrasi selesai. Secara bawaan mati.

1. Taruh foto di `data/private/contoh/` bersama `daftar.csv` dengan kolom `berkas,class_id,izin`. Nilai `class_id` 0 sampai 9
   mengikuti Kamus 10 kelas, dan `izin` berisi dasar izin tampil foto itu.
2. Aktifkan lewat Secrets:

   ```toml
   [demo]
   aktif = true
   ```

3. Pilihan **Contoh riset** muncul di halaman Satu foto.

Contoh ini tidak melewati penyaring karena labelnya diketahui. Foto lain tetap diperiksa seperti biasa. Folder `data/private`
tidak masuk Git, sehingga mode ini dipakai di komputer sendiri.

## Batas layanan

Menurut dokumentasi Streamlit, aplikasi gratis mendapat sekitar 0,078 sampai 2 inti CPU dan 690 MB sampai 2,7 GB RAM. Aplikasi
yang tidak dikunjungi selama 12 jam akan tidur dan perlu dibangunkan lewat tombol di halamannya.

Pada pengujian di komputer Linux dengan 2 utas CPU, kedua model beserta LIME dan SHAP memakai paling banyak sekitar 1,3 GB RAM.
Satu prediksi selesai kurang dari 0,1 detik. LIME dan SHAP memerlukan sekitar 3 sampai 10 detik pada mode Cepat, dan sekitar 30
sampai 60 detik pada mode Standar. Server gratis bisa jauh lebih lambat, jadi pakai mode Cepat di sana.

Bila RAM penuh:

1. Tekan **Reboot app** di menu **Manage app**.
2. Pasang ulang bobot dengan `--ringkas`. Bobot disimpan sebagai FP16 hanya bila skornya terbukti sama (selisih paling besar 0,001),
   dan unduhannya menjadi setengahnya. Unggah ulang ke Release lalu jalankan kalibrasi lagi, karena SHA-256-nya berubah.
3. Analisis satu model saja.

## Memperbarui aplikasi

Setiap `git push` ke branch yang dipilih memperbarui aplikasi secara otomatis. Perubahan `requirements.txt` memasang ulang
pustaka. Versi Python hanya dapat dipilih saat membuat aplikasi, jadi untuk mengubahnya hapus aplikasi lalu buat lagi.

## Sumber

- [Deploy your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
- [Secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
- [Manage your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)
- [Share your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)
- [About large files on GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
- [About releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)
