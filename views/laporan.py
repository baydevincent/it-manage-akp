"""Halaman Laporan: ekspor form cetak (Excel). Lokasi simpan dipilih lewat dialog "Simpan sebagai"."""
import os
from datetime import date

import flet as ft

import config
from repositories import assessments as repo
from repositories import devices as device_repo
from services import export_excel
from services.files import open_path
from ui import components as ui
from ui import theme as t
from ui.file_saver import FileSaver
from views.base import BaseView

SEMUA = "all"

PESAN_CADANGAN = ("Dialog simpan tidak tersedia di sistem ini, jadi berkas disimpan ke folder bawaan. "
                  "Di Linux, dialog butuh layanan xdg-desktop-portal "
                  "(Fedora: sudo dnf install xdg-desktop-portal xdg-desktop-portal-gtk).")


class LaporanView(BaseView):
    key = "laporan"
    label = "Laporan"
    icon = ft.Icons.PRINT_OUTLINED
    selected_icon = ft.Icons.PRINT
    izin = "report.export"

    def __init__(self, app):
        super().__init__(app)
        self.saver = FileSaver(app.page)

    def build(self) -> ft.Control:
        self.semua_dev = device_repo.list_all()
        tahun_ini = date.today().year
        tahun = sorted({tahun_ini, *repo.years_available()}, reverse=True)

        self.dd_dev = ui.select(
            "Perangkat", value=SEMUA, expand=True,
            options=[ft.dropdown.Option(key=SEMUA, text="Semua perangkat (satu sheet per perangkat)")]
                    + [ft.dropdown.Option(key=str(d["id"]), text=f"{d['kode']} - {d['nama']}")
                       for d in self.semua_dev],
        )
        self.dd_tahun = ui.select("Tahun", [str(y) for y in tahun], str(tahun_ini), width=150)
        self.hasil = ft.Container()

        opsi = ft.Column(
            [
                ft.Row([self.dd_dev, self.dd_tahun], spacing=12),
                ft.Row([ft.Button(content="Export ke Excel", icon=ft.Icons.TABLE_VIEW, height=46,
                                  on_click=self._export)]),
            ],
            spacing=16,
        )
        info = ft.Row(
            [ft.Icon(ft.Icons.INFO_OUTLINE, size=18, color=t.MUTED),
             ft.Text("Setelah klik Export, pilih folder dan nama berkas di dialog yang muncul. "
                     "Format A4 landscape, siap dicetak.", size=12, color=t.MUTED, expand=True)],
        )
        return ft.Column(
            [
                ui.page_header("Laporan", "Form Riwayat Perawatan dan Pemeliharaan Perangkat IT"),
                ui.card(ft.Column([opsi, info], spacing=16), "Opsi Laporan"),
                self.hasil,
            ],
            scroll=ft.ScrollMode.AUTO, spacing=t.GAP, expand=True,
        )

    async def _export(self, e):
        if not self.app.guard("report.export"):
            return
        if not self.semua_dev:
            self.app.toast("Belum ada perangkat di inventory")
            return
        tahun = int(self.dd_tahun.value)
        if self.dd_dev.value == SEMUA:
            terpilih, nama = self.semua_dev, f"Riwayat_Perawatan_{tahun}_semua.xlsx"
        else:
            terpilih = [d for d in self.semua_dev if str(d["id"]) == self.dd_dev.value]
            nama = f"Riwayat_Perawatan_{terpilih[0]['kode']}_{tahun}.xlsx"

        data = [(d, repo.for_device_year(d["id"], tahun)) for d in terpilih]
        blob = export_excel.buat_laporan_bytes(data, tahun)
        hasil = await self.saver.simpan(nama, blob, cadangan_dir=config.EXPORT_DIR)

        if hasil.dibatalkan:
            self.app.toast("Penyimpanan dibatalkan")
            return
        if hasil.lokasi is None:
            if hasil.galat:
                self.app.toast(f"Gagal menyimpan: {hasil.galat}")
            else:
                self.app.toast("Laporan diunduh")   # mode web: browser yang menentukan folder
            return

        lokasi = hasil.lokasi
        catatan = [ft.Text(f"{len(data)} sheet • {lokasi}", size=12, color=t.MUTED, selectable=True)]
        if hasil.cadangan:
            catatan.append(ft.Text(PESAN_CADANGAN, size=12, color=ft.Colors.ORANGE_800))
            if hasil.galat:
                catatan.append(ft.Text(f"Detail: {hasil.galat}", size=11, color=t.MUTED, selectable=True))
        self.hasil.content = ui.card(
            ft.Column([
                ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.GREEN),
                        ft.Column([ft.Text(os.path.basename(lokasi), weight=ft.FontWeight.W_600), *catatan],
                                  spacing=2, expand=True)]),
                ft.Row([
                    ft.Button(content="Buka file", icon=ft.Icons.OPEN_IN_NEW, on_click=lambda e: open_path(lokasi)),
                    ft.OutlinedButton(content="Buka folder", icon=ft.Icons.FOLDER_OPEN,
                                      on_click=lambda e: open_path(os.path.dirname(lokasi))),
                ], spacing=12),
            ], spacing=14),
            "Laporan Siap",
        )
        self.page.update()
        self.app.toast("Laporan tersimpan")
