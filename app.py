"""Shell desktop/web: sidebar navigasi (menu menyesuaikan izin pengguna) + area konten."""
import os

import flet as ft

import config
from services import auth
from ui import components as ui
from ui import theme as t
from views import VIEWS


class App:
    def __init__(self, page: ft.Page, root, session: auth.Sesi, start_key: str | None = None):
        self.page = page
        self.root = root
        self.session = session
        # hanya halaman yang diizinkan untuk pengguna ini yang dibuat
        semua = [cls(self) for cls in VIEWS]
        self.views = {v.key: v for v in semua if v.izin is None or session.can(v.izin)}
        self.keys = list(self.views)
        self.current_key: str | None = None

        t.apply(page, config.APP_TITLE)
        self.body = ft.Container(expand=True, padding=t.PAD_PAGE)
        self.rail = ft.NavigationRail(
            selected_index=0,
            bgcolor=t.CARD_BG,
            indicator_color=ft.Colors.with_opacity(0.14, t.PRIMARY),
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=96,
            group_alignment=-1.0,
            leading=self._brand(),
            trailing=self._kotak_akun(),
            destinations=[
                ft.NavigationRailDestination(icon=v.icon, selected_icon=v.selected_icon, label=v.label)
                for v in self.views.values()
            ],
            on_change=lambda e: self.navigate(self.keys[e.control.selected_index]),
        )
        self.rail.visible = len(self.keys) >= 2      # NavigationRail wajib punya minimal 2 tujuan
        sidebar = ft.Container(
            self.rail, bgcolor=t.CARD_BG, border=ft.Border(right=ft.BorderSide(1, t.BORDER)),
            padding=ft.Padding.only(top=12), visible=self.rail.visible,
        )
        page.add(ft.Row([sidebar, self.body], expand=True, spacing=0))
        self.navigate(start_key if start_key in self.views else self.keys[0])

    # ------------------------------------------------------------ akses
    def can(self, izin: str) -> bool:
        return self.session.can(izin)

    def guard(self, izin: str) -> bool:
        """Cek izin sebelum aksi yang mengubah data. Menyembunyikan tombol saja tidak cukup."""
        if self.can(izin):
            return True
        self.toast("Anda tidak memiliki akses untuk aksi ini.")
        return False

    async def keluar(self, e=None):
        await self.root.logout()

    # ------------------------------------------------------------ tampilan
    def _brand(self) -> ft.Control:
        logo = (ft.Image(src="logo.png", width=72, height=40, fit=ft.BoxFit.CONTAIN)
                if os.path.exists(config.LOGO_PATH)
                else ft.Icon(ft.Icons.COMPUTER, size=32, color=t.PRIMARY))
        return ft.Container(
            ft.Column([logo, ft.Text("Penilaian\nPerangkat IT", size=11, weight=ft.FontWeight.W_600,
                                     text_align=ft.TextAlign.CENTER, color=t.TEXT)],
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
            padding=ft.Padding.only(bottom=16, left=4, right=4),
        )

    def _kotak_akun(self) -> ft.Control:
        inisial = "".join(w[0] for w in self.session.nama.split()[:2]).upper() or "?"
        return ft.Container(
            ft.Column([
                ft.Divider(height=1),
                ft.Container(ft.Text(inisial, weight=ft.FontWeight.BOLD, color=t.PRIMARY), width=36, height=36,
                             border_radius=18, bgcolor=ft.Colors.with_opacity(0.12, t.PRIMARY),
                             alignment=ft.Alignment.CENTER),
                ft.Text(self.session.nama.split()[0], size=11, color=t.TEXT, text_align=ft.TextAlign.CENTER),
                ft.IconButton(ft.Icons.LOGOUT, tooltip="Keluar", icon_size=20, on_click=self.keluar),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
            padding=ft.Padding.only(top=12, bottom=12), width=88)

    def navigate(self, key: str):
        izin_lama = self.session.izin
        if not auth.segarkan(self.session):          # sesi habis / akun dinonaktifkan / dikeluarkan admin
            self.page.run_task(self.root.sesi_berakhir)
            return
        if self.session.izin != izin_lama:           # admin mengubah hak akses -> bangun ulang menu
            self.root.mount(key)
            return
        if key not in self.views:
            key = self.keys[0]
        self.current_key = key
        self.body.content = self.views[key].build()
        if len(self.keys) >= 2:
            self.rail.selected_index = self.keys.index(key)
        self.page.update()

    def toast(self, msg: str):
        ui.toast(self.page, msg)
