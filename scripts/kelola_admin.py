"""Skrip pengelolaan akun admin, dijalankan di server (bukan lewat aplikasi).

    python scripts/kelola_admin.py buat     # buat admin pertama
    python scripts/kelola_admin.py reset    # atur ulang password (mis. admin lupa password)
"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
from services import auth  # noqa: E402


def _baca_password() -> str:
    while True:
        p1 = getpass.getpass("Password: ")
        if p1 == getpass.getpass("Ulangi password: "):
            return p1
        print("Password tidak sama, coba lagi.")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("buat", "reset"):
        sys.exit(__doc__)
    database.init_db()
    auth.seed()
    if sys.argv[1] == "buat":
        username = input("Username admin: ").strip()
        nama = input("Nama lengkap: ").strip()
        galat = auth.buat_admin(username, nama, _baca_password())
    else:
        username = input("Username yang direset: ").strip()
        galat = auth.atur_ulang_password(username, _baca_password())
    if galat:
        sys.exit(f"Gagal: {galat}")
    print("Berhasil.")
    database.close_pool()


if __name__ == "__main__":
    main()
