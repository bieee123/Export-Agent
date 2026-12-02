import { FactFieldRow } from "@/components/FactFieldRow";
import type { FactField } from "@/lib/api";

type ConfirmPayload = {
  value_text?: string | null;
  value_numeric?: string | number | null;
  value_json?: unknown;
  unit?: string | null;
};

export function FactFieldGroup({
  title,
  fields,
  onConfirm,
  onReject,
}: {
  title: string;
  fields: FactField[];
  onConfirm: (id: string, payload: ConfirmPayload) => Promise<void>;
  onReject: (id: string) => Promise<void>;
}) {
  if (fields.length === 0) return null;
  return (
    <section className="surface fact-section">
      <div className="section-head">
        <h2>{title}</h2>
        <span className="small muted">{fields.length} field</span>
      </div>
      <div className="field-list">
        {fields.map((field) => (
          <FactFieldRow
            key={field.field_key}
            field={field}
            onConfirm={onConfirm}
            onReject={onReject}
          />
        ))}
      </div>
    </section>
  );
}
