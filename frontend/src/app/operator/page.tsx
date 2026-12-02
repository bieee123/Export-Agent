import Link from "next/link";

import type { AuditLog, Budget, Seller } from "@/lib/api";
import { backendGet } from "@/lib/server-auth";

export const dynamic = "force-dynamic";

function actionLabel(action: string): string {
  return action.replaceAll(".", " ");
}

export default async function OperatorOverview() {
  const [sellers, budgets, audits] = await Promise.all([
    backendGet<Seller[]>("/operator/sellers"),
    backendGet<Budget[]>("/operator/budgets"),
    backendGet<AuditLog[]>("/operator/audit-logs?limit=50"),
  ]);
  const failed = !sellers || !budgets || !audits;
  const pending = sellers?.flatMap((seller) => seller.verifications).filter(
    (check) => check.status === "pending",
  ).length;
  const killed = budgets?.filter((budget) => budget.is_killed).length;

  return (
    <>
      <header className="page-head">
        <div>
          <p className="page-kicker">Operator</p>
          <h1>Ringkasan operasi</h1>
          <p>Pilih area kerja. Data verifikasi, budget, dan audit dipisah per halaman.</p>
        </div>
      </header>

      {failed ? (
        <div className="error-box">Data operator tidak dapat dimuat. Muat ulang halaman.</div>
      ) : null}

      <section className="overview-list" aria-label="Area kerja operator">
        <Link className="overview-row" href="/operator/sellers">
          <div>
            <strong>Seller dan verifikasi</strong>
            <span>
              {sellers?.length ?? 0} seller terdaftar, {pending ?? 0} pemeriksaan menunggu
            </span>
          </div>
          <span className="overview-value">{pending ?? 0}</span>
        </Link>
        <Link className="overview-row" href="/operator/budgets">
          <div>
            <strong>Budget LLM</strong>
            <span>
              {budgets?.length ?? 0} budget aktif, {killed ?? 0} dalam keadaan kill switch
            </span>
          </div>
          <span className="overview-value">{killed ?? 0}</span>
        </Link>
        <Link className="overview-row" href="/operator/audit">
          <div>
            <strong>Audit log</strong>
            <span>{audits?.length ?? 0} aktivitas terbaru tercatat</span>
          </div>
          <span className="overview-value">{audits?.length ?? 0}</span>
        </Link>
      </section>

      <section className="surface" style={{ marginTop: 16 }}>
        <div className="section-head">
          <h2>Aktivitas terbaru</h2>
          <Link className="text-link" href="/operator/audit">
            Lihat semua
          </Link>
        </div>
        {audits?.length ? (
          <ul className="activity-list">
            {audits.slice(0, 6).map((log) => (
              <li key={log.id}>
                <span>{actionLabel(log.action)}</span>
                <span className="muted small">
                  {log.actor_type}, {new Date(log.created_at).toLocaleString("id-ID")}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty-state">Belum ada aktivitas yang tercatat.</p>
        )}
      </section>
    </>
  );
}
