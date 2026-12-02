"""Halaman Dashboard: ringkasan & rata-rata skor per perangkat per bulan."""
import flet as ft

from repositories import assessments as repo
from services import scoring
from ui import components as ui
from ui import theme as t
from ui.pagination import Pagination
from views.base import BaseView

MAKS_BELUM_DINILAI = 6


class DashboardView(BaseView):
    key = "dashboard"
    label = "Dashboard"
    icon = ft.Icons.DASHBOARD_OUTLINED
    selected_icon = ft.Icons.DASHBOARD
    izin = "dashboard.view"

    def __init__(self, app):
        super().__init__(app)
        self.periode = scoring.daftar_periode()[0]
        self.pg = Pagination(self._ganti_halaman)

    # ------------------------------------------------------------ build
    def build(self) -> ft.Control:
        rows = repo.summary_per_device(self.periode)
        self._rows = rows
        ringkas = scoring.ringkasan_dashboard(rows)

        return ft.Column(
            [
                ui.page_header("Dashboard", f"Kondisi perangkat IT • {scoring.nama_periode(self.periode)}",
                               [self._filter_periode()]),
                self._kartu_ringkasan(ringkas),
                ft.ResponsiveRow(
                    [
                        ft.Container(self._kartu_kategori(), col={"xs": 12, "md": 5}),
                        ft.Container(self._kartu_belum_dinilai(rows), col={"xs": 12, "md": 7}),
                    ],
                    spacing=t.GAP, run_spacing=t.GAP,
                ),
                self._kartu_tabel(rows),
            ],
            scroll=ft.ScrollMode.AUTO, spacing=t.GAP, expand=True,
        )

    # ------------------------------------------------------- bagian-bagian
    def _filter_periode(self) -> ft.Dropdown:
        def ganti(e):
            self.periode = e.control.value
            self.pg.reset()
            self.reload()

        return ui.select(
            "Periode", value=self.periode, width=200, on_select=ganti,
            options=[ft.dropdown.Option(key=p, text=scoring.nama_periode(p)) for p in scoring.daftar_periode()],
        )

    def _kartu_ringkasan(self, r: dict) -> ft.ResponsiveRow:
        rata = f"{r['rata']:.1f}" if r["rata"] else "-"
        col = {"xs": 12, "sm": 6, "md": 4, "lg": 2.4}
        return ft.ResponsiveRow(
            [
                ui.stat_card("Total Perangkat", str(r["total"]), ft.Icons.DEVICES, ft.Colors.BLUE, col=col),
                ui.stat_card("Sudah Dinilai", f"{r['sudah']}/{r['total']}", ft.Icons.CHECK_CIRCLE,
                             ft.Colors.GREEN, col=col),
                ui.stat_card("Belum Dinilai", str(r["belum"]), ft.Icons.PENDING_ACTIONS, ft.Colors.ORANGE, col=col),
                ui.stat_card("Rata-rata Skor", rata, ft.Icons.STAR, ft.Colors.PURPLE, "dari skala 5", col=col),
                ui.stat_card("Perlu Perbaikan", str(r["perlu_perbaikan"]), ft.Icons.WARNING, ft.Colors.RED, col=col),
            ],
            spacing=16, run_spacing=16,
        )

    def _kartu_kategori(self) -> ft.Container:
        data = repo.summary_per_kategori(self.periode)
        if data:
            isi = ft.Column([ui.score_bar(k["kategori"] or "-", k["rata"], scoring.rating(k["rata"])[1])
                             for k in data], spacing=14)
        else:
            isi = ui.empty_state(ft.Icons.BAR_CHART, "Belum ada penilaian pada periode ini.")
        return ui.card(isi, "Rata-rata per Kategori", "Skor rata-rata tiap jenis perangkat")

    def _kartu_belum_dinilai(self, rows: list[dict]) -> ft.Container:
        belum = [r for r in rows if not r["jml_cek"] and r["status"] != "Nonaktif"]
        if not belum:
            isi = ui.empty_state(ft.Icons.TASK_ALT, "Semua perangkat aktif sudah dinilai.", ft.Colors.GREEN)
        else:
            baris = [
                ft.Row(
                    [ft.Icon(ft.Icons.COMPUTER, size=18, color=t.MUTED),
                     ft.Text(r["kode"], size=13, weight=ft.FontWeight.W_600, width=100),
                     ft.Text(r["nama"], size=13, expand=True),
                     ui.badge(r["kategori"] or "-", ft.Colors.GREY)],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
                for r in belum[:MAKS_BELUM_DINILAI]
            ]
            if len(belum) > MAKS_BELUM_DINILAI:
                baris.append(ft.Text(f"+ {len(belum) - MAKS_BELUM_DINILAI} perangkat lainnya", size=12, color=t.MUTED))
            isi = ft.Column(baris, spacing=12)
        return ui.card(isi, "Belum Dinilai Bulan Ini", f"{len(belum)} perangkat menunggu pemeriksaan")

    def _kartu_tabel(self, rows: list[dict]) -> ft.Container:
        self.tabel_box = ft.Container()
        self.pager_box = ft.Container()
        self._render_tabel()
        return ui.card(ft.Column([self.tabel_box, self.pager_box], spacing=12), "Skor per Perangkat",
                       f"Rata-rata penilaian {scoring.nama_periode(self.periode)}")

    def _ganti_halaman(self):
        self._render_tabel()
        self.page.update()

    def _render_tabel(self):
        halaman = self.pg.slice(self._rows)
        if halaman:
            self.tabel_box.content = ui.data_table(
                ["Kode", "Perangkat", "Kategori", "Lokasi", "Skor Bulan Ini", "Penilaian", "Rata-rata Total", ""],
                [self._baris(r) for r in halaman], numeric=(4, 6),
            )
        else:
            self.tabel_box.content = ui.empty_state(ft.Icons.INVENTORY_2_OUTLINED,
                                                    "Belum ada perangkat. Tambahkan di menu Inventory.")
        self.pager_box.content = self.pg.build() if self._rows else None

    def _baris(self, r: dict) -> ft.DataRow:
        label, warna = scoring.rating(r["skor_bulan"])
        return ft.DataRow(cells=[
            ui.cell(r["kode"], bold=True),
            ui.cell(r["nama"]),
            ui.cell(r["kategori"] or "-", muted=True),
            ui.cell(r["lokasi"] or "-", muted=True),
            ui.cell(f"{r['skor_bulan']:.1f}" if r["skor_bulan"] else "-", bold=True),
            ft.DataCell(ui.badge(label, warna)),
            ui.cell(f"{r['skor_all']:.1f}" if r["skor_all"] else "-"),
            ft.DataCell(ft.IconButton(ft.Icons.HISTORY, tooltip="Riwayat bulanan", icon_size=20,
                                      on_click=lambda e, r=r: self._dialog_riwayat(r))),
        ])

    def _dialog_riwayat(self, r: dict):
        hist = repo.history_per_device(r["id"])
        body = ft.Column(spacing=14, tight=True)
        pager_box = ft.Container()
        pg = Pagination(lambda: render())

        def render(update: bool = True):
            halaman = pg.slice(hist)
            body.controls = [
                ui.score_bar(scoring.nama_periode(h["periode"]), h["rata"], scoring.rating(h["rata"])[1],
                             label_width=130) for h in halaman
            ] or [ft.Text("Belum ada penilaian untuk perangkat ini.", color=t.MUTED)]
            pager_box.content = pg.build(compact=True) if hist else None
            if update:
                self.page.update()

        render(update=False)
        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(f"Riwayat • {r['kode']}", weight=ft.FontWeight.W_600),
                content=ft.Container(ft.Column([ft.Text(r["nama"], color=t.MUTED), body, pager_box],
                                               tight=True, spacing=16), width=500),
                actions=[ft.TextButton("Tutup", on_click=lambda e: self.page.pop_dialog())],
            )
        )
