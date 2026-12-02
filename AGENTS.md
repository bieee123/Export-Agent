# Aturan Proyek: Ponytail + Security Audit

Berlaku untuk setiap perubahan kode di repo ini, termasuk perubahan kecil. Tidak ada kode yang dianggap selesai sebelum melewati dua gate di bawah.

## Gate 1 — Ponytail

1. Sebelum menulis kode, **panggil `skill("ponytail")` secara eksplisit** dan pakai mode `full`. Jangan hanya mengandalkan mode yang kebetulan sudah aktif. Lakukan ini di awal setiap task yang menulis atau mengubah kode.
2. Baca kode dan semua pemanggil yang terdampak. Tentukan scope: callers, tests, fixtures, config, exports.
3. Terapkan perubahan terkecil yang lengkap. Jangan tambah fitur, abstraksi, dependency, atau opsi yang tidak diminta.
4. Selesaikan semua bagian yang rusak: caller, test, fixture, migrasi, dokumentasi yang terpengaruh.
5. Logika non-trivial wajib punya satu test atau assert-based self-check.
6. Jika skill `ponytail` tidak tersedia, pasang dulu dari paket `@dietrichgebert/ponytail` sebelum menulis kode.

## Aturan ukuran dan pemecahan file (maintainability)

1. **Satu file satu tanggung jawab.** Nama file harus menjelaskan isinya. Jika sulit diberi nama, file itu sudah terlalu besar.
2. **Batas keras:**
   - backend: 250 baris per file;
   - router/handler: 150 baris;
   - komponen frontend: 150 baris;
   - hook frontend: 80 baris;
   - fungsi: 40 baris;
   - parameter posisi fungsi: 5 (keyword-only harus jelas dan satu operasi);
   - kedalaman nesting: 3;
   - kompleksitas siklomatik: 10.
3. File yang sudah mencapai **80% batas** tidak boleh ditambah lagi. Pecah dulu per tanggung jawab, lalu baru tambah fitur.
4. Satu use case per file di `service/`, satu aturan per file di `validator/rules/`, satu faktor per file di `factors/`, satu repo per tabel utama.
5. Jangan campur lapisan: SQL hanya di `repo/`, HTTP/LLM hanya di `gateways/`, aturan murni hanya di `domain/`, orkestrasi di `service/`.
6. File migrasi, klien API hasil generate, fixture, dan data uji dikecualikan dari batas ukuran.
7. `backend/src/app/config/limits.py` dan `backend/scripts/check_limits.py` adalah penegak batas. Jangan menambah pengecualian diam-diam; jika batas berubah, ubah keduanya dan dokumentasikan alasannya.
8. Setelah memecah file, jalankan unit test modul terkait dan E2E. Pemecahan tidak boleh mengubah perilaku.

## Gate 2 — Security audit (Cloudflare)

1. Setelah implementasi dan test lulus, **panggil `skill("security-audit")` secara eksplisit** dan review kode yang berubah. Jangan hanya mengandalkan skill yang masih aktif dari task sebelumnya.
2. Gunakan **guidance mode** untuk mereview kode yang berubah. Jalankan **full audit mode** hanya jika user meminta audit atau pen-test penuh.
3. Minimal periksa area yang relevan dengan perubahan:
   - autentikasi, sesi, peran, dan isolasi tenant/RLS;
   - validasi input, injection, SSRF, dan fetcher;
   - query database dan parameterisasi;
   - XSS, sanitasi HTML email, dan rendering frontend;
   - secret, PII, dan isi log;
   - batas kepercayaan LLM: prompt injection, tool/action boundary, dan output schema;
   - upload file/CSV, rate limit, budget, dan kill switch;
   - dependency dan konfigurasi yang berubah.
4. Perbaiki semua temuan `confirmed` sebelum menyatakan selesai. Jika belum bisa diperbaiki, hentikan dan laporkan sebagai blocker.
5. Jika skill `security-audit` tidak tersedia, pasang dulu mengikuti README repo Cloudflare (<https://github.com/cloudflare/security-audit-skill>) dan pastikan skill muncul di daftar skill sebelum menulis kode.

## Gate 3 — End-to-end milestone gate

1. Setelah satu bagian atau milestone selesai, jalankan **end-to-end test** untuk alur nyata yang terpengaruh, bukan hanya unit test.
2. Cocokkan hasil dengan plan, acceptance criteria, dan Definition of Done milestone tersebut.
3. Jika hasil belum sesuai, perbaiki lalu jalankan E2E lagi. **Loop sampai lulus.** Jangan mulai bagian berikutnya sebelum gate ini lulus.
4. Jika gagal karena blocker eksternal atau tiga kali kegagalan dengan penyebab yang sama, berhenti dan laporkan blocker. Jangan lanjut ke step berikutnya dan jangan mengklaim selesai.
5. Catat hasil E2E terakhir di ringkasan penyelesaian: perintah, hasil, dan bukti alur yang diuji.

## Context handover (>600k)

1. Pantau penggunaan context. Saat sudah melewati **600.000 token** atau harness menunjukkan context mendekati batas, berhenti sebelum memulai pekerjaan besar berikutnya.
2. Beri tahu user secara eksplisit bahwa context sudah melewati ambang dan handover akan disiapkan.
3. Buat `docs/handover/HANDOVER-<YYYY-MM-DD-HHmm>.md` berisi:
   - status milestone dan apa yang sudah/belum lulus E2E;
   - file yang berubah dan perintah test terakhir;
   - keputusan arsitektur dan pertanyaan terbuka;
   - blocker, risiko, dan next step yang paling kecil;
   - perintah untuk menjalankan ulang project.
4. Ringkas handover di chat dan beri instruksi new session: baca `AGENTS.md`, file handover, PRD, dan ERD sebelum bekerja.
5. Jangan memulai task besar baru setelah ambang tercapai; selesaikan handover lebih dulu.
6. Jika angka token pasti tidak tersedia, gunakan estimasi konservatif dari ukuran percakapan dan beri tahu user sebelum ambang.

## Definition of Done

- [ ] Gate Ponytail dijalankan.
- [ ] Tidak ada file/fungsi melebihi batas; file besar sudah dipecah.
- [ ] Test, lint, dan typecheck yang relevan lulus.
- [ ] Security review dijalankan pada diff.
- [ ] Temuan `confirmed` sudah diperbaiki atau dilaporkan sebagai blocker.
- [ ] E2E untuk bagian/milestone yang selesai lulus dan sesuai plan.
- [ ] Bagian berikutnya belum dimulai sebelum E2E lulus.
- [ ] Respons akhir menyertakan baris `Security review: ...` (temuan, perbaikan, atau `no findings`).

## Pengecualian

- Perubahan dokumen saja tanpa kode: security review tidak wajib.
- Perubahan kode trivial tetap melewati security review singkat, minimal untuk secret, injection, authz, dan data exposure.
- Perubahan dokumen atau aturan tidak memerlukan E2E aplikasi, kecuali mengubah perilaku kode.
