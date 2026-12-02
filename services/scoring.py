"""Logika bisnis penilaian (murni Python, tanpa UI & database sehingga mudah dites)."""
from datetime import date

import config


def hitung_skor(nilai: dict[str, int]) -> float:
    return sum(nilai.values()) / len(nilai)


def rating(skor: float | None) -> tuple[str, str]:
    """Kembalikan (label, warna) dari skor."""
    if skor is None:
        return config.BELUM_DINILAI
    for batas, label, warna in config.RATING_LEVELS:
        if skor >= batas:
            return label, warna
    return config.RATING_LEVELS[-1][1:]


BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]


def nama_periode(periode: str) -> str:
    """'2026-11' -> 'November 2026'."""
    y, m = periode.split("-")
    return f"{BULAN[int(m) - 1]} {y}"


def daftar_periode(n: int | None = None) -> list[str]:
    """n bulan terakhir (YYYY-MM), terbaru di atas."""
    n = n or config.JUMLAH_PERIODE
    y, m = date.today().year, date.today().month
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return out


def ringkasan_dashboard(rows: list[dict]) -> dict:
    """Hitung angka kartu dashboard dari hasil summary_per_device."""
    sudah = [r for r in rows if r["jml_cek"]]
    return {
        "total": len(rows),
        "sudah": len(sudah),
        "belum": len(rows) - len(sudah),
        "rata": sum(r["skor_bulan"] for r in sudah) / len(sudah) if sudah else None,
        "perlu_perbaikan": len([r for r in sudah if r["skor_bulan"] < config.BATAS_PERLU_PERBAIKAN]),
    }
