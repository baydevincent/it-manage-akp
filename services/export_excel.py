"""Membuat form cetak "Riwayat Perawatan dan Pemeliharaan Perangkat IT" (.xlsx).

Satu sheet per perangkat, siap cetak A4 landscape. Tidak bergantung pada Flet maupun
database: terima data siap pakai, tulis file. Mudah dites & dikembangkan sendiri.
"""
import io
import os
import re
from datetime import date, datetime

from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter as L

import config
from services.forms import get_profile

FONT = "Times New Roman"
THIN = Side(style="thin")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def _f(size=10, bold=False, italic=False):
    return Font(name=FONT, size=size, bold=bold, italic=italic)


def _border_range(ws, rng):
    for row in ws[rng]:
        for c in row:
            c.border = BOX


def _outline(ws, rng):
    """Garis tepi luar saja (tanpa garis dalam)."""
    rows = list(ws[rng])
    for i, row in enumerate(rows):
        for j, c in enumerate(row):
            c.border = Border(
                top=THIN if i == 0 else None, bottom=THIN if i == len(rows) - 1 else None,
                left=THIN if j == 0 else None, right=THIN if j == len(row) - 1 else None)


def _merge(ws, rng, value=None, font=None, align=CENTER, border=False):
    ws.merge_cells(rng)
    first = ws[rng.split(":")[0]]
    if value is not None:
        first.value = value
    if font:
        first.font = font
    first.alignment = align
    if border:
        _border_range(ws, rng)


def _nama_sheet(kode: str, dipakai: set) -> str:
    base = re.sub(r"[\\/*?:\[\]]", "-", kode)[:28] or "Sheet"
    nama, i = base, 2
    while nama in dipakai:
        nama = f"{base}-{i}"
        i += 1
    dipakai.add(nama)
    return nama


def _pedoman(skala_min, skala_max):
    b = InlineFont(rFont=FONT, sz=8, b=True)
    bi = InlineFont(rFont=FONT, sz=8, b=True, i=True)
    n = InlineFont(rFont=FONT, sz=8)
    return [
        CellRichText("PEDOMAN:"),
        CellRichText(TextBlock(n, "1. Kolom "), TextBlock(b, "Skor Perawatan"),
                     TextBlock(n, " diisi dengan skor "),
                     TextBlock(bi, f"{skala_min} (parah), 2, 3, 4, atau {skala_max} (sangat baik)")),
        CellRichText(TextBlock(n, "2. Kolom "), TextBlock(b, "Tindakan"),
                     TextBlock(n, " berisi penjelasan tentang apa yang dilakukan saat pengecekan di tempat")),
        CellRichText(TextBlock(n, "3. Beri pendapat seperlunya pada kolom "), TextBlock(b, "Keterangan"),
                     TextBlock(n, " tentang kondisi singkat dari perangkat.")),
    ]


def _tulis_sheet(ws, device: dict, rows: list[dict], tahun: int):
    prof = get_profile(device.get("kategori"))
    kriteria = prof["kriteria"]
    n = len(kriteria)

    # kolom: A tanggal | B.. kriteria | skor total | tindakan | perlu | keterangan | paraf
    c_skor = n + 2
    c_tind, c_perlu, c_ket, c_paraf = n + 3, n + 4, n + 5, n + 6
    last = n + 6

    lebar = {1: 17, c_skor: 10, c_tind: 32, c_perlu: 11, c_ket: 30, c_paraf: 16}
    for i, (_, label) in enumerate(kriteria):
        lebar[2 + i] = max(9, len(label) + 3)
    for col in range(1, last + 1):
        ws.column_dimensions[L(col)].width = lebar[col]

    # ---- judul (baris 1-3), logo di kiri
    for r in (1, 2, 3):
        ws.row_dimensions[r].height = 24
    _merge(ws, f"C1:{L(last)}1", config.JUDUL_FORM, _f(14))
    _merge(ws, f"C2:{L(last)}2", prof["judul"], _f(14))
    _merge(ws, f"C3:{L(last)}3", config.PERUSAHAAN, _f(14))
    _merge(ws, "A1:B3", border=False)
    _border_range(ws, f"A1:{L(last)}3")
    if os.path.exists(config.LOGO_PATH):
        img = XLImage(config.LOGO_PATH)
        lebar_px = (lebar[1] + lebar[2]) * 7
        img.width, img.height = min(lebar_px - 10, 150), 66
        ws.add_image(img, "A1")
    ws.row_dimensions[4].height = 8

    # ---- identitas perangkat (baris 5-8)
    info = [
        ("No Identifikasi", device["kode"]),
        ("Nama Perangkat", device["nama"]),
        ("Lokasi", device.get("lokasi") or ""),
        ("Tahun Pemeriksaan", tahun),
    ]
    for i, (lab, val) in enumerate(info):
        r = 5 + i
        ws.row_dimensions[r].height = 15
        ws.cell(r, 1, lab).font = _f(9)
        ws.cell(r, 1).alignment = LEFT
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=c_skor)
        ws.cell(r, 2, f": {val}").font = _f(9)
        ws.cell(r, 2).alignment = LEFT
    if prof["dok_no"]:
        _merge(ws, f"{L(c_tind)}5:{L(last)}5", f"Dok. No : {prof['dok_no']}", _f(9, True, True))
    ws.row_dimensions[9].height = 6

    # ---- header tabel (baris 10-11)
    ws.row_dimensions[10].height = 16
    ws.row_dimensions[11].height = 30
    h = _f(10, bold=True)
    _merge(ws, "A10:A11", "Tanggal", h, border=True)
    _merge(ws, f"B10:{L(n + 1)}10", "Skor Perawatan", _f(9, bold=True), border=True)
    for i, (_, label) in enumerate(kriteria):
        c = ws.cell(11, 2 + i, label)
        c.font, c.alignment, c.border = _f(9, bold=True), CENTER, BOX
    _merge(ws, f"{L(c_skor)}10:{L(c_skor)}11", "Skor Total\nRata-Rata", _f(9, bold=True), border=True)
    _merge(ws, f"{L(c_tind)}10:{L(c_tind)}11", "Tindakan Yang Dilakukan", _f(9, bold=True), border=True)
    _merge(ws, f"{L(c_perlu)}10:{L(c_perlu)}11", "Perlu\nPerbaikan?", _f(9, bold=True), border=True)
    _merge(ws, f"{L(c_ket)}10:{L(c_ket)}11", "Keterangan", h, border=True)
    _merge(ws, f"{L(c_paraf)}10:{L(c_paraf)}11", "Paraf Pelaksana", _f(9, bold=True), border=True)

    # ---- baris data
    awal = 12
    jumlah = max(len(rows), config.BARIS_FORM_MIN)
    for i in range(jumlah):
        r = awal + i
        ws.row_dimensions[r].height = 21
        for col in range(1, last + 1):
            ws.cell(r, col).border = BOX
            ws.cell(r, col).font = _f(10)
            ws.cell(r, col).alignment = CENTER
        ws.cell(r, c_tind).alignment = LEFT
        ws.cell(r, c_ket).alignment = LEFT

        if i < len(rows):
            d = rows[i]
            tgl = d["tanggal"] if isinstance(d["tanggal"], date) else datetime.strptime(d["tanggal"], "%Y-%m-%d").date()
            ws.cell(r, 1, tgl).number_format = "dd/mm/yyyy"
            for j, (key, _) in enumerate(kriteria):
                v = d["nilai"].get(key)
                if v is not None:
                    ws.cell(r, 2 + j, v)
            first, lastc = L(2), L(n + 1)
            ws.cell(r, c_skor, f'=IFERROR(AVERAGE({first}{r}:{lastc}{r}),"")').number_format = "0.0"
            ws.cell(r, c_tind, d.get("tindakan") or "")
            ws.cell(r, c_perlu, "YA" if d.get("perlu_perbaikan") else "TIDAK")
            ws.cell(r, c_ket, d.get("keterangan") or "")
            ws.cell(r, c_paraf, d.get("penilai") or "")
        else:
            ws.cell(r, c_perlu, "YA / TIDAK")   # dilingkari manual saat dicetak
        ws.cell(r, c_perlu).font = _f(9)

    # ---- footer: pedoman (kiri) & pembuat (kanan)
    f0 = awal + jumlah
    for i, teks in enumerate(_pedoman(config.SKALA_MIN, config.SKALA_MAX)):
        r = f0 + i
        ws.row_dimensions[r].height = 13
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=c_perlu)
        c = ws.cell(r, 1, teks)
        c.alignment = Alignment(horizontal="left", vertical="center")
        if i == 0:
            c.font = _f(8)
    _outline(ws, f"A{f0}:{L(c_perlu)}{f0 + 3}")
    ws.merge_cells(start_row=f0, start_column=c_ket, end_row=f0, end_column=c_paraf)
    ws.cell(f0, c_ket, "Dibuat Oleh").font = _f(9)
    ws.cell(f0, c_ket).alignment = CENTER
    ws.merge_cells(start_row=f0 + 3, start_column=c_ket, end_row=f0 + 3, end_column=c_paraf)
    ws.cell(f0 + 3, c_ket, config.PEMBUAT_FORM).font = _f(9)
    ws.cell(f0 + 3, c_ket).alignment = CENTER
    ws.merge_cells(start_row=f0 + 1, start_column=c_ket, end_row=f0 + 2, end_column=c_paraf)
    _outline(ws, f"{L(c_ket)}{f0}:{L(c_paraf)}{f0 + 3}")

    # ---- pengaturan cetak
    ws.print_area = f"A1:{L(last)}{f0 + 3}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5
    ws.print_title_rows = "10:11"
    ws.sheet_view.showGridLines = False


def _buat_workbook(data: list[tuple[dict, list[dict]]], tahun: int) -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    dipakai: set = set()
    for device, rows in data:
        ws = wb.create_sheet(_nama_sheet(device["kode"], dipakai))
        _tulis_sheet(ws, device, rows, tahun)
    return wb


def buat_laporan(data: list[tuple[dict, list[dict]]], tahun: int, path: str) -> str:
    """data: list of (device, rows_penilaian_setahun). Hasilkan satu sheet per perangkat."""
    wb = _buat_workbook(data, tahun)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    wb.save(path)
    return path


def buat_laporan_bytes(data: list[tuple[dict, list[dict]]], tahun: int) -> bytes:
    """Versi di memori (tanpa file) untuk diunduh lewat FilePicker di web/mobile."""
    buf = io.BytesIO()
    _buat_workbook(data, tahun).save(buf)
    return buf.getvalue()
