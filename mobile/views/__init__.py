"""Registry halaman mobile (urutan = urutan menu bawah; sub-halaman memakai in_nav = False)."""
from mobile.views.dashboard import MobileDashboardView
from mobile.views.inventory import MobileInventoryView
from mobile.views.laporan import MobileLaporanView
from mobile.views.penilaian import MobilePenilaianView
from mobile.views.pengguna import MobilePenggunaView
from mobile.views.profil import MobileProfilView

VIEWS = [MobileDashboardView, MobileInventoryView, MobilePenilaianView, MobileLaporanView,
         MobileProfilView, MobilePenggunaView]
