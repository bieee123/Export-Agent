"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { MarketResults } from "@/components/MarketResults";
import {
  api,
  ApiError,
  type HsCodeOption,
  type MarketRun,
  type ProductSummary,
} from "@/lib/api";

export default function MarketsPage() {
  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [hsCodes, setHsCodes] = useState<HsCodeOption[]>([]);
  const [productId, setProductId] = useState("");
  const [hsCode, setHsCode] = useState("4402.90");
  const [run, setRun] = useState<MarketRun | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([api.listProducts(), api.listHsCodes()])
      .then(([productRows, codeRows]) => {
        setProducts(productRows);
        setHsCodes(codeRows);
        if (productRows[0]) setProductId(productRows[0].id);
        if (codeRows[0]) setHsCode(codeRows[0].code);
        setError("");
      })
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Gagal memuat data pasar."),
      )
      .finally(() => setLoading(false));
  }, []);

  const submit = async () => {
    if (!productId) return;
    setBusy(true);
    setError("");
    try {
      setRun(await api.runMarketScore(productId, hsCode));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Scoring gagal.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <header className="page-head">
        <div>
          <p className="page-kicker">Pasar</p>
          <h1>Pilih tujuan ekspor</h1>
          <p>Bandingkan negara kandidat memakai data perdagangan, hambatan, dan logistik.</p>
        </div>
      </header>

      {error ? (
        <div className="error-box" role="alert">
          {error}
        </div>
      ) : null}

      <section className="market-layout">
        <aside className="surface market-controls">
          <div className="section-head">
            <h2>Parameter skor</h2>
          </div>
          {loading ? (
            <p className="empty-state">Memuat produk dan HS code.</p>
          ) : products.length === 0 ? (
            <div className="empty-state">
              <strong>Belum ada produk</strong>
              <p>Buat dan konfirmasi produk sebelum menjalankan skor pasar.</p>
              <Link className="button primary" href="/seller/products">
                Buat produk
              </Link>
            </div>
          ) : (
            <>
              <label className="field">
                Produk
                <select
                  className="input"
                  value={productId}
                  onChange={(event) => setProductId(event.target.value)}
                >
                  {products.map((product) => (
                    <option key={product.id} value={product.id}>
                      {product.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                HS code
                <select
                  className="input"
                  value={hsCode}
                  onChange={(event) => setHsCode(event.target.value)}
                >
                  {hsCodes.map((code) => (
                    <option key={code.code} value={code.code}>
                      {code.code} - {code.description}
                    </option>
                  ))}
                </select>
              </label>
              <button
                className="button primary"
                type="button"
                onClick={() => void submit()}
                disabled={busy || !productId}
              >
                {busy ? "Menghitung..." : "Jalankan skor"}
              </button>
            </>
          )}

          <dl className="definition-list market-legend">
            <div>
              <dt>Indeks</dt>
              <dd>0 sampai 100, relatif terhadap negara kandidat lain.</dd>
            </div>
            <div>
              <dt>Keyakinan</dt>
              <dd>Turun bila data impor, tarif, atau logistik belum lengkap.</dd>
            </div>
            <div>
              <dt>Outreach</dt>
              <dd>Menandai negara yang sudah diizinkan untuk kontak.</dd>
            </div>
          </dl>
        </aside>

        <MarketResults run={run} />
      </section>
    </>
  );
}
