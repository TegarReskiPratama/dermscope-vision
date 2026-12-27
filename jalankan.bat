@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title DermScope Vision

if not exist ".venv\Scripts\python.exe" (
    echo Menyiapkan Python 3.12 untuk aplikasi ini...
    py -3.12 -m venv .venv 2>nul || python -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" 2>nul && python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto tanpa_python

if not exist ".venv\siap.txt" (
    echo Memasang pustaka. Langkah ini hanya sekali dan memakai sekitar 2 GB ruang disk.
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto gagal_pasang
    echo siap> ".venv\siap.txt"
)

echo.
echo DermScope Vision terbuka di browser. Tutup jendela ini untuk menghentikannya.
echo.
".venv\Scripts\python.exe" -m streamlit run app.py --server.address localhost
pause
exit /b 0

:tanpa_python
echo.
echo Python 3.12 belum ditemukan. Pasang dari https://www.python.org/downloads/ lalu jalankan berkas ini lagi.
echo Daftar versi yang terpasang dapat dilihat dengan perintah: py -0
pause
exit /b 1

:gagal_pasang
echo.
echo Pemasangan pustaka belum berhasil. Periksa koneksi internet, lalu jalankan berkas ini lagi.
pause
exit /b 1
