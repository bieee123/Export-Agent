import { CountryLabel } from "@/components/CountryLabel";
import type { MarketRun } from "@/lib/api";

function confidenceClass(value: string): string {
  if (value === "high") return "badge green";
  if (value === "medium") return "badge amber";
  return "badge red";
}

export function MarketResults({ run }: { run: MarketRun | null }) {
  if (!run) {
    return (
      <section className="surface market-results">
        <div className="empty-state">
          <strong>Belum ada skor</strong>
          <p>
            Pilih produk dan HS code di panel kiri. Hasil akan menampilkan peringkat negara,
            keyakinan data, dan status outreach.
          </p>
        </div>
      </section>
    );
  }

  const ranked = run.scores.filter((score) => score.rank > 0);
  const top = ranked.slice(0, 3);

  return (
    <section className="surface market-results">
      <div className="section-head">
        <div>
          <h2>Hasil skor</h2>
          <p className="small muted">
            {run.scores.length} negara kandidat, {ranked.length} masuk peringkat.
          </p>
        </div>
        <span className="badge">{run.context}</span>
      </div>

      <div className="rank-list">
        {top.map((score) => (
          <div className="rank-row" key={score.country_code}>
            <span className="rank-number">{score.rank}</span>
            <div className="rank-body">
              <div className="rank-head">
                <strong>
                  <CountryLabel code={score.country_code} />
                </strong>
                <span>{Number(score.score_total).toFixed(1)}</span>
              </div>
              <div className="score-bar" aria-hidden="true">
                <span style={{ width: `${Number(score.score_total)}%` }} />
              </div>
              <p className="small muted">{score.explanation_text}</p>
            </div>
            <span className={confidenceClass(score.confidence)}>{score.confidence}</span>
          </div>
        ))}
      </div>

      <div className="table-scroll">
        <table className="table">
          <thead>
            <tr>
              <th>Peringkat</th>
              <th>Negara</th>
              <th>Indeks</th>
              <th>Keyakinan</th>
              <th>Outreach</th>
              <th>Data gap</th>
            </tr>
          </thead>
          <tbody>
            {run.scores.map((score) => (
              <tr key={score.country_code}>
                <td>{score.rank || "Belum"}</td>
                <td>
                  <CountryLabel code={score.country_code} />
                </td>
                <td>{Number(score.score_total).toFixed(2)}</td>
                <td>
                  <span className={confidenceClass(score.confidence)}>{score.confidence}</span>
                </td>
                <td>{score.outreach_enabled ? "Aktif" : "Belum tersedia"}</td>
                <td className="small muted">
                  {score.data_gaps?.factors?.join(", ") || "Tidak ada"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="small muted market-note">
        Indeks adalah alat bantu keputusan relatif, bukan prediksi atau jaminan permintaan.
      </p>
    </section>
  );
}
