"""Dialog "Simpan sebagai..." untuk desktop, web, dan mobile (satu kode untuk semuanya).

Pemakaian di dalam handler async:
    self.saver = FileSaver(page)                       # sekali saja, mis. di __init__ view
    hasil = await self.saver.simpan("laporan.xlsx", blob, cadangan_dir=config.EXPORT_DIR)
    if hasil.dibatalkan: ...
"""
import os
from dataclasses import dataclass

import flet as ft


@dataclass
class HasilSimpan:
    lokasi: str | None = None      # path berkas yang dipilih (desktop); None di web/mobile atau jika dibatalkan
    dibatalkan: bool = False       # pengguna menutup dialog tanpa menyimpan
    cadangan: bool = False         # dialog tidak tersedia -> berkas disimpan ke cadangan_dir
    galat: str | None = None       # pesan galat jika dialog gagal / berkas tak bisa ditulis


class FileSaver:
    def __init__(self, page: ft.Page, ekstensi: str = "xlsx"):
        self.page = page
        self.ekstensi = ekstensi.lstrip(".")
        self._picker: ft.FilePicker | None = None

    def _get_picker(self) -> ft.FilePicker:
        if self._picker is None:
            self._picker = ft.FilePicker()
            self.page.services.append(self._picker)
            self.page.update()
        return self._picker

    async def simpan(self, nama: str, isi: bytes, judul: str = "Simpan laporan",
                     cadangan_dir: str | None = None) -> HasilSimpan:
        try:
            lokasi = await self._get_picker().save_file(
                dialog_title=judul,
                file_name=nama,
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=[self.ekstensi],
                src_bytes=isi,      # desktop: Flet menulis isi ke lokasi pilihan; web/mobile: memicu unduhan
            )
        except Exception as e:      # mis. Linux tanpa sesi D-Bus / xdg-desktop-portal
            return self._cadangan(nama, isi, cadangan_dir, str(e))

        if not lokasi:
            # web/mobile bisa mengembalikan None meski berhasil; desktop None = dibatalkan
            di_desktop = not self.page.web and self.page.platform in (
                ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX, ft.PagePlatform.MACOS)
            return HasilSimpan(dibatalkan=di_desktop)

        akhiran = "." + self.ekstensi
        if not self.page.web and not lokasi.lower().endswith(akhiran) and os.path.isfile(lokasi):
            os.replace(lokasi, lokasi + akhiran)      # pengguna menghapus ekstensi dari nama berkas
            lokasi += akhiran
        return HasilSimpan(lokasi=lokasi)

    def _cadangan(self, nama: str, isi: bytes, folder: str | None, galat: str) -> HasilSimpan:
        if not folder:
            return HasilSimpan(galat=galat)
        try:
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, nama)
            with open(path, "wb") as f:
                f.write(isi)
            return HasilSimpan(lokasi=path, cadangan=True, galat=galat)
        except OSError as e:
            return HasilSimpan(galat=f"{galat}; {e}")
