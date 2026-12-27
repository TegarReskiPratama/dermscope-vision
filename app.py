"""DermScope Vision. Jalankan dengan: python -m streamlit run app.py"""

import streamlit as st

from core import bobot
from core.pengaturan import JUDUL, NAMA, PERINGATAN, TAGLINE
from ui import komponen_web, tema
from ui.navigasi import halaman_streamlit

st.set_page_config(page_title=NAMA, page_icon="static/brand/favicon.png", layout="wide", initial_sidebar_state="collapsed",
                   menu_items={"about": f"**{NAMA}**\n\n{TAGLINE}\n\n{JUDUL}\n\n{PERINGATAN}"})
st.logo("static/brand/logo-ringkas-terang-animasi.svg", size="large")

halaman = st.navigation(halaman_streamlit(), position="top")
tema.gaya()
komponen_web.layar()
tema.arahkan()
tema.uji_teknis()
bobot.siapkan()
halaman.run()
