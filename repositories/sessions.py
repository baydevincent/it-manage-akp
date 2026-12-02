"""Sesi login (token disimpan sebagai hash, bukan token aslinya)."""
import database as db


def create(user_id: int, token_hash: str, idle_jam: int, maks_hari: int, login_sebelumnya=None) -> None:
    db.execute(
        """INSERT INTO sessions (user_id, token_hash, kedaluwarsa, login_sebelumnya)
           VALUES (%s, %s, LEAST(now() + make_interval(hours => %s), now() + make_interval(days => %s)), %s)""",
        (user_id, token_hash, idle_jam, maks_hari, login_sebelumnya))


def touch(token_hash: str, idle_jam: int, maks_hari: int) -> dict | None:
    """Perpanjang sesi yang masih berlaku (sliding, dibatasi umur maksimum).
    Kembalikan {'user_id', 'login_sebelumnya'} atau None jika sesi tidak berlaku."""
    return db.fetch_one(
        """UPDATE sessions SET terakhir_aktif = now(),
               kedaluwarsa = LEAST(now() + make_interval(hours => %s), dibuat + make_interval(days => %s))
           WHERE token_hash = %s AND kedaluwarsa > now() RETURNING user_id, login_sebelumnya""",
        (idle_jam, maks_hari, token_hash))


def delete(token_hash: str) -> None:
    db.execute("DELETE FROM sessions WHERE token_hash = %s", (token_hash,))


def delete_user(user_id: int) -> None:
    db.execute("DELETE FROM sessions WHERE user_id = %s", (user_id,))


def delete_user_kecuali(user_id: int, token_hash: str | None) -> None:
    db.execute("DELETE FROM sessions WHERE user_id = %s AND token_hash <> COALESCE(%s, '')", (user_id, token_hash))


def purge_kedaluwarsa() -> None:
    db.execute("DELETE FROM sessions WHERE kedaluwarsa <= now()")
