"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { ChatIcon } from "@/components/icons";
import { api, ApiError } from "@/lib/api";
import { authClient } from "@/lib/auth-client";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await authClient.signIn.email({ email, password });
      if (result.error) {
        throw new Error(result.error.message ?? "Email atau password salah.");
      }
      const me = await api.me();
      const next = new URLSearchParams(window.location.search).get("next");
      const safeNext = next?.startsWith("/") && !next.startsWith("//") ? next : null;
      router.replace(
        safeNext ?? (me.user.role === "platform_admin" ? "/operator" : "/seller"),
      );
      router.refresh();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(`${err.message}${err.correlationId ? ` (kode bantuan: ${err.correlationId})` : ""}`);
      } else {
        setError(err instanceof Error ? err.message : "Login gagal. Coba lagi.");
      }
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
        <h1 style={{ marginTop: 22 }}>Masuk ke workspace</h1>
        <p>Gunakan akun seller atau operator.</p>
        {error ? <div className="error-box">{error}</div> : null}
        <form onSubmit={submit}>
          <label className="field">
            Email
            <input
              className="input"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>
          <label className="field">
            Password
            <input
              className="input"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
          <button className="button primary" style={{ width: "100%" }} disabled={busy}>
            {busy ? "Memeriksa..." : "Masuk"}
          </button>
        </form>
        <p className="small muted" style={{ marginTop: 14 }}>
          Belum punya akun? <Link className="text-link" href="/register">Daftar</Link>
        </p>
      </section>
    </main>
  );
}
