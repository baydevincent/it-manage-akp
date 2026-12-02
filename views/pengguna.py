"""Manajemen pengguna (khusus izin user.manage)."""
from datetime import datetime, timezone

import flet as ft

from repositories import users as repo
from services import auth
from ui import components as ui
from ui import theme as t
from ui import user_forms
from ui.pagination import Pagination
from views.base import BaseView


def status_pengguna(u: dict) -> tuple[str, str]:
    """(label, warna) status akun."""
    if not u["aktif"]:
        return "Nonaktif", ft.Colors.GREY
    if u["terkunci_sampai"] and u["terkunci_sampai"] > datetime.now(timezone.utc):
        return "Terkunci", ft.Colors.ORANGE
    return "Aktif", ft.Colors.GREEN


class PenggunaView(BaseView):
    key = "pengguna"
    label = "Pengguna"
    icon = ft.Icons.PEOPLE_OUTLINE
    selected_icon = ft.Icons.PEOPLE
    izin = "user.manage"

    def __init__(self, app):
        super().__init__(app)
        self.pg = Pagination(self._ganti_halaman)
        self._keyword = ""

    def build(self) -> ft.Control:
        self.keyword = ui.field("Cari username, nama, atau peran", prefix_icon=ft.Icons.SEARCH, width=340,
                                value=self._keyword, on_change=self._cari)
        self.tabel_box = ft.Container()
        self.pager_box = ft.Container()
        self._isi_tabel()
        return ft.Column(
            [
                ui.page_header("Pengguna", "Kelola akun, peran, dan akses",
                               [ft.Button(content="Tambah Pengguna", icon=ft.Icons.PERSON_ADD, height=44,
                                          on_click=lambda e: self._dialog_tambah())]),
                ui.card(ft.Column([self.keyword, self.tabel_box, self.pager_box], spacing=16)),
            ],
            scroll=ft.ScrollMode.AUTO, spacing=t.GAP, expand=True)

    # ------------------------------------------------------------ tabel
    def _cari(self, e):
        self._keyword = e.control.value or ""
        self.pg.reset()
        self._isi_tabel()
        self.page.update()

    def _ganti_halaman(self):
        self._isi_tabel()
        self.page.update()

    def _isi_tabel(self):
        self.pg.set_total(repo.count(self._keyword))
        data = repo.list_page(self._keyword, self.pg.page_size, self.pg.offset)
        if data:
            self.tabel_box.content = ui.data_table(
                ["Username", "Nama", "Peran", "Status", "Terakhir login", "Aksi"],
                [self._baris(u) for u in data])
        else:
            self.tabel_box.content = ui.empty_state(ft.Icons.SEARCH_OFF, "Tidak ada pengguna yang cocok.")
        self.pager_box.content = self.pg.build() if self.pg.total else None

    def _baris(self, u: dict) -> ft.DataRow:
        label, warna = status_pengguna(u)
        saya = u["id"] == self.app.session.id
        aksi = [
            ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Ubah", icon_size=20,
                          on_click=lambda e, u=u: self._dialog_ubah(u)),
            ft.IconButton(ft.Icons.LOCK_RESET, tooltip="Reset password", icon_size=20,
                          on_click=lambda e, u=u: self._dialog_reset(u)),
        ]
        if label == "Terkunci":
            aksi.append(ft.IconButton(ft.Icons.LOCK_OPEN, tooltip="Buka kunci akun", icon_size=20,
                                      icon_color=ft.Colors.ORANGE, on_click=lambda e, u=u: self._buka_kunci(u)))
        return ft.DataRow(cells=[
            ui.cell(u["username"] + ("  (Anda)" if saya else ""), bold=True),
            ui.cell(u["nama_lengkap"]),
            ui.cell(u["role_nama"], muted=True),
            ft.DataCell(ui.badge(label, warna)),
            ui.cell(ui.format_waktu(u["terakhir_login"]), muted=True),
            ft.DataCell(ft.Row(aksi, spacing=0)),
        ])

    # ------------------------------------------------------------ dialog
    def _dialog(self, judul: str, isi: ft.Control, kirim, label: str, pesan_sukses: str):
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

        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text(judul, weight=ft.FontWeight.W_600),
            content=ft.Container(ft.Column([isi, galat], spacing=10, tight=True, scroll=ft.ScrollMode.AUTO),
                                 width=440, padding=ft.Padding.only(top=6)),
            actions=[ft.TextButton("Batal", on_click=lambda e: self.page.pop_dialog()),
                     ft.Button(content=label, icon=ft.Icons.SAVE, on_click=simpan)]))

    def _dialog_tambah(self):
        isi, kirim = user_forms.form_tambah(self.page, self.app.session)
        self._dialog("Tambah Pengguna", isi, kirim, "Simpan", "Pengguna ditambahkan")

    def _dialog_ubah(self, u: dict):
        isi, kirim = user_forms.form_ubah(self.page, self.app.session, u)
        self._dialog("Ubah Pengguna", isi, kirim, "Simpan", "Perubahan disimpan")

    def _dialog_reset(self, u: dict):
        isi, kirim = user_forms.form_reset(self.page, self.app.session, u)
        self._dialog("Reset Password", isi, kirim, "Reset", "Password direset. Sampaikan password sementara ke pengguna.")

    def _buka_kunci(self, u: dict):
        try:
            auth.buka_kunci(self.app.session, u["id"])
        except auth.AksesDitolak:
            self.app.toast("Anda tidak memiliki akses untuk aksi ini.")
            return
        self.reload()
        self.app.toast(f"Akun {u['username']} dibuka")
