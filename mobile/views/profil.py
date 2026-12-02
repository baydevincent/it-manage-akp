"""Akun (mobile): info akun, ganti password, kelola pengguna (admin), keluar."""
import flet as ft

from mobile import components as mc
from mobile.views.base import MobileView
from services import permissions as perm
from ui import components as ui
from ui import theme as t
from views.auth import FormGantiPassword


class MobileProfilView(MobileView):
    key = "profil"
    label = "Akun"
    title = "Akun Saya"
    icon = ft.Icons.PERSON_OUTLINE
    selected_icon = ft.Icons.PERSON
    izin = None

    def build(self) -> ft.Control:
        s = self.app.session
        label_izin = {k: lab for k, lab, _ in perm.KATALOG}
        chips = [ui.badge(label_izin[k], ft.Colors.BLUE) for k, _, _ in perm.KATALOG if s.can(k)]

        async def sukses():
            self.app.toast("Password diperbarui. Perangkat lain perlu login ulang.")

        form = FormGantiPassword(self.page, s, sukses)
        info = ft.Column([
            ft.Text(s.nama, size=20, weight=ft.FontWeight.BOLD, color=t.TEXT),
            ft.Text(f"@{s.user['username']}  •  {s.user['role_nama']}", size=13, color=t.MUTED),
            ft.Text(f"Login sebelumnya: {ui.format_waktu(s.login_sebelumnya)}", size=12, color=t.MUTED),
            ft.Divider(),
            ft.Text("Akses Anda", size=13, weight=ft.FontWeight.W_600),
            ft.Row(chips or [ft.Text("Belum ada hak akses. Hubungi admin.", size=12, color=t.MUTED)],
                   wrap=True, spacing=6, run_spacing=6),
        ], spacing=8)
        isi = [ui.card(info)]
        if s.can("user.manage"):
            isi.append(mc.tombol_penuh("Kelola Pengguna", ft.Icons.PEOPLE, lambda e: self.app.navigate("pengguna")))
        if s.can("role.manage"):
            isi.append(ft.Text("Pengaturan peran & hak akses tersedia di tampilan desktop/layar lebar.",
                               size=12, color=t.MUTED))
        isi += [ui.card(form.build(), "Ganti Password"),
                ft.Row([ft.OutlinedButton(content="Keluar", icon=ft.Icons.LOGOUT, height=48, expand=True,
                                          on_click=self.app.keluar)]),
                ft.Container(height=8)]
        return ft.Column(isi, scroll=ft.ScrollMode.AUTO, spacing=14, expand=True)
