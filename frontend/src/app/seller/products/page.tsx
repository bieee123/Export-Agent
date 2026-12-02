"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";

import { api, ApiError, type ProductSummary } from "@/lib/api";

function statusLabel(status: string): string {
  if (status === "confirmed") return "Siap dinilai";
  if (status === "pending_confirmation") return "Perlu konfirmasi";
  if (status === "extracting") return "Sedang diekstrak";
  return "Draft";
}

export default function ProductsPage() {
  const router = useRouter();
  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      setProducts(await api.listProducts());
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat produk.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await api.createProduct(name, url || undefined);
      router.push(`/seller/products/${created.product.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal membuat produk.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <header className="page-head">
        <div>
          <p className="page-kicker">Fact sheet</p>
          <h1>Produk</h1>
          <p>Setiap produk punya sumber website, field terkonfirmasi, dan snapshot sendiri.</p>
        </div>
        <span className="page-count">{products.length} produk</span>
      </header>

      {error ? (
        <div className="error-box" role="alert">
          {error}
        </div>
      ) : null}

      <section className="workspace-grid">
        <div className="surface">
          <div className="section-head">
            <h2>Daftar produk</h2>
            <span className="small muted">Pilih produk untuk membuka fact sheet</span>
          </div>
          {loading ? (
            <p className="empty-state">Memuat produk.</p>
          ) : products.length === 0 ? (
            <div className="empty-state">
              <strong>Belum ada produk</strong>
              <p>Isi formulir di samping untuk membuat produk pertama.</p>
              <a className="button" href="#product-form">
                Isi formulir produk
              </a>
            </div>
          ) : (
            <div className="product-list">
              {products.map((product) => (
                <Link
                  className="product-row"
                  key={product.id}
                  href={`/seller/products/${product.id}`}
                >
                  <div>
                    <strong>{product.name}</strong>
                    <span>{product.primary_website_url ?? "URL website belum diisi"}</span>
                  </div>
                  <div className="row-meta">
                    <span className="badge">{statusLabel(product.status)}</span>
                    <span className="small muted">
                      {product.current_snapshot_id ? "Snapshot siap" : "Belum snapshot"}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>

        <form className="surface form-panel" id="product-form" onSubmit={submit}>
          <div className="section-head">
            <h2>Produk baru</h2>
          </div>
          <p className="muted small">
            Anda akan diarahkan ke fact sheet setelah produk dibuat.
          </p>
          <label className="field">
            Nama produk
            <input
              className="input"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Briket tempurung kelapa"
              required
            />
          </label>
          <label className="field">
            URL website
            <input
              className="input"
              type="url"
              placeholder="https://exporter.com"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
            />
          </label>
          <button className="button primary" type="submit" disabled={busy}>
            {busy ? "Membuat produk..." : "Buat produk"}
          </button>
        </form>
      </section>
    </>
  );
}
