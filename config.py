from pathlib import Path

import os

import flet as ft

BASE_DIR = Path(__file__).resolve().parent


def _load_env(path: Path) -> None:
    """Baca file .env"""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load_env(BASE_DIR / ".env")

APP_TITLE = "Penilaian Perangkat IT"
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/penilaian_it"
)
DB_POOL_MIN = 1
DB_POOL_MAX = 5
DB_CONNECT_TIMEOUT = 5   # detik
EXPORT_DIR = str(BASE_DIR / "exports")
LOGO_PATH = str(BASE_DIR / "assets" / "logo.png") 

#identitas form cetak
PERUSAHAAN = "PT ANEKA KENCANA PLASTINDO"
JUDUL_FORM = "RIWAYAT PERAWATAN DAN PEMELIHARAAN PERANGKAT IT"
PEMBUAT_FORM = "Spv. IT PT ANEKA KENCANA PLASTINDO"
BARIS_FORM_MIN = 13   # jumlah baris minimal pada form cetak (sisanya dikosongkan untuk isi manual)

# profil form per kategori
# Setiap kategori perangkat punya kriteria & judul/nomor dokumen sendiri.
# Untuk kategori baru: tambahkan satu entri di FORM_PROFILES (key = nama kategori).
FORM_PROFILES = {
    "PC": {
        "judul": "KOMPUTER",
        "dok_no": "FRM.IT.01.05.Rev.00",
        "kriteria": [
            ("mouse", "Mouse"),
            ("keyboard", "Keyboard"),
            ("monitor", "Monitor"),
            ("av", "AV"),
            ("update_os", "Update OS"),
            ("koneksi", "Kualitas Koneksi"),
            ("responsif", "Responsif"),
        ],
    },
}

# Dipakai oleh kategori yang belum punya profil sendiri
DEFAULT_PROFILE = {
    "judul": "PERANGKAT IT",
    "dok_no": "",
    "kriteria": [
        ("fisik", "Kondisi Fisik"),
        ("performa", "Performa"),
        ("keamanan", "Keamanan"),
        ("konektivitas", "Konektivitas"),
        ("perawatan", "Kebersihan & Perawatan"),
    ],
}

SKALA_MIN = 1   # 1 = parah
SKALA_MAX = 5   # 5 = sangat baik

KATEGORI = ["PC", "Laptop", "Server", "Printer", "Switch/Router", "Access Point", "CCTV", "Lainnya"]
STATUS_PERANGKAT = ["Aktif", "Perbaikan", "Nonaktif"]

# Level rating dashboard, urut dari batas tertinggi: (batas_minimal, label, warna)
RATING_LEVELS = [
    (4.5, "Sangat Baik", ft.Colors.GREEN),
    (3.5, "Baik", ft.Colors.LIGHT_GREEN),
    (2.5, "Cukup", ft.Colors.ORANGE),
    (0.0, "Perlu Perbaikan", ft.Colors.RED),
]
BELUM_DINILAI = ("Belum dinilai", ft.Colors.GREY)
BATAS_PERLU_PERBAIKAN = 2.5

# tampilan desktop / web / mobile
# LAYOUT: "auto" (otomatis), "desktop", atau "mobile" (paksa). Atur lewat variabel lingkungan LAYOUT atau .env
LAYOUT = os.environ.get("LAYOUT", "auto").lower()
MOBILE_BREAKPOINT = 700            # lebar (px) di bawah ini dianggap tampilan mobile (mode auto)
DESKTOP_WINDOW = (1280, 800)       # ukuran awal jendela desktop
MIN_WINDOW = (360, 560)            # jendela boleh dikecilkan sampai ukuran ponsel

# ----------------------------------------------------------- keamanan & login
PASSWORD_MIN = 8            # panjang minimal password
LOGIN_MAX_GAGAL = 5         # percobaan gagal berturut-turut sebelum akun dikunci sementara
LOGIN_KUNCI_MENIT = 15      # lama akun terkunci
SESI_IDLE_JAM = 12          # sesi berakhir jika tidak aktif selama ini
SESI_MAKS_HARI = 7          # umur maksimum sesi walau terus aktif (setelah itu wajib login ulang)
TOKEN_KEY = "auth_token"    # nama penyimpanan token sesi di browser/perangkat

# ----------------------------------------------------------- server (mode web untuk ponsel)
SERVER_HOST = os.environ.get("SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.environ.get("SERVER_PORT", "8550"))

PAGE_SIZE = 10   # maksimal baris data per halaman pada semua daftar

# Ikon kartu jumlah perangkat per kategori (kategori lain memakai DEVICES_OTHER)
KATEGORI_ICON = {
    "PC": ft.Icons.COMPUTER,
    "Laptop": ft.Icons.LAPTOP,
    "Server": ft.Icons.DNS,
    "Printer": ft.Icons.PRINT,
    "Switch/Router": ft.Icons.ROUTER,
    "Access Point": ft.Icons.WIFI,
    "CCTV": ft.Icons.VIDEOCAM,
}

JUMLAH_PERIODE = 12   # berapa bulan terakhir di filter dashboard
