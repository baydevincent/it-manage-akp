# Panduan Login & Hak Akses

## 1. Pemasangan di server

```bash
pip install -r requirements.txt
cp .env.example .env            # isi DATABASE_URL (server PostgreSQL)
python scripts/kelola_admin.py buat     # buat akun admin pertama (password diketik, tidak ditampilkan)
python server.py                # aplikasi web di http://SERVER:8550
```

Teknisi membuka `http://ALAMAT-SERVER:8550` dari browser ponsel. Tampilan mobile dipilih otomatis.
Kredensial database hanya ada di server (`.env`), tidak di ponsel.

**Pasang HTTPS** jika diakses lewat jaringan: tanpa HTTPS, password terkirim sebagai teks biasa.
Contoh reverse proxy Caddy (sertifikat otomatis jika memakai domain):

```
penilaian.perusahaan.id {
    reverse_proxy 127.0.0.1:8550
}
```

## 2. Peran bawaan

| Hak akses | Admin | Supervisor IT | Teknisi | Viewer |
|---|:-:|:-:|:-:|:-:|
| Lihat Dashboard & Inventory | ✓ | ✓ | ✓ | ✓ |
| Tambah / ubah perangkat | ✓ | ✓ | | |
| Hapus perangkat | ✓ | | | |
| Buat penilaian | ✓ | ✓ | ✓ | |
| Ekspor laporan | ✓ | ✓ | ✓ | ✓ |
| Kelola pengguna | ✓ | | | |
| Kelola peran & hak akses | ✓ | | | |

Admin dapat mengubah izin tiap peran (kecuali Admin) dan membuat peran baru di menu **Peran**.
Perubahan berlaku bagi pengguna saat mereka berpindah halaman berikutnya.

## 3. Alur harian

- **Menambah pengguna:** menu Pengguna → Tambah. Isi password awal (atau "Buat password acak") dan sampaikan ke
  pengguna. Saat login pertama, pengguna **wajib membuat password sendiri**.
- **Lupa password:** admin memilih Reset password pada pengguna itu. Pengguna keluar dari semua perangkat.
- **Akun terkunci:** setelah 5 kali salah password, akun terkunci 15 menit. Admin bisa membukanya lebih awal.
- **Pengguna berhenti:** nonaktifkan (jangan hapus) agar riwayat penilaiannya tetap punya pemilik.
- **Admin lupa password:** di server jalankan `python scripts/kelola_admin.py reset`.

## 4. Ketentuan keamanan (atur di `config.py`)

| Pengaturan | Nilai bawaan |
|---|---|
| Panjang minimal password | 8 karakter |
| Percobaan gagal sebelum terkunci | 5 kali → 15 menit |
| Sesi berakhir jika tidak aktif | 12 jam |
| Umur maksimum sesi | 7 hari |

- Password disimpan sebagai hash Argon2id; token sesi hanya disimpan dalam bentuk hash.
- Sesi disimpan di browser/perangkat, jadi refresh halaman atau ponsel terkunci tidak memaksa login ulang.
- Mengganti password mengeluarkan akun itu dari perangkat lain. Menonaktifkan akun mencabut semua sesinya.
- Harus selalu ada minimal satu admin aktif; admin tidak bisa menonaktifkan atau mengubah peran dirinya sendiri.
- Kolom **Paraf Pelaksana** pada penilaian terisi otomatis dari akun yang login (dan `created_by` tersimpan).

## 5. Menambah izin baru (untuk developer)

1. Tambahkan satu baris di `KATALOG` pada `services/permissions.py`.
2. Beri `izin = "kode.izin"` pada halaman terkait (`views/` dan `mobile/views/`).
3. Untuk aksi yang mengubah data, panggil `self.app.guard("kode.izin")` di awal handler.
4. Beri izin itu ke peran yang sesuai lewat menu Peran.
