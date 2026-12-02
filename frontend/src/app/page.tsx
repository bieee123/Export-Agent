import Link from "next/link";

import { DemoChat } from "@/components/DemoChat";
import { ChatIcon } from "@/components/icons";

export default function HomePage() {
  return (
    <main className="public-shell">
      <header className="public-header">
        <Link className="brand" href="/">
          <span className="brand-icon">
            <ChatIcon />
          </span>
          <span className="brand-text">Export Buyer Agent</span>
        </Link>
        <nav aria-label="Akun">
          <Link className="button" href="/login">
            Masuk
          </Link>
        </nav>
      </header>
      <section className="public-main">
        <header className="hero">
          <h1>Temukan buyer ekspor lewat percakapan.</h1>
          <p>
            Masukkan website exporter. Agent membaca produk, menilai negara tujuan, dan
            menampilkan tiga pasar teratas. Kontak buyer terbuka setelah onboarding.
          </p>
        </header>
        <DemoChat />
        <footer className="public-footer">
          Hasil demo adalah teaser. Skor pasar bukan prediksi permintaan. Gunakan hanya
          website yang Anda miliki atau berwenang.
        </footer>
      </section>
    </main>
  );
}
