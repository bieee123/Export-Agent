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
        <nav className="public-nav" aria-label="Akun">
          <Link className="button" href="/login">
            Masuk
          </Link>
          <Link className="button primary" href="/register">
            Daftar
          </Link>
        </nav>
      </header>
      <section className="public-main">
        <header className="hero">
          <span className="landing-pill">Demo pasar ekspor</span>
          <h1>Riset pasar ekspor, dimulai dari website Anda.</h1>
          <p>
            Masukkan website exporter. Agent membaca produk, memeriksa data impor, tarif,
            dan logistik, lalu menampilkan tiga negara tujuan yang paling siap.
          </p>
        </header>
        <DemoChat />
      </section>
      <footer className="public-footer">
        Hasil demo adalah teaser. Skor pasar bukan prediksi permintaan. Gunakan hanya
        website yang Anda miliki atau berwenang.
      </footer>
    </main>
  );
}
