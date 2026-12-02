"""Akses data pengguna."""
import database as db

DuplicateError = db.IntegrityError   # username sudah dipakai

_SEL = "SELECT u.*, r.nama AS role_nama FROM users u JOIN roles r ON r.id = u.role_id"
_CARI = "(u.username ILIKE %s OR u.nama_lengkap ILIKE %s OR r.nama ILIKE %s)"


def _pola(keyword: str) -> tuple:
    k = f"%{keyword.strip()}%"
    return (k, k, k)


def count_all() -> int:
    return db.fetch_one("SELECT COUNT(*) AS n FROM users")["n"]


def count(keyword: str = "") -> int:
    return db.fetch_one(
        f"SELECT COUNT(*) AS n FROM users u JOIN roles r ON r.id = u.role_id WHERE {_CARI}", _pola(keyword))["n"]


def list_page(keyword: str, limit: int, offset: int) -> list[dict]:
    return db.fetch_all(f"{_SEL} WHERE {_CARI} ORDER BY lower(u.username) LIMIT %s OFFSET %s",
                        _pola(keyword) + (limit, offset))


def get(user_id: int) -> dict | None:
    return db.fetch_one(f"{_SEL} WHERE u.id = %s", (user_id,))


def get_by_username(username: str) -> dict | None:
    return db.fetch_one(f"{_SEL} WHERE lower(u.username) = lower(%s)", (username,))


def create(username: str, nama_lengkap: str, role_id: int, password_hash: str,
           wajib_ganti: bool = True) -> int:
    return db.execute(
        """INSERT INTO users (username, nama_lengkap, role_id, password_hash, wajib_ganti_password)
           VALUES (%s,%s,%s,%s,%s) RETURNING id""",
        (username, nama_lengkap, role_id, password_hash, wajib_ganti))


def update(user_id: int, nama_lengkap: str, role_id: int, aktif: bool) -> None:
    db.execute("UPDATE users SET nama_lengkap=%s, role_id=%s, aktif=%s WHERE id=%s",
               (nama_lengkap, role_id, aktif, user_id))


def set_password(user_id: int, password_hash: str, wajib_ganti: bool) -> None:
    db.execute("""UPDATE users SET password_hash=%s, wajib_ganti_password=%s, gagal_login=0, terkunci_sampai=NULL
                  WHERE id=%s""", (password_hash, wajib_ganti, user_id))


def catat_gagal(user_id: int, maks: int, menit: int):
    """Tambah hitungan gagal; kunci akun jika mencapai batas. Kembalikan waktu kunci (atau None)."""
    row = db.fetch_one(
        """UPDATE users SET
              terkunci_sampai = CASE WHEN gagal_login + 1 >= %s THEN now() + make_interval(mins => %s)
                                     ELSE terkunci_sampai END,
              gagal_login     = CASE WHEN gagal_login + 1 >= %s THEN 0 ELSE gagal_login + 1 END
           WHERE id = %s RETURNING terkunci_sampai""",
        (maks, menit, maks, user_id))
    return row["terkunci_sampai"] if row else None


def catat_sukses(user_id: int) -> None:
    db.execute("UPDATE users SET gagal_login=0, terkunci_sampai=NULL, terakhir_login=now() WHERE id=%s", (user_id,))


def buka_kunci(user_id: int) -> None:
    db.execute("UPDATE users SET gagal_login=0, terkunci_sampai=NULL WHERE id=%s", (user_id,))


def set_hash(user_id: int, password_hash: str) -> None:
    db.execute("UPDATE users SET password_hash=%s WHERE id=%s", (password_hash, user_id))


def count_admin_aktif(admin_role_id: int, kecuali_user_id: int | None = None) -> int:
    return db.fetch_one(
        "SELECT COUNT(*) AS n FROM users WHERE role_id=%s AND aktif AND id <> COALESCE(%s, -1)",
        (admin_role_id, kecuali_user_id))["n"]
