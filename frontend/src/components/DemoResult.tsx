import Link from "next/link";

import { CountryLabel } from "@/components/CountryLabel";
import type { DemoRequest } from "@/lib/api";

export function DemoResult({ result }: { result: DemoRequest }) {
  if (result.status !== "completed" || !result.top_countries?.length) {
    return (
      <div className="card" style={{ marginTop: 10 }}>
        <p className="small muted" style={{ margin: 0 }}>
          {result.error ?? "Demo belum selesai. Coba lagi nanti."}
        </p>
      </div>
    );
  }
  return (
    <div className="stack" style={{ marginTop: 10 }}>
      {result.top_countries.map((country) => (
        <div className="card" key={country.country_code}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
            <strong>
              <CountryLabel code={country.country_code} name={country.country_name} />
            </strong>
            <span className="badge green">{country.score_total.toFixed(1)}/100</span>
          </div>
          <p className="small muted" style={{ margin: "6px 0 0" }}>
            {country.explanation_text}
          </p>
          <p className="small muted" style={{ margin: "4px 0 0" }}>
            Keyakinan: {country.confidence}
          </p>
        </div>
      ))}
      <div className="card">
        <p className="small muted" style={{ margin: "0 0 10px" }}>
          Lihat analisis lengkap dan simpan hasil ini ke akun Anda. Login atau daftar
          dulu; data akan otomatis masuk ke akun setelah berhasil.
        </p>
        <Link className="button primary" href={`/demo/${result.id}`}>
          Lihat detail lengkap
        </Link>
        <p className="small muted" style={{ margin: "10px 0 0" }}>
          Buyer dan kontak belum ditampilkan pada demo ini.
        </p>
      </div>
    </div>
  );
}
