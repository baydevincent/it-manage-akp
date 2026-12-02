"""Peran & Hak Akses (khusus izin role.manage): atur izin tiap peran lewat matriks saklar."""
import flet as ft

from repositories import roles as repo
from services import auth
from services import permissions as perm
from ui import components as ui
from ui import theme as t
from views.base import BaseView


class PeranView(BaseView):
    key = "peran"
    label = "Peran"
    icon = ft.Icons.ADMIN_PANEL_SETTINGS_OUTLINED
    selected_icon = ft.Icons.ADMIN_PANEL_SETTINGS
    izin = "role.manage"

    def __init__(self, app):
        super().__init__(app)
        self.role_id: int | None = None

    def build(self) -> ft.Control:
        self.daftar = repo.list_all()
        if self.role_id not in {r["id"] for r in self.daftar}:
            self.role_id = self.daftar[0]["id"]
        return ft.Column(
            [
                ui.page_header("Peran & Hak Akses", "Tentukan apa yang boleh dilakukan tiap peran",
                               [ft.Button(content="Tambah Peran", icon=ft.Icons.ADD, height=44,
                                          on_click=lambda e: self._dialog_tambah())]),
                ft.ResponsiveRow(
                    [ft.Container(self._kartu_daftar(), col={"xs": 12, "md": 4}),
                     ft.Container(self._kartu_izin(), col={"xs": 12, "md": 8})],
                    spacing=t.GAP, run_spacing=t.GAP, vertical_alignment=ft.CrossAxisAlignment.START),
            ],
            scroll=ft.ScrollMode.AUTO, spacing=t.GAP, expand=True)

    # ------------------------------------------------------------ daftar peran
    def _kartu_daftar(self) -> ft.Container:
        def pilih(e, rid):
            self.role_id = rid
            self.reload()

        item = []
        for r in self.daftar:
            aktif = r["id"] == self.role_id
            item.append(ft.Container(
                ft.Column([ft.Row([ft.Text(r["nama"], weight=ft.FontWeight.W_600, color=t.TEXT, expand=True),
                                   ui.badge(f"{r['jumlah_user']} pengguna", ft.Colors.GREY)]),
                           ft.Text(r["deskripsi"] or "-", size=12, color=t.MUTED)], spacing=2),
                padding=12, border_radius=10, ink=True, on_click=lambda e, rid=r["id"]: pilih(e, rid),
                bgcolor=ft.Colors.with_opacity(0.10, t.PRIMARY) if aktif else None,
                border=ft.Border.all(1, t.PRIMARY if aktif else t.BORDER)))
        return ui.card(ft.Column(item, spacing=10), "Peran")

    # ------------------------------------------------------------ matriks izin
    def _kartu_izin(self) -> ft.Container:
        role = next(r for r in self.daftar if r["id"] == self.role_id)
        admin = role["nama"] == perm.ADMIN_ROLE
        punya = set(perm.SEMUA_IZIN) if admin else repo.permissions(role["id"])
        self.saklar: dict[str, ft.Switch] = {}

        baris, kelompok_lama = [], None
        for kode, label, kelompok in perm.KATALOG:
            if kelompok != kelompok_lama:
                baris.append(ft.Text(kelompok, size=12, weight=ft.FontWeight.W_600, color=t.MUTED))
                kelompok_lama = kelompok
            sw = ft.Switch(value=kode in punya, disabled=admin)
            self.saklar[kode] = sw
            baris.append(ft.Row([ft.Text(label, size=14, color=t.TEXT, expand=True), sw]))

        aksi = []
        if admin:
            aksi.append(ft.Text("Peran Admin selalu memiliki semua izin dan tidak dapat diubah.",
                                size=12, color=t.MUTED, expand=True))
        else:
            aksi += [ft.Button(content="Simpan Perubahan", icon=ft.Icons.SAVE, height=44, on_click=self._simpan)]
            if not role["sistem"]:
                aksi.append(ft.OutlinedButton(content="Hapus Peran", icon=ft.Icons.DELETE_OUTLINE, height=44,
                                              on_click=lambda e: self._hapus(role)))
        return ui.card(
            ft.Column([*baris, ft.Divider(), ft.Row(aksi, spacing=12)], spacing=10),
            f"Izin: {role['nama']}", "Perubahan berlaku bagi pengguna saat mereka berpindah halaman berikutnya.")

    def _simpan(self, e):
        izin = {k for k, sw in self.saklar.items() if sw.value}
        try:
            galat = auth.simpan_izin_peran(self.app.session, self.role_id, izin)
        except auth.AksesDitolak:
            galat = "Anda tidak memiliki akses untuk aksi ini."
        self.app.toast(galat or "Hak akses disimpan")

    def _hapus(self, role: dict):
        def lakukan():
            try:
                galat = auth.hapus_peran(self.app.session, role["id"])
            except auth.AksesDitolak:
                galat = "Anda tidak memiliki akses untuk aksi ini."
            if galat:
                self.app.toast(galat)
                return
            self.reload()
            self.app.toast("Peran dihapus")

        ui.confirm_dialog(self.page, "Hapus peran?", f"Peran '{role['nama']}' akan dihapus.", lakukan, "Hapus")

    def _dialog_tambah(self):
        nama = ui.field("Nama peran", autofocus=True)
        desk = ui.field("Deskripsi (opsional)")
        galat = ft.Text("", color=ft.Colors.RED_700, size=13, visible=False)

        def simpan(e):
            try:
                pesan = auth.buat_peran(self.app.session, nama.value, desk.value)
            except auth.AksesDitolak:
                pesan = "Anda tidak memiliki akses untuk aksi ini."
            if pesan:
                galat.value, galat.visible = pesan, True
                self.page.update()
                return
            self.role_id = repo.get_by_nama(nama.value.strip())["id"]
            self.page.pop_dialog()
            self.reload()
            self.app.toast("Peran dibuat. Atur izinnya lalu simpan.")

        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text("Tambah Peran", weight=ft.FontWeight.W_600),
            content=ft.Container(ft.Column([nama, desk, galat], spacing=14, tight=True,
                                           horizontal_alignment=ft.CrossAxisAlignment.STRETCH), width=420),
            actions=[ft.TextButton("Batal", on_click=lambda e: self.page.pop_dialog()),
                     ft.Button(content="Buat", icon=ft.Icons.ADD, on_click=simpan)]))
