"""Isi diagram dan teks arsitektur. Jumlah parameter dihitung dari SkinModel dan diuji di tests/."""

from __future__ import annotations

from core.format import angka

# Parameter tiap bagian, dihitung dari core.skin_model.SkinModel.
PARAMETER = {
    "CN": {"stem": 4_896, "tahap1": 237_888, "tahap2": 74_112 + 918_144, "tahap3": 295_680 + 10_817_280, "turun4": 1_181_184, "tahap4": 14_289_408, "kepala": 9_226},
    "RN": {"stem": 9_408 + 128, "tahap1": 215_808, "tahap2": 1_219_584, "tahap3": 7_098_368, "tahap4": 14_964_736, "kepala": 20_490},
}
WARNA = {"CN": ["#2156CE", "#17419F", "#769FF3"], "RN": ["#D9602B", "#B4481A", "#EE8F62"]}


def _juta(n: int) -> str:
    return f"{angka(n / 1e6, 2)} juta parameter" if n >= 1e5 else f"{angka(n)} parameter"


def blok(arch: str) -> list[dict]:
    """tahap: 1 dilatih sejak head-only, 2 dilatih saat fine-tuning, 3 selalu dibekukan."""
    p = PARAMETER[arch]
    if arch == "CN":
        return [
            dict(nama="Citra masukan", singkat="Citra", rinci="RGB 224 × 224 dengan normalisasi ImageNet.", sisi=224, kanal=3, ulang=1, tahap=3),
            dict(nama="Stem 4 × 4", singkat="Stem", rinci=f"Konvolusi 4 × 4 dengan langkah 4 membagi citra menjadi petak yang tidak bertumpuk. {_juta(p['stem'])}.", sisi=56, kanal=96, ulang=1, tahap=3),
            dict(nama="Tahap 1, 3 blok ConvNeXt", singkat="Tahap 1", rinci=f"Tiap blok memakai konvolusi depthwise 7 × 7, LayerNorm, dan GELU. {_juta(p['tahap1'])}.", sisi=56, kanal=96, ulang=3, tahap=3),
            dict(nama="Tahap 2, 3 blok ConvNeXt", singkat="Tahap 2", rinci=f"Resolusi dibagi dua dan kanal digandakan. {_juta(p['tahap2'])}, termasuk lapisan penurun resolusi.", sisi=28, kanal=192, ulang=3, tahap=3),
            dict(nama="Tahap 3, 9 blok ConvNeXt", singkat="Tahap 3", rinci=f"Bagian terpanjang, tempat pola tekstur dan bentuk digabung. {_juta(p['tahap3'])}, termasuk penurun resolusi.", sisi=14, kanal=384, ulang=9, tahap=3),
            dict(nama="Tahap 4, 3 blok ConvNeXt", singkat="Tahap 4", rinci=f"features[-1], lapisan yang dibuka saat fine-tuning dan dibaca Grad-CAM++. {_juta(p['tahap4'])}.", sisi=7, kanal=768, ulang=3, tahap=2),
            dict(nama="Kepala klasifikasi", singkat="Kepala", rinci=f"Rerata global, LayerNorm, lalu lapisan linear 768 ke 10 kelas. {_juta(p['kepala'])}.", sisi=None, kanal=10, ulang=1, tahap=1)]
    return [
        dict(nama="Citra masukan", singkat="Citra", rinci="RGB 224 × 224 dengan normalisasi ImageNet.", sisi=224, kanal=3, ulang=1, tahap=3),
        dict(nama="Stem 7 × 7 dan max pooling", singkat="Stem", rinci=f"Konvolusi 7 × 7 langkah 2, BatchNorm, ReLU, lalu max pooling 3 × 3 langkah 2. {_juta(p['stem'])}.", sisi=56, kanal=64, ulang=1, tahap=3),
        dict(nama="layer1, 3 blok bottleneck", singkat="layer1", rinci=f"Tiap blok memakai konvolusi 1 × 1, 3 × 3, dan 1 × 1 dengan jalur residual. {_juta(p['tahap1'])}.", sisi=56, kanal=256, ulang=3, tahap=3),
        dict(nama="layer2, 4 blok bottleneck", singkat="layer2", rinci=f"Resolusi dibagi dua dan kanal digandakan. {_juta(p['tahap2'])}.", sisi=28, kanal=512, ulang=4, tahap=3),
        dict(nama="layer3, 6 blok bottleneck", singkat="layer3", rinci=f"Bagian terpanjang, tempat pola tekstur dan bentuk digabung. {_juta(p['tahap3'])}.", sisi=14, kanal=1024, ulang=6, tahap=3),
        dict(nama="layer4, 3 blok bottleneck", singkat="layer4", rinci=f"Lapisan yang dibuka saat fine-tuning dan dibaca Grad-CAM++ pada blok terakhir. {_juta(p['tahap4'])}.", sisi=7, kanal=2048, ulang=3, tahap=2),
        dict(nama="Kepala klasifikasi", singkat="Kepala", rinci=f"Rerata global, lalu lapisan linear 2.048 ke 10 kelas. {_juta(p['kepala'])}.", sisi=None, kanal=10, ulang=1, tahap=1)]


def ringkas(arch: str) -> list[str]:
    p = PARAMETER[arch]
    lapis = "tahap 4" if arch == "CN" else "layer4"
    return [f"Hanya kepala klasifikasi yang dilatih, {angka(p['kepala'])} parameter. Backbone tetap memakai bobot ImageNet dan berjalan dalam mode evaluasi.",
            f"Kepala dan {lapis} dilatih bersama dengan learning rate lebih kecil, {angka(p['kepala'] + p['tahap4'])} parameter. Bagian lain tetap dibekukan."]


BEDA = [
    {"Bagian": "Stem", "ConvNeXt-Tiny": "Konvolusi 4 × 4", "ResNet50": "Konvolusi 7 × 7 dan max pooling"},
    {"Bagian": "Konvolusi utama", "ConvNeXt-Tiny": "Depthwise 7 × 7", "ResNet50": "Biasa 3 × 3 di dalam bottleneck"},
    {"Bagian": "Normalisasi", "ConvNeXt-Tiny": "LayerNorm", "ResNet50": "BatchNorm"},
    {"Bagian": "Aktivasi", "ConvNeXt-Tiny": "GELU", "ResNet50": "ReLU"},
    {"Bagian": "Susunan blok", "ConvNeXt-Tiny": "3, 3, 9, 3", "ResNet50": "3, 4, 6, 3"},
    {"Bagian": "Fitur akhir", "ConvNeXt-Tiny": "768 kanal, 7 × 7", "ResNet50": "2.048 kanal, 7 × 7"},
]
