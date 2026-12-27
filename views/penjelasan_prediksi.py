from functools import partial

import numpy as np
import streamlit as st

from core import bobot, ekspor, sesi
from core.explain import ANGGARAN, explain_image, uji_hapus
from core.format import angka, detik, persen
from core.pengaturan import ARSITEKTUR, KELAS, METODE
from core.tumpang import besarkan, peta_saja, tumpang
from ui import foto, tema
from ui import grafik as g
from ui import komponen_web as kw
from ui.isi_xai import isi_konsep
from ui.navigasi import tautan

tema.kepala("penjelasan-prediksi", "Lihat bagian foto yang memengaruhi skor satu kelas, dengan Grad-CAM++, LIME, atau SHAP pada target yang sama untuk kedua model.")
siap = foto.kesiapan()
calon = sesi.dapat_dijelaskan()


def biaya(m: str, a: str) -> int:
    """Perkiraan jumlah prediksi model yang diperlukan satu peta."""
    k = ANGGARAN[a]
    return 3 if m == "Grad-CAM++" else k["lime_samples"] + 1 if m == "LIME" else k["shap_evals"] + 1


if not calon:
    st.info("Belum ada foto yang diterima di sesi ini. Analisis satu foto dulu, lalu buka lagi halaman ini.", icon=":material/image_search:")
    with st.container(horizontal=True):
        tautan("satu-foto", "Analisis satu foto")
        tautan("banyak-foto", "Pilih dari banyak foto")
    st.space("small")
    tema.subjudul("Apa yang akan Anda lihat")
    kw.konsep(isi_konsep())
    foto.bantuan_bobot(siap)
    tema.kaki("penjelasan-prediksi")
    st.stop()

ids = [h.id for h in calon]
aktif = st.session_state.get("terpilih")
kiri, kanan = st.columns([1, 1.7], gap="large")
with kanan:
    id_ = st.selectbox("Foto dari sesi ini", ids, index=ids.index(aktif) if aktif in ids else 0, format_func=lambda i: (lambda h: f"{h.nama}, {h.waktu:%H:%M}, ID {h.id}")(sesi.ambil(i)), key="xai_id")
    h = sesi.ambil(id_)
    sesi.pilih(id_)
    if h.uji:
        tema.warta("<b>UJI TEKNIS.</b> Peta dihitung dari model fixture dan bukan hasil penelitian.")
    pertama = {a: h.model[a].peringkat[0]["class_id"] for a in h.diterima}
    urut = list(dict.fromkeys([*pertama.values(), *(r["class_id"] for a in h.diterima for r in h.model[a].peringkat[1:3]), *range(len(KELAS))]))
    a, b = st.columns(2, gap="medium")
    ars = a.pills("Model", h.diterima, default=h.diterima, selection_mode="multi", format_func=lambda x: ARSITEKTUR[x], key=f"xai_ars_{id_}") or h.diterima
    metode = b.pills("Metode", METODE, default=["Grad-CAM++"], selection_mode="multi", key="xai_metode") or ["Grad-CAM++"]
    ket = {k: gabungan for k in urut if (gabungan := " dan ".join(ARSITEKTUR[x] for x, v in pertama.items() if v == k))}
    target = st.selectbox("Kelas target", urut, format_func=lambda k: KELAS[k] + (f", urutan pertama {ket[k]}" if k in ket else ""), key=f"xai_target_{id_}", help="Peta menjawab pertanyaan: bagian mana yang menaikkan skor kelas ini? Kedua model memakai target yang sama.")
    c, d = st.columns([1, 1.3], gap="medium", vertical_alignment="bottom")
    mode = c.segmented_control("Kedalaman", list(ANGGARAN), default="Cepat", key="xai_mode", help="Cepat memakai 48 sampel LIME dan 32 evaluasi SHAP. Standar memakai 1.000 dan 500 seperti penelitian.") or "Cepat"
    kunci = {(x, m): (id_, x, m, target, mode) for x in ars for m in metode}
    belum = [k for k, v in kunci.items() if v not in sesi.peta()]
    kira = sum(biaya(m, mode) * (h.model[x].detik or .1) * .7 for x, m in belum)  # batch lebih hemat daripada satu per satu
    tekan = d.button("Buat penjelasan" if belum else "Semua peta sudah dibuat", type="primary", icon=":material/visibility:", disabled=not belum, key="buat_xai", width="stretch")
    if belum:
        st.caption(f"{angka(len(belum))} peta, perkiraan {angka(max(1, kira))} detik pada server ini." + (" Mode Standar dapat berjalan beberapa menit di server gratis." if mode == "Standar" and kira > 60 else ""))
with kiri:
    foto.gambar(h.citra.pratinjau, h.nama, f"Skor target: {', '.join(f'{ARSITEKTUR[x]} {persen(h.model[x].skor(target), 1)}' for x in h.diterima)}")

if tekan:
    wadah = st.empty()
    with wadah.container():
        kw.pusaran("Menghitung peta penjelasan", key="pusaran_xai")
        batang = st.progress(0.0)
        for i, (x, m) in enumerate(belum):
            total, hitung = biaya(m, mode), []

            def maju(n, i=i, x=x, m=m, total=total, hitung=hitung):
                hitung.append(n)
                sudah = min(total, sum(hitung))
                batang.progress((i + sudah / total) / len(belum), f"{ARSITEKTUR[x]}, {m}: {angka(sudah)} dari {angka(total)} prediksi")

            try:
                sesi.simpan_peta(kunci[x, m], explain_image(bobot.muat(x), h.citra.masukan, target, m, progres=maju, **ANGGARAN[mode]))
            except Exception as e:  # noqa: BLE001 — galat satu metode tidak menghapus hasil metode lain
                st.session_state.setdefault("xai_gagal", {})[kunci[x, m]] = type(e).__name__
    wadah.empty()

ada = {k: sesi.peta()[v] for k, v in kunci.items() if v in sesi.peta()}
gagal = [(k, st.session_state.get("xai_gagal", {}).get(v)) for k, v in kunci.items() if v in st.session_state.get("xai_gagal", {}) and v not in sesi.peta()]
for (x, m), e in gagal:
    st.warning(f"{m} untuk {ARSITEKTUR[x]} gagal dihitung ({e}). Prediksi dan peta lain tetap berlaku. Coba lagi atau pakai kedalaman Cepat.", icon=":material/error:")

if not ada:
    st.info("Pilih metode, lalu tekan Buat penjelasan.", icon=":material/touch_app:")
else:
    st.divider()
    a, b = st.columns([1.4, 1], gap="large", vertical_alignment="bottom")
    a.markdown(f"#### Bagian yang memengaruhi skor {KELAS[target]}")
    if mode == "Cepat" and {"LIME", "SHAP"} & {m for _, m in ada}:
        a.caption("Mode Cepat hanya pratinjau. Jumlah sampelnya jauh di bawah penelitian, sehingga peta LIME dan SHAP dapat berubah pada kedalaman Standar.")
    op = b.slider("Kekuatan warna", 0, 100, 86, step=2, format="%d%%", key="xai_opasitas", help="Mengubah tampilan tanpa menghitung ulang.") / 100
    dasar = np.asarray(h.citra.pratinjau)
    ukuran_foto = (dasar.shape[1], dasar.shape[0])
    lapis = {}
    for x in [z for z in ars if any(k[0] == z for k in ada)]:
        st.markdown(f"**{ARSITEKTUR[x]}** ({h.model[x].tag}), skor target {persen(h.model[x].skor(target), 2)}" + ("" if pertama[x] == target else ". Target ini bukan urutan pertama model tersebut."))
        kol = st.columns(3, gap="medium")
        for kk, (m, info) in zip(kol, [(m, ada[x, m]) for m in METODE if (x, m) in ada]):
            with kk, st.container(border=True, height="stretch"):
                st.markdown(f"**{m}**")
                if info["status"] != "ok":
                    st.markdown("Peta kosong. Metode ini tidak menemukan bukti untuk kelas target, jadi tidak ada warna yang ditampilkan." if info["status"] == "zero" else "Peta seragam. Tidak ada area yang lebih berpengaruh dari area lain.")
                    continue
                im = tumpang(dasar, besarkan(info["map"], ukuran_foto), info["signed"], op)
                lapis[f"{ARSITEKTUR[x]}, {m}"] = im
                st.image(im, width="stretch", alt=f"Peta {m} dari {ARSITEKTUR[x]} untuk {KELAS[target]}")
                r = info["details"]
                st.caption({"Grad-CAM++": "Kuning terang berarti aktivasi positif lebih kuat. Peta ini tidak menunjukkan area yang menurunkan skor.",
                            "LIME": f"Merah mendukung, biru menurunkan skor. {angka(r.get('samples'))} sampel, {angka(r.get('segments'))} segmen, R² {angka(r.get('r2'), 3)}.",
                            "SHAP": f"Merah mendukung, biru menurunkan skor. Nilai dasar {angka(r.get('base_value'), 3)}, residu {angka(r.get('residual'), 3)}."}[m] + f" Selesai dalam {detik(info['seconds'])}.")
                with st.popover("Unduh", icon=":material/download:", width="stretch"):
                    n = f"dermscope_{h.id}_{h.model[x].tag}_{m.replace('+', 'p').lower()}"
                    st.download_button("PNG dengan foto", partial(ekspor.png, im), f"{n}.png", "image/png", key=f"u1_{x}_{m}", on_click="ignore", width="stretch")
                    st.download_button("PNG peta saja", partial(ekspor.png, peta_saja(info["map"], info["signed"])), f"{n}_peta.png", "image/png", key=f"u2_{x}_{m}", on_click="ignore", width="stretch")
                    st.download_button("CSV nilai asli", partial(ekspor.csv_peta, info), f"{n}.csv", "text/csv", key=f"u3_{x}_{m}", on_click="ignore", width="stretch")
    if lapis:
        st.space("small")
        tema.subjudul("Bandingkan pada titik yang sama")
        pil = ["Foto asli", *lapis]
        a, b = st.columns(2, gap="medium")
        p = a.selectbox("Gambar kiri", pil, index=0, key="banding_a")
        q = b.selectbox("Gambar kanan", pil, index=min(len(pil) - 1, 1), key="banding_b")
        gambar = {"Foto asli": dasar, **lapis}
        kw.banding(gambar[p], gambar[q], p, q, "banding_xai")

        st.space("small")
        tema.subjudul("Apakah peta ini setia pada model?", "Uji penghapusan mengaburkan piksel yang dianggap paling mendukung, lalu membandingkan penurunan skornya dengan piksel acak seluas sama. Rumusnya sama dengan evaluasi penelitian.")
        nama_peta = {f"{ARSITEKTUR[x]}, {m}": (x, m) for x, m in ada if ada[x, m]["status"] == "ok"}
        a, b = st.columns([2, 1], gap="medium", vertical_alignment="bottom")
        pilih = a.selectbox("Peta yang diuji", list(nama_peta), key="uji_peta")
        x, m = nama_peta[pilih]
        simpanan = st.session_state.setdefault("uji_hapus", {})
        if b.button("Jalankan uji", icon=":material/science:", key="jalankan_uji", width="stretch"):
            with st.spinner("Mengaburkan piksel dan menghitung ulang skor"):
                simpanan[kunci[x, m]] = uji_hapus(bobot.muat(x), h.citra.masukan, ada[x, m])
        baris = simpanan.get(kunci[x, m])
        if baris:
            sah = [r for r in baris if r["gain"] is not None]
            if sah:
                g.tampil(g.uji_hapus(baris, g.WARNA_XAI[m]), "grafik_uji")
                s = sah[-1]
                st.markdown(f"Pada {persen(s['fraksi'], 0)} piksel, mengaburkan pilihan {m} mengubah skor sebesar {angka(-s['turun'], 3, True)}, sedangkan piksel acak {angka(-s['turun_acak'], 3, True)}. "
                            + (f"Selisihnya {angka(s['gain'], 3, True)}, jadi peta ini lebih baik daripada pilihan acak pada foto ini." if s["gain"] > 0 else f"Selisihnya {angka(s['gain'], 3, True)}, jadi pada foto ini peta tidak lebih baik daripada pilihan acak."))
            if len(sah) < len(baris):
                st.caption("Sebagian ukuran tidak dapat diuji karena piksel dengan dukungan positif kurang banyak. Nilainya dilaporkan NA, bukan nol.")
            st.caption("Hasil satu foto tidak mewakili metode secara umum. Perbandingan yang sah ada di halaman Evaluasi XAI.")
            tautan("evaluasi-xai", "Lihat evaluasi pada data penelitian")
tema.warta("Warna menunjukkan pengaruh terhadap skor model. Area terang bukan batas lesi dan tidak membuktikan penyebab medis.", tenang=True)
tema.peringatan()
tema.kaki("penjelasan-prediksi")
