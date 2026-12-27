"""Alur analisis yang dipakai bersama oleh unggah satu foto, banyak foto, kamera, dan perbandingan.

berkas → mutu → gerbang domain → bobot → skor energi → prediksi. Hasil yang ditolak tidak membawa label, skor,
maupun logit, sehingga tidak ada yang dapat bocor ke tampilan, riwayat, atau ekspor.
"""

from __future__ import annotations

import datetime as dt
import secrets
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace

from core import bobot, domain_check
from core.kualitas import Mutu, periksa
from core.pengaturan import ARSITEKTUR, PESAN_BELUM_VALID, PESAN_TOLAK, PILIHAN
from core.praproses import BerkasDitolak, Citra, baca

WIB = dt.timezone(dt.timedelta(hours=7), "WIB")
JUDUL_STATUS = {
    "diterima": "Dianalisis",
    "ditolak": PESAN_TOLAK,
    "belum_valid": PESAN_BELUM_VALID,
    "tanpa_bobot": "Bobot model belum dipasang.",
    "mutu": "Mutu foto tidak memadai.",
    "berkas": "Berkas tidak dapat diproses.",
    "gagal": "Analisis gagal karena masalah teknis.",
}
LABEL_STATUS = {
    "diterima": "Diterima", "ditolak": "Tidak diketahui", "belum_valid": "Ditahan", "tanpa_bobot": "Tanpa bobot",
    "mutu": "Mutu rendah", "berkas": "Berkas gagal", "gagal": "Gagal teknis",
}


@dataclass(slots=True)
class HasilModel:
    arch: str
    status: str  # diterima | abstain | belum_valid | tanpa_bobot | gagal
    pesan: str = ""
    peringkat: list[dict] | None = None
    detik: float | None = None

    @property
    def tag(self) -> str:
        return PILIHAN[self.arch]

    @property
    def nama(self) -> str:
        return ARSITEKTUR[self.arch]

    def skor(self, class_id: int) -> float:
        return next(r["probability"] for r in self.peringkat if r["class_id"] == class_id)


@dataclass(slots=True)
class Hasil:
    id: str
    waktu: dt.datetime
    sumber: str  # unggah | banyak | kamera | contoh | riset
    nama: str
    status: str
    pesan: str
    alasan: str = ""
    citra: Citra | None = None
    mutu: Mutu | None = None
    model: dict[str, HasilModel] = field(default_factory=dict)
    uji: bool = False
    contoh: bool = False
    catatan: str = ""

    @property
    def diterima(self) -> list[str]:
        return [a for a, m in self.model.items() if m.status == "diterima"]

    @property
    def lengkap(self) -> bool:
        return len(self.diterima) == len(self.model)


def _baru(sumber: str, nama: str, status: str, alasan: str = "", **k) -> Hasil:
    return Hasil(secrets.token_hex(4).upper(), dt.datetime.now(WIB), sumber, nama, status, JUDUL_STATUS[status], alasan, **k)


def _diam(_: str) -> None:
    """Pengganti laporan langkah bila pemanggil tidak menampilkannya."""


def _satu_model(arch: str, citra: Citra, contoh: bool, langkah: Callable[[str], None]) -> tuple[HasilModel, bool]:
    from core.inference import prediksi_terukur

    langkah(f"Menyiapkan bobot {ARSITEKTUR[arch]}")
    s = bobot.status(arch)
    if not s.siap:
        return HasilModel(arch, "tanpa_bobot" if s.kode == "tidak_ada" else "gagal", s.pesan), False
    kal = domain_check.kalibrasi_energi(arch, s.sha256)
    if kal is None and not contoh:
        return HasilModel(arch, "belum_valid", PESAN_BELUM_VALID), s.uji
    langkah(f"Menghitung prediksi {ARSITEKTUR[arch]}")
    try:
        peringkat, logit, detik = prediksi_terukur(citra.masukan, bobot.muat(arch))
    except Exception as e:  # noqa: BLE001 — pesan publik tidak memuat rincian internal
        return HasilModel(arch, "gagal", f"Inferensi {ARSITEKTUR[arch]} gagal ({type(e).__name__})."), s.uji
    if not contoh and not domain_check.terima_energi(logit, kal):
        return HasilModel(arch, "abstain", PESAN_TOLAK), s.uji
    return HasilModel(arch, "diterima", "", peringkat, detik), s.uji


def _alasan_domain() -> str:
    return "Gambar ini tidak dikenali sebagai foto kondisi kulit yang masuk cakupan 10 kelas penelitian."


def analisis_citra(citra: Citra, arsitektur: Iterable[str] = ("CN",), *, sumber: str = "unggah", nama: str = "Foto",
                   contoh: bool = False, langkah: Callable[[str], None] = _diam) -> Hasil:
    """Jalankan alur lengkap pada citra yang sudah dibaca. ``contoh`` hanya untuk contoh riset berlabel milik pengelola.

    ``langkah`` dipanggil tepat sebelum tiap tahap berjalan, sehingga tampilan mengikuti pekerjaan yang sebenarnya.
    """
    arsitektur = list(arsitektur)
    if not arsitektur:
        raise ValueError("Pilih paling sedikit satu model.")
    langkah("Memeriksa mutu foto")
    mutu = periksa(citra)
    dasar = dict(citra=citra, mutu=mutu, contoh=contoh)
    if mutu.status == "tidak_layak":
        return _baru(sumber, nama, "mutu", mutu.temuan[0]["judul"] + ". " + mutu.temuan[0]["saran"], **dasar)
    if not contoh:
        langkah("Memeriksa apakah foto termasuk cakupan penelitian")
        try:
            if not domain_check.di_dalam_domain(citra.masukan):
                return _baru(sumber, nama, "ditolak", _alasan_domain(), **dasar)
        except Exception as e:  # noqa: BLE001
            return _baru(sumber, nama, "gagal", f"Penyaring gambar tidak dapat dijalankan ({type(e).__name__}).", **dasar)
    model, uji = {}, False
    for a in arsitektur:
        model[a], u = _satu_model(a, citra, contoh, langkah)
        uji |= u
    kode = [m.status for m in model.values()]
    dasar.update(model=model, uji=uji)
    if "diterima" in kode:
        h = _baru(sumber, nama, "diterima", **dasar)
        h.pesan = JUDUL_STATUS["diterima"] if h.lengkap else "Sebagian model tidak memberi hasil."
        return h
    if "abstain" in kode:
        return _baru(sumber, nama, "ditolak", "Pola pada foto ini terlalu berbeda dari data latih model.", **dasar)
    if "belum_valid" in kode:
        return _baru(sumber, nama, "belum_valid", "Bobot sudah terpasang, tetapi ambang penolakannya belum dikalibrasi. Hasil ditahan sampai kalibrasi selesai.", **dasar)
    if "tanpa_bobot" in kode:
        return _baru(sumber, nama, "tanpa_bobot", "Foto ini lolos pemeriksaan sebagai foto kulit, tetapi nama kelas baru muncul setelah bobot hasil pelatihan dipasang.", **dasar)
    return _baru(sumber, nama, "gagal", next(iter(model.values())).pesan, **dasar)


def analisis_berkas(isi: bytes, arsitektur: Iterable[str] = ("CN",), *, sumber: str = "unggah", nama: str = "Foto") -> Hasil:
    try:
        c = baca(isi)
    except BerkasDitolak as e:
        return _baru(sumber, nama, "berkas", str(e))
    return analisis_citra(c, arsitektur, sumber=sumber, nama=nama)


def analisis_banyak(berkas: list[bytes], arsitektur: Iterable[str], progres: Callable[[int, int, Hasil], None] | None = None) -> list[Hasil]:
    """Proses berurutan. Satu berkas rusak tidak menghentikan yang lain, dan duplikat hanya dicari di batch ini."""
    hasil, terlihat = [], {}
    arsitektur = list(arsitektur)
    for i, isi in enumerate(berkas, 1):
        nama = f"Foto {i}"
        h = analisis_berkas(isi, arsitektur, sumber="banyak", nama=nama)
        if h.citra is not None:
            if h.citra.sidik in terlihat:
                h.catatan = f"Isi berkas sama dengan {terlihat[h.citra.sidik]}."
            else:
                terlihat[h.citra.sidik] = nama
        hasil.append(h)
        if progres:
            progres(i, len(berkas), h)
    return hasil


def ringkas_citra(h: Hasil, sisi: int = 640) -> Hasil:
    """Salinan hemat memori untuk riwayat. Pratinjau diperkecil, masukan model tetap utuh."""
    if h.citra is None or max(h.citra.pratinjau.size) <= sisi:
        return h
    kecil = h.citra.pratinjau.copy()
    kecil.thumbnail((sisi, sisi))
    return replace(h, citra=replace(h.citra, pratinjau=kecil))
