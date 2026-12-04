"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { ChatIcon } from "@/components/icons";

export default function RegisterPage() {
  const router = useRouter();
  const [company, setCompany] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [country, setCountry] = useState("ID");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/register", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          company_name: company,
          name: company,
          email,
          password,
          country_code: country,
        }),
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(payload?.error?.message ?? "Pendaftaran gagal.");
      }
      const next = new URLSearchParams(window.location.search).get("next");
      const safeNext = next?.startsWith("/") && !next.startsWith("//") ? next : null;
      router.replace(safeNext ?? "/seller");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Pendaftaran gagal.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="login-wrap">
      <section className="login-card">
        <Link className="brand" href="/">
          <span className="brand-icon">
            <ChatIcon />
          </span>
          <span className="brand-text">Export Buyer Agent</span>
        </Link>
        <h1 style={{ marginTop: 22 }}>Buat akun seller</h1>
        <p>Akun ini dipakai untuk melihat detail hasil demo dan workspace seller.</p>
        {error ? <div className="error-box">{error}</div> : null}
        <form onSubmit={submit}>
          <label className="field">
            Nama perusahaan
            <input
              className="input"
              value={company}
              onChange={(event) => setCompany(event.target.value)}
              autoComplete="organization"
              required
            />
          </label>
          <label className="field">
            Email
            <input
              className="input"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
            />
          </label>
          <label className="field">
            Password
            <input
              className="input"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="new-password"
              minLength={12}
              required
            />
            <span className="small muted">
              Minimal 12 karakter, ada huruf kecil, huruf kapital, angka, dan simbol.
            </span>
          </label>
          <label className="field">
            Kode negara
            <input
              className="input"
              value={country}
              onChange={(event) => setCountry(event.target.value.toUpperCase())}
              maxLength={2}
              required
            />
          </label>
          <button className="button primary" style={{ width: "100%" }} disabled={busy}>
            {busy ? "Mendaftarkan..." : "Daftar"}
          </button>
        </form>
        <p className="small muted" style={{ marginTop: 14 }}>
          Sudah punya akun? <Link className="text-link" href="/login">Masuk</Link>
        </p>
      </section>
    </main>
  );
}
