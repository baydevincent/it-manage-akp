"""Kelola pengguna (mobile): daftar kartu + form di bottom sheet. Hanya untuk izin user.manage."""
import flet as ft

from mobile import components as mc
from mobile.views.base import MobileView
from repositories import users as repo
from services import auth
from ui import components as ui
from ui import theme as t
from ui import user_forms
from ui.pagination import Pagination
from views.pengguna import status_pengguna


class MobilePenggunaView(MobileView):
    key = "pengguna"
    label = "Pengguna"
    title = "Kelola Pengguna"
    icon = ft.Icons.PEOPLE_OUTLINE
    selected_icon = ft.Icons.PEOPLE
    izin = "user.manage"
    in_nav = False            # dibuka dari halaman Akun
    parent_key = "profil"

    def __init__(self, app):
        super().__init__(app)
        self.pg = Pagination(self._ganti_halaman)
        self._keyword = ""

    def fab(self):
        return ft.FloatingActionButton(icon=ft.Icons.PERSON_ADD, tooltip="Tambah pengguna",
                                       on_click=lambda e: self._sheet_tambah())

    def build(self) -> ft.Control:
        self.keyword = ui.field("Cari username, nama, atau peran", prefix_icon=ft.Icons.SEARCH,
                                value=self._keyword, on_change=self._cari, expand=True)
        self.jumlah = ft.Text("", size=12, color=t.MUTED)
        self.list_box = ft.Column(spacing=10)
        self.pager_box = ft.Container()
        self._isi_daftar()
        kembali = ft.Row([ft.TextButton("Kembali ke Akun", icon=ft.Icons.ARROW_BACK,
                                        on_click=lambda e: self.app.navigate("profil"))])
        return ft.Column([kembali, ft.Row([self.keyword]), self.jumlah, self.list_box, self.pager_box,
                          ft.Container(height=72)], scroll=ft.ScrollMode.AUTO, spacing=12, expand=True)

    def _cari(self, e):
        self._keyword = e.control.value or ""
        self.pg.reset()
        self._isi_daftar()
        self.page.update()

    def _ganti_halaman(self):
        self._isi_daftar()
        self.page.update()

    def _isi_daftar(self):
        self.pg.set_total(repo.count(self._keyword))
        data = repo.list_page(self._keyword, self.pg.page_size, self.pg.offset)
        self.jumlah.value = f"{self.pg.total} pengguna"
        self.list_box.controls = [self._item(u) for u in data] or [
            ui.empty_state(ft.Icons.SEARCH_OFF, "Tidak ada pengguna yang cocok.")]
        self.pager_box.content = self.pg.build(compact=True) if self.pg.total else None

    def _item(self, u: dict) -> ft.Container:
        label, warna = status_pengguna(u)
        saya = u["id"] == self.app.session.id
        info = ft.Column([
            ft.Row([ft.Text(u["username"] + ("  (Anda)" if saya else ""), size=14, weight=ft.FontWeight.W_600,
                            color=t.TEXT), ui.badge(label, warna)], spacing=8),
            ft.Text(f"{u['nama_lengkap']} • {u['role_nama']}", size=13, color=t.TEXT),
            ft.Text(f"Login terakhir: {ui.format_waktu(u['terakhir_login'])}", size=12, color=t.MUTED)],
            spacing=2, expand=True)
        aksi = [ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Ubah", on_click=lambda e, u=u: self._sheet_ubah(u)),
                ft.IconButton(ft.Icons.LOCK_RESET, tooltip="Reset password", on_click=lambda e, u=u: self._sheet_reset(u))]
        if label == "Terkunci":
            aksi.append(ft.IconButton(ft.Icons.LOCK_OPEN, tooltip="Buka kunci", icon_color=ft.Colors.ORANGE,
                                      on_click=lambda e, u=u: self._buka_kunci(u)))
        return mc.item_card(ft.Row([info, ft.Column(aksi, spacing=0)], vertical_alignment=ft.CrossAxisAlignment.START))

    def _sheet(self, judul: str, isi: ft.Control, kirim, label: str, pesan_sukses: str):
        galat = ft.Text("", color=ft.Colors.RED_700, size=13, visible=False)

        def simpan(e):
            try:
                pesan = kirim()
            except auth.AksesDitolak:
                pesan = "Anda tidak memiliki akses untuk aksi ini."
            if pesan:
                galat.value, galat.visible = pesan, True
                self.page.update()
                return
            self.page.pop_dialog()
            self.reload()
            self.app.toast(pesan_sukses)

        mc.show_sheet(self.page, judul, ft.Column([isi, galat], spacing=10, tight=True), [
            ft.TextButton("Batal", on_click=lambda e: self.page.pop_dialog()),
            ft.Button(content=label, icon=ft.Icons.SAVE, height=46, on_click=simpan)])

    def _sheet_tambah(self):
        isi, kirim = user_forms.form_tambah(self.page, self.app.session)
        self._sheet("Tambah Pengguna", isi, kirim, "Simpan", "Pengguna ditambahkan")

    def _sheet_ubah(self, u: dict):
        isi, kirim = user_forms.form_ubah(self.page, self.app.session, u)
        self._sheet("Ubah Pengguna", isi, kirim, "Simpan", "Perubahan disimpan")

    def _sheet_reset(self, u: dict):
        isi, kirim = user_forms.form_reset(self.page, self.app.session, u)
        self._sheet("Reset Password", isi, kirim, "Reset", "Password direset. Sampaikan password sementara.")

    def _buka_kunci(self, u: dict):
        try:
            auth.buka_kunci(self.app.session, u["id"])
        except auth.AksesDitolak:
            self.app.toast("Anda tidak memiliki akses untuk aksi ini.")
            return
        self.reload()
        self.app.toast(f"Akun {u['username']} dibuka")
