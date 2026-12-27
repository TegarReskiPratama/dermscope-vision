"""Grafik Plotly. Warna mengikuti entitas, satu sumbu per grafik, dan teks selalu memakai warna tinta."""

from __future__ import annotations

from textwrap import wrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from core.format import angka, persen
from core.pengaturan import ARSITEKTUR, KELAS, SINGKAT
from ui.komponen_web import sempit

CN, RN = "#2156CE", "#D9602B"
WARNA_ARCH = {"CN": CN, "RN": RN}
WARNA_XAI = {"Grad-CAM++": "#0B8FA3", "LIME": "#D23F77", "SHAP": "#6D4BD8"}
SIMBOL_XAI = {"Grad-CAM++": "circle", "LIME": "diamond", "SHAP": "square"}
TINTA, TINTA2, GRID, NETRAL, LATAR = "#13233B", "#465877", "#E6EDF8", "#9FB3D1", "#FFFFFF"
BIRU_BERURUT = [[0, "#F4F8FF"], [.08, "#DCE8FD"], [.25, "#A9C6F8"], [.5, "#6296EE"], [.75, "#2F66D4"], [1, "#0B2A78"]]
HURUF = '"Plus Jakarta Sans", system-ui, sans-serif'
KONFIG = {"displayModeBar": False, "responsive": True, "scrollZoom": False}


def _dasar(fig: go.Figure, tinggi: int, legenda: bool = False, kiri: int = 10) -> go.Figure:
    fig.update_layout(height=tinggi, margin=dict(l=kiri, r=18, t=44 if legenda else 14, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=HURUF, size=14.5, color=TINTA), showlegend=legenda, separators=",.", hovermode="closest", bargap=.38,
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", font=dict(size=14.5, color=TINTA), itemsizing="constant", title=None),
                      hoverlabel=dict(bgcolor="#0D2145", bordercolor="#0D2145", font=dict(family=HURUF, size=14.5, color="#fff")))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, tickfont=dict(size=14, color=TINTA2), title_font=dict(size=14.5, color=TINTA2, family=HURUF), automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(size=14.5, color=TINTA), title_font=dict(size=14.5, color=TINTA2, family=HURUF), automargin=True, fixedrange=True)
    return fig


PENDEK = dict(zip(KELAS, SINGKAT))


def _label_ponsel(nama: str) -> str:
    """Label sumbu paling banyak dua baris. Nama kelas yang lebih panjang memakai singkatannya."""
    nama = nama.replace("<br>", " ")
    lipat = _lipat(nama, 15)
    return PENDEK.get(nama, lipat) if lipat.count("<br>") > 1 else lipat


def _tik(lo: float, hi: float, n: int = 4) -> list[float]:
    """Nilai sumbu yang bulat dan berada di dalam rentang data, supaya ruang untuk label tidak diberi angka."""
    langkah = next(s for s in (.01, .02, .05, .1, .2, .25, .5, 1, 2, 5, 10, 20, 25, 50) if (hi - lo) / s <= n)
    return [round(k * langkah, 6) for k in range(int(np.ceil(lo / langkah - 1e-9)), int(np.floor(hi / langkah + 1e-9)) + 1)]


def _ponsel(fig: go.Figure) -> None:
    """Rapikan grafik untuk layar selebar ponsel: huruf lebih kecil, label dilipat, garis bantu lebih jarang."""
    fig.update_layout(margin_r=8, legend_font_size=13)
    for arah, sumbu in (("x", fig.select_xaxes()), ("y", fig.select_yaxes())):
        nama = list(dict.fromkeys(v for t in fig.data if getattr(t, arah, None) is not None for v in getattr(t, arah) if isinstance(v, str)))
        for s in sumbu:
            s.tickfont.size = 12.5
            if s.title.text:
                s.title.text, s.title.font.size = _lipat(s.title.text, 36), 13
            if nama and max(map(len, nama)) > 12:
                s.update(tickmode="array", tickvals=nama, ticktext=[_label_ponsel(n) for n in nama])
            elif not nama and arah == "x":
                s.tickangle = 0
                if s.tickvals is None:
                    s.nticks, s.dtick = 6, None
    for t in fig.data:
        if t.type == "heatmap":
            t.showscale = False
            t.textfont.size = 10.5 if len(t.x) > 5 else 14


def tampil(fig: go.Figure, key: str) -> None:
    if sempit():
        _ponsel(fig)
    st.plotly_chart(fig, width="stretch", theme=None, config=KONFIG, key=key)


def _titik(warna: str, simbol: str = "circle", ukuran: int = 13) -> dict:
    return dict(size=ukuran, color=warna, symbol=simbol, line=dict(width=2, color=LATAR))


def distribusi(d: pd.DataFrame, kolom: str = "lolos", sorot: int | None = None) -> go.Figure:
    d = d.sort_values(kolom)
    warna = [CN if sorot is None or i == sorot else "#A9BFE6" for i in d.class_id]
    fig = go.Figure(go.Bar(x=d[kolom], y=d.kelas, orientation="h", marker=dict(color=warna, cornerradius=4), text=[angka(v) for v in d[kolom]], textposition="outside",
                           textfont=dict(color=TINTA, size=14), cliponaxis=False, customdata=d[["train", "validasi", "test", "arsip"]],
                           hovertemplate="<b>%{y}</b><br>%{x:,} citra<br>Latih %{customdata[0]:,}, validasi %{customdata[1]:,}, uji %{customdata[2]:,}<br>Pada arsip %{customdata[3]:,}<extra></extra>"))
    _dasar(fig, 430)
    fig.update_xaxes(range=[0, d[kolom].max() * (1.3 if sempit() else 1.12)], title_text="Jumlah citra", tickformat=",d")
    fig.update_yaxes(showgrid=False)
    return fig


def aliran(r: dict) -> go.Figure:
    label = ["Diperiksa", "Lolos", "Duplikat eksak", "Label bertentangan", "Latih", "Validasi", "Uji"]
    n = [r["diperiksa"], r["lolos"], r["duplikat_eksak"], r["konflik_label"], r["train"], r["validasi"], r["test"]]
    kecil = sempit()
    fig = go.Figure(go.Sankey(
        arrangement="fixed", textfont=dict(family=HURUF, size=12.5 if kecil else 15, color=TINTA),
        node=dict(label=[f"{a}<br>{angka(b)}" for a, b in zip(label, n)], x=[.01, .38 if kecil else .42] + [.38 if kecil else .42] * 2 + [.98] * 3,
                  y=[.42, .33, .84, .98, .25, .62, .76] if kecil else [.45, .36, .86, .97, .3, .74, .92], pad=26, thickness=16,
                  color=["#0D2145", CN, "#FF985A", "#D23F77", "#6296EE", "#6D4BD8", "#0B8FA3"], line=dict(width=0), hovertemplate="%{label}<extra></extra>"),
        link=dict(source=[0, 0, 0, 1, 1, 1], target=[1, 2, 3, 4, 5, 6], value=n[1:], color=["rgba(33,86,206,.24)", "rgba(255,152,90,.45)", "rgba(210,63,119,.4)", "rgba(98,150,238,.32)", "rgba(109,75,216,.3)", "rgba(11,143,163,.3)"],
                  hovertemplate="%{source.label} ke %{target.label}<extra></extra>")))
    return _dasar(fig, 430 if kecil else 360)


def bobot_kelas(d: pd.DataFrame) -> go.Figure:
    d = d.sort_values("bobot_ce")
    fig = go.Figure(go.Bar(x=d.bobot_ce, y=d.kelas, orientation="h", marker=dict(color="#6D4BD8", cornerradius=4), text=[angka(v, 2) for v in d.bobot_ce], textposition="outside",
                           textfont=dict(color=TINTA, size=14), cliponaxis=False, customdata=d.train, hovertemplate="<b>%{y}</b><br>Bobot %{x:.3f}<br>Latih %{customdata:,} citra<extra></extra>"))
    _dasar(fig, 420)
    fig.add_vline(x=1, line=dict(color=TINTA2, dash="dash", width=1.5), annotation_text="Bobot 1", annotation_position="top", annotation_font=dict(size=13.5, color=TINTA2))
    fig.update_xaxes(title_text="Bobot cross-entropy", range=[0, d.bobot_ce.max() * (1.25 if sempit() else 1.12)])
    fig.update_yaxes(showgrid=False)
    fig.update_layout(margin_t=30)
    return fig


def berpasangan(baris: list[dict], judul_x: str, fmt="persen", tinggi: int | None = None, rentang=None) -> go.Figure:
    """Grafik titik berpasangan. Baris berisi nama, CN, RN dan opsional hover."""
    b = baris[::-1]
    f = (lambda v: persen(v, 1)) if fmt == "persen" else (lambda v: angka(v, 3))
    fig = go.Figure()
    for r in b:
        fig.add_trace(go.Scatter(x=[r["CN"], r["RN"]], y=[r["nama"]] * 2, mode="lines", line=dict(color="#B9C9E6", width=4), showlegend=False, hoverinfo="skip"))
    v = [r[k] for r in b for k in ("CN", "RN")]
    # Bila kedua nilai berimpit, belah ketupat ResNet50 diperbesar supaya sudutnya tetap tampak di belakang lingkaran ConvNeXt-Tiny.
    timpa = [abs(r["CN"] - r["RN"]) < .008 * ((max(v) - min(v)) or .1) for r in b]
    for a in ("RN", "CN"):
        lain = "CN" if a == "RN" else "RN"
        kanan = [r[a] > r[lain] or (r[a] == r[lain] and a == "CN") for r in b]
        titik = _titik(WARNA_ARCH[a], "circle" if a == "CN" else "diamond", [24 if t and a == "RN" else 14 for t in timpa]) | dict(opacity=1)
        fig.add_trace(go.Scatter(x=[r[a] for r in b], y=[r["nama"] for r in b], mode="markers+text", name=ARSITEKTUR[a], marker=titik,
                                 text=["\u00a0" * (2 if t and k else 0) + f(r[a]) for r, k, t in zip(b, kanan, timpa)], textposition=["middle right" if k else "middle left" for k in kanan], textfont=dict(size=13.5, color=TINTA),
                                 cliponaxis=False, hovertemplate="<b>%{y}</b><br>" + ARSITEKTUR[a] + " %{text}<extra></extra>"))
    _dasar(fig, tinggi or 96 + 46 * len(b), True)
    lebar = (max(v) - min(v) or .1) * (.55 if sempit() else .22)
    fig.update_xaxes(range=rentang if rentang and not sempit() else [min(v) - lebar, max(v) + lebar], tickformat=".0%" if fmt == "persen" else ".2f", title_text=judul_x, tickvals=_tik(min(v), max(v)) if sempit() else None)
    fig.update_yaxes(showgrid=True, range=[-.6, len(b) - .4])
    fig.update_layout(legend_traceorder="reversed")
    return fig


def selisih(baris: list[dict], judul_x: str, desimal: int = 2, satuan: str = " pp") -> go.Figure:
    """Selisih dan interval 95% dengan garis nol. Baris: nama, nilai, lo, hi, warna, simbol."""
    b = baris[::-1]
    fig = go.Figure()
    for r in b:
        fig.add_trace(go.Scatter(x=[r["lo"], r["hi"]], y=[r["nama"]] * 2, mode="lines", line=dict(color=r["warna"], width=4), opacity=.42, hoverinfo="skip"))
        fig.add_annotation(x=r["nilai"], y=r["nama"], text=angka(r["nilai"], desimal, True), showarrow=False, yshift=20, bgcolor="rgba(248,250,254,.92)", borderpad=1, font=dict(size=14, color=TINTA))
        fig.add_trace(go.Scatter(x=[r["nilai"]], y=[r["nama"]], mode="markers", marker=_titik(r["warna"], r.get("simbol", "circle"), 14), cliponaxis=False,
                                 hovertemplate=f"<b>{r['nama']}</b><br>{angka(r['nilai'], 3, True)}{satuan}<br>IK 95% {angka(r['lo'], 3, True)} sampai {angka(r['hi'], 3, True)}{satuan}<extra></extra>"))
    _dasar(fig, 78 + 62 * len(b))
    fig.add_vline(x=0, line=dict(color=TINTA, width=1.5, dash="dash"))
    kiri, kanan = min([0] + [r["lo"] for r in b]), max([0] + [r["hi"] for r in b])
    fig.update_xaxes(title_text=judul_x, range=[kiri - (kanan - kiri) * .07, kanan + (kanan - kiri) * .07])
    fig.update_yaxes(range=[-.6, len(b) - .35])
    return fig


def _lipat(teks: str, n: int) -> str:
    """Pecah label panjang menjadi beberapa baris."""
    return "<br>".join(wrap(teks, n))


def _posisi(x, y, awal: str = "top center") -> list[str]:
    """Pilih sisi label tiap titik supaya label titik yang berdekatan tidak bertumpuk."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    u, v = (x - x.min()) / (np.ptp(x) or 1), (y - y.min()) / (np.ptp(y) or 1)
    pusat = {"top center": (0, .06), "bottom center": (0, -.06), "middle right": (.055, 0), "middle left": (-.055, 0)}
    urutan = [awal] + [p for p in pusat if p != awal]
    hasil, kotak = [""] * len(x), []
    for i in np.argsort(-v):
        def biaya(p):
            cx, cy = u[i] + pusat[p][0], v[i] + pusat[p][1]
            tumpuk = sum(max(0, .1 - abs(cx - a)) * max(0, .055 - abs(cy - b)) for a, b in kotak) * 400
            return tumpuk + sum(max(0, .06 - abs(cx - u[j])) * max(0, .045 - abs(cy - v[j])) for j in range(len(x)) if j != i) * 400
        p = min(urutan, key=lambda q: (round(biaya(q), 4), urutan.index(q)))
        hasil[i] = p
        kotak.append((u[i] + pusat[p][0], v[i] + pusat[p][1]))
    return hasil


def _renggang(nilai: list[float], jarak: float) -> list[float]:
    """Geser posisi label supaya antar label berjarak paling sedikit `jarak`, urutan dan pusatnya tetap."""
    urut = sorted(range(len(nilai)), key=lambda i: nilai[i])
    y = [nilai[i] for i in urut]
    for _ in range(60):
        for i in range(len(y) - 1):
            kurang = jarak - (y[i + 1] - y[i])
            if kurang > 1e-9:
                y[i] -= kurang / 2
                y[i + 1] += kurang / 2
    hasil = [0.0] * len(nilai)
    for i, v in zip(urut, y):
        hasil[i] = v
    return hasil


KONDISI = [("O", 1, "Original, head-only"), ("O", 2, "Original, fine-tuning"), ("G", 1, "Guard, head-only"), ("G", 2, "Guard, fine-tuning")]


def konfigurasi(d: pd.DataFrame, kolom: str, judul: str, fmt: str = "persen") -> go.Figure:
    d = d.set_index("tag")
    return berpasangan([dict(nama=n, CN=d.loc[f"CN-{k}{t}", kolom], RN=d.loc[f"RN-{k}{t}", kolom]) for k, t, n in KONDISI], judul, fmt)


def konfusi(m: np.ndarray, proporsi: bool = True) -> go.Figure:
    p = m / m.sum(1, keepdims=True)
    teks = [[(f"{p[i, j] * 100:.0f}%" if p[i, j] >= .005 else "") if proporsi else (angka(m[i, j]) if m[i, j] else "") for j in range(10)] for i in range(10)]
    fig = go.Figure(go.Heatmap(z=p, x=SINGKAT, y=SINGKAT, colorscale=BIRU_BERURUT, zmin=0, zmax=1, xgap=2, ygap=2, text=teks, texttemplate="%{text}", textfont=dict(size=13.5), customdata=m,
                               hovertemplate="Aktual <b>%{y}</b><br>Prediksi <b>%{x}</b><br>%{customdata:,} citra, %{z:.1%} dari kelas aktual<extra></extra>",
                               colorbar=dict(title=dict(text="Proporsi<br>kelas aktual", font=dict(size=13.5, color=TINTA2)), tickformat=".0%", thickness=12, len=.7, outlinewidth=0, tickfont=dict(size=13.5, color=TINTA2))))
    _dasar(fig, 560)
    fig.update_xaxes(side="top", showgrid=False, title_text="Kelas prediksi", tickangle=-90 if sempit() else -35, tickfont=dict(color=TINTA))
    fig.update_yaxes(autorange="reversed", showgrid=False, title_text="Kelas aktual")
    return fig


def konfusi_selisih(a: np.ndarray, b: np.ndarray) -> go.Figure:
    """Selisih proporsi kelas aktual, matriks a dikurangi matriks b, dalam poin persentase."""
    d = (a / a.sum(1, keepdims=True) - b / b.sum(1, keepdims=True)) * 100
    m = float(np.abs(d).max())
    teks = [[angka(d[i, j], 0, True) if abs(d[i, j]) >= .95 else "" for j in range(10)] for i in range(10)]
    fig = go.Figure(go.Heatmap(z=d, x=SINGKAT, y=SINGKAT, zmin=-m, zmax=m, colorscale=[[0, "#B4481A"], [.25, "#EE8F62"], [.5, "#F1F3F7"], [.75, "#7BA0EF"], [1, "#17419F"]], xgap=2, ygap=2, text=teks, texttemplate="%{text}", textfont=dict(size=13.5),
                               hovertemplate="Aktual <b>%{y}</b><br>Prediksi <b>%{x}</b><br>Selisih %{z:+.1f} poin<extra></extra>",
                               colorbar=dict(title=dict(text="Poin<br>persentase", font=dict(size=13.5, color=TINTA2)), thickness=12, len=.7, outlinewidth=0, tickfont=dict(size=13.5, color=TINTA2))))
    _dasar(fig, 560)
    fig.update_xaxes(side="top", showgrid=False, title_text="Kelas prediksi", tickangle=-90 if sempit() else -35, tickfont=dict(color=TINTA))
    fig.update_yaxes(autorange="reversed", showgrid=False, title_text="Kelas aktual")
    return fig


def panas(z, kolom: list[str], baris: list[str], fmt: str = "angka", judul: str = "", tinggi: int = 480, zmin=None, zmax=None) -> go.Figure:
    """Peta panas umum dengan satu ramp biru dan nilai tercetak di tiap sel."""
    f = (lambda v: persen(v, 1)) if fmt == "persen" else (lambda v: angka(v, 3))
    z = np.asarray(z, dtype=float)
    fig = go.Figure(go.Heatmap(z=z, x=kolom, y=baris, colorscale=BIRU_BERURUT, zmin=np.nanmin(z) if zmin is None else zmin, zmax=np.nanmax(z) if zmax is None else zmax, xgap=3, ygap=3, text=[[f(v) for v in r] for r in z], texttemplate="%{text}", textfont=dict(size=14),
                               hovertemplate="<b>%{y}</b>, %{x}<br>" + judul + " %{text}<extra></extra>", colorbar=dict(title=dict(text=judul, font=dict(size=13.5, color=TINTA2)), tickformat=".0%" if fmt == "persen" else ".1f", thickness=12, len=.75, outlinewidth=0, tickfont=dict(size=13.5, color=TINTA2))))
    _dasar(fig, tinggi)
    fig.update_xaxes(side="top", showgrid=False, tickfont=dict(color=TINTA, size=14.5))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


def pencar_kelas(d: pd.DataFrame) -> go.Figure:
    """F1 terhadap jumlah citra latih tiap kelas. Kolom: singkat, train, CN, RN."""
    kanan = {"BKL", "Psoriasis", "BCC", "Warts"}
    fig = go.Figure()
    for q in d.itertuples():
        fig.add_trace(go.Scatter(x=[q.train] * 2, y=[q.CN, q.RN], mode="lines", line=dict(color="#B9C9E6", width=3), showlegend=False, hoverinfo="skip"))
    for a in ("CN", "RN"):
        fig.add_trace(go.Scatter(x=d.train, y=d[a], mode="markers+text" if a == "CN" else "markers", name=ARSITEKTUR[a], marker=_titik(WARNA_ARCH[a], "circle" if a == "CN" else "diamond", 13), text=[f" {n} " for n in d.singkat] if a == "CN" else None, textposition=["middle right" if n in kanan else "middle left" for n in d.singkat],
                                 textfont=dict(size=13, color=TINTA2), cliponaxis=False, customdata=d.singkat, hovertemplate="<b>%{customdata}</b><br>" + ARSITEKTUR[a] + " F1 %{y:.4f}<br>%{x:,} citra latih<extra></extra>"))
    _dasar(fig, 520, True)
    fig.update_xaxes(title_text="Jumlah citra latih", tickformat=",d", range=[-d.train.max() * .16, d.train.max() * 1.12] if sempit() else [0, d.train.max() * 1.06])
    fig.update_yaxes(title_text="F1 uji", tickfont=dict(color=TINTA2))
    return fig


def dua_status(baris: list[dict], warna: str) -> go.Figure:
    """Recall dengan dan tanpa watermark dalam kelas yang sama. Baris: nama, ya, tidak, n1, n0."""
    b = baris[::-1]
    fig = go.Figure()
    for r in b:
        fig.add_trace(go.Scatter(x=[r["ya"], r["tidak"]], y=[r["nama"]] * 2, mode="lines", line=dict(color="#B9C9E6", width=4), showlegend=False, hoverinfo="skip"))
    for k, lain, n, nama, isi in (("tidak", "ya", "n0", "Tidak terdeteksi", LATAR), ("ya", "tidak", "n1", "Watermark terdeteksi", warna)):
        fig.add_trace(go.Scatter(x=[r[k] for r in b], y=[r["nama"] for r in b], mode="markers+text", name=nama, marker=dict(size=14, color=isi, line=dict(width=3, color=warna)), text=[f"{angka(r[k], 1)}%" for r in b], textposition=["middle right" if r[k] >= r[lain] else "middle left" for r in b],
                                 textfont=dict(size=13.5, color=TINTA), cliponaxis=False, customdata=[r[n] for r in b], hovertemplate="<b>%{y}</b>, " + nama.lower() + "<br>Recall %{text}, n = %{customdata}<extra></extra>"))
    _dasar(fig, 92 + 48 * len(b), True)
    fig.update_yaxes(range=[-.6, len(b) - .4])
    v = [r[k] for r in b for k in ("ya", "tidak")]
    lebar = (max(v) - min(v) or 10) * (.5 if sempit() else .24)
    fig.update_xaxes(range=[min(v) - lebar, max(v) + lebar], ticksuffix="%", title_text="Recall", tickvals=_tik(min(v), max(v)) if sempit() else None)
    return fig


def titik_baris(baris: list[dict], judul_x: str, fmt: str = "angka", rentang=None) -> go.Figure:
    """Satu titik per baris. Baris: nama, nilai, warna, simbol."""
    b = baris[::-1]
    f = (lambda v: persen(v, 1)) if fmt == "persen" else (lambda v: angka(v, 4))
    fig = go.Figure(go.Scatter(x=[r["nilai"] for r in b], y=[r["nama"] for r in b], mode="markers+text", marker=dict(size=14, color=[r["warna"] for r in b], symbol=[r.get("simbol", "circle") for r in b], line=dict(width=2, color=LATAR)),
                               text=[f(r["nilai"]) for r in b], textposition="middle right", textfont=dict(size=14, color=TINTA), cliponaxis=False, hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>"))
    _dasar(fig, 60 + 40 * len(b))
    v = [r["nilai"] for r in b]
    lebar = max(v) - min(v) or .1
    fig.update_xaxes(title_text=judul_x, range=rentang or [min(v) - lebar * .12, max(v) + lebar * (.4 if sempit() else .16)])
    return fig


def batang_terima(baris: list[dict]) -> go.Figure:
    """Porsi foto yang diterima penyaring. Baris: nama, nilai, n, lo, hi, warna."""
    b = baris[::-1]
    fig = go.Figure(go.Bar(x=[r["nilai"] for r in b], y=[_lipat(r["nama"], 30) for r in b], orientation="h", width=.56, marker=dict(color=[r["warna"] for r in b], cornerradius=4), error_x=dict(type="data", symmetric=False, array=[r["hi"] - r["nilai"] for r in b], arrayminus=[r["nilai"] - r["lo"] for r in b], color=TINTA2, thickness=1.5, width=5),
                           customdata=[[persen(r["lo"], 1), persen(r["hi"], 1), angka(r["n"])] for r in b], hovertemplate="<b>%{y}</b><br>Diterima %{x:.1%}, IK 95% %{customdata[0]} sampai %{customdata[1]}<br>n = %{customdata[2]}<extra></extra>"))
    kecil = sempit()
    for r in b:
        fig.add_annotation(x=r["hi"], y=_lipat(r["nama"], 30), text=f"{persen(r['nilai'], 1)}, n = {angka(r['n'])}", showarrow=False, xanchor="left", xshift=9, font=dict(size=13 if kecil else 14, color=TINTA))
        if kecil:  # nama di atas batangnya
            fig.add_annotation(x=0, y=_lipat(r["nama"], 30), text=r["nama"], showarrow=False, xanchor="left", yshift=22, font=dict(size=13, color=TINTA))
    _dasar(fig, 70 + (62 if kecil else 50) * len(b))
    if kecil:
        fig.update_traces(width=.3)
        fig.update_yaxes(range=[-.4, len(b) - .3])
    fig.update_xaxes(title_text="Porsi foto yang diterima", tickformat=".0%", range=[0, 1.62 if kecil else 1.3], tickvals=[0, .25, .5, .75, 1])
    fig.update_yaxes(showgrid=False, showticklabels=not kecil)
    return fig


def batang_salah(baris: list[dict], warna: str) -> go.Figure:
    """Pasangan kesalahan terbanyak. Baris: nama, jumlah, porsi."""
    b = baris[::-1]
    fig = go.Figure(go.Bar(x=[r["jumlah"] for r in b], y=[r["nama"] for r in b], orientation="h", marker=dict(color=warna, cornerradius=4), text=[f"{angka(r['jumlah'])} ({persen(r['porsi'], 1)})" for r in b], textposition="outside", textfont=dict(size=14, color=TINTA), cliponaxis=False,
                           hovertemplate="<b>%{y}</b><br>%{text} citra kelas aktual<extra></extra>"))
    _dasar(fig, 60 + 42 * len(b))
    fig.update_xaxes(title_text="Jumlah citra", range=[0, max(r["jumlah"] for r in b) * (1.6 if sempit() else 1.28)])
    fig.update_yaxes(showgrid=False)
    return fig


def roc(d: pd.DataFrame, tag: str) -> go.Figure:
    """Kurva ROC one-vs-rest dari probabilitas per citra. Kolom: tag, class_id, fpr, tpr, auc."""
    fig = go.Figure(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=NETRAL, dash="dash", width=1.5), name="Tebakan acak", hoverinfo="skip"))
    for i, q in d[d.tag == tag].groupby("class_id"):
        fig.add_trace(go.Scatter(x=q.fpr, y=q.tpr, mode="lines", line=dict(color=WARNA_ARCH[tag[:2]], width=1.8), opacity=.65, name=SINGKAT[int(i)], showlegend=False, hovertemplate=f"<b>{KELAS[int(i)]}</b>, AUC {angka(q.auc.iloc[0], 4)}<br>FPR %{{x:.3f}}, TPR %{{y:.3f}}<extra></extra>"))
    _dasar(fig, 460, True)
    fig.update_xaxes(title_text="False positive rate", range=[-.03, 1.03])
    fig.update_yaxes(title_text="True positive rate", range=[-.03, 1.03], tickfont=dict(color=TINTA2))
    return fig


def reliabilitas(d: pd.DataFrame, tags: list[str]) -> go.Figure:
    """Akurasi terhadap keyakinan Top-1 pada 10 bin sama lebar. Kolom: tag, bin, n, keyakinan, akurasi."""
    fig = go.Figure(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=TINTA2, dash="dash", width=1.5), name="Kalibrasi sempurna", hoverinfo="skip"))
    for t in tags:
        q = d[(d.tag == t) & (d.n > 0)]
        fig.add_trace(go.Scatter(x=q.keyakinan, y=q.akurasi, mode="lines+markers", name=t, line=dict(color=WARNA_ARCH[t[:2]], width=2.5), marker=_titik(WARNA_ARCH[t[:2]], "circle" if t[:2] == "CN" else "diamond", 11), customdata=q.n, hovertemplate=f"<b>{t}</b><br>Keyakinan %{{x:.1%}}<br>Akurasi %{{y:.1%}}, n = %{{customdata:,}}<extra></extra>"))
    _dasar(fig, 460, True)
    fig.update_xaxes(title_text="Rerata keyakinan Top-1", tickformat=".0%", range=[-.03, 1.03])
    fig.update_yaxes(title_text="Akurasi", tickformat=".0%", range=[-.03, 1.03], tickfont=dict(color=TINTA2))
    return fig


NAMA_METRIK = {"loss": "Loss", "akurasi": "Akurasi", "macro_f1": "Macro-F1"}


def kurva(d: pd.DataFrame, tag: str, terbaik: int, metrik: list[str]) -> go.Figure:
    """Kurva latih dan validasi. Titik kosong menandai nilai yang dibaca dari gambar, titik penuh nilai yang tercetak."""
    d = d[d.tag == tag]
    w = WARNA_ARCH[tag[:2]]
    n, turun = len(metrik), sempit()
    fig = make_subplots(rows=n if turun else 1, cols=1 if turun else n, subplot_titles=[NAMA_METRIK[m] for m in metrik], horizontal_spacing=.07, vertical_spacing=.2 / n)
    for i, m in enumerate(metrik, 1):
        baris, kolom = (i, 1) if turun else (1, i)
        for bagian, warna, nama in (("latih", NETRAL, "Latih"), ("validasi", w, "Validasi")):
            q = d[(d.metrik == m) & (d.bagian == bagian)].sort_values("epoch")
            penuh = q.asal != "dibaca dari figur"
            fig.add_trace(go.Scatter(x=q.epoch, y=q.nilai, mode="lines+markers", name=nama, legendgroup=nama, showlegend=i == 1, line=dict(color=warna, width=2.5), customdata=q.asal,
                                     marker=dict(size=8, color=[warna if p else LATAR for p in penuh], line=dict(width=2, color=warna)),
                                     hovertemplate=f"<b>{nama}, epoch %{{x}}</b><br>{NAMA_METRIK[m]} %{{y:.4f}}<br>%{{customdata}}<extra></extra>"), baris, kolom)
        fig.add_vline(x=terbaik, line=dict(color="#FF985A", width=2, dash="dash"), row=baris, col=kolom)
    _dasar(fig, 110 + 230 * n if turun else 380, True)
    fig.update_layout(margin_t=78, legend_y=1 + 46 / (22 + 230 * n) if turun else 1.13)
    fig.update_annotations(font=dict(size=15.5, color=TINTA, family=HURUF))
    fig.update_xaxes(dtick=2)
    fig.update_xaxes(title_text="Epoch", **(dict(row=n, col=1) if turun else {}))
    fig.update_yaxes(tickfont=dict(size=13.5, color=TINTA2))
    return fig


def titik_operasi(d: pd.DataFrame, tag: list[str]) -> go.Figure:
    """Satu titik (FPR, TPR) per kelas dari keputusan argmax. Bukan kurva ROC."""
    fig = go.Figure()
    for t in tag:
        q = d[d.tag == t]
        a = t[:2]
        fig.add_trace(go.Scatter(x=q.fpr, y=q.recall, mode="markers+text", name=f"{ARSITEKTUR[a]} ({t})", marker=_titik(WARNA_ARCH[a], "circle" if a == "CN" else "diamond", 13), text=[SINGKAT[i] for i in q.class_id],
                                 textposition=_posisi(q.fpr, q.recall), textfont=dict(size=14, color=TINTA), cliponaxis=False,
                                 hovertemplate="<b>%{text}</b> " + t + "<br>TPR %{y:.3f}, FPR %{x:.4f}<extra></extra>"))
    _dasar(fig, 480, True)
    fig.update_xaxes(title_text="False positive rate", tickformat=".1%", rangemode="tozero")
    fig.update_yaxes(title_text="True positive rate", tickformat=".0%")
    return fig


def jalur_tahap(d: pd.DataFrame) -> go.Figure:
    """Macro-F1 uji dari tahap 1 ke tahap 2 untuk empat jalur induk dan turunan."""
    d = d.set_index("tag")
    fig = go.Figure()
    jalur = [(a, k) for a in ("CN", "RN") for k in ("O", "G")]
    x = ["Tahap 1, head-only", "Tahap 2, fine-tuning"]
    for a, k in jalur:
        q = [d.loc[f"{a}-{k}{t}"] for t in (1, 2)]
        fig.add_trace(go.Scatter(x=x, y=[r.macro_f1 for r in q], mode="lines+markers", showlegend=False, line=dict(color=WARNA_ARCH[a], width=3, dash="solid" if k == "O" else "dot"), marker=_titik(WARNA_ARCH[a], "circle" if a == "CN" else "diamond", 13),
                                 text=[f"{r.name}  {angka(r.macro_f1, 3)}" for r in q], cliponaxis=False, hovertemplate="<b>%{text}</b><br>%{x}<extra></extra>"))
    lebar = d.macro_f1.max() - d.macro_f1.min()
    for t in (1, 2):
        v = [d.loc[f"{a}-{k}{t}"].macro_f1 for a, k in jalur]
        for (a, k), asli, y in zip(jalur, v, _renggang(v, lebar * .058)):
            fig.add_annotation(x=x[t - 1], y=y, text=f"{a}-{k}{t}  {angka(asli, 3)}", showarrow=False, xanchor="right" if t == 1 else "left", xshift=-13 if t == 1 else 13, font=dict(size=12.5 if sempit() else 14.5, color=TINTA))
    for nama, w, dash in (("ConvNeXt-Tiny original", CN, "solid"), ("ConvNeXt-Tiny guard", CN, "dot"), ("ResNet50 original", RN, "solid"), ("ResNet50 guard", RN, "dot")):
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=nama, line=dict(color=w, width=3, dash=dash)))
    _dasar(fig, 430, True)
    fig.update_xaxes(showgrid=False, range=[-.72, 1.72] if sempit() else [-.42, 1.42], tickfont=dict(size=15, color=TINTA))
    fig.update_yaxes(title_text="Macro-F1 uji", tickfont=dict(color=TINTA2), showticklabels=not sempit())
    return fig


def kurva_banding(d: pd.DataFrame, tahap: int, metrik: str) -> go.Figure:
    """Kurva validasi empat jalur pada tahap yang sama."""
    fig = go.Figure()
    for a in ("CN", "RN"):
        for k, dash in (("O", "solid"), ("G", "dot")):
            t = f"{a}-{k}{tahap}"
            q = d[(d.tag == t) & (d.metrik == metrik) & (d.bagian == "validasi")].sort_values("epoch")
            fig.add_trace(go.Scatter(x=q.epoch, y=q.nilai, mode="lines+markers", name=f"{t}, {'original' if k == 'O' else 'guard'}", line=dict(color=WARNA_ARCH[a], width=2.5, dash=dash), marker=_titik(WARNA_ARCH[a], "circle" if a == "CN" else "diamond", 9),
                                     hovertemplate=f"<b>{t}</b>, epoch %{{x}}<br>{NAMA_METRIK[metrik]} validasi %{{y:.4f}}<extra></extra>"))
    _dasar(fig, 380, True)
    fig.update_xaxes(title_text="Epoch", dtick=1)
    fig.update_yaxes(title_text=f"{NAMA_METRIK[metrik]} validasi", tickfont=dict(color=TINTA2))
    return fig


def validasi_uji(d: pd.DataFrame) -> go.Figure:
    """Macro-F1 validasi dan uji untuk tiap konfigurasi. Titik kosong validasi, titik penuh uji."""
    d = d.sort_values("macro_f1")
    fig = go.Figure()
    for r in d.itertuples():
        fig.add_shape(type="line", x0=r.f1_validasi, x1=r.macro_f1, y0=r.tag, y1=r.tag, line=dict(color="#B9C9E6", width=4), layer="below")
    warna = [WARNA_ARCH[t[:2]] for t in d.tag]
    fig.add_trace(go.Scatter(x=d.f1_validasi, y=d.tag, mode="markers", showlegend=False, marker=dict(size=14, color=LATAR, line=dict(width=3, color=warna)), hovertemplate="<b>%{y}</b><br>Validasi %{x:.4f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=d.macro_f1, y=d.tag, mode="markers+text", showlegend=False, marker=dict(size=14, color=warna, line=dict(width=2, color=LATAR)), text=[angka(v, 3) for v in d.macro_f1],
                             textposition=["middle left" if a < b else "middle right" for a, b in zip(d.macro_f1, d.f1_validasi)], textfont=dict(size=14, color=TINTA), cliponaxis=False, hovertemplate="<b>%{y}</b><br>Uji %{x:.4f}<extra></extra>"))
    for nama, isi in (("Validasi", LATAR), ("Uji", TINTA2)):
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=nama, marker=dict(size=13, color=isi, line=dict(width=3, color=TINTA2))))
    _dasar(fig, 400, True)
    fig.update_xaxes(title_text="Macro-F1", range=[d[["macro_f1", "f1_validasi"]].min().min() - .03, d[["macro_f1", "f1_validasi"]].max().max() + .05])
    return fig


# ── Watermark ───────────────────────────────────────────────────────────────────────────────────────────────
def wm_prevalensi(d: pd.DataFrame) -> go.Figure:
    q = d.groupby("kelas", as_index=False)[["terdeteksi", "n"]].sum()
    q["p"] = q.terdeteksi / q.n
    q = q.sort_values("p")
    fig = go.Figure(go.Bar(x=q.p, y=q.kelas, orientation="h", marker=dict(color="#0B8FA3", cornerradius=4), text=[f"{persen(p, 1)}" for p in q.p], textposition="outside", textfont=dict(size=14, color=TINTA), cliponaxis=False,
                           customdata=q[["terdeteksi", "n"]], hovertemplate="<b>%{y}</b><br>%{customdata[0]:,} dari %{customdata[1]:,} citra<extra></extra>"))
    _dasar(fig, 420)
    fig.update_xaxes(tickformat=".0%", title_text="Proporsi citra dengan watermark terdeteksi", range=[0, max(.1, q.p.max() * (1.35 if sempit() else 1.15))])
    fig.update_yaxes(showgrid=False)
    return fig


def intervensi(d: pd.DataFrame, jenis: str) -> go.Figure:
    """Respons absolut setelah dikurangi kontrol, original dan guard."""
    urut = [("CN-O2", CN, "circle"), ("CN-G2", CN, "circle-open"), ("RN-O2", RN, "diamond"), ("RN-G2", RN, "diamond-open")]
    q = d[d.jenis == jenis].set_index("tag")
    nama = {"O": "original", "G": "guard"}
    return selisih([dict(nama=f"{t} ({nama[t[3]]})", nilai=q.absolut_bersih[t], lo=q.bersih_lo[t], hi=q.bersih_hi[t], warna=w, simbol=s) for t, w, s in urut], "Perubahan skor absolut dikurangi kontrol", 3, "")


# ── XAI ─────────────────────────────────────────────────────────────────────────────────────────────────────
def xai_gain(d: pd.DataFrame, kolom: str = "gain", judul: str = "Fidelity gain") -> go.Figure:
    metode = [m for m in WARNA_XAI if m in set(d.metode)]
    fig = go.Figure()
    for t in d.tag.unique()[::-1]:
        q = d[d.tag == t].set_index("metode")
        fig.add_shape(type="line", x0=min(0, q[kolom].min()), x1=q[kolom].max(), y0=t, y1=t, line=dict(color="#CBD8EE", width=4), layer="below")
    for m in metode:
        q = d[d.metode == m].iloc[::-1]
        fig.add_trace(go.Scatter(x=q[kolom], y=q.tag, mode="markers+text", name=m, marker=_titik(WARNA_XAI[m], SIMBOL_XAI[m], 17), text=[angka(v, 3, True) for v in q[kolom]], textposition=["top right" if abs(v) < .03 else "top center" for v in q[kolom]], textfont=dict(size=14, color=TINTA),
                                 cliponaxis=False, hovertemplate=f"<b>{m}</b>, %{{y}}<br>{judul} %{{x:+.5f}}<extra></extra>"))
    _dasar(fig, 116 + 78 * d.tag.nunique(), True)
    fig.add_vline(x=0, line=dict(color=TINTA, width=1.5, dash="dash"), annotation_text="Sama dengan acak", annotation_position="bottom right", annotation_font=dict(size=13, color=TINTA2))
    fig.update_xaxes(title_text=judul)
    fig.update_yaxes(range=[-.6, d.tag.nunique() - .3], tickfont=dict(size=15.5))
    return fig


def xai_fraksi(d: pd.DataFrame, tag: str) -> go.Figure:
    fig = go.Figure()
    for m, w in WARNA_XAI.items():
        q = d[(d.tag == tag) & (d.metode == m)].sort_values("fraksi")
        if len(q):
            fig.add_trace(go.Scatter(x=q.fraksi, y=q.gain, mode="lines+markers+text", name=m, line=dict(color=w, width=2.5), marker=_titik(w, SIMBOL_XAI[m], 13), text=[angka(v, 3, True) for v in q.gain], textposition="bottom center" if m == "Grad-CAM++" else "top center",
                                     textfont=dict(size=13.5, color=TINTA), cliponaxis=False, customdata=q.n, hovertemplate=f"<b>{m}</b><br>Fraksi %{{x:.0%}}<br>Gain %{{y:+.5f}}, n = %{{customdata}}<extra></extra>"))
    _dasar(fig, 380, True)
    fig.add_hline(y=0, line=dict(color=TINTA, width=1.5, dash="dash"))
    fig.update_xaxes(title_text="Bagian piksel yang dikaburkan", tickformat=".0%", tickvals=sorted(d.fraksi.unique()), range=[d.fraksi.min() - .03, d.fraksi.max() + .03], showgrid=False)
    fig.update_yaxes(title_text="Fidelity gain", tickfont=dict(color=TINTA2), range=[min(-.07, d.gain.min() - .06), d.gain.max() + .06])
    return fig


def xai_stabil(d: pd.DataFrame) -> go.Figure:
    baris = [(t, m) for t in d.tag.unique() for m in WARNA_XAI if ((d.tag == t) & (d.metode == m)).any()]
    q = d.set_index(["tag", "metode"])
    z = [[q.rho_seed[b], q.rho_kecerahan[b]] for b in baris]
    fig = go.Figure(go.Heatmap(z=z, x=["Antar-seed", "Kecerahan 0,99 dan 1,01"], y=[f"{t} · {m}" for t, m in baris], zmin=.6, zmax=1, colorscale=BIRU_BERURUT, xgap=3, ygap=3, text=[[angka(v, 3) for v in r] for r in z], texttemplate="%{text}",
                               textfont=dict(size=16), hovertemplate="<b>%{y}</b><br>%{x}<br>Spearman ρ %{z:.5f}<extra></extra>",
                               colorbar=dict(title=dict(text="Spearman ρ", font=dict(size=13.5, color=TINTA2)), thickness=12, len=.8, outlinewidth=0, tickfont=dict(size=13.5, color=TINTA2))))
    _dasar(fig, 74 + 50 * len(baris))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(side="top", showgrid=False, tickfont=dict(color=TINTA))
    return fig


def xai_waktu(d: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for m, w in WARNA_XAI.items():
        q = d[d.metode == m].iloc[::-1]
        if len(q):
            fig.add_trace(go.Scatter(x=q.detik, y=q.tag, mode="markers+text", name=m, marker=_titik(w, SIMBOL_XAI[m], 16), text=[f"{angka(v, 3 if v < .1 else 2)} detik" for v in q.detik], textposition="top center" if m != "SHAP" else "bottom center",
                                     textfont=dict(size=14, color=TINTA), cliponaxis=False, hovertemplate=f"<b>{m}</b>, %{{y}}<br>%{{x:.5f}} detik per peta<extra></extra>"))
    _dasar(fig, 126 + 80 * d.tag.nunique(), True)
    fig.update_xaxes(type="log", title_text="Detik per peta, skala logaritmik", tickvals=[.01, .1, 1, 10], ticktext=["0,01", "0,1", "1", "10"], range=[-2.35, 1.1])
    fig.update_yaxes(range=[-.65, d.tag.nunique() - .3], tickfont=dict(size=15.5))
    return fig


def xai_tukar(d: pd.DataFrame) -> go.Figure:
    """Waktu terhadap gain. Bentuk menandai metode, titik kosong menandai ResNet50."""
    fig = go.Figure()
    for m, w in WARNA_XAI.items():
        q = d[d.metode == m]
        for _, r in q.iterrows():
            rn, atas = r.tag.startswith("RN"), r.gain >= q.gain.max() or r.gain < .05
            fig.add_trace(go.Scatter(x=[r.detik], y=[r.gain], mode="markers+text", name=m, legendgroup=m, showlegend=not rn, text=[r.tag], textposition="top center" if atas else "bottom center", textfont=dict(size=13.5, color=TINTA2), cliponaxis=False,
                                     marker=dict(size=17, symbol=SIMBOL_XAI[m], color=LATAR if rn else w, line=dict(width=3, color=w)), hovertemplate=f"<b>{m}</b>, {r.tag}<br>{angka(r.detik, 4)} detik<br>Gain {angka(r.gain, 5, True)}<extra></extra>"))
    _dasar(fig, 420, True)
    fig.add_hline(y=0, line=dict(color=TINTA, width=1.5, dash="dash"))
    fig.update_xaxes(type="log", title_text="Detik per peta, skala logaritmik", tickvals=[.01, .1, 1, 10], ticktext=["0,01", "0,1", "1", "10"], range=[-2.3, 1.05])
    fig.update_yaxes(title_text="Fidelity gain", tickfont=dict(color=TINTA2), range=[-.05, d.gain.max() + .06])
    return fig


def xai_massa(d: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for m, w in reversed(WARNA_XAI.items()):  # batang pertama digambar paling bawah
        q = d[d.metode == m].iloc[::-1]
        if len(q):
            fig.add_trace(go.Bar(x=q.massa, y=q.tag, orientation="h", name=m, marker=dict(color=w, cornerradius=4), text=[persen(v, 1) for v in q.massa], textposition="outside", textfont=dict(size=14, color=TINTA), cliponaxis=False,
                                 customdata=q.n, hovertemplate=f"<b>{m}</b>, %{{y}}<br>Massa atribusi %{{x:.1%}}, n = %{{customdata}}<extra></extra>"))
    _dasar(fig, 120 + 120 * d.tag.nunique(), True)
    luas = d.luas.iloc[0]
    fig.add_vline(x=luas, line=dict(color=TINTA, width=2, dash="dash"), annotation_text=f"Luas area watermark {persen(luas, 1)}", annotation_position="bottom right", annotation_xshift=5, annotation_font=dict(size=13.5, color=TINTA))
    fig.update_layout(barmode="group", bargap=.3, bargroupgap=.12, legend_traceorder="reversed")
    fig.update_xaxes(tickformat=".0%", title_text="Porsi atribusi absolut di dalam area watermark", range=[0, d.massa.max() * 1.2])
    fig.update_yaxes(showgrid=False, tickfont=dict(size=15.5))
    return fig


# ── Hasil foto ──────────────────────────────────────────────────────────────────────────────────────────────
def skor_model(model: dict) -> go.Figure:
    """Skor 10 kelas untuk model yang diterima. Urutan kelas sama untuk kedua model supaya mudah dibandingkan."""
    ada = {a: m for a, m in model.items() if m.status == "diterima"}
    urut = sorted(range(10), key=lambda k: max(m.skor(k) for m in ada.values()))
    fig = go.Figure()
    for a, m in reversed(ada.items()):
        fig.add_trace(go.Bar(x=[m.skor(k) for k in urut], y=[KELAS[k] for k in urut], orientation="h", name=f"{m.nama} ({m.tag})", marker=dict(color=WARNA_ARCH[a], cornerradius=4), constraintext="none",
                             text=[persen(m.skor(k), 1) for k in urut], textposition="outside", textfont=dict(size=13.5, color=TINTA), cliponaxis=False, hovertemplate="<b>%{y}</b><br>" + m.nama + " %{x:.2%}<extra></extra>"))
    _dasar(fig, 420 if len(ada) == 1 else 580, len(ada) > 1)
    fig.update_layout(barmode="group", bargap=.3, bargroupgap=.08, legend_traceorder="reversed", legend_entrywidth=190)
    fig.update_xaxes(tickformat=".0%", range=[0, 1.12], title_text="Skor softmax")
    fig.update_yaxes(showgrid=False)
    return fig


def uji_hapus(baris: list[dict], warna: str) -> go.Figure:
    """Penurunan skor saat piksel pilihan peta dikaburkan, dibanding piksel acak seluas sama."""
    b = [r for r in baris if r["gain"] is not None]
    x = [persen(r["fraksi"], 0) for r in b]
    fig = go.Figure()
    for kunci, nama, w, simbol in (("turun_acak", "Piksel acak, rerata 5 kali", NETRAL, "circle"), ("turun", "Piksel pilihan peta", warna, "diamond")):
        fig.add_trace(go.Scatter(x=x, y=[r[kunci] for r in b], mode="lines+markers+text", name=nama, line=dict(color=w, width=2.5), marker=_titik(w, simbol, 13), text=[angka(r[kunci], 3, True) for r in b],
                                 textposition="top center" if kunci == "turun" else "bottom center", textfont=dict(size=13.5, color=TINTA), cliponaxis=False, hovertemplate=f"<b>{nama}</b><br>%{{x}} piksel<br>Skor turun %{{text}}<extra></extra>"))
    _dasar(fig, 330, True)
    fig.add_hline(y=0, line=dict(color=TINTA, width=1.5, dash="dash"))
    fig.update_xaxes(title_text="Bagian piksel yang dikaburkan", type="category", showgrid=False)
    fig.update_yaxes(title_text="Penurunan skor target", tickfont=dict(color=TINTA2))
    return fig
