"use client";

import type { AuditLog } from "@/lib/api";

export function AuditTable({ logs }: { logs: AuditLog[] }) {
  if (logs.length === 0) {
    return <p className="empty-state">Belum ada audit log yang tercatat.</p>;
  }
  return (
    <table className="table">
      <thead>
        <tr>
          <th>Waktu</th>
          <th>Aksi</th>
          <th>Aktor</th>
          <th>Entitas</th>
        </tr>
      </thead>
      <tbody>
        {logs.map((log) => (
          <tr key={log.id}>
            <td>{new Date(log.created_at).toLocaleString("id-ID")}</td>
            <td>{log.action}</td>
            <td>{log.actor_type}</td>
            <td>{log.entity_type}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
