## 1. Pasang di server

pip install -r requirements.txt
cp .env.example .env            # isi DATABASE_URL (server PostgreSQL)
python scripts/kelola_admin.py buat     # buat akun admin pertama (password diketik, tidak ditampilkan)
python server.py
