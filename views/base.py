"""Kelas dasar untuk semua halaman. Halaman baru cukup turunan BaseView."""
import flet as ft


class BaseView:
    key: str = ""                       # id unik halaman
    label: str = ""                     # teks di menu navigasi
    icon = ft.Icons.CIRCLE_OUTLINED     # ikon menu
    selected_icon = ft.Icons.CIRCLE     # ikon menu saat aktif
    izin: str | None = None             # izin yang dibutuhkan untuk melihat halaman (None = semua pengguna)

    def __init__(self, app):
        self.app = app

    @property
    def page(self) -> ft.Page:
        return self.app.page

    def build(self) -> ft.Control:
        """Dipanggil setiap halaman dibuka; kembalikan kontrol yang akan ditampilkan."""
        raise NotImplementedError

    def reload(self):
        """Bangun ulang halaman ini (mis. setelah data berubah)."""
        self.app.navigate(self.key)
