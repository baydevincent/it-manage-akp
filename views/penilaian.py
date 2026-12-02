"""Halaman Form Penilaian. Kriteria mengikuti kategori perangkat yang dipilih."""
from datetime import date

import flet as ft

import config
from repositories import assessments as repo
from repositories import devices as device_repo
from services import forms, scoring
from ui import components as ui
from ui import theme as t
from ui.pagination import Pagination
from views.base import BaseView

W600 = ft.FontWeight.W_600


class PenilaianView(BaseView):
    key = "penilaian"
    label = "Penilaian"
    icon = ft.Icons.FACT_CHECK_OUTLINED
    selected_icon = ft.Icons.FACT_CHECK
    izin = "assessment.create"

    def __init__(self, app):
        super().__init__(app)
        self.pg = Pagination(self._ganti_halaman_riwayat)

    def build(self) -> ft.Control:
        self.devices = {str(d["id"]): d for d in device_repo.list_penilaian()}
        if not self.devices:
            return ft.Column([
                ui.page_header("Form Penilaian"),
                ui.card(ui.empty_state(ft.Icons.INVENTORY_2_OUTLINED,
                                       "Belum ada perangkat aktif.\nTambahkan dulu di menu Inventory.")),
            ])

        
        self.dd_dev = ui.select(
            "Perangkat", on_select=self._ganti_perangkat, expand=True,
            hint_text="Ketik kode atau nama perangkat...", leading_icon=ft.Icons.SEARCH,
            editable=True, enable_filter=True, enable_search=True, menu_height=350,
            options=[ft.dropdown.Option(key=k, text=f"{d['kode']} - {d['nama']} ({d['kategori']})")
                     for k, d in self.devices.items()],
        )
        self.tanggal = ui.field("Tanggal (YYYY-MM-DD)", value=date.today().isoformat(), width=210)
        self.penilai = ui.field("Paraf pelaksana", value=self.app.session.nama, read_only=True, expand=True)   # otomatis dari akun yang login
        self.tindakan = ui.field("Tindakan yang dilakukan", multiline=True, min_lines=2, max_lines=4, expand=True)
        self.perlu = ui.select("Perlu perbaikan?", ["TIDAK", "YA"], "TIDAK", width=210)
        self.keterangan = ui.field("Keterangan (kondisi singkat perangkat)", multiline=True, min_lines=2, max_lines=4,
                                   expand=True)

        self.sliders: dict[str, ft.Slider] = {}
        self.nilai_txt: dict[str, ft.Container] = {}
        self.kriteria_box = ft.Column(
            [ft.Text("Pilih perangkat terlebih dahulu untuk menampilkan kriteria penilaian.",
                     italic=True, color=t.MUTED)], spacing=6)

        # panel ringkasan skor (kanan)
        self.skor_angka = ft.Text("-", size=56, weight=ft.FontWeight.BOLD, color=t.MUTED)
        self.skor_badge = ft.Container(ui.badge("Belum dinilai", ft.Colors.GREY))
        self.skor_bar = ft.ProgressBar(value=0, bar_height=8, border_radius=4, color=ft.Colors.GREY)
        self.riwayat_box = ft.Column(spacing=14)
        self.pager_box = ft.Container()
        self._isi_riwayat()

        kiri = ft.Column(
            [
                ui.card(
                    ft.Column([
                        ft.Row([self.dd_dev, self.tanggal], spacing=12),
                        ft.Row([self.penilai], spacing=12),
                    ], spacing=14),
                    "Data Pemeriksaan", "Perangkat yang diperiksa dan pelaksananya",
                ),
                ui.card(
                    ft.Column([
                        ft.Text(f"Skala {config.SKALA_MIN} (parah) sampai {config.SKALA_MAX} (sangat baik)",
                                size=12, color=t.MUTED),
                        self.kriteria_box,
                    ], spacing=10),
                    "Skor Perawatan",
                ),
                ui.card(
                    ft.Column([ft.Row([self.tindakan]), ft.Row([self.perlu]), ft.Row([self.keterangan])], spacing=14),
                    "Tindakan & Keterangan",
                ),
                ft.Row([ft.Button(content="Simpan Penilaian", icon=ft.Icons.SAVE, height=48,
                                  on_click=self._simpan)], alignment=ft.MainAxisAlignment.END),
            ],
            spacing=t.GAP,
        )
        kanan = ft.Column(
            [
                ui.card(
                    ft.Column([self.skor_angka, ft.Text("dari 5", size=12, color=t.MUTED),
                               self.skor_bar, self.skor_badge],
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
                    "Skor Rata-rata",
                ),
                ui.card(ft.Column([self.riwayat_box, self.pager_box], spacing=12), "Riwayat Penilaian"),
            ],
            spacing=t.GAP,
        )

        return ft.Column(
            [
                ui.page_header("Form Penilaian", "Isi hasil pemeriksaan perangkat IT"),
                ft.ResponsiveRow(
                    [ft.Container(kiri, col={"xs": 12, "lg": 8}), ft.Container(kanan, col={"xs": 12, "lg": 4})],
                    spacing=t.GAP, run_spacing=t.GAP, vertical_alignment=ft.CrossAxisAlignment.START,
                ),
            ],
            scroll=ft.ScrollMode.AUTO, spacing=t.GAP, expand=True,
        )

    # --------------------------------------------------------- kriteria dinamis
    def _ganti_perangkat(self, e):
        dev = self.devices[self.dd_dev.value]
        mid = (config.SKALA_MIN + config.SKALA_MAX) // 2
        self.sliders, self.nilai_txt = {}, {}
        baris = []
        for key, label in forms.get_kriteria(dev["kategori"]):
            s = ft.Slider(min=config.SKALA_MIN, max=config.SKALA_MAX,
                          divisions=config.SKALA_MAX - config.SKALA_MIN,
                          value=mid, expand=True, on_change=self._hitung)
            chip = ft.Container(ft.Text(str(mid), weight=ft.FontWeight.BOLD, color=t.PRIMARY),
                                width=34, height=34, border_radius=17, alignment=ft.Alignment.CENTER,
                                bgcolor=ft.Colors.with_opacity(0.12, t.PRIMARY))
            self.sliders[key], self.nilai_txt[key] = s, chip
            baris.append(ft.Row([ft.Text(label, width=190, size=14), s, chip],
                                vertical_alignment=ft.CrossAxisAlignment.CENTER))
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
            ft.Row(
                [
                    ft.Column([ft.Text(f"{r['kode']} • {r['nama']}", size=13, weight=W600),
                               ft.Text(f"{ui.format_tanggal(r['tanggal'])} • {r['penilai'] or '-'}",
                                       size=11, color=t.MUTED)],
                              spacing=0, expand=True),
                    ui.badge(f"{r['skor']:.1f}", scoring.rating(r["skor"])[1]),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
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
        self.pg.reset()   # penilaian terbaru tampil di halaman pertama
        self.reload()
        self.app.toast(f"Penilaian tersimpan (skor {skor:.1f})")