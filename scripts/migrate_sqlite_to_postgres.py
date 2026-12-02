"""Pindahkan data dari versi SQLite lama ke PostgreSQL.

Pemakaian (dari folder penilaian_it):
    python scripts/migrate_sqlite_to_postgres.py penilaian_it.db

Aman dijalankan pada database PostgreSQL yang masih kosong. Data yang sudah ada
dengan id yang sama dilewati (ON CONFLICT DO NOTHING).
"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database as db  # noqa: E402


def kolom(conn, tabel):
    return {r[1] for r in conn.execute(f"PRAGMA table_info({tabel})")}


def main(path_sqlite: str):
    src = sqlite3.connect(path_sqlite)
    src.row_factory = sqlite3.Row
    db.init_db()

    devices = [dict(r) for r in src.execute("SELECT * FROM devices")]
    kolom_a = kolom(src, "assessments")
    assess = [dict(r) for r in src.execute("SELECT * FROM assessments")]
    try:
        scores = [dict(r) for r in src.execute("SELECT * FROM assessment_scores")]
    except sqlite3.OperationalError:   # versi pertama belum punya tabel ini
        scores = []

    with db.transaction() as c:
        for d in devices:
            c.execute(
                """INSERT INTO devices (id, kode, nama, kategori, lokasi, pic, status, tanggal_instalasi)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (d["id"], d["kode"], d["nama"], d.get("kategori"), d.get("lokasi"), d.get("pic"),
                 d.get("status") or "Aktif", d.get("tanggal_instalasi") or None),
            )
        for a in assess:
            c.execute(
                """INSERT INTO assessments
                   (id, device_id, periode, tanggal, skor, penilai, catatan, tindakan, perlu_perbaikan)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (a["id"], a["device_id"], a["periode"], a["tanggal"], a["skor"], a.get("penilai"),
                 a.get("catatan"), a.get("tindakan") if "tindakan" in kolom_a else None,
                 bool(a.get("perlu_perbaikan") or 0)),
            )
        for s in scores:
            c.execute(
                """INSERT INTO assessment_scores (assessment_id, kriteria, nilai)
                   VALUES (%s,%s,%s) ON CONFLICT DO NOTHING""",
                (s["assessment_id"], s["kriteria"], s["nilai"]),
            )
        # sinkronkan counter id supaya insert berikutnya tidak bentrok
        for tabel in ("devices", "assessments"):
            c.execute(
                f"""SELECT setval(pg_get_serial_sequence('{tabel}', 'id'),
                                  COALESCE((SELECT MAX(id) FROM {tabel}), 1), true)"""
            )

    print(f"Selesai: {len(devices)} perangkat, {len(assess)} penilaian, {len(scores)} nilai kriteria.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
