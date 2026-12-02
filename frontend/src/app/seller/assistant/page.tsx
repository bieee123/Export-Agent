import { ChatShell } from "@/components/ChatShell";

export default function AssistantPage() {
  return (
    <>
      <header className="page-head">
        <div>
          <p className="page-kicker">Agent workspace</p>
          <h1>Percakapan</h1>
          <p>Percakapan tersimpan di browser ini. Respons agent dan thread server belum aktif.</p>
        </div>
        <span className="badge">Penyimpanan lokal</span>
      </header>
      <ChatShell />
    </>
  );
}
