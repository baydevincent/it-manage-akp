"""
Registry halaman desktop/web. Untuk menambah modul baru:
  1. buat views/nama_modul.py berisi turunan BaseView (isi `izin` jika perlu pembatasan akses)
  2. import dan tambahkan ke daftar VIEWS di bawah (urutan = urutan menu)
"""
from views.dashboard import DashboardView
from views.inventory import InventoryView
from views.laporan import LaporanView
from views.pengguna import PenggunaView
from views.penilaian import PenilaianView
from views.peran import PeranView
from views.profil import ProfilView

VIEWS = [DashboardView, InventoryView, PenilaianView, LaporanView, PenggunaView, PeranView, ProfilView]
