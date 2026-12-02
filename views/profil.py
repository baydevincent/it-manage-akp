"""Profil Saya: info akun, ganti password, keluar. Tersedia untuk semua pengguna."""
import flet as ft

from services import permissions as perm
from ui import components as ui
from ui import theme as t
from views.auth import FormGantiPassword
from views.base import BaseView


class ProfilView(BaseView):
    key = "profil"
    label = "Profil"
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
            ft.Divider(),
            ft.Row([ft.OutlinedButton(content="Keluar", icon=ft.Icons.LOGOUT, height=44, on_click=self.app.keluar)]),
        ], spacing=8)
        return ft.Column(
            [ui.page_header("Profil Saya", "Informasi akun dan keamanan"),
             ft.ResponsiveRow([ft.Container(ui.card(info), col={"xs": 12, "md": 6}),
                               ft.Container(ui.card(form.build(), "Ganti Password"), col={"xs": 12, "md": 6})],
                              spacing=t.GAP, run_spacing=t.GAP, vertical_alignment=ft.CrossAxisAlignment.START)],
            scroll=ft.ScrollMode.AUTO, spacing=t.GAP, expand=True)
