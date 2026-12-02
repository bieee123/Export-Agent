"use client";

import { FormEvent, useState } from "react";

import { api, type DemoRequest } from "@/lib/api";
import {
  demoSummary,
  errorText,
  isFinal,
  pollDemo,
  urlProblem,
  type ChatMessage,
} from "@/lib/demo-chat";

export function useDemoChat(captchaToken: string) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 1,
      role: "assistant",
      text: "Tempel URL website exporter Anda. Saya akan menebak produk, menilai pasar, dan menampilkan tiga negara teratas.",
    },
  ]);
  const [text, setText] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");

  const update = (id: number, body: string, result?: DemoRequest) => {
    setMessages((current) =>
      current.map((message) => (message.id === id ? { ...message, text: body, result } : message)),
    );
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const value = text.trim();
    if (!value || busy) return;
    if (!consent) {
      setNotice("Centang pernyataan kepemilikan atau izin sebelum melanjutkan.");
      return;
    }
    const problem = urlProblem(value);
    if (problem) {
      setNotice(problem);
      return;
    }
    if (!captchaToken) {
      setNotice("Selesaikan verifikasi keamanan sebelum melanjutkan.");
      return;
    }
    setNotice("");
    setBusy(true);
    setText("");
    const base = Date.now();
    const pendingId = base + 1;
    setMessages((current) => [
      ...current,
      { id: base, role: "user", text: value },
      {
        id: pendingId,
        role: "assistant",
        text: "Menganalisis halaman, menebak produk, dan menghitung skor pasar…",
      },
    ]);
    try {
      let row = await api.createDemoRequest(value, captchaToken, true);
      if (!isFinal(row.status)) row = await pollDemo(row.id);
      update(pendingId, demoSummary(row), row);
    } catch (error) {
      update(pendingId, errorText(error));
    } finally {
      setBusy(false);
    }
  };

  return { messages, text, setText, consent, setConsent, busy, notice, submit };
}
