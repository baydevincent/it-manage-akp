"""Design token: warna, jarak, dan tema global. Ubah di sini untuk mengganti tampilan seluruh aplikasi."""
import flet as ft

PRIMARY = ft.Colors.INDIGO
BG = "#F4F6FA"            # latar halaman
CARD_BG = ft.Colors.WHITE
BORDER = "#E3E7EF"
MUTED = ft.Colors.BLUE_GREY_500
TEXT = ft.Colors.BLUE_GREY_900

RADIUS = 12
GAP = 20                  # jarak antar blok
PAD_CARD = 20
PAD_PAGE = 28

# Warna teks yang lebih gelap agar badge/skor mudah dibaca di latar muda
TEXT_SHADE = {
    ft.Colors.GREEN: ft.Colors.GREEN_800,
    ft.Colors.LIGHT_GREEN: ft.Colors.LIGHT_GREEN_900,
    ft.Colors.ORANGE: ft.Colors.ORANGE_900,
    ft.Colors.RED: ft.Colors.RED_700,
    ft.Colors.GREY: ft.Colors.GREY_700,
}


def build_theme() -> ft.Theme:
    return ft.Theme(color_scheme_seed=PRIMARY, scaffold_bgcolor=BG, font_family="Roboto")


def apply(page: ft.Page, title: str) -> None:
    """Pengaturan halaman yang sama untuk shell desktop maupun mobile."""
    page.title = title
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = build_theme()
    page.bgcolor = BG
    page.padding = 0
