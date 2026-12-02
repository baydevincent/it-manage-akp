"""Autentikasi & otorisasi (tanpa UI). Semua aturan keamanan ada di sini agar mudah dites.

- Password disimpan sebagai hash Argon2id (parameter di atas minimum rekomendasi OWASP).
- Token sesi acak; yang disimpan di database hanya hash-nya.
- Akun dikunci sementara setelah beberapa kali gagal login.
- Aksi administrasi dicek izinnya di sini (bukan hanya menyembunyikan menu).
"""
import hashlib
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

import config
from repositories import roles as roles_repo
from repositories import sessions as sessions_repo
from repositories import users as users_repo
from services import permissions as perm

_hasher = PasswordHasher(time_cost=3, memory_cost=64 * 1024, parallelism=4)   # ~64 MiB, 3 iterasi
_DUMMY_HASH = _hasher.hash("password-tiruan-agar-waktu-respons-sama")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,32}$")
_PASSWORD_UMUM = {
    "password", "password1", "password123", "12345678", "123456789", "1234567890", "qwerty123",
    "qwertyuiop", "admin123", "admin1234", "administrator", "iloveyou", "11111111", "00000000",
    "abc12345", "welcome1", "passw0rd", "letmein1",
}
GENERIK = "Username atau password salah."


class AksesDitolak(Exception):
    """Pengguna tidak memiliki izin untuk aksi ini."""


@dataclass
class Sesi:
    user: dict                 # baris pengguna tanpa password_hash
    izin: frozenset[str]
    token_hash: str | None = None
    login_sebelumnya: datetime | None = None     # waktu login akun ini sebelum sesi sekarang

    def can(self, izin: str) -> bool:
        return izin in self.izin

    @property
    def id(self) -> int:
        return self.user["id"]

    @property
    def nama(self) -> str:
        return self.user["nama_lengkap"]

    @property
    def wajib_ganti(self) -> bool:
        return bool(self.user.get("wajib_ganti_password"))


@dataclass
class HasilLogin:
    ok: bool
    pesan: str = ""
    sesi: Sesi | None = None
    token: str | None = None


def butuh(sesi: Sesi, izin: str) -> None:
    if not sesi.can(izin):
        raise AksesDitolak(f"Anda tidak memiliki izin: {izin}")


# ------------------------------------------------------------------ password
def hash_password(password: str) -> str:
    return _hasher.hash(password)


def _cocok(hash_: str, password: str) -> bool:
    try:
        return _hasher.verify(hash_, password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def validasi_password(password: str, username: str = "") -> str | None:
    """Kembalikan pesan galat, atau None jika password memenuhi syarat."""
    if len(password) < config.PASSWORD_MIN:
        return f"Password minimal {config.PASSWORD_MIN} karakter."
    if len(password) > 128:
        return "Password maksimal 128 karakter."
    if password.lower() in _PASSWORD_UMUM or len(set(password)) < 3:
        return "Password terlalu mudah ditebak. Gunakan kombinasi yang lebih unik."
    if len(username) >= 3 and username.lower() in password.lower():
        return "Password tidak boleh mengandung username."
    return None


def validasi_username(username: str) -> str | None:
    if not _USERNAME_RE.match(username or ""):
        return "Username 3-32 karakter: huruf, angka, titik, garis bawah, atau strip."
    return None


def password_acak(panjang: int = 12) -> str:
    huruf = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # tanpa karakter yang mirip (l, 1, O, 0)
    return "".join(secrets.choice(huruf) for _ in range(panjang))


# ------------------------------------------------------------------ sesi
def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _izin_role(role_id: int, role_nama: str) -> frozenset[str]:
    if role_nama == perm.ADMIN_ROLE:
        return perm.SEMUA_IZIN
    return frozenset(roles_repo.permissions(role_id)) & perm.SEMUA_IZIN


def _bangun_sesi(user: dict, token_hash: str | None, login_sebelumnya: datetime | None = None) -> Sesi:
    bersih = {k: v for k, v in user.items() if k != "password_hash"}
    return Sesi(user=bersih, izin=_izin_role(user["role_id"], user["role_nama"]), token_hash=token_hash,
                login_sebelumnya=login_sebelumnya)


def login(username: str, password: str) -> HasilLogin:
    username = (username or "").strip()
    password = password or ""
    user = users_repo.get_by_username(username) if username else None
    if user is None:
        _cocok(_DUMMY_HASH, password)          # samakan waktu respons agar username tidak bisa ditebak
        return HasilLogin(False, GENERIK)

    sekarang = datetime.now(timezone.utc)
    if user["terkunci_sampai"] and user["terkunci_sampai"] > sekarang:
        return HasilLogin(False, _pesan_kunci(user["terkunci_sampai"], sekarang))

    if not _cocok(user["password_hash"], password):
        kunci = users_repo.catat_gagal(user["id"], config.LOGIN_MAX_GAGAL, config.LOGIN_KUNCI_MENIT)
        if kunci and kunci > sekarang:
            return HasilLogin(False, _pesan_kunci(kunci, sekarang))
        return HasilLogin(False, GENERIK)

    if not user["aktif"]:
        return HasilLogin(False, "Akun dinonaktifkan. Hubungi admin.")

    if _hasher.check_needs_rehash(user["password_hash"]):
        users_repo.set_hash(user["id"], hash_password(password))
    users_repo.catat_sukses(user["id"])

    token = secrets.token_urlsafe(32)
    sessions_repo.purge_kedaluwarsa()
    sessions_repo.create(user["id"], _hash_token(token), config.SESI_IDLE_JAM, config.SESI_MAKS_HARI,
                         login_sebelumnya=user["terakhir_login"])
    return HasilLogin(True, sesi=_bangun_sesi(user, _hash_token(token), user["terakhir_login"]), token=token)


def _pesan_kunci(sampai: datetime, sekarang: datetime) -> str:
    menit = max(1, round((sampai - sekarang).total_seconds() / 60))
    return f"Akun dikunci sementara karena terlalu banyak percobaan. Coba lagi dalam {menit} menit."


def pulihkan(token: str | None) -> Sesi | None:
    """Pulihkan sesi dari token yang tersimpan di perangkat (mis. setelah refresh halaman)."""
    if not token:
        return None
    th = _hash_token(token)
    baris = sessions_repo.touch(th, config.SESI_IDLE_JAM, config.SESI_MAKS_HARI)
    if baris is None:
        return None
    user = users_repo.get(baris["user_id"])
    if not user or not user["aktif"]:
        sessions_repo.delete(th)
        return None
    return _bangun_sesi(user, th, baris["login_sebelumnya"])


def segarkan(sesi: Sesi) -> bool:
    """Dipanggil tiap pindah halaman: perpanjang sesi, muat ulang izin, dan tolak akun nonaktif."""
    if not sesi.token_hash:
        return False
    baris = sessions_repo.touch(sesi.token_hash, config.SESI_IDLE_JAM, config.SESI_MAKS_HARI)
    if baris is None or baris["user_id"] != sesi.id:
        return False
    user = users_repo.get(sesi.id)
    if not user or not user["aktif"]:
        sessions_repo.delete(sesi.token_hash)
        return False
    baru = _bangun_sesi(user, sesi.token_hash)
    sesi.user, sesi.izin = baru.user, baru.izin
    return True


def logout(sesi: Sesi | None) -> None:
    if sesi and sesi.token_hash:
        sessions_repo.delete(sesi.token_hash)


# ------------------------------------------------------------------ akun sendiri
def ganti_password(sesi: Sesi, lama: str, baru: str) -> str | None:
    user = users_repo.get(sesi.id)
    if not user or not _cocok(user["password_hash"], lama or ""):
        return "Password lama salah."
    galat = validasi_password(baru or "", user["username"])
    if galat:
        return galat
    if _cocok(user["password_hash"], baru):
        return "Password baru harus berbeda dari password lama."
    users_repo.set_password(sesi.id, hash_password(baru), False)
    sessions_repo.delete_user_kecuali(sesi.id, sesi.token_hash)    # perangkat lain harus login ulang
    sesi.user["wajib_ganti_password"] = False
    return None


# ------------------------------------------------------------------ administrasi pengguna
def _admin_role_id() -> int:
    return roles_repo.get_by_nama(perm.ADMIN_ROLE)["id"]


def buat_pengguna(actor: Sesi, username: str, nama_lengkap: str, role_id: int, password: str) -> str | None:
    butuh(actor, "user.manage")
    username, nama_lengkap = (username or "").strip(), (nama_lengkap or "").strip()
    galat = validasi_username(username) or (None if nama_lengkap else "Nama lengkap wajib diisi.") \
        or validasi_password(password or "", username)
    if galat:
        return galat
    try:
        users_repo.create(username, nama_lengkap, role_id, hash_password(password), wajib_ganti=True)
    except users_repo.DuplicateError:
        return "Username sudah dipakai."
    return None


def ubah_pengguna(actor: Sesi, user_id: int, nama_lengkap: str, role_id: int, aktif: bool) -> str | None:
    butuh(actor, "user.manage")
    target = users_repo.get(user_id)
    if not target:
        return "Pengguna tidak ditemukan."
    if not (nama_lengkap or "").strip():
        return "Nama lengkap wajib diisi."
    if user_id == actor.id:
        if not aktif:
            return "Anda tidak dapat menonaktifkan akun sendiri."
        if role_id != target["role_id"]:
            return "Anda tidak dapat mengubah peran akun sendiri."
    admin_id = _admin_role_id()
    if target["role_id"] == admin_id and (role_id != admin_id or not aktif) \
            and users_repo.count_admin_aktif(admin_id, kecuali_user_id=user_id) == 0:
        return "Harus ada minimal satu admin aktif."
    users_repo.update(user_id, nama_lengkap.strip(), role_id, aktif)
    if not aktif:
        sessions_repo.delete_user(user_id)       # langsung dikeluarkan dari semua perangkat
    return None


def reset_password(actor: Sesi, user_id: int, password_baru: str) -> str | None:
    butuh(actor, "user.manage")
    target = users_repo.get(user_id)
    if not target:
        return "Pengguna tidak ditemukan."
    galat = validasi_password(password_baru or "", target["username"])
    if galat:
        return galat
    users_repo.set_password(user_id, hash_password(password_baru), True)    # wajib diganti saat login berikutnya
    sessions_repo.delete_user(user_id)
    return None


def buka_kunci(actor: Sesi, user_id: int) -> None:
    butuh(actor, "user.manage")
    users_repo.buka_kunci(user_id)


# ------------------------------------------------------------------ administrasi peran
def simpan_izin_peran(actor: Sesi, role_id: int, izin: set[str]) -> str | None:
    butuh(actor, "role.manage")
    role = roles_repo.get(role_id)
    if not role:
        return "Peran tidak ditemukan."
    if role["nama"] == perm.ADMIN_ROLE:
        return "Peran Admin selalu memiliki semua izin dan tidak dapat diubah."
    roles_repo.set_permissions(role_id, set(izin) & perm.SEMUA_IZIN)
    return None


def buat_peran(actor: Sesi, nama: str, deskripsi: str = "") -> str | None:
    butuh(actor, "role.manage")
    nama = (nama or "").strip()
    if len(nama) < 3:
        return "Nama peran minimal 3 karakter."
    try:
        roles_repo.create(nama, (deskripsi or "").strip())
    except roles_repo.DuplicateError:
        return "Nama peran sudah dipakai."
    return None


def hapus_peran(actor: Sesi, role_id: int) -> str | None:
    butuh(actor, "role.manage")
    role = roles_repo.get(role_id)
    if not role:
        return "Peran tidak ditemukan."
    if role["nama"] == perm.ADMIN_ROLE or role["sistem"]:
        return "Peran sistem tidak dapat dihapus."
    if next((r for r in roles_repo.list_all() if r["id"] == role_id), {}).get("jumlah_user"):
        return "Peran masih dipakai pengguna. Pindahkan pengguna ke peran lain dulu."
    roles_repo.delete(role_id)
    return None


# ------------------------------------------------------------------ inisialisasi & CLI
def seed() -> None:
    """Buat peran bawaan jika belum ada (aman dijalankan berulang)."""
    for nama, deskripsi, izin in perm.PERAN_BAWAAN:
        if not roles_repo.get_by_nama(nama):
            rid = roles_repo.create(nama, deskripsi, sistem=(nama == perm.ADMIN_ROLE))
            roles_repo.set_permissions(rid, izin)


def buat_admin(username: str, nama_lengkap: str, password: str) -> str | None:
    """Untuk skrip setup di server (tanpa sesi)."""
    galat = validasi_username(username) or validasi_password(password, username)
    if galat:
        return galat
    try:
        users_repo.create(username, nama_lengkap.strip() or username, _admin_role_id(),
                          hash_password(password), wajib_ganti=False)
    except users_repo.DuplicateError:
        return "Username sudah dipakai."
    return None


def atur_ulang_password(username: str, password: str) -> str | None:
    """Pemulihan di server (mis. admin lupa password)."""
    user = users_repo.get_by_username(username)
    if not user:
        return "Pengguna tidak ditemukan."
    galat = validasi_password(password, user["username"])
    if galat:
        return galat
    users_repo.set_password(user["id"], hash_password(password), False)
    users_repo.buka_kunci(user["id"])
    sessions_repo.delete_user(user["id"])
    return None
