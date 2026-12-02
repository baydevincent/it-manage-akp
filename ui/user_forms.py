"""Isian form pengguna yang dipakai bersama oleh dialog (desktop) dan bottom sheet (mobile).

Setiap fungsi mengembalikan (isi_form, kirim). `kirim()` menjalankan aksi lewat services.auth dan
mengembalikan pesan galat (str) atau None jika berhasil.
"""
import flet as ft

from repositories import roles as roles_repo
from services import auth
from ui import components as ui
from ui import theme as t


def _opsi_peran() -> list[ft.dropdown.Option]:
    return [ft.dropdown.Option(key=str(r["id"]), text=r["nama"]) for r in roles_repo.list_all()]


def _kolom(*isi: ft.Control) -> ft.Column:
    return ft.Column(list(isi), spacing=14, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def _lebar(kontrol: ft.Control) -> ft.Row:
    """Dropdown tidak melebar sendiri di dalam Column; bungkus dengan Row + expand."""
    kontrol.expand = True
    return ft.Row([kontrol])


def _password_acak(field: ft.TextField, page: ft.Page) -> ft.TextButton:
    def isi(e):
        field.value = auth.password_acak()
        page.update()
    return ft.TextButton("Buat password acak", icon=ft.Icons.AUTORENEW, on_click=isi)


def form_tambah(page: ft.Page, sesi: auth.Sesi):
    username = ui.field("Username", hint_text="contoh. Prabsky", autofocus=True)
    nama = ui.field("Nama lengkap")
    peran = ui.select("Peran", _opsi_peran())
    pw = ui.field("Password awal", hint_text="Dibagikan ke pengguna, wajib diganti saat login pertama")

    def kirim():
        if not peran.value:
            return "Pilih peran terlebih dahulu."
        return auth.buat_pengguna(sesi, username.value, nama.value, int(peran.value), pw.value)

    return _kolom(username, nama, _lebar(peran), pw, _password_acak(pw, page)), kirim


def form_ubah(page: ft.Page, sesi: auth.Sesi, user: dict):
    nama = ui.field("Nama lengkap", value=user["nama_lengkap"])
    peran = ui.select("Peran", _opsi_peran(), str(user["role_id"]))
    aktif = ft.Switch(label="Akun aktif", value=bool(user["aktif"]))
    if user["id"] == sesi.id:
        peran.disabled = aktif.disabled = True      # tidak boleh mengubah peran / menonaktifkan akun sendiri

    def kirim():
        return auth.ubah_pengguna(sesi, user["id"], nama.value, int(peran.value), bool(aktif.value))

    info = ft.Text(f"Username: {user['username']}", size=12, color=t.MUTED)
    return _kolom(info, nama, _lebar(peran), aktif), kirim


def form_reset(page: ft.Page, sesi: auth.Sesi, user: dict):
    pw = ui.field("Password sementara baru", autofocus=True)

    def kirim():
        return auth.reset_password(sesi, user["id"], pw.value)

    info = ft.Text(f"Reset password untuk {user['nama_lengkap']} ({user['username']}). Pengguna akan keluar dari "
                   "semua perangkat dan wajib membuat password baru saat login berikutnya.",
                   size=12, color=t.MUTED)
    return _kolom(info, pw, _password_acak(pw, page)), kirim
