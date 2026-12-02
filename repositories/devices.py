"""Akses data tabel devices (master inventory)."""
from datetime import date

import database as db

DuplicateError = db.IntegrityError   # dilempar saat kode aset sudah dipakai

_CARI = "(kode ILIKE %s OR nama ILIKE %s OR lokasi ILIKE %s)"


def _tgl(v) -> date | None:
    """Terima date / 'YYYY-MM-DD' / kosong."""
    if not v:
        return None
    return v if isinstance(v, date) else date.fromisoformat(v)


def _pola(keyword: str) -> tuple:
    k = f"%{keyword.strip()}%"
    return (k, k, k)


def list_all(keyword: str = "") -> list[dict]:
    return db.fetch_all(f"SELECT * FROM devices WHERE {_CARI} ORDER BY kode", _pola(keyword))


def count(keyword: str = "") -> int:
    return db.fetch_one(f"SELECT COUNT(*) AS n FROM devices WHERE {_CARI}", _pola(keyword))["n"]


def list_page(keyword: str, limit: int, offset: int) -> list[dict]:
    """Satu halaman data (untuk pagination)."""
    return db.fetch_all(
        f"SELECT * FROM devices WHERE {_CARI} ORDER BY kode LIMIT %s OFFSET %s",
        _pola(keyword) + (limit, offset),
    )


def count_per_kategori() -> dict[str, int]:
    """Jumlah perangkat tiap kategori. Kategori tanpa perangkat tidak muncul."""
    rows = db.fetch_all(
        """SELECT COALESCE(NULLIF(kategori, ''), 'Lainnya') AS kategori, COUNT(*) AS n
           FROM devices GROUP BY 1 HAVING COUNT(*) > 0"""
    )
    return {r["kategori"]: r["n"] for r in rows}


def list_active() -> list[dict]:
    return db.fetch_all(
        "SELECT id, kode, nama, kategori FROM devices WHERE status <> 'Nonaktif' ORDER BY kode"
    )

def list_penilaian() -> list[dict]:
    return db.fetch_all(
        """SELECT id, kode, nama, kategori FROM devices
           WHERE status <> 'Nonaktif' and kategori in ('PC', 'CCTV', 'PRINTER') ORDER BY kode"""
    )


def get(device_id: int) -> dict | None:
    return db.fetch_one("SELECT * FROM devices WHERE id = %s", (device_id,))


def create(data: dict) -> int:
    return db.execute(
        """INSERT INTO devices (kode, nama, kategori, lokasi, pic, status, tanggal_instalasi)
           VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
        (data["kode"], data["nama"], data["kategori"], data["lokasi"], data["pic"], data["status"],
         _tgl(data.get("tanggal_instalasi"))),
    )


def update(device_id: int, data: dict) -> None:
    db.execute(
        """UPDATE devices SET kode=%s, nama=%s, kategori=%s, lokasi=%s, pic=%s, status=%s,
                  tanggal_instalasi=%s WHERE id=%s""",
        (data["kode"], data["nama"], data["kategori"], data["lokasi"], data["pic"], data["status"],
         _tgl(data.get("tanggal_instalasi")), device_id),
    )


def delete(device_id: int) -> None:
    db.execute("DELETE FROM devices WHERE id = %s", (device_id,))  # assessments ikut terhapus (CASCADE)
