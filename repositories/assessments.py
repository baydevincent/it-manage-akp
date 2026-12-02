"""Akses data penilaian & agregasinya untuk dashboard."""
from datetime import date

import database as db


def create(device_id: int, tanggal: str, skor: float, nilai: dict[str, int],
           penilai: str = "", tindakan: str = "", perlu_perbaikan: bool = False,
           keterangan: str = "", created_by: int | None = None) -> int:
    """tanggal: 'YYYY-MM-DD'. Periode (YYYY-MM) diturunkan dari tanggal."""
    with db.transaction() as c:
        aid = c.execute(
            """INSERT INTO assessments
               (device_id, periode, tanggal, skor, penilai, catatan, tindakan, perlu_perbaikan, created_by)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (device_id, tanggal[:7], date.fromisoformat(tanggal), skor, penilai, keterangan,
             tindakan, bool(perlu_perbaikan), created_by),
        ).fetchone()["id"]
        with c.cursor() as cur:
            cur.executemany(
                "INSERT INTO assessment_scores (assessment_id, kriteria, nilai) VALUES (%s,%s,%s)",
                [(aid, k, v) for k, v in nilai.items()],
            )
        return aid


def count() -> int:
    return db.fetch_one("SELECT COUNT(*) AS n FROM assessments")["n"]


def latest(limit: int = 10, offset: int = 0) -> list[dict]:
    """Penilaian terbaru lebih dulu; limit/offset untuk pagination."""
    return db.fetch_all(
        """SELECT a.id, a.tanggal, a.periode, a.skor, a.penilai, d.kode, d.nama
           FROM assessments a JOIN devices d ON d.id = a.device_id
           ORDER BY a.id DESC LIMIT %s OFFSET %s""",
        (limit, offset),
    )


def summary_per_device(periode: str) -> list[dict]:
    """Rata-rata skor tiap perangkat pada satu periode + rata-rata keseluruhan."""
    return db.fetch_all(
        """SELECT d.id, d.kode, d.nama, d.kategori, d.lokasi, d.status,
                  (SELECT AVG(skor) FROM assessments a WHERE a.device_id = d.id AND a.periode = %s) AS skor_bulan,
                  (SELECT COUNT(*)  FROM assessments a WHERE a.device_id = d.id AND a.periode = %s) AS jml_cek,
                  (SELECT AVG(skor) FROM assessments a WHERE a.device_id = d.id) AS skor_all
           FROM devices d ORDER BY d.kode""",
        (periode, periode),
    )


def summary_per_kategori(periode: str) -> list[dict]:
    return db.fetch_all(
        """SELECT d.kategori AS kategori, AVG(a.skor) AS rata
           FROM assessments a JOIN devices d ON d.id = a.device_id
           WHERE a.periode = %s GROUP BY d.kategori ORDER BY rata DESC""",
        (periode,),
    )


def history_per_device(device_id: int) -> list[dict]:
    return db.fetch_all(
        """SELECT periode, AVG(skor) AS rata, COUNT(*) AS n
           FROM assessments WHERE device_id = %s GROUP BY periode ORDER BY periode DESC""",
        (device_id,),
    )


def for_device_year(device_id: int, tahun: int) -> list[dict]:
    """Semua penilaian satu perangkat dalam satu tahun (untuk form cetak), urut tanggal."""
    rows = db.fetch_all(
        """SELECT id, tanggal, skor, penilai, tindakan, perlu_perbaikan, catatan AS keterangan
           FROM assessments WHERE device_id = %s AND substr(periode, 1, 4) = %s
           ORDER BY tanggal, id""",
        (device_id, str(tahun)),
    )
    for r in rows:
        r["nilai"] = {
            s["kriteria"]: s["nilai"]
            for s in db.fetch_all(
                "SELECT kriteria, nilai FROM assessment_scores WHERE assessment_id = %s", (r["id"],))
        }
    return rows


def years_available() -> list[int]:
    rows = db.fetch_all(
        "SELECT DISTINCT substr(periode, 1, 4) AS y FROM assessments ORDER BY y DESC")
    return [int(r["y"]) for r in rows]
