"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { ChatIcon } from "@/components/icons";
import { api, ApiError } from "@/lib/api";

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
      const result = await api.login(email, password);
      router.replace(result.user.role === "platform_admin" ? "/operator" : "/seller");
      router.refresh();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(`${err.message}${err.correlationId ? ` (kode bantuan: ${err.correlationId})` : ""}`);
      } else {
        setError("Login gagal. Coba lagi.");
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
        <p>Gunakan akun yang diundang operator.</p>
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
            {busy ? "Memeriksa…" : "Masuk"}
          </button>
        </form>
      </section>
    </main>
  );
}
