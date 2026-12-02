"use client";

import Link from "next/link";
import { useState } from "react";

import { FactFieldGroup } from "@/components/FactFieldGroup";
import { api, ApiError, type ProductDetail } from "@/lib/api";

export function FactSheetClient({ initialDetail }: { initialDetail: ProductDetail }) {
  const [detail, setDetail] = useState(initialDetail);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const update = async (action: () => Promise<ProductDetail>) => {
    setError("");
    try {
      setDetail(await action());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Aksi gagal.");
    }
  };

  const extract = async () => {
    setBusy(true);
    await update(() => api.extractProduct(detail.product.id));
    setBusy(false);
  };

  const snapshot = async () => {
    setBusy(true);
    setNotice("");
    try {
      const result = await api.createSnapshot(detail.product.id);
      setNotice(`Snapshot versi ${result.version} dibuat.`);
      setDetail(await api.getProduct(detail.product.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Snapshot gagal.");
    } finally {
      setBusy(false);
    }
  };

  const confirmed = detail.fields.filter((field) => field.status === "confirmed").length;
  const total = detail.fields.length;
  const percent = total > 0 ? Math.round((confirmed / total) * 100) : 0;
  const required = detail.fields.filter((field) => field.is_required_for_outreach);
  const optional = detail.fields.filter((field) => !field.is_required_for_outreach);
  const requiredPending = required.filter((field) => field.status !== "confirmed").length;

  return (
    <>
      <header className="page-head fact-head">
        <div>
          <Link className="back-link" href="/seller/products">
            Produk
          </Link>
          <p className="page-kicker">Fact sheet</p>
          <h1>{detail.product.name}</h1>
          <p>
            {detail.product.primary_website_url ?? "URL website belum diisi"}, status{" "}
            {detail.product.status}.
          </p>
        </div>
        <div className="button-row">
          <button
            className="button"
            type="button"
            onClick={() => void extract()}
            disabled={busy || !detail.product.primary_website_url}
          >
            {busy ? "Memproses..." : "Ekstrak dari website"}
          </button>
          <button
            className="button primary"
            type="button"
            onClick={() => void snapshot()}
            disabled={busy || requiredPending > 0}
            title={
              requiredPending > 0
                ? "Konfirmasi semua field wajib sebelum membuat snapshot."
                : "Buat snapshot fact sheet."
            }
          >
            Buat snapshot
          </button>
        </div>
      </header>

      {error ? (
        <div className="error-box" role="alert">
          {error}
        </div>
      ) : null}
      {notice ? (
        <div className="notice-box" role="status">
          {notice}
        </div>
      ) : null}

      <section className="surface fact-summary">
        <div className="fact-progress">
          <div className="fact-progress-head">
            <span>Field dikonfirmasi</span>
            <strong>
              {confirmed} dari {total}
            </strong>
          </div>
          <div className="progress" aria-hidden="true">
            <span style={{ width: `${percent}%` }} />
          </div>
        </div>
        <dl className="definition-list fact-stats">
          <div>
            <dt>Wajib outreach</dt>
            <dd>{required.length}</dd>
          </div>
          <div>
            <dt>Wajib belum dikonfirmasi</dt>
            <dd>{requiredPending}</dd>
          </div>
          <div>
            <dt>Snapshot</dt>
            <dd>{detail.product.current_snapshot_id ? "Sudah ada" : "Belum dibuat"}</dd>
          </div>
        </dl>
      </section>

      <FactFieldGroup
        title="Wajib untuk outreach"
        fields={required}
        onConfirm={(id, payload) => update(() => api.confirmField(id, payload))}
        onReject={(id) => update(() => api.rejectField(id))}
      />
      <FactFieldGroup
        title="Field pendukung"
        fields={optional}
        onConfirm={(id, payload) => update(() => api.confirmField(id, payload))}
        onReject={(id) => update(() => api.rejectField(id))}
      />
    </>
  );
}
