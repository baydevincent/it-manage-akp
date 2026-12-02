"""Laporan versi mobile. Berkas diunduh/disimpan lewat FilePicker (web & ponsel); jika gagal, disimpan ke folder exports."""
from datetime import date

import flet as ft

import config
from mobile import components as mc
from mobile.views.base import MobileView
from repositories import assessments as repo
from repositories import devices as device_repo
from services import export_excel
from ui import components as ui
from ui import theme as t
from ui.file_saver import FileSaver

SEMUA = "all"


class MobileLaporanView(MobileView):
    key = "laporan"
    label = "Laporan"
    title = "Laporan"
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
            "Perangkat", value=SEMUA, expand=True, menu_height=300,
            options=[ft.dropdown.Option(key=SEMUA, text="Semua perangkat")]
                    + [ft.dropdown.Option(key=str(d["id"]), text=f"{d['kode']} - {d['nama']}")
                       for d in self.semua_dev])
        self.dd_tahun = ui.select("Tahun", [str(y) for y in tahun], str(tahun_ini), expand=True)
        self.hasil = ft.Container()
        return ft.Column(
            [
                ui.card(ft.Column([
                    ft.Row([self.dd_dev]), ft.Row([self.dd_tahun]),
                    mc.tombol_penuh("Export ke Excel", ft.Icons.TABLE_VIEW, self._export),
                    ft.Text("Satu sheet per perangkat, format A4 landscape siap cetak.", size=12, color=t.MUTED),
                ], spacing=14), "Form Riwayat Perawatan"),
                self.hasil,
            ],
            scroll=ft.ScrollMode.AUTO, spacing=14, expand=True,
        )

    def _pilih_data(self):
        tahun = int(self.dd_tahun.value)
        if self.dd_dev.value == SEMUA:
            terpilih, nama = self.semua_dev, f"Riwayat_Perawatan_{tahun}_semua.xlsx"
        else:
            terpilih = [d for d in self.semua_dev if str(d["id"]) == self.dd_dev.value]
            nama = f"Riwayat_Perawatan_{terpilih[0]['kode']}_{tahun}.xlsx"
        return tahun, nama, [(d, repo.for_device_year(d["id"], tahun)) for d in terpilih]

    async def _export(self, e):
        if not self.app.guard("report.export"):
            return
        if not self.semua_dev:
            self.app.toast("Belum ada perangkat di inventory")
            return
        tahun, nama, data = self._pilih_data()
        blob = export_excel.buat_laporan_bytes(data, tahun)
        hasil = await self.saver.simpan(nama, blob, cadangan_dir=config.EXPORT_DIR)

        if hasil.dibatalkan:
            self.app.toast("Penyimpanan dibatalkan")
            return
        if hasil.lokasi:
            pesan = f"Disimpan: {hasil.lokasi}"
            if hasil.cadangan:
                pesan += " (dialog simpan tidak tersedia)"
        elif hasil.galat:
            self.app.toast(f"Gagal menyimpan: {hasil.galat}")
            return
        else:
            pesan = "Diunduh / disimpan di perangkat (cek folder Unduhan)"
        self.hasil.content = ui.card(ft.Row([
            ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.GREEN),
            ft.Column([ft.Text(nama, weight=ft.FontWeight.W_600, size=13),
                       ft.Text(f"{len(data)} sheet • {pesan}", size=12, color=t.MUTED, selectable=True)],
                      spacing=0, expand=True)]))
        self.page.update()
        self.app.toast("Laporan diproses")
