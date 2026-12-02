"""Komponen UI yang dipakai ulang di semua halaman, supaya tampilan konsisten."""
import flet as ft

from ui import theme as t

W600, W700 = ft.FontWeight.W_600, ft.FontWeight.BOLD


# --------------------------------------------------------------- kerangka
def card(content: ft.Control, title: str | None = None, subtitle: str | None = None,
         trailing: ft.Control | None = None, padding: int = t.PAD_CARD, expand: bool | int = False) -> ft.Container:
    """Kartu putih dengan judul opsional."""
    isi = []
    if title:
        kepala = ft.Column(
            [ft.Text(title, size=16, weight=W600, color=t.TEXT)]
            + ([ft.Text(subtitle, size=12, color=t.MUTED)] if subtitle else []),
            spacing=2, expand=True,
        )
        isi.append(ft.Row([kepala] + ([trailing] if trailing else []),
                          vertical_alignment=ft.CrossAxisAlignment.START))
    isi.append(content)
    return ft.Container(
        content=ft.Column(isi, spacing=16, tight=True),
        bgcolor=t.CARD_BG, border_radius=t.RADIUS, padding=padding, expand=expand,
        border=ft.Border.all(1, t.BORDER),
        shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
                            offset=ft.Offset(0, 2)),
    )


def page_header(title: str, subtitle: str | None = None, actions: list[ft.Control] | None = None) -> ft.Row:
    teks = ft.Column(
        [ft.Text(title, size=26, weight=W700, color=t.TEXT)]
        + ([ft.Text(subtitle, size=13, color=t.MUTED)] if subtitle else []),
        spacing=2, expand=True,
    )
    return ft.Row([teks] + (actions or []), vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=16)


def section_title(text: str) -> ft.Text:
    return ft.Text(text, size=16, weight=W600, color=t.TEXT)


def empty_state(icon, pesan: str, warna=t.MUTED) -> ft.Container:
    return ft.Container(
        ft.Column([ft.Icon(icon, size=36, color=warna),
                   ft.Text(pesan, color=t.MUTED, text_align=ft.TextAlign.CENTER)],
                  horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
        padding=ft.Padding.symmetric(vertical=24), alignment=ft.Alignment.CENTER,
    )


# --------------------------------------------------------------- indikator
def stat_card(judul: str, nilai: str, icon, warna, catatan: str | None = None, **layout) -> ft.Container:
    ikon = ft.Container(ft.Icon(icon, color=warna, size=24), width=48, height=48, border_radius=24,
                        bgcolor=ft.Colors.with_opacity(0.12, warna), alignment=ft.Alignment.CENTER)
    teks = ft.Column(
        [ft.Text(judul, size=12, color=t.MUTED),
         ft.Text(nilai, size=26, weight=W700, color=t.TEXT)]
        + ([ft.Text(catatan, size=11, color=t.MUTED)] if catatan else []),
        spacing=0, tight=True,
    )
    c = card(ft.Row([ikon, teks], spacing=14), padding=16)
    for k, v in layout.items():
        setattr(c, k, v)
    return c


def badge(label: str, warna) -> ft.Container:
    return ft.Container(
        ft.Text(label, size=12, weight=W600, color=t.TEXT_SHADE.get(warna, warna)),
        bgcolor=ft.Colors.with_opacity(0.16, warna),
        padding=ft.Padding.symmetric(horizontal=10, vertical=3), border_radius=12,
    )


def score_bar(label: str, nilai: float, warna, label_width: int = 110, skala_max: float = 5) -> ft.Row:
    return ft.Row(
        [
            ft.Text(label, width=label_width, size=13, color=t.TEXT),
            ft.ProgressBar(value=nilai / skala_max, color=warna, bgcolor=ft.Colors.with_opacity(0.12, warna),
                           bar_height=8, border_radius=4, expand=True),
            ft.Text(f"{nilai:.1f}", width=32, size=13, weight=W600, text_align=ft.TextAlign.END),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


# --------------------------------------------------------------- input
def _input_style(**kw):
    kw.setdefault("border", ft.OutlineInputBorder(side=ft.BorderSide(1, t.BORDER), border_radius=8))
    kw.setdefault("content_padding", ft.Padding.symmetric(horizontal=14, vertical=12))
    return kw


def field(label: str, **kw) -> ft.TextField:
    return ft.TextField(label=label, **_input_style(**kw))


def dd_options(items) -> list[ft.dropdown.Option]:
    return [ft.dropdown.Option(i) for i in items]


def select(label: str, options, value=None, **kw) -> ft.Dropdown:
    """options: list[str] atau list[ft.dropdown.Option]."""
    opts = [o if isinstance(o, ft.dropdown.Option) else ft.dropdown.Option(o) for o in options]
    return ft.Dropdown(label=label, options=opts, value=value, **_input_style(**kw))


def format_tanggal(d) -> str:
    """date -> '26/11/2026'; kosong -> '-'."""
    return d.strftime("%d/%m/%Y") if d else "-"


def format_waktu(dt) -> str:
    """datetime (UTC dari database) -> waktu lokal server '26/11/2026 14:05'; kosong -> '-'."""
    return dt.astimezone().strftime("%d/%m/%Y %H:%M") if dt else "-"


# --------------------------------------------------------------- tabel
def cell(teks, bold: bool = False, muted: bool = False) -> ft.DataCell:
    return ft.DataCell(ft.Text(str(teks), size=13, weight=W600 if bold else None,
                               color=t.MUTED if muted else t.TEXT))


def data_table(headers: list[str], rows: list[ft.DataRow], numeric: tuple[int, ...] = ()) -> ft.ResponsiveRow:
    return ft.ResponsiveRow(
        [ft.DataTable(
            expand=True,
            columns=[ft.DataColumn(ft.Text(h, size=12, weight=W600, color=t.MUTED), numeric=i in numeric)
                     for i, h in enumerate(headers)],
            rows=rows,
            heading_row_color=t.BG, heading_row_height=42,
            data_row_min_height=48, data_row_max_height=60,
            # column_spacing=28, divider_thickness=0,
            column_spacing=100, divider_thickness=0,
            horizontal_lines=ft.BorderSide(1, t.BORDER),
        )],
        scroll=ft.ScrollMode.AUTO,
    )


# --------------------------------------------------------------- dialog & notifikasi
def toast(page: ft.Page, msg: str):
    page.show_dialog(ft.SnackBar(ft.Text(msg), behavior=ft.SnackBarBehavior.FLOATING, width=420))


def confirm_dialog(page: ft.Page, judul: str, pesan: str, on_yes, label_yes: str = "Ya"):
    def ya(e):
        page.pop_dialog()
        on_yes()

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(judul, weight=W600),
            content=ft.Text(pesan),
            actions=[
                ft.TextButton("Batal", on_click=lambda e: page.pop_dialog()),
                ft.Button(content=label_yes, bgcolor=ft.Colors.RED, color=ft.Colors.WHITE, on_click=ya),
            ],
        )
    )
