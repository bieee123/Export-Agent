import Link from "next/link";

import { CountryLabel } from "@/components/CountryLabel";
import type { DemoSummary, ProductSummary } from "@/lib/api";
import { backendGet, requireUser } from "@/lib/server-auth";

export const dynamic = "force-dynamic";

function statusLabel(status: string): string {
  if (status === "confirmed") return "Siap dinilai";
  if (status === "pending_confirmation") return "Perlu konfirmasi";
  if (status === "extracting") return "Sedang diekstrak";
  return "Draft";
}

export default async function SellerDashboard() {
  const me = await requireUser(["seller_owner", "seller_member"]);
  const org = me.organization;
  const [loaded, demos] = await Promise.all([
    backendGet<ProductSummary[]>("/products"),
    backendGet<DemoSummary[]>("/demo-requests"),
  ]);
  const products = loaded ?? [];
  const confirmed = products.filter((product) => product.status === "confirmed").length;
  const pending = products.filter(
    (product) => product.status === "pending_confirmation",
  ).length;
  const withSnapshot = products.filter((product) => product.current_snapshot_id).length;
  const nextProduct = products.find((product) => !product.current_snapshot_id) ?? products[0];
  const next = !products.length
    ? {
        title: "Buat produk pertama",
        text: "Tambahkan nama dan website exporter. Fact sheet akan disiapkan dari halaman itu.",
        href: "/seller/products",
        cta: "Buat produk",
      }
    : nextProduct && !nextProduct.current_snapshot_id
      ? {
          title: `Lengkapi ${nextProduct.name}`,
          text: "Konfirmasi field wajib, lalu buat snapshot sebelum menilai pasar.",
          href: `/seller/products/${nextProduct.id}`,
          cta: "Buka fact sheet",
        }
      : {
          title: "Jalankan skor pasar",
          text: "Pilih produk dan HS code. Skor memakai data perdagangan yang sudah dimuat.",
          href: "/seller/markets",
          cta: "Buka pasar",
        };

  return (
    <>
      <header className="page-head">
        <div>
          <p className="page-kicker">Workspace seller</p>
          <h1>{org?.name ?? "Seller"}</h1>
          <p>
            Verifikasi {org?.status ?? "pending"}, tahap {org?.stage ?? "pilot"}.
          </p>
        </div>
        <Link className="button primary" href="/seller/products">
          Tambah produk
        </Link>
      </header>

      {loaded === null ? (
        <div className="error-box">Daftar produk tidak dapat dimuat. Muat ulang halaman.</div>
      ) : null}

      <section className="metric-grid" aria-label="Ringkasan produk">
        <article className="metric-card">
          <span className="metric-label">Produk</span>
          <strong className="metric-value">{products.length}</strong>
          <span className="metric-note">Total produk di workspace</span>
        </article>
        <article className="metric-card accent">
          <span className="metric-label">Siap dinilai</span>
          <strong className="metric-value">{confirmed}</strong>
          <span className="metric-note">Fact sheet sudah dikonfirmasi</span>
        </article>
        <article className="metric-card">
          <span className="metric-label">Perlu konfirmasi</span>
          <strong className="metric-value">{pending}</strong>
          <span className="metric-note">Field menunggu keputusan Anda</span>
        </article>
        <article className="metric-card">
          <span className="metric-label">Snapshot siap</span>
          <strong className="metric-value">{withSnapshot}</strong>
          <span className="metric-note">Produk siap masuk penilaian pasar</span>
        </article>
      </section>

      <section className="dashboard-layout">
        <article className="surface">
          <div className="section-head">
            <h2>Produk</h2>
            <span className="small muted">{products.length} produk</span>
          </div>
          {products.length === 0 ? (
            <div className="empty-state">
              <strong>Belum ada produk</strong>
              <p>Mulai dari satu website exporter. Setiap produk punya fact sheet sendiri.</p>
              <Link className="button primary" href="/seller/products">
                Buat produk pertama
              </Link>
            </div>
          ) : (
            <div className="product-list">
              {products.slice(0, 6).map((product) => (
                <Link
                  className="product-row"
                  key={product.id}
                  href={`/seller/products/${product.id}`}
                >
                  <div>
                    <strong>{product.name}</strong>
                    <span>{product.primary_website_url ?? "URL website belum diisi"}</span>
                  </div>
                  <span className="badge">{statusLabel(product.status)}</span>
                </Link>
              ))}
            </div>
          )}
        </article>

        <aside className="stack">
          <article className="surface next-action">
            <p className="page-kicker">Langkah berikutnya</p>
            <h2>{next.title}</h2>
            <p>{next.text}</p>
            <Link className="button primary" href={next.href}>
              {next.cta}
            </Link>
          </article>
          <article className="surface">
            <h2>Status akun</h2>
            <dl className="definition-list">
              <div>
                <dt>Verifikasi</dt>
                <dd>{org?.status ?? "pending"}</dd>
              </div>
              <div>
                <dt>Tahap</dt>
                <dd>{org?.stage ?? "pilot"}</dd>
              </div>
              <div>
                <dt>Negara</dt>
                <dd>
                  <CountryLabel code={org?.country_code ?? "ID"} />
                </dd>
              </div>
            </dl>
          </article>
        </aside>
      </section>

      {demos && demos.length > 0 ? (
        <section className="surface" style={{ marginTop: 16 }}>
          <div className="section-head">
            <h2>Demo tersimpan</h2>
            <span className="small muted">{demos.length} demo</span>
          </div>
          <div className="product-list">
            {demos.map((demo) => (
              <Link className="product-row" key={demo.id} href={`/demo/${demo.id}`}>
                <div>
                  <strong>{demo.product_guess?.name ?? demo.domain}</strong>
                  <span>{demo.domain}</span>
                </div>
                <span className="badge green">Buka detail</span>
              </Link>
            ))}
          </div>
        </section>
      ) : null}
    </>
  );
}
