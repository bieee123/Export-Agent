"use client";

import { FormEvent, useEffect, useState } from "react";

type Message = { id: number; role: "user" | "assistant"; text: string };

const STORAGE_KEY = "ea.seller.chat.v1";
const OPENING: Message = {
  id: 1,
  role: "assistant",
  text: "Halo. Percakapan ini tersimpan di browser Anda. Respons agent dan aksi workspace belum aktif pada milestone ini.",
};

function parseStored(raw: string | null): Message[] | null {
  if (!raw) return null;
  try {
    const value = JSON.parse(raw) as Message[];
    if (
      Array.isArray(value) &&
      value.length > 0 &&
      value.every(
        (item) =>
          typeof item.id === "number" &&
          (item.role === "user" || item.role === "assistant") &&
          typeof item.text === "string",
      )
    ) {
      return value;
    }
  } catch {
    return null;
  }
  return null;
}

export function ChatShell() {
  const [messages, setMessages] = useState<Message[]>([OPENING]);
  const [text, setText] = useState("");
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    try {
      setMessages(parseStored(window.localStorage.getItem(STORAGE_KEY)) ?? [OPENING]);
    } catch {
      setMessages([OPENING]);
    }
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
    } catch {
      // Browser storage can be disabled; chat still works for this session.
    }
  }, [messages, hydrated]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const value = text.trim();
    if (!value) return;
    setMessages((current) => [
      ...current,
      { id: Date.now(), role: "user", text: value },
      {
        id: Date.now() + 1,
        role: "assistant",
        text: "Pesan tersimpan. Pipeline agent dan thread server dihubungkan pada milestone berikutnya.",
      },
    ]);
    setText("");
  };

  const clear = () => {
    if (!window.confirm("Hapus riwayat percakapan di browser ini?")) return;
    setMessages([OPENING]);
    setText("");
  };

  return (
    <section className="chat assistant-chat" aria-label="Percakapan seller">
      <div className="assistant-toolbar">
        <span className="small muted">Riwayat lokal browser</span>
        <button className="button compact" type="button" onClick={clear}>
          Hapus riwayat
        </button>
      </div>
      <div className="chat-scroll" aria-live="polite">
        {messages.map((message) => (
          <div key={message.id} className={`message ${message.role}`}>
            {message.text}
          </div>
        ))}
      </div>
      <form className="composer" onSubmit={submit}>
        <textarea
          rows={2}
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="Tulis pertanyaan atau perintah..."
          aria-label="Pesan untuk agent"
        />
        <button className="button primary" type="submit">
          Kirim
        </button>
      </form>
    </section>
  );
}
