"""Shell mobile: AppBar di atas, navigasi di bawah (menyesuaikan izin), satu halaman penuh di tengah."""
import flet as ft

import config
from mobile.views import VIEWS
from services import auth
from ui import components as ui
from ui import theme as t


class MobileApp:
    def __init__(self, page: ft.Page, root, session: auth.Sesi, start_key: str | None = None):
        self.page = page
        self.root = root
        self.session = session
        semua = [cls(self) for cls in VIEWS]
        self.views = {v.key: v for v in semua if v.izin is None or session.can(v.izin)}
        self.nav_keys = [k for k, v in self.views.items() if v.in_nav]
        self.keys = list(self.views)
        self.current_key: str | None = None

        t.apply(page, config.APP_TITLE)
        self.body = ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=14, vertical=12))
        self.nav = ft.NavigationBar(
            destinations=[ft.NavigationBarDestination(icon=self.views[k].icon,
                                                      selected_icon=self.views[k].selected_icon,
                                                      label=self.views[k].label) for k in self.nav_keys],
            selected_index=0, bgcolor=t.CARD_BG,
            indicator_color=ft.Colors.with_opacity(0.14, t.PRIMARY),
            on_change=lambda e: self.navigate(self.nav_keys[e.control.selected_index]),
        )
        page.navigation_bar = self.nav if len(self.nav_keys) >= 2 else None   # NavigationBar butuh minimal 2 tujuan
        page.add(ft.SafeArea(self.body, expand=True))
        self.navigate(start_key if start_key in self.views else self.nav_keys[0])

    # ------------------------------------------------------------ akses
    def can(self, izin: str) -> bool:
        return self.session.can(izin)

    def guard(self, izin: str) -> bool:
        if self.can(izin):
            return True
        self.toast("Anda tidak memiliki akses untuk aksi ini.")
        return False

    async def keluar(self, e=None):
        await self.root.logout()

    # ------------------------------------------------------------ navigasi
    def navigate(self, key: str):
        izin_lama = self.session.izin
        if not auth.segarkan(self.session):
            self.page.run_task(self.root.sesi_berakhir)
            return
        if self.session.izin != izin_lama:
            self.root.mount(key)
            return
        if key not in self.views:
            key = self.nav_keys[0]
        view = self.views[key]
        self.current_key = key
        self.page.appbar = ft.AppBar(
            title=ft.Text(view.title, weight=ft.FontWeight.W_600, color=t.TEXT),
            center_title=False, bgcolor=t.CARD_BG, elevation=0,
            actions=[ft.IconButton(ft.Icons.REFRESH, tooltip="Muat ulang", on_click=lambda e: view.reload())],
        )
        self.page.floating_action_button = view.fab()
        self.body.content = view.build()
        menu = key if view.in_nav else view.parent_key
        if menu in self.nav_keys and len(self.nav_keys) >= 2:
            self.nav.selected_index = self.nav_keys.index(menu)
        self.page.update()

    def toast(self, msg: str):
        ui.toast(self.page, msg)
