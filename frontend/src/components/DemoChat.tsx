"use client";

import { FormEvent, useCallback, useState } from "react";

import { DemoResult } from "@/components/DemoResult";
import { Turnstile } from "@/components/Turnstile";
import { useDemoChat } from "@/hooks/useDemoChat";

const siteKey = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY;

export function DemoChat() {
  const [captchaToken, setCaptchaToken] = useState(siteKey ? "" : "dev");
  const chat = useDemoChat(captchaToken);
  const onToken = useCallback((token: string) => setCaptchaToken(token), []);

  const submit = async (event: FormEvent) => {
    await chat.submit(event);
    if (siteKey) {
      setCaptchaToken("");
      window.turnstile?.reset();
    }
  };

  return (
    <section className={`chat ${chat.messages.length > 1 ? "messages" : ""}`} aria-label="Demo chat">
      <div className="chat-scroll" aria-live="polite">
        {chat.messages.map((message) => (
          <div key={message.id} className={`message ${message.role}`}>
            {message.text}
            {message.result ? <DemoResult result={message.result} /> : null}
          </div>
        ))}
      </div>
      <form className="composer" onSubmit={submit}>
        <textarea
          rows={2}
          value={chat.text}
          onChange={(event) => chat.setText(event.target.value)}
          placeholder="https://website-exporter.com"
          aria-label="URL website"
        />
        <button className="button primary" type="submit" disabled={chat.busy}>
          {chat.busy ? "Memproses…" : "Kirim"}
        </button>
      </form>
      {siteKey ? (
        <div style={{ padding: "0 14px 8px" }}>
          <Turnstile siteKey={siteKey} onToken={onToken} />
        </div>
      ) : null}
      <label className="consent">
        <input
          type="checkbox"
          checked={chat.consent}
          onChange={(event) => chat.setConsent(event.target.checked)}
        />
        <span>Saya memiliki website ini atau punya izin eksplisit untuk memprosesnya.</span>
      </label>
      {chat.notice ? (
        <p className="consent" role="alert" style={{ color: "var(--red)" }}>
          {chat.notice}
        </p>
      ) : null}
    </section>
  );
}
