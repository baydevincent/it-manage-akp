"""Katalog izin (permission) dan peran bawaan. Izin granular: menambah fitur baru = menambah satu baris di KATALOG."""

ADMIN_ROLE = "Admin"   # selalu memiliki semua izin & tidak bisa dihapus/dikurangi

# (kode, label, kelompok)
KATALOG: list[tuple[str, str, str]] = [
    ("dashboard.view", "Melihat Dashboard", "Dashboard"),
    ("inventory.view", "Melihat daftar perangkat", "Inventory"),
    ("inventory.manage", "Menambah & mengubah perangkat", "Inventory"),
    ("inventory.delete", "Menghapus perangkat", "Inventory"),
    ("assessment.create", "Membuat penilaian perangkat", "Penilaian"),
    ("report.export", "Mengekspor laporan", "Laporan"),
    ("user.manage", "Mengelola pengguna", "Administrasi"),
    ("role.manage", "Mengelola peran & hak akses", "Administrasi"),
]
SEMUA_IZIN: frozenset[str] = frozenset(k for k, _, _ in KATALOG)

# Peran bawaan: (nama, deskripsi, izin). Admin ditangani khusus (semua izin).
PERAN_BAWAAN: list[tuple[str, str, set[str]]] = [
    (ADMIN_ROLE, "Akses penuh, termasuk pengelolaan pengguna dan peran", set(SEMUA_IZIN)),
    ("Supervisor IT", "Mengelola inventory, membuat penilaian, dan melihat semua laporan",
     {"dashboard.view", "inventory.view", "inventory.manage", "assessment.create", "report.export"}),
    ("Teknisi", "Melakukan pemeriksaan di lapangan dan mengisi penilaian",
     {"dashboard.view", "inventory.view", "assessment.create", "report.export"}),
    ("Viewer", "Hanya melihat dashboard, daftar perangkat, dan laporan",
     {"dashboard.view", "inventory.view", "report.export"}),
]
