"use client";

import { CountryLabel } from "@/components/CountryLabel";
import type { Seller } from "@/lib/api";

const CHECK_LABELS: Record<string, string> = {
  nib: "NIB",
  website_ownership: "Kepemilikan website",
  business_address: "Alamat usaha",
  export_history: "Riwayat ekspor",
  owner_identity: "Identitas pemilik",
};

function badge(status: string): string {
  if (status === "passed") return "badge green";
  if (status === "failed") return "badge red";
  return "badge amber";
}

export function SellerTable({
  sellers,
  onUpdate,
}: {
  sellers: Seller[];
  onUpdate: (id: string, status: "passed" | "failed") => void;
}) {
  if (sellers.length === 0) {
    return <p className="empty-state">Belum ada seller yang mendaftar.</p>;
  }
  return (
    <div className="seller-list">
      {sellers.map((seller) => (
        <article key={seller.id} className="seller-block">
          <header className="seller-head">
            <div>
              <h3>{seller.name}</h3>
              <p className="small muted">
                <CountryLabel code={seller.country_code} />, {seller.user_count} pengguna,
                status {seller.status}
              </p>
            </div>
            <span className="badge">{seller.stage}</span>
          </header>
          <div className="verification-list">
            {seller.verifications.map((check) => (
              <div key={check.id} className="verification-row">
                <span>{CHECK_LABELS[check.check_type] ?? check.check_type}</span>
                <span className={badge(check.status)}>{check.status}</span>
                <div className="verification-actions">
                  <button
                    className="button compact"
                    type="button"
                    onClick={() => onUpdate(check.id, "passed")}
                  >
                    Lulus
                  </button>
                  <button
                    className="button compact danger-quiet"
                    type="button"
                    onClick={() => onUpdate(check.id, "failed")}
                  >
                    Gagal
                  </button>
                </div>
              </div>
            ))}
          </div>
        </article>
      ))}
    </div>
  );
}
