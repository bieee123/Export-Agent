import Link from "next/link";
import { notFound, redirect } from "next/navigation";

import { CountryLabel } from "@/components/CountryLabel";
import { ChatIcon } from "@/components/icons";
import type { DemoDetail } from "@/lib/api";
import { backendPost, getMe } from "@/lib/server-auth";

export const dynamic = "force-dynamic";

export default async function DemoDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const me = await getMe();
  if (!me) redirect(`/login?next=/demo/${id}`);
  if (!["seller_owner", "seller_member"].includes(me.user.role)) {
    redirect("/operator");
  }

  const demo = await backendPost<DemoDetail>(`/demo-requests/${id}/claim`);
  if (!demo) notFound();
  const countries = demo.country_scores ?? demo.top_countries ?? [];

  return (
    <main className="detail-page">
      <header className="public-header" style={{ paddingInline: 0 }}>
        <Link className="brand" href="/">
          <span className="brand-icon">
            <ChatIcon />
          </span>
          <span className="brand-text">Export Buyer Agent</span>
        </Link>
        <Link className="button" href="/seller">
          Buka workspace
        </Link>
      </header>

      <header className="page-head" style={{ marginTop: 24 }}>
        <div>
          <p className="page-kicker">Hasil demo tersimpan</p>
          <h1>{demo.product_guess?.name ?? demo.domain}</h1>
          <p>
            {demo.domain} · HS {demo.product_guess?.hs_code ?? "-"} · confidence{" "}
            {demo.product_guess?.confidence ?? "-"}
          </p>
        </div>
        <span className="badge green">Tersimpan di akun</span>
      </header>

      <section className="surface">
        <div className="section-head">
          <h2>Peringkat negara</h2>
          <span className="small muted">{countries.length} negara</span>
        </div>
        <div className="stack">
          {countries.map((country, index) => (
            <article className="card" key={country.country_code}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                <strong>
                  <CountryLabel code={country.country_code} name={country.country_name} />
                </strong>
                <span className="badge green">
                  {Number(country.score_total).toFixed(1)}/100
                </span>
              </div>
              <p className="small muted" style={{ margin: "5px 0 0" }}>
                Rank {index + 1} · keyakinan {country.confidence}
              </p>
              <p className="small muted" style={{ margin: "4px 0 0" }}>
                {country.explanation_text}
              </p>
            </article>
          ))}
        </div>
      </section>

      <p className="small muted" style={{ marginTop: 16 }}>
        Demo ini tersimpan ke {me.organization?.name ?? "akun Anda"}. Skor pasar adalah alat
        bantu keputusan relatif, bukan prediksi atau jaminan permintaan.
      </p>
    </main>
  );
}
