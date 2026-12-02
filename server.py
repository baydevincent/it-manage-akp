"""Menjalankan aplikasi sebagai server web (untuk diakses teknisi lewat browser ponsel).

    python server.py

Atur SERVER_HOST / SERVER_PORT di .env. Untuk akses lewat internet/jaringan kantor, pasang HTTPS di depan
aplikasi (mis. reverse proxy Caddy/Nginx) agar password tidak terkirim sebagai teks biasa.
"""
import flet as ft

import config
from main import main

if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, host=config.SERVER_HOST, port=config.SERVER_PORT,
           assets_dir=str(config.BASE_DIR / "assets"))
