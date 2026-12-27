"""Kamus 10 kelas. Penjelasan umum disusun ulang dari sumber yang tercantum, bukan pedoman diagnosis."""

from __future__ import annotations

DERMNET = "DermNet"
KAMUS: list[dict] = [
    dict(apa="Radang kulit kronis yang paling umum. Kulit cenderung kering, gatal, dan mudah meradang, biasanya dimulai sejak kecil.",
         ciri=["Merah dan basah saat akut, lalu menebal dan bersisik saat kronis", "Lipatan siku dan lutut pada anak, tangan dan leher pada dewasa", "Batas ruam sering tidak tegas"],
         sumber=[("DermNet, Atopic dermatitis", "https://www.dermnetnz.org/topics/atopic-eczema/")]),
    dict(apa="Kanker kulit yang paling sering ditemukan. Tumbuh lambat dan umumnya menyerang jaringan di sekitarnya.",
         ciri=["Benjolan mengilap seperti mutiara dengan permukaan licin", "Pembuluh darah halus melintas di permukaan", "Dapat memiliki cekungan atau luka di tengah"],
         sumber=[("DermNet, Basal cell carcinoma", "https://pro.dermnetnz.org/topics/basal-cell-carcinoma")]),
    dict(apa="Kelompok lesi jinak yang mirip keratosis. Isinya keratosis seboroik, lentigo solaris, dan keratosis mirip liken planus.",
         ciri=["Bercak cokelat datar atau sedikit menonjol", "Sebagian mirip nevi atau melanoma pada citra dermoskopi", "Kelas ini mengikuti pengelompokan dataset HAM10000"],
         sumber=[("Tschandl dkk., HAM10000, Scientific Data 2018", "https://doi.org/10.1038/sdata.2018.161"), ("ISIC Archive, koleksi HAM10000", "https://api.isic-archive.com/collections/212")]),
    dict(apa="Istilah umum untuk kelompok radang kulit yang gatal dengan pemicu beragam, dari iritan sampai faktor dalam tubuh.",
         ciri=["Merah, bengkak, dan berlepuh saat akut", "Menebal, bersisik, dan pecah saat kronis", "Tampilannya bertumpang tindih dengan dermatitis atopik"],
         sumber=[("DermNet, Dermatitis", "https://dermnetnz.org/topics/dermatitis")]),
    dict(apa="Tahi lalat, yaitu pertumbuhan jinak dari kumpulan melanosit. Sebagian besar tidak berbahaya.",
         ciri=["Bulat atau oval, datar atau menonjol", "Warna merata, dari merah muda sampai cokelat tua", "Perubahan ukuran, bentuk, atau warna perlu diperiksa dokter"],
         sumber=[("DermNet, Melanocytic naevus", "https://dermnetnz.org/topics/melanocytic-naevus")]),
    dict(apa="Kanker kulit yang berasal dari melanosit. Pemeriksaan dini oleh dokter penting bila ada bercak yang berubah.",
         ciri=["Bentuk tidak simetris dan tepi tidak rata", "Warna tidak merata", "Lebih lebar dari kacang polong, atau berubah dalam beberapa minggu sampai bulan"],
         sumber=[("CDC, Symptoms of Skin Cancer", "https://www.cdc.gov/skin-cancer/symptoms/index.html")]),
    dict(apa="Psoriasis adalah radang kulit kronis yang dimediasi sistem imun. Folder dataset ini juga memuat liken planus dan penyakit terkait.",
         ciri=["Plak merah berbatas tegas", "Sisik putih keperakan", "Sering simetris di siku, lutut, dan kulit kepala"],
         sumber=[("DermNet, Psoriasis", "https://dermnetnz.org/topics/psoriasis")]),
    dict(apa="Pertumbuhan jinak yang sangat umum pada usia dewasa. Folder dataset ini juga memuat tumor jinak kulit lainnya.",
         ciri=["Tampak menempel di permukaan kulit", "Permukaan licin, berlilin, atau berkutil", "Warna kulit sampai cokelat kehitaman"],
         sumber=[("DermNet, Seborrhoeic keratosis", "https://pro.dermnetnz.org/topics/seborrhoeic-keratosis")]),
    dict(apa="Infeksi jamur pada kulit. Folder dataset ini memuat kurap, kandidiasis, dan infeksi jamur lain.",
         ciri=["Bercak bulat merah yang melebar ke luar", "Tepi lebih menonjol dan bersisik, tengah lebih bersih", "Gatal dan dapat menular lewat barang bersama"],
         sumber=[("DermNet, Tinea corporis", "https://dermnetnz.org/topics/tinea-corporis")]),
    dict(apa="Kutil disebabkan human papillomavirus. Folder dataset ini juga memuat moluskum dan infeksi virus lain.",
         ciri=["Permukaan keras dan kasar", "Titik merah atau hitam kecil dari pembuluh darah", "Menular lewat kontak kulit"],
         sumber=[("DermNet, Viral wart", "https://dermnetnz.org/topics/viral-wart")]),
]
