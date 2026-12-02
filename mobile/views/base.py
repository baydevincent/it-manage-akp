"""Kelas dasar halaman mobile. Halaman baru: turunan MobileView + daftarkan di mobile/views/__init__.py."""
import flet as ft


class MobileView:
    key: str = ""                        # id unik halaman (samakan dengan versi desktop agar posisi terjaga)
    label: str = ""                      # teks di navigasi bawah
    title: str = ""                      # judul di AppBar
    icon = ft.Icons.CIRCLE_OUTLINED
    selected_icon = ft.Icons.CIRCLE
    izin: str | None = None              # izin yang dibutuhkan (None = semua pengguna)
    in_nav: bool = True                  # False = sub-halaman yang tidak tampil di navigasi bawah
    parent_key: str | None = None        # menu yang disorot jika in_nav False

    def __init__(self, app):
        self.app = app

    @property
    def page(self) -> ft.Page:
        return self.app.page

    def build(self) -> ft.Control:
        raise NotImplementedError

    def fab(self) -> ft.Control | None:
        """Tombol aksi melayang (opsional)."""
        return None

    def reload(self):
        self.app.navigate(self.key)
