"""Entry point.  Jalankan:  flet run main.py   (server produksi: python server.py)"""
import flet as ft

import config
import database
from layout import Root
from services import auth
from ui import components as ui
from ui import theme as t


def tampil_error_database(page: ft.Page, error: Exception):
    """Layar bantuan jika PostgreSQL tidak bisa dihubungi."""
    page.title = config.APP_TITLE
    page.bgcolor = t.BG
    page.padding = 28

    async def coba_lagi(e):
        page.controls.clear()
        await main(page)

    page.add(
        ft.Column([
            ui.page_header("Tidak dapat terhubung ke database"),
            ui.card(ft.Column([
                ft.Text("Pastikan server PostgreSQL berjalan dan DATABASE_URL benar:", color=t.TEXT),
                ft.Text("• Cek file .env (lihat .env.example) atau variabel lingkungan DATABASE_URL\n"
                        "• Pastikan database sudah dibuat (contoh: createdb penilaian_it)\n"
                        "• Pastikan user, password, host, dan port sesuai", color=t.MUTED),
                ft.Text(f"Detail: {str(error).strip()}", size=12, color=ft.Colors.RED_700, selectable=True),
                ft.Row([ft.Button(content="Coba lagi", icon=ft.Icons.REFRESH, on_click=coba_lagi)]),
            ], spacing=14), "Periksa koneksi"),
        ], spacing=t.GAP)
    )


async def main(page: ft.Page):
    try:
        database.init_db()
        auth.seed()
    except Exception as e:  # ngecek server mati, kredensial salah, database belum dibuat, dll.
        tampil_error_database(page, e)
        return
    root = Root(page)
    await root.start()


if __name__ == "__main__":
    ft.run(main, assets_dir=str(config.BASE_DIR / "assets"))
