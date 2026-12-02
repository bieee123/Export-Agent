"use client";

import type { Budget } from "@/lib/api";

const SCOPE_LABELS: Record<string, string> = {
  global: "Global",
  organization: "Organisasi",
  demo: "Demo",
};

export function BudgetCard({
  budgets,
  onToggle,
}: {
  budgets: Budget[];
  onToggle: (id: string, killed: boolean) => void;
}) {
  if (budgets.length === 0) {
    return <p className="empty-state">Belum ada budget LLM.</p>;
  }
  return (
    <div className="budget-list">
      {budgets.map((budget) => {
        const spent = Number(budget.spent_usd);
        const limit = Number(budget.limit_usd);
        const percent = limit > 0 ? Math.min(100, (spent / limit) * 100) : 0;
        return (
          <article key={budget.id} className="budget-row">
            <div className="budget-main">
              <div>
                <h3>{SCOPE_LABELS[budget.scope] ?? budget.scope}</h3>
                <p className="small muted">
                  {budget.period}, mulai {budget.period_start}
                </p>
              </div>
              <span className={budget.is_killed ? "badge red" : "badge green"}>
                {budget.is_killed ? "kill switch aktif" : "aktif"}
              </span>
            </div>
            <div className="budget-meter">
              <span style={{ width: `${percent}%` }} />
            </div>
            <div className="budget-meta">
              <span>
                ${spent.toFixed(3)} dari ${limit.toFixed(2)}
              </span>
              <button
                className={`button compact ${budget.is_killed ? "primary" : "danger-quiet"}`}
                type="button"
                onClick={() => onToggle(budget.id, !budget.is_killed)}
              >
                {budget.is_killed ? "Aktifkan LLM" : "Hentikan LLM"}
              </button>
            </div>
          </article>
        );
      })}
    </div>
  );
}
