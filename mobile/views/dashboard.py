"""Dashboard versi mobile: grid angka 2 kolom, daftar kartu (bukan tabel), riwayat di bottom sheet."""
import flet as ft

from mobile import components as mc
from mobile.views.base import MobileView
from repositories import assessments as repo
from services import scoring
from ui import components as ui
from ui import theme as t
from ui.pagination import Pagination

MAKS_BELUM_DINILAI = 5


class MobileDashboardView(MobileView):
    key = "dashboard"
    label = "Dashboard"
    title = "Dashboard"
    icon = ft.Icons.DASHBOARD_OUTLINED
    selected_icon = ft.Icons.DASHBOARD
    izin = "dashboard.view"

    def __init__(self, app):
        super().__init__(app)
        self.periode = scoring.daftar_periode()[0]
        self.pg = Pagination(self._ganti_halaman)

    def build(self) -> ft.Control:
        rows = repo.summary_per_device(self.periode)
        self._rows = rows
        self.list_box = ft.Column(spacing=10)
        self.pager_box = ft.Container()
        self._render_daftar()
        return ft.Column(
            [
                ft.Container(height=6),
                self._filter_periode(),
                self._kpi(scoring.ringkasan_dashboard(rows)),
                self._kartu_kategori(),
                self._kartu_belum_dinilai(rows),
                ui.section_title("Skor per Perangkat"),
                self.list_box,
                self.pager_box,
                ft.Container(height=8),
            ],
            scroll=ft.ScrollMode.AUTO, spacing=14, expand=True,
        )

    # ------------------------------------------------------------ bagian
    def _filter_periode(self) -> ft.Row:
        def ganti(e):
            self.periode = e.control.value
            self.pg.reset()
            self.reload()

        return ft.Row([ui.select(
            "Periode", value=self.periode, expand=True, on_select=ganti,
            options=[ft.dropdown.Option(key=p, text=scoring.nama_periode(p)) for p in scoring.daftar_periode()],
        )])

    def _kpi(self, r: dict) -> ft.ResponsiveRow:
        rata = f"{r['rata']:.1f}" if r["rata"] else "-"
        return ft.ResponsiveRow(
            [
                mc.kpi_card("Rata-rata Skor", rata, ft.Icons.STAR, ft.Colors.PURPLE, col=12),
                mc.kpi_card("Total", str(r["total"]), ft.Icons.DEVICES, ft.Colors.BLUE, col=6),
                mc.kpi_card("Sudah Dinilai", f"{r['sudah']}/{r['total']}", ft.Icons.CHECK_CIRCLE,
                            ft.Colors.GREEN, col=6),
                mc.kpi_card("Belum Dinilai", str(r["belum"]), ft.Icons.PENDING_ACTIONS, ft.Colors.ORANGE, col=6),
                mc.kpi_card("Perlu Perbaikan", str(r["perlu_perbaikan"]), ft.Icons.WARNING, ft.Colors.RED, col=6),
            ],
            spacing=12, run_spacing=12,
        )

    def _kartu_kategori(self) -> ft.Container:
        data = repo.summary_per_kategori(self.periode)
        if data:
            isi = ft.Column([ui.score_bar(k["kategori"] or "-", k["rata"], scoring.rating(k["rata"])[1],
                                          label_width=84) for k in data], spacing=12)
        else:
            isi = ui.empty_state(ft.Icons.BAR_CHART, "Belum ada penilaian pada periode ini.")
        return ui.card(isi, "Rata-rata per Kategori")

    def _kartu_belum_dinilai(self, rows: list[dict]) -> ft.Control:
        belum = [r for r in rows if not r["jml_cek"] and r["status"] != "Nonaktif"]
        if not belum:
            return ui.card(ui.empty_state(ft.Icons.TASK_ALT, "Semua perangkat aktif sudah dinilai.",
                                          ft.Colors.GREEN), "Belum Dinilai")
        baris = [
            ft.Row([ft.Icon(ft.Icons.COMPUTER, size=18, color=t.MUTED),
                    ft.Text(r["kode"], size=13, weight=ft.FontWeight.W_600),
                    ft.Text(r["nama"], size=13, expand=True, no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS)],
                   vertical_alignment=ft.CrossAxisAlignment.CENTER)
            for r in belum[:MAKS_BELUM_DINILAI]
        ]
        if len(belum) > MAKS_BELUM_DINILAI:
            baris.append(ft.Text(f"+ {len(belum) - MAKS_BELUM_DINILAI} perangkat lainnya", size=12, color=t.MUTED))
        return ui.card(ft.Column(baris, spacing=10), "Belum Dinilai", f"{len(belum)} perangkat menunggu")

    # ------------------------------------------------------------ daftar
    def _ganti_halaman(self):
        self._render_daftar()
        self.page.update()

    def _render_daftar(self):
        halaman = self.pg.slice(self._rows)
        self.list_box.controls = [self._item(r) for r in halaman] or [
            ui.empty_state(ft.Icons.INVENTORY_2_OUTLINED, "Belum ada perangkat.")]
        self.pager_box.content = self.pg.build(compact=True) if self._rows else None

    def _item(self, r: dict) -> ft.Container:
        label, warna = scoring.rating(r["skor_bulan"])
        skor = f"{r['skor_bulan']:.1f}" if r["skor_bulan"] else "-"
        info = ft.Column(
            [ft.Text(r["kode"], size=14, weight=ft.FontWeight.W_600, color=t.TEXT),
             ft.Text(r["nama"], size=13, color=t.TEXT, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
             ft.Text(f"{r['kategori'] or '-'} • {r['lokasi'] or '-'}", size=12, color=t.MUTED)],
            spacing=2, expand=True)
        nilai = ft.Column([ft.Text(skor, size=22, weight=ft.FontWeight.BOLD, color=t.TEXT), ui.badge(label, warna)],
                          spacing=4, horizontal_alignment=ft.CrossAxisAlignment.END)
        return mc.item_card(ft.Row([info, nilai], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            on_click=lambda e, r=r: self._sheet_riwayat(r))

    def _sheet_riwayat(self, r: dict):
        hist = repo.history_per_device(r["id"])
        body = ft.Column(spacing=14, tight=True)
        pager_box = ft.Container()
        pg = Pagination(lambda: render())

        def render(update: bool = True):
            halaman = pg.slice(hist)
            body.controls = [
                ui.score_bar(scoring.nama_periode(h["periode"]), h["rata"], scoring.rating(h["rata"])[1],
                             label_width=104) for h in halaman
            ] or [ft.Text("Belum ada penilaian untuk perangkat ini.", color=t.MUTED)]
            pager_box.content = pg.build(compact=True) if hist else None
            if update:
                self.page.update()

        render(update=False)
        mc.show_sheet(self.page, f"Riwayat • {r['kode']}",
                      ft.Column([ft.Text(r["nama"], color=t.MUTED), body, pager_box], spacing=14, tight=True))
