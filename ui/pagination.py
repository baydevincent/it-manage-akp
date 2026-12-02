"""Pagination yang dipakai ulang di semua daftar (maksimal config.PAGE_SIZE baris per halaman)."""
import math

import flet as ft

import config
from ui import theme as t


class Pagination:
    """
    Pemakaian:
        self.pg = Pagination(self._ganti_halaman)       # callback dipanggil saat halaman berubah
        self.pg.set_total(jumlah_data)                  # clamp halaman otomatis
        data = self.pg.slice(list_data)                 # ATAU pakai self.pg.offset / page_size untuk LIMIT/OFFSET
        kontrol = self.pg.build()                       # tombol & info, taruh di bawah daftar
    """

    def __init__(self, on_change, page_size: int | None = None):
        self.on_change = on_change
        self.page_size = page_size or config.PAGE_SIZE
        self.page = 1
        self.total = 0

    @property
    def pages(self) -> int:
        return max(1, math.ceil(self.total / self.page_size))

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    def reset(self) -> None:
        self.page = 1

    def set_total(self, total: int) -> None:
        self.total = total
        self.page = min(max(1, self.page), self.pages)   # mis. setelah menghapus data di halaman terakhir

    def slice(self, items: list) -> list:
        self.set_total(len(items))
        return items[self.offset:self.offset + self.page_size]

    def _go(self, page: int) -> None:
        self.page = min(max(1, page), self.pages)
        self.on_change()

    def build(self, compact: bool = False) -> ft.Control:
        awal = self.offset + 1 if self.total else 0
        akhir = min(self.offset + self.page_size, self.total)
        info = ft.Text(f"Menampilkan {awal}–{akhir} dari {self.total}", size=12, color=t.MUTED)
        label = ft.Text(f"{self.page} / {self.pages}", size=13, weight=ft.FontWeight.W_600)

        def tombol(icon, tip, tujuan, nonaktif):
            return ft.IconButton(icon, tooltip=tip, icon_size=20, disabled=nonaktif,
                                 on_click=lambda e: self._go(tujuan))

        awal_btn = self.page <= 1
        akhir_btn = self.page >= self.pages
        kontrol = [
            tombol(ft.Icons.FIRST_PAGE, "Halaman pertama", 1, awal_btn),
            tombol(ft.Icons.CHEVRON_LEFT, "Sebelumnya", self.page - 1, awal_btn),
            label,
            tombol(ft.Icons.CHEVRON_RIGHT, "Berikutnya", self.page + 1, akhir_btn),
            tombol(ft.Icons.LAST_PAGE, "Halaman terakhir", self.pages, akhir_btn),
        ]
        if compact:   # untuk panel sempit
            return ft.Column(
                [ft.Row(kontrol, alignment=ft.MainAxisAlignment.CENTER, spacing=0), info],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0,
            )
        return ft.Row([info, ft.Row(kontrol, spacing=0)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                      vertical_alignment=ft.CrossAxisAlignment.CENTER)
