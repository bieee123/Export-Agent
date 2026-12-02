"use client";

import { useState } from "react";

import type { FactField } from "@/lib/api";

export function FactFieldRow({
  field,
  onConfirm,
  onReject,
}: {
  field: FactField;
  onConfirm: (
    id: string,
    payload: {
      value_text?: string | null;
      value_numeric?: string | number | null;
      value_json?: unknown;
      unit?: string | null;
    },
  ) => Promise<void>;
  onReject: (id: string) => Promise<void>;
}) {
  const initial =
    field.value_text ?? (field.value_numeric ? String(field.value_numeric) : "");
  const [value, setValue] = useState(initial);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    if (!field.id) return;
    setBusy(true);
    try {
      const payload =
        field.data_type === "number"
          ? { value_numeric: value }
          : { value_text: value };
      await onConfirm(field.id, payload);
    } finally {
      setBusy(false);
    }
  };

  const badge =
    field.status === "confirmed"
      ? "badge green"
      : field.status === "rejected"
        ? "badge red"
        : "badge amber";

  return (
    <article className="field-row">
      <div className="field-main">
        <div className="field-title">
          <strong>{field.label_id}</strong>
          <span className={`badge ${field.is_required_for_outreach ? "amber" : ""}`}>
            {field.is_required_for_outreach ? "Wajib" : "Pendukung"}
          </span>
          <span className={badge}>{field.status}</span>
        </div>
        <p className="small muted field-key">
          {field.field_key}
          {field.unit ? `, satuan ${field.unit}` : ""}
        </p>
      </div>

      <div className="field-editor">
        <input
          className="input"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          placeholder={field.label_id}
          disabled={!field.id}
          aria-label={`Nilai ${field.label_id}`}
        />
        <div className="field-actions">
          <button
            className="button compact primary"
            type="button"
            onClick={() => void submit()}
            disabled={busy || !field.id}
          >
            Konfirmasi
          </button>
          <button
            className="button compact"
            type="button"
            onClick={() => field.id && void onReject(field.id)}
            disabled={busy || !field.id}
          >
            Tolak
          </button>
        </div>
      </div>

      {field.source_snippet ? (
        <p className="field-source">
          Sumber: {field.source_snippet}
          {field.extraction_confidence
            ? `, keyakinan ${field.extraction_confidence}`
            : ""}
        </p>
      ) : null}
    </article>
  );
}
