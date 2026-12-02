"""Akses data peran (roles) dan izin per peran."""
import database as db

DuplicateError = db.IntegrityError


def list_all() -> list[dict]:
    return db.fetch_all(
        """SELECT r.*, (SELECT COUNT(*) FROM users u WHERE u.role_id = r.id) AS jumlah_user
           FROM roles r ORDER BY r.sistem DESC, r.id""")


def get(role_id: int) -> dict | None:
    return db.fetch_one("SELECT * FROM roles WHERE id = %s", (role_id,))


def get_by_nama(nama: str) -> dict | None:
    return db.fetch_one("SELECT * FROM roles WHERE nama = %s", (nama,))


def create(nama: str, deskripsi: str = "", sistem: bool = False) -> int:
    return db.execute("INSERT INTO roles (nama, deskripsi, sistem) VALUES (%s,%s,%s) RETURNING id",
                      (nama, deskripsi, sistem))


def update_info(role_id: int, nama: str, deskripsi: str) -> None:
    db.execute("UPDATE roles SET nama=%s, deskripsi=%s WHERE id=%s", (nama, deskripsi, role_id))


def delete(role_id: int) -> None:
    db.execute("DELETE FROM roles WHERE id = %s AND sistem = FALSE", (role_id,))


def permissions(role_id: int) -> set[str]:
    rows = db.fetch_all("SELECT permission FROM role_permissions WHERE role_id = %s", (role_id,))
    return {r["permission"] for r in rows}


def set_permissions(role_id: int, perms: set[str] | list[str]) -> None:
    with db.transaction() as c:
        c.execute("DELETE FROM role_permissions WHERE role_id = %s", (role_id,))
        with c.cursor() as cur:
            cur.executemany("INSERT INTO role_permissions (role_id, permission) VALUES (%s,%s)",
                            [(role_id, p) for p in sorted(set(perms))])
