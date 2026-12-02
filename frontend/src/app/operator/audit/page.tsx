import { AuditTable } from "@/components/AuditTable";
import type { AuditLog } from "@/lib/api";
import { backendGet } from "@/lib/server-auth";

export const dynamic = "force-dynamic";

export default async function OperatorAuditPage() {
  const logs = await backendGet<AuditLog[]>("/operator/audit-logs?limit=100");
  return (
    <>
      <header className="page-head">
        <div>
          <p className="page-kicker">Operator</p>
          <h1>Audit log</h1>
          <p>Catatan append-only untuk aksi sensitif di seluruh tenant.</p>
        </div>
      </header>
      {logs === null ? (
        <div className="error-box">Audit log tidak dapat dimuat. Muat ulang halaman.</div>
      ) : (
        <section className="surface table-scroll">
          <AuditTable logs={logs} />
        </section>
      )}
    </>
  );
}
