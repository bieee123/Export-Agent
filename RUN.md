# Cara Menjalankan Project

Project ini terdiri dari dua proses:

- backend FastAPI: `http://localhost:8000`
- frontend Next.js: `http://localhost:3000`

## Cara tercepat (Windows, macOS, Linux)

Dari root project:

```bash
node run.mjs
```

Script akan menjalankan migrasi, start backend, menunggu `/health`, lalu start frontend. Tekan `Ctrl+C` untuk menghentikan keduanya.

Prasyarat: `.venv` backend, `backend/.env`, `node_modules` frontend, dan PostgreSQL sudah siap.

## Prasyarat

- Python 3.12+ (lokal diuji 3.14)
- Node.js 22+
- PostgreSQL 15+ (lokal diuji 18)
- PostgreSQL service berjalan

```powershell
Get-Service postgresql-x64-18
# kalau berhenti:
Start-Service postgresql-x64-18
```

## Jalankan yang sudah ter-setup

Butuh dua terminal.

### Terminal 1 — backend

```powershell
cd D:\Projects\Export-agent\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### Terminal 2 — frontend

```powershell
cd D:\Projects\Export-agent\frontend
npm run dev
```

Buka:

- Publik/demo chat: `http://localhost:3000`
- Login: `http://localhost:3000/login`
- Seller: `http://localhost:3000/seller`
- Produk/fact sheet: `http://localhost:3000/seller/products`
- Operator: `http://localhost:3000/operator`

Auth memakai Better Auth. Setelah backend di-seed, buat akun auth seed:

```powershell
cd D:\Projects\Export-agent\frontend
npm run seed:auth
```

Akun seed:

- Admin: `admin@example.com`
- Seller owner: `owner@example.com`

Password ada di `backend/.env` dan `frontend/.env.local`:

```text
SEED_ADMIN_PASSWORD=...
SEED_OWNER_PASSWORD=...
```

Auth env frontend ada di `frontend/.env.local`:

```text
AUTH_DATABASE_URL=postgresql://export_app:...@localhost:5432/export_agent_dev
BETTER_AUTH_SECRET=...
BETTER_AUTH_URL=http://localhost:3000
AUTH_BRIDGE_SECRET=...
```

## Setup dari nol

### 1. Database

```powershell
$env:PGPASSWORD='postgres'
psql -h localhost -U postgres -d postgres -c "CREATE ROLE export_app LOGIN PASSWORD 'export_app_dev';"
psql -h localhost -U postgres -d postgres -c "CREATE DATABASE export_agent_dev OWNER postgres;"
psql -h localhost -U postgres -d postgres -c "GRANT CONNECT ON DATABASE export_agent_dev TO export_app;"
```

### 2. Backend

```powershell
cd D:\Projects\Export-agent\backend
Copy-Item .env.example .env
# isi SECRET_KEY, DATABASE_URL, ADMIN_DATABASE_URL, SEED_*_PASSWORD
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe scripts\seed.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```powershell
cd D:\Projects\Export-agent\frontend
npm install
npm run dev
```

Mode production-like:

```powershell
npm run build
npm run start -- --port 3000
```

## LLM nyata (DeepSeek)

Isi `backend/.env`:

```text
LLM_PROVIDER=deepseek
LLM_MODEL=deepseek-chat
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=sk-...
LLM_COST_PER_1K_USD=0.01
```

Tanpa `LLM_API_KEY` atau dengan biaya 0, backend menolak provider nyata.

## CAPTCHA produksi

Backend:

```text
CAPTCHA_PROVIDER=turnstile
TURNSTILE_SECRET=...
```

Frontend, set sebelum `npm run build`:

```text
NEXT_PUBLIC_TURNSTILE_SITE_KEY=...
```

Kosongkan site key untuk mode dev; frontend memakai token `dev` dan backend menolak mode itu saat `ENVIRONMENT=prod`.

## Test

```powershell
cd D:\Projects\Export-agent\backend
.\.venv\Scripts\python.exe -m ruff check src tests scripts
.\.venv\Scripts\python.exe scripts\check_limits.py
.\.venv\Scripts\python.exe -m pytest -q
```

E2E penuh (otomatis start backend + frontend, lalu cleanup):

```powershell
cd D:\Projects\Export-agent
node scripts\e2e.mjs
```

## Catatan

- `backend/.env` berisi kredensial dev. Jangan di-commit.
- Frontend memanggil backend lewat rewrite same-origin `/api/backend/*`.
- Jika port 8000 atau 3000 dipakai proses lain, hentikan proses tersebut atau ganti port.
