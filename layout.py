"""Pengatur utama: login/sesi + pemilihan tampilan (desktop/web atau mobile).

  views/   -> halaman versi desktop/web (sidebar)
  mobile/  -> halaman versi mobile (AppBar + navigasi bawah)
Keduanya memakai database, repositories, dan services yang sama.
"""
import asyncio

import flet as ft

import config
from app import App
from mobile.app import MobileApp
from services import auth
from ui import components as ui
from ui import theme as t
from views.auth import GantiPasswordWajib, LoginScreen

PLATFORM_MOBILE = {ft.PagePlatform.ANDROID, ft.PagePlatform.IOS}
PLATFORM_DESKTOP = {ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX, ft.PagePlatform.MACOS}


def pilih_layout(page: ft.Page) -> str:
    """Kembalikan 'mobile' atau 'desktop'."""
    if config.LAYOUT in ("mobile", "desktop"):
        return config.LAYOUT
    if page.platform in PLATFORM_MOBILE:
        return "mobile"
    lebar = page.width or 0
    return "mobile" if 0 < lebar < config.MOBILE_BREAKPOINT else "desktop"


class Root:
    def __init__(self, page: ft.Page):
        self.page = page
        self.mode: str | None = None
        self.shell = None
        self.session: auth.Sesi | None = None
        self.prefs = ft.SharedPreferences()          # token sesi disimpan di browser/perangkat
        page.services.append(self.prefs)

        if not page.web and page.platform in PLATFORM_DESKTOP:
            page.window.min_width, page.window.min_height = config.MIN_WINDOW
            if pilih_layout(page) == "desktop":
                page.window.width, page.window.height = config.DESKTOP_WINDOW
        page.on_resize = self._on_resize

    async def start(self):
        """Pulihkan sesi dari token tersimpan (mis. setelah refresh halaman), lalu tampilkan layar yang sesuai."""
        token = await self.prefs.get(config.TOKEN_KEY)
        if token:
            self.session = await asyncio.to_thread(auth.pulihkan, token)
            if not self.session:
                await self.prefs.remove(config.TOKEN_KEY)
        self.mount()

    # ------------------------------------------------------------ alur login/logout
    async def login_berhasil(self, hasil: auth.HasilLogin):
        self.session = hasil.sesi
        await self.prefs.set(config.TOKEN_KEY, hasil.token)
        self.shell = None
        self.mount()

    async def logout(self):
        await asyncio.to_thread(auth.logout, self.session)
        await self.prefs.remove(config.TOKEN_KEY)
        self.session, self.shell = None, None
        self.mount()

    async def sesi_berakhir(self):
        await self.prefs.remove(config.TOKEN_KEY)
        self.session, self.shell = None, None
        self.mount()
        ui.toast(self.page, "Sesi berakhir. Silakan masuk kembali.")

    # ------------------------------------------------------------ tampilan
    def mount(self, start_key: str | None = None):
        mode = pilih_layout(self.page)
        kunci = start_key or (self.shell.current_key if self.shell else None)   # tetap di halaman yang sama
        self.page.controls.clear()
        self.page.appbar = None
        self.page.navigation_bar = None
        self.page.floating_action_button = None
        t.apply(self.page, config.APP_TITLE)
        if self.session is None:
            self.shell = None
            self.page.add(LoginScreen(self).build())
            self.page.update()
        elif self.session.wajib_ganti:
            self.shell = None
            self.page.add(GantiPasswordWajib(self).build())
            self.page.update()
        else:
            self.shell = (MobileApp if mode == "mobile" else App)(self.page, self, self.session, start_key=kunci)
        self.mode = mode

    def _on_resize(self, e):
        if pilih_layout(self.page) != self.mode:
            self.mount()
