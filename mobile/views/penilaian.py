"""Form penilaian versi mobile: satu kolom, slider lebar, skor langsung terlihat."""
from datetime import date

import flet as ft

import config
from mobile import components as mc
from mobile.views.base import MobileView
from repositories import assessments as repo
from repositories import devices as device_repo
from services import forms, scoring
from ui import components as ui
from ui import theme as t
from ui.pagination import Pagination

W600 = ft.FontWeight.W_600


class MobilePenilaianView(MobileView):
    key = "penilaian"
    label = "Penilaian"
    title = "Form Penilaian"
    icon = ft.Icons.FACT_CHECK_OUTLINED
    selected_icon = ft.Icons.FACT_CHECK
    izin = "assessment.create"

    def __init__(self, app):
        super().__init__(app)
        self.pg = Pagination(self._ganti_halaman_riwayat)

    def build(self) -> ft.Control:
        self.devices = {str(d["id"]): d for d in device_repo.list_active()}
        if not self.devices:
            return ft.Column([ui.card(ui.empty_state(
                ft.Icons.INVENTORY_2_OUTLINED, "Belum ada perangkat aktif.\nTambahkan dulu di menu Inventory."))])

        self.dd_dev = ui.select(
            "Perangkat", on_select=self._ganti_perangkat, expand=True,
            hint_text="Ketik kode atau nama perangkat...", leading_icon=ft.Icons.SEARCH,
            editable=True, enable_filter=True, enable_search=True, menu_height=300,
            options=[ft.dropdown.Option(key=k, text=f"{d['kode']} - {d['nama']} ({d['kategori']})")
                     for k, d in self.devices.items()],
        )
        self.tanggal = ui.field("Tanggal (YYYY-MM-DD)", value=date.today().isoformat(), expand=True)
        self.penilai = ui.field("Paraf pelaksana", value=self.app.session.nama, read_only=True, expand=True)
        self.tindakan = ui.field("Tindakan yang dilakukan", multiline=True, min_lines=2, max_lines=4, expand=True)
        self.perlu = ui.select("Perlu perbaikan?", ["TIDAK", "YA"], "TIDAK", expand=True)
        self.keterangan = ui.field("Keterangan (kondisi singkat)", multiline=True, min_lines=2, max_lines=4,
                                   expand=True)

        self.sliders: dict[str, ft.Slider] = {}
        self.nilai_txt: dict[str, ft.Container] = {}
        self.kriteria_box = ft.Column(
            [ft.Text("Pilih perangkat untuk menampilkan kriteria.", italic=True, color=t.MUTED)], spacing=10)
        self.skor_angka = ft.Text("-", size=40, weight=ft.FontWeight.BOLD, color=t.MUTED)
        self.skor_badge = ft.Container(ui.badge("Belum dinilai", ft.Colors.GREY))
        self.skor_bar = ft.ProgressBar(value=0, bar_height=8, border_radius=4, color=ft.Colors.GREY, expand=True)
        self.riwayat_box = ft.Column(spacing=12)
        self.pager_box = ft.Container()
        self._isi_riwayat()

        ringkasan = ft.Row(
            [self.skor_angka,
             ft.Column([ft.Row([self.skor_bar]), self.skor_badge], spacing=6, expand=True)],
            spacing=16, vertical_alignment=ft.CrossAxisAlignment.CENTER)

        return ft.Column(
            [
                ui.card(ft.Column([ft.Row([self.dd_dev]), ft.Row([self.tanggal]), ft.Row([self.penilai])],
                                  spacing=12), "Data Pemeriksaan"),
                ui.card(ft.Column([ringkasan, ft.Text(
                    f"Skala {config.SKALA_MIN} (parah) sampai {config.SKALA_MAX} (sangat baik)",
                    size=12, color=t.MUTED), self.kriteria_box], spacing=14), "Skor Perawatan"),
                ui.card(ft.Column([ft.Row([self.tindakan]), ft.Row([self.perlu]), ft.Row([self.keterangan])],
                                  spacing=12), "Tindakan & Keterangan"),
                mc.tombol_penuh("Simpan Penilaian", ft.Icons.SAVE, self._simpan),
                ui.card(ft.Column([self.riwayat_box, self.pager_box], spacing=12), "Riwayat Penilaian"),
                ft.Container(height=8),
            ],
            scroll=ft.ScrollMode.AUTO, spacing=14, expand=True,
        )

    # --------------------------------------------------------- kriteria dinamis
    def _ganti_perangkat(self, e):
        dev = self.devices[self.dd_dev.value]
        mid = (config.SKALA_MIN + config.SKALA_MAX) // 2
        self.sliders, self.nilai_txt = {}, {}
        baris = []
        for key, label in forms.get_kriteria(dev["kategori"]):
            s = ft.Slider(min=config.SKALA_MIN, max=config.SKALA_MAX, divisions=config.SKALA_MAX - config.SKALA_MIN,
                          value=mid, expand=True, on_change=self._hitung)
            chip = ft.Container(ft.Text(str(mid), weight=ft.FontWeight.BOLD, color=t.PRIMARY),
                                width=32, height=32, border_radius=16, alignment=ft.Alignment.CENTER,
                                bgcolor=ft.Colors.with_opacity(0.12, t.PRIMARY))
            self.sliders[key], self.nilai_txt[key] = s, chip
            baris.append(ft.Column([ft.Row([ft.Text(label, size=14, expand=True), chip]), ft.Row([s])],
                                   spacing=0))
        self.kriteria_box.controls = baris
        self._update_skor()
        self.page.update()

    def _nilai(self) -> dict[str, int]:
        return {k: int(s.value) for k, s in self.sliders.items()}

    def _update_skor(self):
        if not self.sliders:
            return
        skor = scoring.hitung_skor(self._nilai())
        label, warna = scoring.rating(skor)
        self.skor_angka.value = f"{skor:.1f}"
        self.skor_angka.color = t.TEXT_SHADE.get(warna, warna)
        self.skor_bar.value = skor / config.SKALA_MAX
        self.skor_bar.color = warna
        self.skor_badge.content = ui.badge(label, warna)
        for k, s in self.sliders.items():
            self.nilai_txt[k].content.value = str(int(s.value))

    def _hitung(self, e):
        self._update_skor()
        self.page.update()

    # ------------------------------------------------------------ riwayat & simpan
    def _ganti_halaman_riwayat(self):
        self._isi_riwayat()
        self.page.update()

    def _isi_riwayat(self):
        self.pg.set_total(repo.count())
        data = repo.latest(self.pg.page_size, self.pg.offset)
        if not data:
            self.riwayat_box.controls = [ui.empty_state(ft.Icons.HISTORY, "Belum ada penilaian.")]
            self.pager_box.content = None
            return
        self.riwayat_box.controls = [
            ft.Row([
                ft.Column([ft.Text(f"{r['kode']} • {r['nama']}", size=13, weight=W600, no_wrap=True,
                                   overflow=ft.TextOverflow.ELLIPSIS),
                           ft.Text(f"{ui.format_tanggal(r['tanggal'])} • {r['penilai'] or '-'}",
                                   size=11, color=t.MUTED)], spacing=0, expand=True),
                ui.badge(f"{r['skor']:.1f}", scoring.rating(r["skor"])[1]),
            ], vertical_alignment=ft.CrossAxisAlignment.CENTER)
            for r in data
        ]
        self.pager_box.content = self.pg.build(compact=True)

    def _simpan(self, e):
        if not self.app.guard("assessment.create"):
            return
        if not self.dd_dev.value or not self.sliders:
            self.app.toast("Pilih perangkat terlebih dahulu")
            return
        try:
            tgl = date.fromisoformat((self.tanggal.value or "").strip()).isoformat()
        except ValueError:
            self.app.toast("Format tanggal harus YYYY-MM-DD, contoh 2026-11-26")
            return
        nilai = self._nilai()
        skor = scoring.hitung_skor(nilai)
        repo.create(int(self.dd_dev.value), tgl, skor, nilai,
                    penilai=self.app.session.nama, created_by=self.app.session.id, tindakan=self.tindakan.value or "",
                    perlu_perbaikan=self.perlu.value == "YA", keterangan=self.keterangan.value or "")
        self.pg.reset()
        self.reload()
        self.app.toast(f"Penilaian tersimpan (skor {skor:.1f})")
