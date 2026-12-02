# Export Buyer Agent

Monorepo M1.1 + M1.2a: fondasi FastAPI + Next.js + PostgreSQL untuk agent buyer ekspor.
Dokumen produk: [`docs/PRD-export-buyer-agent.md`](docs/PRD-export-buyer-agent.md) dan
[`docs/ERD-export-buyer-agent.md`](docs/ERD-export-buyer-agent.md).

## Status M1.1

- Auth cookie HttpOnly, role `platform_admin` / `seller_owner` / `seller_member`
- RLS per `organization_id` + security-definer login lookup
- Audit log append-only + `llm_runs` append-only
- LLM gateway tunggal dengan budget check, kill switch, dan `llm_runs`
- Operator console minimal: verifikasi seller, audit log, budget
- Shell chat publik `/` dan seller `/seller/assistant`
- CI: ruff, pytest, batas file/fungsi/import, typecheck/build frontend, gitleaks

## Progres M1.2a

- Safe fetcher: SSRF guard dengan IP pinning, robots.txt, redirect revalidation,
  batas 2 MB dan timeout.
- Fact sheet: definisi field briket, ekstraksi LLM ber-schema, kartu konfirmasi,
  reject, snapshot append-only, dan halaman `/seller/products/[id]`.

## Progres M1.2b

- Validator pesan V01–V19 sebagai fungsi murni di `modules/messaging/domain/validator/`.
- Eval harness: `eval_test_cases`, `eval_runs`, `eval_results`; 134 kasus validator awal.
- Endpoint operator `POST /api/v1/operator/eval-runs` dan daftar run.
- Gate: 134/134 lulus, 0 kegagalan kritis.
- Generator pesan, template, approval, dan UI evaluasi belum dikerjakan (M1.2c).

## Progres M1.3a

- Tabel market: `countries`, `hs_codes`, `trade_stats`, hambatan, logistik,
  `scoring_versions`, `market_score_runs`, `market_scores`.
- Scoring deterministik: volume, growth, unit_value, access, competition, logistics;
  keyakinan dan data gap; exclusion `import_ban`.
- Endpoint seller `POST /api/v1/market-score-runs` dan halaman `/seller/markets`.
- Data seed contoh 10 negara importir + HS 4402.90, jelas berlabel seed.
- Demo publik, buyer preview, rate limit demo, dan CAPTCHA belum dikerjakan (M1.3b).

## Prasyarat

- Python 3.12+ (lokal diuji 3.14)
- Node.js 22+
- PostgreSQL 15+ (lokal diuji 18)

## Setup lokal

```powershell
# 1) Database role + database
$env:PGPASSWORD='postgres'
psql -h localhost -U postgres -d postgres -c "CREATE ROLE export_app LOGIN PASSWORD 'export_app_dev';"
psql -h localhost -U postgres -d postgres -c "CREATE DATABASE export_agent_dev OWNER postgres;"
psql -h localhost -U postgres -d postgres -c "GRANT CONNECT ON DATABASE export_agent_dev TO export_app;"

# 2) Backend
cd backend
Copy-Item .env.example .env   # isi SECRET_KEY dan password
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m alembic upgrade head
$env:SEED_ADMIN_PASSWORD='<strong-admin-password>'
$env:SEED_OWNER_PASSWORD='<strong-owner-password>'
.\.venv\Scripts\python.exe scripts\seed.py

# 3) Frontend
cd ..\frontend
npm install
npm run build
```

Jalankan dua proses:

```powershell
# terminal 1
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# terminal 2
cd frontend
npm run start -- --port 3000
```

Buka `http://localhost:3000`. Login seed:

- Admin: `admin@example.com`
- Seller owner: `owner@example.com`
- Password: dari `SEED_*` environment.

## Test

```powershell
cd backend
.\.venv\Scripts\python.exe -m ruff check src tests scripts
.\.venv\Scripts\python.exe scripts\check_limits.py
.\.venv\Scripts\python.exe -m pytest -q
```

E2E (butuh database sudah dimigrasi + seed, frontend sudah `npm run build`):

```powershell
node scripts\e2e.mjs
```

## Struktur

```text
backend/src/app/
├── config/          settings + limits
├── core/            db, RLS, errors, logging, security, audit
├── gateways/llm/    satu pintu LLM + budget + provider stub
└── modules/
    ├── identity/    auth, user, org, verifikasi
    ├── ai_ops/      budget, llm_runs, kill switch
    └── operator/    seller list, audit, verifikasi

frontend/src/
├── app/             `/`, `/login`, `/seller`, `/seller/assistant`, `/operator`
├── components/      chat shell, sidebar, operator console
└── lib/             API client + server auth guard
```

## Catatan keamanan M1.1

- `SECRET_KEY` wajib 32+ karakter dan tidak boleh di-commit.
- Cookie session HttpOnly + SameSite=Lax; CSRF token double-submit untuk mutasi.
- Semua tabel tenant memakai RLS; login memakai fungsi `auth_find_user` security definer.
- `audit_logs` dan `llm_runs` menolak UPDATE/DELETE.
- MFA admin, session revocation server-side, dan rate limit login multi-worker belum ada;
  jadwalkan sebelum pilot live.
