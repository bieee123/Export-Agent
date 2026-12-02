# ADR 0001 — Stack M1.1

- Status: accepted
- Tanggal: 2 Desember 2026

## Keputusan

Monorepo dengan backend **FastAPI + SQLAlchemy async + PostgreSQL + Alembic** dan frontend
**Next.js App Router + TypeScript**. Frontend memanggil backend lewat rewrite same-origin
`/api/backend/*`; cookie sesi HttpOnly tetap di origin frontend.

## Alasan

- Pola dan tooling sudah terbukti di project referensi (FastAPI + Next.js + Postgres).
- PostgreSQL dibutuhkan untuk RLS, trigger append-only, dan `citext`.
- Satu bahasa untuk UI dan API contract; frontend bisa diganti tanpa mengubah domain.
- Alembic memberi migrasi berversi untuk M1.1 dan seterusnya.

## Konsekuensi

- Dua proses saat development: uvicorn dan Next.js.
- OpenAPI belum di-generate menjadi klien TypeScript; M1.1 memakai klien manual kecil.
- Session revocation server-side, MFA admin, dan worker antrean belum ada; ditunda ke
  milestone berikutnya.
