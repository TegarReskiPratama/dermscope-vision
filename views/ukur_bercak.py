import pandas as pd
import streamlit as st

from core import sesi
from core.format import angka
from core.praproses import BerkasDitolak
from core.ukur import ACUAN, ringkas
from ui import foto, tema
from ui import komponen_web as kw

tema.kepala("ukur-bercak", "Ukur panjang dan luas bercak dari foto. Letakkan koin atau penggaris di samping bercak supaya hasilnya dalam milimeter.")
KOSONG = {"acuan": [], "garis": [], "area": []}
ada = [h for h in reversed(sesi.riwayat()) if h.citra is not None]
asal = st.segmented_control("Foto yang diukur", ["Unggah foto", "Dari sesi ini"], default="Dari sesi ini" if ada else "Unggah foto", key="asal_ukur", disabled=not ada) or "Unggah foto"
gambar, cap = None, None
if asal == "Dari sesi ini" and ada:
    ids = [h.id for h in ada]
    aktif = st.session_state.get("terpilih")
    id_ = st.selectbox("Pilih foto", ids, index=ids.index(aktif) if aktif in ids else 0, format_func=lambda i: (lambda h: f"{h.nama}, {h.waktu:%H:%M}, ID {h.id}")(sesi.ambil(i)), key="ukur_id")
    gambar, cap = sesi.ambil(id_).citra.pratinjau, sesi.ambil(id_).citra.sidik[:16]
elif foto.persetujuan("ukur"):
    berkas = st.file_uploader("Pilih foto dengan benda acuan", foto.JENIS, key=f"unggah_ukur_{sesi.versi_widget()}", max_upload_size=foto.batas_ukuran())
    if berkas is not None:
        try:
            c = foto.muat(berkas.getvalue())
            gambar, cap = c.pratinjau, c.sidik[:16]
        except BerkasDitolak as e:
            st.error(str(e), icon=":material/broken_image:")

if gambar is None:
    st.html('<ol class="ds-langkah"><li><b>Letakkan benda acuan</b>Taruh koin atau penggaris tepat di samping bercak, pada permukaan kulit yang sama.</li>'
            "<li><b>Potret tegak lurus</b>Foto miring membuat ukuran tampak lebih pendek. Sejajarkan kamera dengan kulit.</li>"
            "<li><b>Tandai acuan</b>Ketuk dua tepi benda acuan supaya aplikasi mengetahui skala foto.</li>"
            "<li><b>Tandai bercak</b>Ketuk dua titik untuk jarak, atau kelilingi bercak untuk luas.</li></ol>")
else:
    simpan = st.session_state.setdefault("ukur", {})
    data_ukur = simpan.setdefault(cap, dict(titik=KOSONG))
    a, b = st.columns([1.7, 1], gap="large")
    with b:
        benda = st.selectbox("Benda acuan", list(ACUAN), key="benda_acuan")
        mm = ACUAN[benda] or st.number_input("Panjang benda acuan (mm)", 1.0, 300.0, 20.0, .1, key="mm_acuan")
        r = ringkas(data_ukur["titik"], mm)
    with a:
        label = [dict(x=(q["a"][0] + q["b"][0]) / 2, y=(q["a"][1] + q["b"][1]) / 2, teks=f"{angka(q['mm'], 1)} mm" if q["mm"] else f"{angka(q['px'])} piksel") for q in r["garis"]]
        if r["area"]:
            label.append(dict(x=r["area"]["pusat"][0], y=r["area"]["pusat"][1], teks=f"{angka(r['area']['luas_mm2'], 1)} mm²" if r["area"]["luas_mm2"] else f"{angka(r['area']['luas_px'])} piksel²"))
        titik = kw.ukur(gambar, cap, data_ukur["titik"], label)
        bersih = {k: [[float(p[0]), float(p[1])] for p in (titik.get(k) or [])[:60]] for k in KOSONG}
        if bersih != data_ukur["titik"]:
            data_ukur["titik"] = bersih
            st.rerun()
    with b:
        if r["skala"]:
            st.markdown(f"Skala foto {angka(1 / r['skala'], 1)} piksel per milimeter.")
        else:
            st.info("Tandai dua ujung benda acuan supaya ukuran tampil dalam milimeter.", icon=":material/straighten:")
        baris = [{"Ukuran": f"Jarak {i}", "Milimeter": q["mm"], "Piksel": q["px"]} for i, q in enumerate(r["garis"], 1)]
        if r["area"]:
            z = r["area"]
            baris += [{"Ukuran": "Diameter terpanjang", "Milimeter": z["diameter_mm"], "Piksel": z["diameter_px"]}, {"Ukuran": "Keliling", "Milimeter": z["keliling_mm"], "Piksel": z["keliling_px"]}]
            st.metric("Luas area", f"{angka(z['luas_mm2'], 1)} mm²" if z["luas_mm2"] else f"{angka(z['luas_px'])} piksel²", border=True)
        if baris:
            tema.tabel(pd.DataFrame(baris), "ukuran", {"Milimeter": tema.des(1), "Piksel": tema.bulat})
        if r["skala"] and (r["area"] or r["garis"]) and st.button("Catat di jurnal", icon=":material/timeline:", type="primary", key="ukur_jurnal", width="stretch"):
            z = r["area"] or {}
            st.session_state["bawa_jurnal"] = dict(gambar=gambar, ukuran={k: v for k, v in dict(panjang_mm=z.get("diameter_mm") or max(q["mm"] for q in r["garis"]), luas_mm2=z.get("luas_mm2"), keliling_mm=z.get("keliling_mm")).items() if v})
            st.switch_page("views/jurnal_bercak.py")
tema.warta("<b>Ukuran ini perkiraan.</b> Kemiringan kamera, lengkung kulit, dan ketepatan titik dapat menggeser hasil beberapa milimeter. Ukuran tidak menunjukkan apakah bercak berbahaya.", tenang=True)
tema.kaki("ukur-bercak")
