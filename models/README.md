# Folder model

| Folder | Isi | Cara mengisinya |
|---|---|---|
| `CN/` | `model.pt`, `config.json`, dan `berkas.json` untuk ConvNeXt-Tiny (CN-O2) | `tools/prepare_assets.py --source <arsip atau folder run>` |
| `RN/` | `model.pt`, `config.json`, dan `berkas.json` untuk ResNet50 (RN-O2) | Perintah yang sama |
| `domain/` | Penyaring gambar di luar cakupan. `ood_config.json` ditambahkan setelah kalibrasi | `tools/calibrate_ood.py --data-terbuka` |

`CN/` dan `RN/` kosong di paket ini karena bobot hasil pelatihan belum disertakan. Jangan mengisinya dengan bobot lain. Aplikasi
memeriksa SHA-256, urutan kelas, dan jumlah parameter sebelum memakainya.

`model.pt` tidak masuk Git karena ukurannya di atas 100 MiB. Untuk aplikasi online, unggah lewat GitHub Release sesuai
[panduan deploy](../docs/PANDUAN_DEPLOY.md).
