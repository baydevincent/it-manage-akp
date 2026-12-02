"""Halaman Master IT Inventory (CRUD perangkat)."""
from datetime import date

import flet as ft

import config
from repositories import devices as repo
from ui import components as ui
from ui import theme as t
from ui.pagination import Pagination
from views.base import BaseView

WARNA_STATUS = {"Aktif": ft.Colors.GREEN, "Perbaikan": ft.Colors.ORANGE, "Nonaktif": ft.Colors.GREY}
PALET = [ft.Colors.BLUE, ft.Colors.TEAL, ft.Colors.PURPLE, ft.Colors.ORANGE,
         ft.Colors.PINK, ft.Colors.INDIGO, ft.Colors.CYAN, ft.Colors.GREEN]


class InventoryView(BaseView):
    key = "inventory"
    label = "Inventory"
    icon = ft.Icons.INVENTORY_2_OUTLINED
    selected_icon = ft.Icons.INVENTORY_2
    izin = "inventory.view"

    def __init__(self, app):
        super().__init__(app)
        self.pg = Pagination(self._ganti_halaman)
        self._keyword = ""      # disimpan agar pencarian & halaman tetap setelah tambah/ubah/hapus

    def build(self) -> ft.Control:
        self.keyword = ui.field("Cari kode, nama, atau lokasi", prefix_icon=ft.Icons.SEARCH, width=340,
                                value=self._keyword, on_change=self._cari)
        self.tabel_box = ft.Container()
        self.pager_box = ft.Container()
        self._isi_tabel()

        return ft.Column(
            [
                ui.page_header(
                    "Master IT Inventory", "Daftar seluruh perangkat IT perusahaan",
                    [ft.Button(content="Tambah Perangkat", icon=ft.Icons.ADD, height=44,
                               on_click=lambda e: self._dialog_form())] if self.app.can("inventory.manage") else [],
                ),
                *self._blok_kategori(),
                ui.card(ft.Column([self.keyword, self.tabel_box, self.pager_box], spacing=16)),
            ],
            scroll=ft.ScrollMode.AUTO, spacing=t.GAP, expand=True,
        )

    # ------------------------------------------------- kartu jumlah per kategori
    def _blok_kategori(self) -> list[ft.Control]:
        """Kartu pembungkus hanya dibuat jika ada kategori berisi perangkat (agar tidak muncul kartu kosong)."""
        baris = self._kartu_kategori()
        return [ui.card(baris)] if baris.controls else []

    def _kartu_kategori(self) -> ft.ResponsiveRow:
        """Kartu jumlah perangkat per kategori."""

        data = {
            k: n
            for k, n in repo.count_per_kategori().items()
            if n > 0
        }

        if not data:
            return ft.ResponsiveRow([])

        urut = sorted(
            data.items(),
            key=lambda kv: (
                config.KATEGORI.index(kv[0])
                if kv[0] in config.KATEGORI else 99,
                kv[0]
            )
        )

        col = {"xs": 12, "sm": 6, "md": 4, "lg": 3}

        return ft.ResponsiveRow(
            [
                ui.stat_card(
                    kategori,
                    str(jumlah),
                    config.KATEGORI_ICON.get(
                        kategori,
                        ft.Icons.DEVICES_OTHER
                    ),
                    PALET[i % len(PALET)],
                    "perangkat",
                    col=col,
                )
                for i, (kategori, jumlah) in enumerate(urut)
            ],
            spacing=16,
            run_spacing=16,
        )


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
                ["Kode", "Nama", "Kategori", "Lokasi", "PIC", "Tgl Instalasi", "Status", "Aksi"],
                [self._baris(d) for d in data],
            )
        else:
            self.tabel_box.content = ui.empty_state(ft.Icons.SEARCH_OFF, "Tidak ada perangkat yang cocok.")
        self.pager_box.content = self.pg.build() if self.pg.total else None

    def _baris(self, d: dict) -> ft.DataRow:
        return ft.DataRow(cells=[
            ui.cell(d["kode"], bold=True),
            ui.cell(d["nama"]),
            ui.cell(d["kategori"] or "-", muted=True),
            ui.cell(d["lokasi"] or "-", muted=True),
            ui.cell(d["pic"] or "-", muted=True),
            ui.cell(ui.format_tanggal(d.get("tanggal_instalasi")), muted=True),
            ft.DataCell(ui.badge(d["status"], WARNA_STATUS.get(d["status"], ft.Colors.GREY))),
            ft.DataCell(ft.Row(self._aksi(d), spacing=0)),
        ])

    def _aksi(self, d: dict) -> list[ft.Control]:
        """Tombol baris sesuai izin pengguna (ubah: inventory.manage, hapus: inventory.delete)."""
        tombol = []
        if self.app.can("inventory.manage"):
            tombol.append(ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Ubah", icon_size=20,
                                        on_click=lambda e, d=d: self._dialog_form(d)))
        if self.app.can("inventory.delete"):
            tombol.append(ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Hapus", icon_size=20,
                                        icon_color=ft.Colors.RED, on_click=lambda e, d=d: self._hapus(d)))
        return tombol or [ft.Text("-", color=t.MUTED)]

    # ------------------------------------------------------------ aksi
    def _hapus(self, d: dict):
        if not self.app.guard("inventory.delete"):
            return
        def lakukan():
            repo.delete(d["id"])
            self.reload()
            self.app.toast("Perangkat dihapus")

        ui.confirm_dialog(
            self.page, "Hapus perangkat?",
            f"{d['kode']} - {d['nama']} beserta seluruh riwayat penilaiannya akan dihapus.",
            lakukan, "Hapus",
        )

    def _dialog_form(self, dev: dict | None = None):
        if not self.app.guard("inventory.manage"):
            return
        if dev:
            tgl_awal = dev["tanggal_instalasi"].isoformat() if dev.get("tanggal_instalasi") else ""
        else:
            tgl_awal = date.today().isoformat()   # perangkat baru: bawaan hari ini, boleh diubah/dikosongkan

        f = {
            "kode": ui.field("Kode Aset / No Identifikasi", value=dev["kode"] if dev else ""),
            "nama": ui.field("Nama Perangkat", value=dev["nama"] if dev else ""),
            "kategori": ui.select("Kategori", config.KATEGORI, dev["kategori"] if dev else config.KATEGORI[0]),
            "lokasi": ui.field("Lokasi", value=(dev["lokasi"] or "") if dev else ""),
            "pic": ui.field("PIC / Pengguna", value=(dev["pic"] or "") if dev else ""),
            "tanggal_instalasi": ui.field("Tanggal Instalasi (YYYY-MM-DD)", value=tgl_awal,
                                          hint_text="Kosongkan jika belum diketahui",
                                          prefix_icon=ft.Icons.EVENT_AVAILABLE),
            "status": ui.select("Status", config.STATUS_PERANGKAT, dev["status"] if dev else config.STATUS_PERANGKAT[0]),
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
                    self.app.toast("Format tanggal instalasi harus YYYY-MM-DD, contoh 2026-11-26")
                    return
            try:
                repo.update(dev["id"], data) if dev else repo.create(data)
            except repo.DuplicateError:
                self.app.toast("Kode aset sudah dipakai")
                return
            self.page.pop_dialog()
            self.reload()
            self.app.toast("Perangkat tersimpan")

        form = ft.Column([
            f["kode"], f["nama"],
            ft.Row([ft.Container(f["kategori"], expand=True), ft.Container(f["status"], expand=True)], spacing=12),
            f["lokasi"], f["pic"], f["tanggal_instalasi"],
        ], tight=True, spacing=14, scroll=ft.ScrollMode.AUTO)
        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Ubah Perangkat" if dev else "Tambah Perangkat", weight=ft.FontWeight.W_600),
                content=ft.Container(form, width=480, padding=ft.Padding.only(top=6)),
                actions=[
                    ft.TextButton("Batal", on_click=lambda e: self.page.pop_dialog()),
                    ft.Button(content="Simpan", icon=ft.Icons.SAVE, on_click=simpan),
                ],
            )
        )