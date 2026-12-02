"""Komponen khusus tampilan mobile (target sentuh besar, daftar kartu menggantikan tabel)."""
import flet as ft

from ui import components as ui
from ui import theme as t

W600 = ft.FontWeight.W_600


def kpi_card(judul: str, nilai: str, icon, warna, **layout) -> ft.Container:
    """Kartu angka ringkas untuk grid 2 kolom."""
    ikon = ft.Container(ft.Icon(icon, size=20, color=warna), width=36, height=36, border_radius=18,
                        bgcolor=ft.Colors.with_opacity(0.12, warna), alignment=ft.Alignment.CENTER)
    teks = ft.Column([ft.Text(judul, size=11, color=t.MUTED),
                      ft.Text(nilai, size=22, weight=ft.FontWeight.BOLD, color=t.TEXT)],
                     spacing=0, tight=True, expand=True)
    c = ui.card(ft.Row([ikon, teks], spacing=10), padding=12)
    for k, v in layout.items():
        setattr(c, k, v)
    return c


def item_card(content: ft.Control, on_click=None) -> ft.Container:
    """Satu baris data dalam bentuk kartu (pengganti baris tabel)."""
    return ft.Container(content, padding=14, bgcolor=t.CARD_BG, border_radius=t.RADIUS,
                        border=ft.Border.all(1, t.BORDER), on_click=on_click, ink=on_click is not None)


def chip(label: str, icon, warna) -> ft.Container:
    return ft.Container(
        ft.Row([ft.Icon(icon, size=16, color=warna), ft.Text(label, size=13, weight=W600, color=t.TEXT)],
               spacing=6, tight=True),
        padding=ft.Padding.symmetric(horizontal=12, vertical=8), border_radius=20,
        bgcolor=ft.Colors.with_opacity(0.10, warna), border=ft.Border.all(1, ft.Colors.with_opacity(0.25, warna)),
    )


def tombol_penuh(teks: str, icon, on_click, tinggi: int = 50) -> ft.Row:
    """Tombol selebar layar."""
    return ft.Row([ft.Button(content=teks, icon=icon, height=tinggi, expand=True, on_click=on_click)])


def show_sheet(page: ft.Page, judul: str, body: ft.Control, actions: list[ft.Control] | None = None):
    """Bottom sheet yang bisa digulir (dipakai untuk form dan riwayat)."""
    isi = [ft.Text(judul, size=18, weight=W600, color=t.TEXT), body]
    if actions:
        isi.append(ft.Row(actions, alignment=ft.MainAxisAlignment.END, spacing=8))
    page.show_dialog(
        ft.BottomSheet(
            content=ft.Container(ft.Column(isi, spacing=16, tight=True, scroll=ft.ScrollMode.AUTO),
                                 padding=ft.Padding.only(left=20, right=20, top=4, bottom=24)),
            scrollable=True, show_drag_handle=True, use_safe_area=True,
        )
    )
