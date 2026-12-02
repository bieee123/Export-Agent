"use client";

import { useEffect, useState } from "react";

import { BudgetCard } from "@/components/BudgetCard";
import { api, ApiError, type Budget } from "@/lib/api";

export default function OperatorBudgetsPage() {
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      setBudgets(await api.listBudgets());
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat budget.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const toggle = async (id: string, killed: boolean) => {
    try {
      await api.setBudgetKilled(id, killed);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal mengubah kill switch.");
    }
  };

  return (
    <>
      <header className="page-head">
        <div>
          <p className="page-kicker">Operator</p>
          <h1>Budget LLM</h1>
          <p>Pantau pemakaian dan hentikan panggilan LLM tanpa menghentikan dashboard.</p>
        </div>
        <button className="button" type="button" onClick={() => void load()} disabled={loading}>
          {loading ? "Memuat..." : "Muat ulang"}
        </button>
      </header>
      {error ? <div className="error-box">{error}</div> : null}
      <section className="surface">
        {loading ? (
          <p className="empty-state">Memuat budget LLM.</p>
        ) : (
          <BudgetCard budgets={budgets} onToggle={toggle} />
        )}
      </section>
    </>
  );
}
