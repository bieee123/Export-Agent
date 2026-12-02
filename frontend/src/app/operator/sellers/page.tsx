"use client";

import { useEffect, useState } from "react";

import { SellerTable } from "@/components/SellerTable";
import { api, ApiError, type Seller } from "@/lib/api";

export default function OperatorSellersPage() {
  const [sellers, setSellers] = useState<Seller[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      setSellers(await api.listSellers());
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat seller.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const updateCheck = async (id: string, status: "passed" | "failed") => {
    try {
      await api.updateVerification(id, status, "Diperbarui dari konsol operator");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memperbarui verifikasi.");
    }
  };

  return (
    <>
      <header className="page-head">
        <div>
          <p className="page-kicker">Operator</p>
          <h1>Seller dan verifikasi</h1>
          <p>Tinjau pemeriksaan identitas, legal, dan ekspor sebelum seller aktif.</p>
        </div>
        <button className="button" type="button" onClick={() => void load()} disabled={loading}>
          {loading ? "Memuat..." : "Muat ulang"}
        </button>
      </header>
      {error ? <div className="error-box">{error}</div> : null}
      <section className="surface">
        {loading ? (
          <p className="empty-state">Memuat daftar seller.</p>
        ) : (
          <SellerTable sellers={sellers} onUpdate={updateCheck} />
        )}
      </section>
    </>
  );
}
