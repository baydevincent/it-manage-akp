"""Layar login, ganti password wajib, dan form ganti password.
Satu implementasi untuk desktop/web dan mobile: lebar kartu menyesuaikan layar (ResponsiveRow)."""
import asyncio
import os

import flet as ft

import config
from repositories import users as users_repo
from services import auth
from ui import components as ui
from ui import theme as t


def _layar(isi: ft.Control) -> ft.Control:
    """Kartu di tengah layar; penuh di ponsel, menyempit di layar lebar."""
    return ft.Container(
        ft.Column(
            [ft.ResponsiveRow([ft.Container(isi, col={"xs": 12, "sm": 9, "md": 6, "lg": 4, "xl": 3})],
                              alignment=ft.MainAxisAlignment.CENTER)],
            alignment=ft.MainAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        padding=ft.Padding.symmetric(horizontal=16, vertical=12), expand=True)


def _kepala(judul: str, sub: str) -> ft.Column:
    logo = (ft.Image(src="logo.png", width=96, height=48, fit=ft.BoxFit.CONTAIN) if os.path.exists(config.LOGO_PATH)
            else ft.Icon(ft.Icons.LOCK_OUTLINE, size=40, color=t.PRIMARY))
    return ft.Column([logo, ft.Text(judul, size=22, weight=ft.FontWeight.BOLD, color=t.TEXT),
                      ft.Text(sub, size=13, color=t.MUTED, text_align=ft.TextAlign.CENTER)],
                     horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6)


def _tombol(teks: str, on_click) -> ft.Row:
    return ft.Row([ft.Button(content=teks, height=48, expand=True, on_click=on_click)])


class LoginScreen:
    def __init__(self, root):
        self.root = root
        self._proses = False

    def build(self) -> ft.Control:
        if users_repo.count_all() == 0:
            return _layar(ui.card(ft.Column([
                _kepala("Belum ada pengguna", "Aplikasi belum diatur."),
                ft.Text("Buat akun admin pertama di server dengan menjalankan:", size=13, color=t.TEXT),
                ft.Container(ft.Text("python scripts/kelola_admin.py buat", size=13, selectable=True,
                                     font_family="monospace"),
                             padding=10, bgcolor=t.BG, border_radius=8),
                ft.Text("Lalu muat ulang halaman ini.", size=13, color=t.MUTED),
            ], spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH), padding=28))
        self.user = ui.field("Username", prefix_icon=ft.Icons.PERSON_OUTLINE, autofocus=True,
                             on_submit=self._masuk)
        self.pw = ui.field("Password", password=True, can_reveal_password=True,
                           prefix_icon=ft.Icons.LOCK_OUTLINE, on_submit=self._masuk)
        self.galat = ft.Text("", color=ft.Colors.RED_700, size=13, visible=False)
        self.tombol = ft.Button(content="Masuk", height=48, expand=True, on_click=self._masuk)
        return _layar(ui.card(ft.Column([
            _kepala(config.APP_TITLE, "Masuk dengan akun Anda"),
            ft.Container(height=4), self.user, self.pw, self.galat, ft.Row([self.tombol]),
        ], spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH), padding=28))

    async def _masuk(self, e):
        if self._proses:
            return
        self._proses = True
        self.tombol.disabled = True
        self.galat.visible = False
        self.root.page.update()
        hasil = await asyncio.to_thread(auth.login, self.user.value, self.pw.value)   # hash Argon2 tidak memblokir UI
        if hasil.ok:
            await self.root.login_berhasil(hasil)
            return
        self.galat.value, self.galat.visible = hasil.pesan, True
        self.pw.value = ""
        self.tombol.disabled = False
        self._proses = False
        self.root.page.update()


class FormGantiPassword:
    """Isian ganti password (dipakai di Profil/Akun dan layar wajib ganti password)."""

    def __init__(self, page: ft.Page, sesi: auth.Sesi, on_sukses):
        self.page, self.sesi, self.on_sukses = page, sesi, on_sukses
        self.lama = ui.field("Password saat ini", password=True, can_reveal_password=True)
        self.baru = ui.field("Password baru", password=True, can_reveal_password=True)
        self.ulang = ui.field("Ulangi password baru", password=True, can_reveal_password=True,
                              on_submit=self._simpan)
        self.galat = ft.Text("", color=ft.Colors.RED_700, size=13, visible=False)
        self._proses = False

    def build(self) -> ft.Control:
        return ft.Column([
            self.lama, self.baru, self.ulang,
            ft.Text(f"Minimal {config.PASSWORD_MIN} karakter, tidak mengandung username, dan tidak umum dipakai.",
                    size=12, color=t.MUTED),
            self.galat,
            ft.Row([ft.Button(content="Simpan Password", icon=ft.Icons.SAVE, height=46, expand=True,
                              on_click=self._simpan)]),
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    def _tampilkan_galat(self, pesan: str):
        self.galat.value, self.galat.visible = pesan, True
        self.page.update()

    async def _simpan(self, e):
        if self._proses:
            return
        if (self.baru.value or "") != (self.ulang.value or ""):
            self._tampilkan_galat("Konfirmasi password tidak sama.")
            return
        self._proses = True
        self.galat.visible = False
        galat = await asyncio.to_thread(auth.ganti_password, self.sesi, self.lama.value, self.baru.value)
        self._proses = False
        if galat:
            self._tampilkan_galat(galat)
            return
        for f in (self.lama, self.baru, self.ulang):
            f.value = ""
        self.page.update()
        await self.on_sukses()


class GantiPasswordWajib:
    """Ditampilkan setelah admin membuat/mereset akun: pengguna harus memilih password sendiri."""

    def __init__(self, root):
        self.root = root

    def build(self) -> ft.Control:
        async def selesai():
            ui.toast(self.root.page, "Password diperbarui")
            self.root.mount()

        form = FormGantiPassword(self.root.page, self.root.session, selesai)
        return _layar(ui.card(ft.Column([
            _kepala("Ganti password", f"Halo {self.root.session.nama}. Untuk keamanan, buat password baru "
                                      "sebelum melanjutkan. Password saat ini adalah password sementara dari admin."),
            form.build(),
            ft.Row([ft.TextButton("Keluar", icon=ft.Icons.LOGOUT, on_click=lambda e: self.root.page.run_task(
                self.root.logout))], alignment=ft.MainAxisAlignment.CENTER),
        ], spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH), padding=28))
