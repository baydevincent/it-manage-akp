"""Inventory versi mobile: chip kategori, pencarian, daftar kartu, form di bottom sheet."""
from datetime import date

import flet as ft

import config
from mobile import components as mc
from mobile.views.base import MobileView
from repositories import devices as repo
from ui import components as ui
from ui import theme as t
from ui.pagination import Pagination

WARNA_STATUS = {"Aktif": ft.Colors.GREEN, "Perbaikan": ft.Colors.ORANGE, "Nonaktif": ft.Colors.GREY}
PALET = [ft.Colors.BLUE, ft.Colors.TEAL, ft.Colors.PURPLE, ft.Colors.ORANGE,
         ft.Colors.PINK, ft.Colors.INDIGO, ft.Colors.CYAN, ft.Colors.GREEN]


class MobileInventoryView(MobileView):
    key = "inventory"
    label = "Inventory"
    title = "Inventory"
    icon = ft.Icons.INVENTORY_2_OUTLINED
    selected_icon = ft.Icons.INVENTORY_2
    izin = "inventory.view"

    def __init__(self, app):
        super().__init__(app)
        self.pg = Pagination(self._ganti_halaman)
        self._keyword = ""

    def fab(self):
        if not self.app.can("inventory.manage"):
            return None
        return ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="Tambah perangkat",
                                       on_click=lambda e: self._sheet_form())

    def build(self) -> ft.Control:
        self.keyword = ui.field("Cari kode, nama, atau lokasi", prefix_icon=ft.Icons.SEARCH,
                                value=self._keyword, on_change=self._cari, expand=True)
        self.jumlah = ft.Text("", size=12, color=t.MUTED)
        self.list_box = ft.Column(spacing=10)
        self.pager_box = ft.Container()
        self._isi_daftar()
        return ft.Column(
            [ft.Container(height=4), *self._chip_kategori(), ft.Row([self.keyword]), self.jumlah, self.list_box, self.pager_box,
             ft.Container(height=72)],   # ruang agar tidak tertutup tombol +
            scroll=ft.ScrollMode.AUTO, spacing=12, expand=True,
        )

    # ------------------------------------------------- jumlah per kategori
    def _chip_kategori(self) -> list[ft.Control]:
        """Satu chip per kategori yang punya perangkat (jumlah 0 disembunyikan)."""
        data = {k: n for k, n in repo.count_per_kategori().items() if n > 0}
        if not data:
            return []
        urut = sorted(data.items(),
                      key=lambda kv: (config.KATEGORI.index(kv[0]) if kv[0] in config.KATEGORI else 99, kv[0]))
        chips = [mc.chip(f"{k}  {n}", config.KATEGORI_ICON.get(k, ft.Icons.DEVICES_OTHER), PALET[i % len(PALET)])
                 for i, (k, n) in enumerate(urut)]
        return [ft.Row(chips, scroll=ft.ScrollMode.AUTO, spacing=8)]

    # ------------------------------------------------------------ daftar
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
        self.jumlah.value = f"{self.pg.total} perangkat"
        self.list_box.controls = [self._item(d) for d in data] or [
            ui.empty_state(ft.Icons.SEARCH_OFF, "Tidak ada perangkat yang cocok.")]
        self.pager_box.content = self.pg.build(compact=True) if self.pg.total else None

    def _item(self, d: dict) -> ft.Container:
        info = ft.Column(
            [ft.Row([ft.Text(d["kode"], size=14, weight=ft.FontWeight.W_600, color=t.TEXT),
                     ui.badge(d["status"], WARNA_STATUS.get(d["status"], ft.Colors.GREY))], spacing=8),
             ft.Text(d["nama"], size=13, color=t.TEXT),
             ft.Text(f"{d['kategori'] or '-'} • {d['lokasi'] or '-'}", size=12, color=t.MUTED),
             ft.Text(f"PIC: {d['pic'] or '-'}  •  Instalasi: {ui.format_tanggal(d.get('tanggal_instalasi'))}",
                     size=12, color=t.MUTED)],
            spacing=2, expand=True)
        tombol = []
        if self.app.can("inventory.manage"):
            tombol.append(ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Ubah",
                                        on_click=lambda e, d=d: self._sheet_form(d)))
        if self.app.can("inventory.delete"):
            tombol.append(ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Hapus", icon_color=ft.Colors.RED,
                                        on_click=lambda e, d=d: self._hapus(d)))
        aksi = ft.Column(tombol, spacing=0)
        return mc.item_card(ft.Row([info, aksi], vertical_alignment=ft.CrossAxisAlignment.START))

    # ------------------------------------------------------------ aksi
    def _hapus(self, d: dict):
        if not self.app.guard("inventory.delete"):
            return
        def lakukan():
            repo.delete(d["id"])
            self.reload()
            self.app.toast("Perangkat dihapus")

        ui.confirm_dialog(self.page, "Hapus perangkat?",
                          f"{d['kode']} - {d['nama']} beserta seluruh riwayat penilaiannya akan dihapus.",
                          lakukan, "Hapus")

    def _sheet_form(self, dev: dict | None = None):
        if not self.app.guard("inventory.manage"):
            return
        if dev:
            tgl_awal = dev["tanggal_instalasi"].isoformat() if dev.get("tanggal_instalasi") else ""
        else:
            tgl_awal = date.today().isoformat()

        f = {
            "kode": ui.field("Kode Aset / No Identifikasi", value=dev["kode"] if dev else ""),
            "nama": ui.field("Nama Perangkat", value=dev["nama"] if dev else ""),
            "kategori": ui.select("Kategori", config.KATEGORI, dev["kategori"] if dev else config.KATEGORI[0]),
            "lokasi": ui.field("Lokasi", value=(dev["lokasi"] or "") if dev else ""),
            "pic": ui.field("PIC / Pengguna", value=(dev["pic"] or "") if dev else ""),
            "tanggal_instalasi": ui.field("Tanggal Instalasi (YYYY-MM-DD)", value=tgl_awal,
                                          hint_text="Kosongkan jika belum diketahui",
                                          prefix_icon=ft.Icons.EVENT_AVAILABLE),
            "status": ui.select("Status", config.STATUS_PERANGKAT,
                                dev["status"] if dev else config.STATUS_PERANGKAT[0]),
        }

        def simpan(e):
            if not self.app.guard("inventory.manage"):
                return
            data = {k: (c.value or "").strip() for k, c in f.items()}
            if not data["kode"] or not data["nama"]:
                self.app.toast("Kode dan nama wajib diisi")
                return
            if data["tanggal_instalasi"]:
                try:
                    date.fromisoformat(data["tanggal_instalasi"])
                except ValueError:
                    self.app.toast("Format tanggal harus YYYY-MM-DD, contoh 2026-11-26")
                    return
            try:
                repo.update(dev["id"], data) if dev else repo.create(data)
            except repo.DuplicateError:
                self.app.toast("Kode aset sudah dipakai")
                return
            self.page.pop_dialog()
            self.reload()
            self.app.toast("Perangkat tersimpan")

        form = ft.Column([ft.Row([f["kode"]]), ft.Row([f["nama"]]), ft.Row([f["kategori"]]), ft.Row([f["status"]]),
                          ft.Row([f["lokasi"]]), ft.Row([f["pic"]]), ft.Row([f["tanggal_instalasi"]])],
                         spacing=14, tight=True)
        for c in f.values():
            c.expand = True   # selebar layar di dalam Row
        mc.show_sheet(self.page, "Ubah Perangkat" if dev else "Tambah Perangkat", form, [
            ft.TextButton("Batal", on_click=lambda e: self.page.pop_dialog()),
            ft.Button(content="Simpan", icon=ft.Icons.SAVE, height=46, on_click=simpan),
        ])
