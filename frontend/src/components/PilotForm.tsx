"use client";

import { FormEvent, useState } from "react";

import { api } from "@/lib/api";

export function PilotForm({ demoId }: { demoId: string }) {
  const [email, setEmail] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [done, setDone] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (busy) return;
    if (!consent) {
      setNotice("Centang persetujuan dihubungi sebelum mengirim.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      await api.requestPilot(demoId, email.trim(), true);
      setDone(true);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Gagal mengirim. Coba lagi.");
    } finally {
      setBusy(false);
    }
  };

  if (done) {
    return (
      <p className="small muted" style={{ margin: 0 }}>
        Terima kasih. Tim kami akan menghubungi Anda untuk pilot.
      </p>
    );
  }

  return (
    <form onSubmit={submit} className="stack" style={{ gap: 8 }}>
      <input
        className="input"
        type="email"
        required
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        placeholder="email@perusahaan.com"
        aria-label="Email untuk pilot"
      />
      <label className="consent" style={{ padding: 0 }}>
        <input
          type="checkbox"
          checked={consent}
          onChange={(event) => setConsent(event.target.checked)}
        />
        <span>Setuju dihubungi soal pilot dan penyimpanan email maksimal 30 hari.</span>
      </label>
      <button className="button primary" type="submit" disabled={busy}>
        {busy ? "Mengirim…" : "Ikut pilot"}
      </button>
      {notice ? (
        <p className="small" role="alert" style={{ color: "var(--red)", margin: 0 }}>
          {notice}
        </p>
      ) : null}
    </form>
  );
}
