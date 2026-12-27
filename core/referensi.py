"""Daftar pustaka aplikasi. Judul, penulis, dan tautan sudah dicocokkan dengan halaman sumbernya."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Rujukan:
    kunci: str
    penulis: str
    tahun: int
    judul: str
    tempat: str
    tautan: str
    peran: str  # dipakai untuk apa di penelitian atau aplikasi ini


RUJUKAN: dict[str, list[Rujukan]] = {
    "Arsitektur": [
        Rujukan("convnext", "Liu, Mao, Wu, Feichtenhofer, Darrell, Xie", 2022, "A ConvNet for the 2020s", "CVPR", "https://openaccess.thecvf.com/content/CVPR2022/html/Liu_A_ConvNet_for_the_2020s_CVPR_2022_paper.html", "Arsitektur ConvNeXt-Tiny."),
        Rujukan("resnet", "He, Zhang, Ren, Sun", 2016, "Deep Residual Learning for Image Recognition", "CVPR", "https://openaccess.thecvf.com/content_cvpr_2016/html/He_Deep_Residual_Learning_CVPR_2016_paper.html", "Arsitektur ResNet50."),
        Rujukan("mobilenet", "Howard dkk.", 2019, "Searching for MobileNetV3", "ICCV", "https://arxiv.org/abs/1905.02244", "Pengekstrak fitur pada penyaring foto."),
    ],
    "Explainable AI": [
        Rujukan("gradcampp", "Chattopadhay, Sarkar, Howlader, Balasubramanian", 2018, "Grad-CAM++: Improved Visual Explanations for Deep Convolutional Networks", "WACV", "https://arxiv.org/abs/1710.11063", "Metode Grad-CAM++."),
        Rujukan("lime", "Ribeiro, Singh, Guestrin", 2016, "“Why Should I Trust You?”: Explaining the Predictions of Any Classifier", "KDD", "https://arxiv.org/abs/1602.04938", "Metode LIME."),
        Rujukan("shap", "Lundberg, Lee", 2017, "A Unified Approach to Interpreting Model Predictions", "NeurIPS", "https://arxiv.org/abs/1705.07874", "Metode SHAP."),
        Rujukan("slic", "Achanta dkk.", 2012, "SLIC Superpixels Compared to State-of-the-Art Superpixel Methods", "IEEE TPAMI", "https://infoscience.epfl.ch/record/177415", "Pembagian citra menjadi segmen pada LIME."),
        Rujukan("rise", "Petsiuk, Das, Saenko", 2018, "RISE: Randomized Input Sampling for Explanation of Black-box Models", "BMVC", "https://arxiv.org/abs/1806.07421", "Gagasan menilai peta dengan menghapus piksel penting."),
    ],
    "Evaluasi dan keandalan": [
        Rujukan("kalibrasi", "Guo, Pleiss, Sun, Weinberger", 2017, "On Calibration of Modern Neural Networks", "ICML", "https://proceedings.mlr.press/v70/guo17a.html", "Diagram kalibrasi dan ECE."),
        Rujukan("shortcut", "Geirhos dkk.", 2020, "Shortcut learning in deep neural networks", "Nature Machine Intelligence", "https://link.springer.com/article/10.1038/s42256-020-00257-z", "Landasan pemeriksaan jalan pintas watermark."),
        Rujukan("msp", "Hendrycks, Gimpel", 2017, "A Baseline for Detecting Misclassified and Out-of-Distribution Examples in Neural Networks", "ICLR", "https://arxiv.org/abs/1610.02136", "Pembanding skor untuk foto di luar cakupan."),
        Rujukan("energi", "Liu, Wang, Owens, Li", 2020, "Energy-based Out-of-distribution Detection", "NeurIPS", "https://arxiv.org/abs/2010.03759", "Skor energi pada penyaring lapis kedua."),
    ],
    "Data": [
        Rujukan("kaggle", "Hossain (akun Kaggle ismailpromus)", 2021, "Skin diseases image dataset", "Kaggle", "https://www.kaggle.com/datasets/ismailpromus/skin-diseases-image-dataset/data", "Dataset penelitian ini."),
        Rujukan("ham", "Tschandl, Rosendahl, Kittler", 2018, "The HAM10000 dataset, a large collection of multi-source dermatoscopic images of common pigmented skin lesions", "Scientific Data", "https://pmc.ncbi.nlm.nih.gov/articles/PMC6091241", "Citra dermoskopi pembanding pada uji penyaring foto."),
        Rujukan("isic", "Codella dkk.", 2019, "Skin Lesion Analysis Toward Melanoma Detection 2018: A Challenge Hosted by the International Skin Imaging Collaboration (ISIC)", "arXiv", "https://arxiv.org/abs/1902.03368", "Citra dermoskopi pembanding pada uji penyaring foto."),
        Rujukan("scin", "Ward dkk.", 2024, "Creating an Empirical Dermatology Dataset Through Crowdsourcing With Web Search Advertisements", "JAMA Network Open", "https://arxiv.org/abs/2402.18545", "Foto kulit terbuka untuk penyaring dan contoh foto."),
        Rujukan("openimages", "Kuznetsova dkk.", 2020, "The Open Images Dataset V4", "International Journal of Computer Vision", "https://arxiv.org/abs/1811.00982", "Foto nonkulit untuk menguji penyaring."),
        Rujukan("coco", "Lin dkk.", 2014, "Microsoft COCO: Common Objects in Context", "ECCV", "https://arxiv.org/abs/1405.0312", "Foto nonkulit untuk melatih penyaring."),
        Rujukan("pad", "Pacheco dkk.", 2020, "PAD-UFES-20: A skin lesion dataset composed of patient data and clinical images collected from smartphones", "Data in Brief", "https://pmc.ncbi.nlm.nih.gov/articles/PMC7479321", "Calon data uji eksternal."),
        Rujukan("fitz", "Groh dkk.", 2021, "Evaluating Deep Neural Networks Trained on Clinical Images in Dermatology with the Fitzpatrick 17k Dataset", "CVPR Workshops", "https://arxiv.org/abs/2104.09957", "Calon data uji eksternal."),
    ],
}

SEMUA = {r.kunci: r for daftar in RUJUKAN.values() for r in daftar}
