"use client";

import { FormEvent, useCallback, useState } from "react";

import { DemoResult } from "@/components/DemoResult";
import { ChatIcon } from "@/components/icons";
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

  const restart = () => {
    chat.reset();
    if (siteKey) {
      setCaptchaToken("");
      window.turnstile?.reset();
    }
  };

  if (chat.messages.length === 0) {
    return (
      <section className="demo-start" aria-label="Mulai demo">
        <form className="demo-start-card" onSubmit={submit}>
          <div className="demo-start-head">
            <span className="demo-start-icon">
              <ChatIcon />
            </span>
            <div>
              <h2>Mulai dari website arang atau briket</h2>
              <p className="small muted">
                Agent membaca halaman, menebak produk, lalu memeringkat tiga negara tujuan.
              </p>
            </div>
          </div>
          <div className="demo-start-row">
            <input
              className="input"
              type="url"
              value={chat.text}
              onChange={(event) => chat.setText(event.target.value)}
              placeholder="https://website-exporter.com"
              aria-label="URL website exporter"
              required
            />
            <button className="button primary" type="submit" disabled={chat.busy}>
              {chat.busy ? "Memproses..." : "Mulai demo"}
            </button>
          </div>
          {siteKey ? (
            <div className="demo-turnstile">
              <Turnstile siteKey={siteKey} onToken={onToken} />
            </div>
          ) : null}
          <label className="consent demo-consent">
            <input
              type="checkbox"
              checked={chat.consent}
              onChange={(event) => chat.setConsent(event.target.checked)}
            />
            <span>
              Saya memiliki website ini atau punya izin eksplisit untuk memprosesnya.
            </span>
          </label>
          {chat.notice ? (
            <p className="demo-error" role="alert">
              {chat.notice}
            </p>
          ) : null}
          <p className="demo-start-note">
            Gratis, tanpa akun. Hasil demo adalah preview tiga negara, bukan laporan lengkap.
          </p>
        </form>
      </section>
    );
  }

  const done = chat.messages.some((message) => message.result);

  return (
    <section className="chat messages" aria-label="Demo chat">
      <div className="chat-scroll" aria-live="polite">
        {chat.messages.map((message) => (
          <div key={message.id} className={`message ${message.role}`}>
            {message.text}
            {message.result ? <DemoResult result={message.result} /> : null}
          </div>
        ))}
      </div>
      <div className="chat-actions">
        <span className="small muted">
          {done
            ? "Demo selesai. Jalankan URL lain untuk membandingkan."
            : chat.busy
              ? "Sedang memproses website."
              : "Demo belum selesai. Coba ulang."}
        </span>
        <button
          className="button compact"
          type="button"
          onClick={restart}
          disabled={chat.busy}
        >
          {done ? "Demo lain" : "Coba lagi"}
        </button>
      </div>
    </section>
  );
}
