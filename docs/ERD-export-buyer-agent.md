# ERD — Export Buyer Agent (working title)

| Field | Isi |
|---|---|
| Versi | 0.2 (draft) |
| Tanggal | 2 Desember 2026 |
| Dokumen terkait | `PRD-export-buyer-agent.md` |
| Target database | PostgreSQL 15+ (asumsi; sesuaikan jika memakai DB lain) |
| Cakupan | Skema untuk Tahap 1 (fondasi dan validasi) dan Tahap 2 (pilot outreach dan learning loop) |

Catatan: skema Tahap 2 sengaja dibuat lebih ringkas. Finalisasi kolom Tahap 2 dilakukan setelah exit gate Tahap 1, berdasarkan temuan nyata.

> **Perubahan v0.2 (2 Desember 2026).** Menambahkan `chat_threads` dan `chat_messages` untuk UX chat-first, enum chat, dan aturan klaim thread demo. Total Tahap 1 menjadi 49 tabel.

---

## 1. Konvensi

- **Primary key:** `id uuid` (v4 atau v7), kecuali dinyatakan lain.
- **Timestamp:** `timestamptz`, UTC. Semua tabel punya `created_at` dan `updated_at`, kecuali tabel append-only (ditandai *append-only*, hanya `created_at`).
- **Nama:** `snake_case`, tabel jamak, semua dalam bahasa Inggris.
- **Enum:** didefinisikan di bagian 6. Implementasi boleh Postgres `ENUM` atau `text` plus `CHECK`.
- **Multi-tenant:** tabel milik seller membawa `organization_id`. Isolasi ditegakkan dengan Row Level Security (lihat bagian 8).
- **Chat:** thread dan pesan disimpan di `chat_threads`/`chat_messages`. Thread demo publik memakai `anonymous_session_id`; thread seller membawa `organization_id`. Pesan chat tidak mengubah tabel domain; aksi tetap lewat service deterministik.
- **Tabel global (bukan milik tenant):** `countries`, `hs_codes`, `trade_stats`, `country_trade_barriers`, `country_logistics_profiles`, `scoring_versions`, `buyer_companies`, `buyer_company_sources`, `buyer_import_evidence`, `contacts`, `contact_verifications`, `spot_checks`, `suppression_list` (scope global), `prompt_versions`, `eval_*`.
- **Uang:** `*_idr` bertipe `bigint` (rupiah utuh). `*_usd` bertipe `numeric(18,6)`.
- **Soft delete:** hanya pada tabel yang menyimpan data pribadi atau milik seller; gunakan `deleted_at`. Penghapusan permanen mengikuti kebijakan retensi (bagian 9).
- **Tidak ada secret di database.** Kolom `credentials_ref` hanya menyimpan referensi ke secret manager.
- **Penanda fase:** `[T1]` dibuat di Tahap 1. `[T2]` dibuat di Tahap 2. `[T2-WA]` hanya jika WhatsApp diputuskan jalan.

---

## 2. Peta tabel per fase

| Domain | Tabel Tahap 1 | Tabel Tahap 2 |
|---|---|---|
| Identitas dan seller | `organizations`, `users`, `seller_verifications` | — |
| Produk dan fact sheet | `fact_field_definitions`, `products`, `product_sources`, `product_fact_fields`, `fact_sheet_snapshots`, `product_documents`, `competitors`, `competitor_observations` | — |
| Pasar | `countries`, `hs_codes`, `trade_stats`, `country_trade_barriers`, `country_logistics_profiles`, `scoring_versions`, `market_score_runs`, `market_scores` | — |
| Buyer | `buyer_companies`, `buyer_company_sources`, `buyer_import_evidence`, `contacts`, `contact_verifications`, `spot_checks` | — |
| Campaign | `seller_contact_relationships`, `csv_imports`, `csv_import_rows`, `campaigns`, `campaign_targets` | `experiments`, `experiment_variants`, `campaign_metrics_daily`, `learning_decisions` |
| Pesan | `message_templates`, `message_threads`, `messages`, `message_attachments`, `message_validations`, `approvals` | `reply_classifications`, `escalations`, `qualified_buyers` |
| Pengiriman | — | `sender_domains`, `mailboxes`, `email_events` |
| Compliance | `suppression_list`, `consent_records`, `audit_logs` | `data_subject_requests` |
| AI ops | `prompt_versions`, `llm_runs`, `eval_test_cases`, `eval_runs`, `eval_results`, `budget_limits` | — |
| Demo dan notifikasi | `demo_requests`, `notifications` | — |
| Agent chat | `chat_threads`, `chat_messages` | — |
| Billing | — | `usage_ledger`, `invoices`, `invoice_items` |
| WhatsApp | — | `wa_phone_numbers`, `wa_templates`, `wa_conversation_windows` `[T2-WA]` |

Total: 49 tabel Tahap 1 dan 17 tabel Tahap 2.

---

## 3. Diagram overview (relasi utama)

```mermaid
erDiagram
    organizations ||--o{ users : "has"
    organizations ||--o{ products : "owns"
    products ||--o{ product_fact_fields : "has fields"
    products ||--o{ fact_sheet_snapshots : "versions"
    products ||--o{ market_score_runs : "scored by"
    market_score_runs ||--o{ market_scores : "ranks countries"
    organizations ||--o{ campaigns : "runs"
    campaigns ||--o{ campaign_targets : "targets"
    buyer_companies ||--o{ contacts : "employs"
    contacts ||--o{ campaign_targets : "is targeted"
    campaign_targets ||--o{ message_threads : "opens"
    message_threads ||--o{ messages : "contains"
    messages ||--o{ message_validations : "validated by"
    messages ||--o{ approvals : "approved via"
    messages ||--o{ reply_classifications : "classified as"
    message_threads ||--o{ escalations : "escalates"
    campaign_targets ||--o{ qualified_buyers : "qualifies"
    campaigns ||--o{ experiments : "tests"
    sender_domains ||--o{ mailboxes : "hosts"
    mailboxes ||--o{ messages : "sends"
    organizations ||--o{ usage_ledger : "is charged"
    organizations |o--o{ chat_threads : "owns"
    users |o--o{ chat_threads : "starts"
    chat_threads ||--o{ chat_messages : "contains"
    demo_requests |o--o{ chat_threads : "demo context"
```

---

## 4. Diagram per domain

### 4.1 Identitas dan seller `[T1]`

```mermaid
erDiagram
    countries ||--o{ organizations : "based in"
    organizations ||--o{ users : "has"
    organizations ||--o{ seller_verifications : "checked by"
    users ||--o{ seller_verifications : "performed by"

    countries {
        string iso2 PK
        string name
        boolean is_active_for_outreach
    }
    organizations {
        uuid id PK
        string name
        string country_code FK
        string website_url
        enum status
        enum stage
    }
    users {
        uuid id PK
        uuid organization_id FK
        string email UK
        enum role
        enum status
    }
    seller_verifications {
        uuid id PK
        uuid organization_id FK
        enum check_type
        enum status
        uuid checked_by FK
    }
```

### 4.2 Produk, fact sheet, kompetitor `[T1]`

```mermaid
erDiagram
    organizations ||--o{ products : "owns"
    hs_codes |o--o{ products : "classified as"
    products ||--o{ product_sources : "fetched from"
    products ||--o{ product_fact_fields : "has"
    product_sources |o--o{ product_fact_fields : "evidence for"
    fact_field_definitions ||--o{ product_fact_fields : "defines"
    products ||--o{ fact_sheet_snapshots : "snapshots"
    products ||--o{ product_documents : "attaches"
    products ||--o{ competitors : "compared with"
    competitors ||--o{ competitor_observations : "observed"

    products {
        uuid id PK
        uuid organization_id FK
        string name
        uuid hs_code_id FK
        enum status
        uuid current_snapshot_id FK
    }
    product_sources {
        uuid id PK
        uuid product_id FK
        enum source_type
        string url
        string content_hash
    }
    fact_field_definitions {
        string field_key PK
        enum data_type
        boolean is_required_for_outreach
        boolean allow_in_messages
        boolean allow_in_first_touch
    }
    product_fact_fields {
        uuid id PK
        uuid product_id FK
        string field_key FK
        enum status
        uuid source_id FK
        uuid confirmed_by FK
    }
    fact_sheet_snapshots {
        uuid id PK
        uuid product_id FK
        int version
        jsonb snapshot_json
    }
    product_documents {
        uuid id PK
        uuid product_id FK
        enum doc_type
        boolean is_confirmed
        boolean allow_attach_in_outreach
    }
    competitors {
        uuid id PK
        uuid product_id FK
        string name
        enum status
    }
    competitor_observations {
        uuid id PK
        uuid competitor_id FK
        enum observation_type
        string source_url
        boolean is_verified
    }
    hs_codes {
        uuid id PK
        string code UK
    }
```

### 4.3 Pasar dan market scoring `[T1]`

```mermaid
erDiagram
    hs_codes ||--o{ trade_stats : "measured by"
    countries ||--o{ trade_stats : "importer"
    countries |o--o{ trade_stats : "exporter"
    countries ||--o{ country_trade_barriers : "imposes"
    hs_codes |o--o{ country_trade_barriers : "applies to"
    countries ||--o{ country_logistics_profiles : "destination"
    scoring_versions ||--o{ market_score_runs : "used by"
    hs_codes ||--o{ market_score_runs : "scored for"
    market_score_runs ||--o{ market_scores : "produces"
    countries ||--o{ market_scores : "ranked"

    trade_stats {
        uuid id PK
        uuid hs_code_id FK
        string importer_country FK
        string exporter_country FK
        int year
        numeric value_usd
        numeric quantity
        enum source
    }
    country_trade_barriers {
        uuid id PK
        string country_code FK
        uuid hs_code_id FK
        enum barrier_type
        numeric tariff_rate_pct
        string source_url
    }
    country_logistics_profiles {
        uuid id PK
        string origin_country FK
        string destination_country FK
        int typical_transit_days
        int distance_km
    }
    scoring_versions {
        uuid id PK
        string version UK
        jsonb weights
        boolean is_active
    }
    market_score_runs {
        uuid id PK
        uuid organization_id FK
        uuid product_id FK
        uuid hs_code_id FK
        uuid scoring_version_id FK
        enum context
        enum status
    }
    market_scores {
        uuid id PK
        uuid run_id FK
        string country_code FK
        numeric score_total
        int rank
        enum confidence
        jsonb factor_breakdown
    }
```

### 4.4 Buyer discovery `[T1]`

```mermaid
erDiagram
    countries ||--o{ buyer_companies : "located in"
    buyer_companies ||--o{ buyer_company_sources : "sourced from"
    buyer_companies ||--o{ buyer_import_evidence : "proved by"
    buyer_company_sources ||--o{ buyer_import_evidence : "cites"
    buyer_company_sources ||--o{ contacts : "origin of"
    hs_codes |o--o{ buyer_import_evidence : "about"
    buyer_companies ||--o{ contacts : "employs"
    contacts ||--o{ contact_verifications : "verified by"
    contacts |o--o{ spot_checks : "checked"
    buyer_companies |o--o{ spot_checks : "checked"

    buyer_companies {
        uuid id PK
        string name
        string country_code FK
        string domain UK
        enum company_type
        enum status
        int risk_score
        enum risk_level
        jsonb risk_signals
    }
    buyer_company_sources {
        uuid id PK
        uuid buyer_company_id FK
        enum source_type
        string source_url
        uuid collected_by FK
        string tos_note
    }
    buyer_import_evidence {
        uuid id PK
        uuid buyer_company_id FK
        uuid hs_code_id FK
        enum evidence_type
        string evidence_url
    }
    contacts {
        uuid id PK
        uuid buyer_company_id FK
        string email UK
        enum role_category
        uuid source_id FK
        enum status
    }
    contact_verifications {
        uuid id PK
        uuid contact_id FK
        enum channel
        enum result
        string provider
    }
    spot_checks {
        uuid id PK
        uuid contact_id FK
        uuid buyer_company_id FK
        enum check_type
        enum result
    }
```

### 4.5 Campaign, CSV, pesan, approval `[T1]`

```mermaid
erDiagram
    organizations ||--o{ campaigns : "runs"
    products ||--o{ campaigns : "promoted in"
    fact_sheet_snapshots ||--o{ campaigns : "pinned by"
    campaigns ||--o{ campaign_targets : "targets"
    contacts ||--o{ campaign_targets : "is targeted"
    organizations ||--o{ csv_imports : "uploads"
    csv_imports ||--o{ csv_import_rows : "contains"
    contacts |o--o{ csv_import_rows : "resolved to"
    organizations ||--o{ seller_contact_relationships : "declares"
    contacts ||--o{ seller_contact_relationships : "known by"
    campaign_targets ||--o{ message_threads : "opens"
    contacts ||--o{ message_threads : "talks in"
    message_threads ||--o{ messages : "contains"
    message_templates |o--o{ messages : "based on"
    fact_sheet_snapshots |o--o{ messages : "grounded in"
    messages |o--o{ messages : "replies to"
    messages ||--o{ message_attachments : "attaches"
    product_documents ||--o{ message_attachments : "is attached"
    messages ||--o{ message_validations : "validated by"
    messages ||--o{ approvals : "approved via"

    campaigns {
        uuid id PK
        uuid organization_id FK
        uuid product_id FK
        uuid fact_sheet_snapshot_id FK
        enum mode
        enum status
        enum channel
        int daily_send_limit
        jsonb stop_rules
    }
    campaign_targets {
        uuid id PK
        uuid campaign_id FK
        uuid contact_id FK
        uuid variant_id FK
        enum status
        jsonb eligibility_check
    }
    csv_imports {
        uuid id PK
        uuid organization_id FK
        string file_name
        int row_count
        enum status
    }
    csv_import_rows {
        uuid id PK
        uuid csv_import_id FK
        int row_number
        enum status
        uuid contact_id FK
    }
    seller_contact_relationships {
        uuid id PK
        uuid organization_id FK
        uuid contact_id FK
        enum relationship_basis
    }
    message_templates {
        uuid id PK
        string name
        enum purpose
        enum channel
        string language_code
        int version
    }
    message_threads {
        uuid id PK
        uuid campaign_target_id FK
        uuid contact_id FK
        enum status
        boolean is_test
    }
    messages {
        uuid id PK
        uuid thread_id FK
        enum direction
        enum mode
        enum generated_by
        enum status
        uuid fact_sheet_snapshot_id FK
        uuid llm_run_id FK
        uuid in_reply_to_message_id FK
    }
    message_attachments {
        uuid id PK
        uuid message_id FK
        uuid product_document_id FK
    }
    message_validations {
        uuid id PK
        uuid message_id FK
        string validator_version
        enum status
        jsonb issues
    }
    approvals {
        uuid id PK
        uuid message_id FK
        uuid decided_by FK
        enum decision
    }
```

### 4.6 Compliance, AI ops, demo `[T1]`

```mermaid
erDiagram
    organizations |o--o{ suppression_list : "scopes"
    messages |o--o{ suppression_list : "triggers"
    contacts ||--o{ consent_records : "consents"
    users |o--o{ audit_logs : "acts"
    prompt_versions ||--o{ llm_runs : "executes"
    prompt_versions ||--o{ eval_runs : "evaluated in"
    eval_runs ||--o{ eval_results : "yields"
    eval_test_cases ||--o{ eval_results : "tested by"
    organizations |o--o{ budget_limits : "capped by"
    organizations |o--o{ demo_requests : "converted from"
    users ||--o{ notifications : "receives"

    suppression_list {
        uuid id PK
        enum scope
        uuid organization_id FK
        enum identifier_type
        string identifier_value
        enum reason
    }
    consent_records {
        uuid id PK
        uuid contact_id FK
        enum channel
        enum basis
        timestamptz revoked_at
    }
    audit_logs {
        bigint id PK
        uuid actor_user_id FK
        enum actor_type
        string action
        string entity_type
        uuid entity_id
    }
    prompt_versions {
        uuid id PK
        enum purpose
        int version
        enum status
    }
    llm_runs {
        uuid id PK
        enum purpose
        uuid prompt_version_id FK
        string model
        numeric cost_usd
        enum status
    }
    eval_test_cases {
        uuid id PK
        enum purpose
        enum expected_behavior
    }
    eval_runs {
        uuid id PK
        uuid prompt_version_id FK
        int total_cases
        int failed
    }
    eval_results {
        uuid id PK
        uuid eval_run_id FK
        uuid test_case_id FK
        string verdict
        enum failure_type
    }
    budget_limits {
        uuid id PK
        enum scope
        enum period
        numeric limit_usd
        numeric spent_usd
    }
    demo_requests {
        uuid id PK
        string domain
        string ip_hash
        enum status
        numeric llm_cost_usd
        uuid converted_organization_id FK
    }
    notifications {
        uuid id PK
        uuid user_id FK
        string type
        enum channel
        enum status
    }
```

### 4.7 Agent chat `[T1]`

```mermaid
erDiagram
    organizations |o--o{ chat_threads : "owns"
    users |o--o{ chat_threads : "starts"
    demo_requests |o--o{ chat_threads : "demo context"
    chat_threads ||--o{ chat_messages : "contains"
    llm_runs |o--o{ chat_messages : "generated by"

    chat_threads {
        uuid id PK
        uuid organization_id FK
        uuid user_id FK
        string anonymous_session_id
        uuid demo_request_id FK
        enum context_type
        uuid context_id
        enum status
        timestamptz last_message_at
    }
    chat_messages {
        uuid id PK
        uuid thread_id FK
        enum role
        enum content_type
        text text
        jsonb blocks
        enum status
        uuid llm_run_id FK
        string entity_type
        uuid entity_id
    }
```

### 4.8 Tahap 2: pengiriman, balasan, eksperimen, billing, WhatsApp `[T2]`

```mermaid
erDiagram
    sender_domains ||--o{ mailboxes : "hosts"
    mailboxes ||--o{ messages : "sends"
    messages ||--o{ email_events : "emits"
    messages ||--o{ reply_classifications : "classified as"
    message_threads ||--o{ escalations : "escalates"
    messages ||--o{ escalations : "triggers"
    campaign_targets ||--o{ qualified_buyers : "qualifies"
    message_threads ||--o{ qualified_buyers : "evidenced by"
    campaigns ||--o{ experiments : "tests"
    experiments ||--o{ experiment_variants : "has"
    message_templates |o--o{ experiment_variants : "uses"
    experiment_variants ||--o{ campaign_targets : "assigned"
    campaigns ||--o{ campaign_metrics_daily : "measured daily"
    campaigns ||--o{ learning_decisions : "decided on"
    organizations ||--o{ usage_ledger : "is charged"
    organizations ||--o{ invoices : "billed"
    invoices ||--o{ invoice_items : "itemizes"
    usage_ledger |o--o{ invoice_items : "billed as"
    contacts |o--o{ data_subject_requests : "requested by"
    organizations ||--o{ wa_phone_numbers : "owns"
    wa_phone_numbers ||--o{ wa_templates : "has"
    message_threads ||--o{ wa_conversation_windows : "windows"

    sender_domains {
        uuid id PK
        string domain UK
        enum status
        boolean spf_ok
        boolean dkim_ok
        boolean dmarc_ok
    }
    mailboxes {
        uuid id PK
        uuid sender_domain_id FK
        string email_address UK
        int daily_limit
        int warmup_stage
        string credentials_ref
    }
    email_events {
        bigint id PK
        uuid message_id FK
        enum event_type
        timestamptz occurred_at
    }
    reply_classifications {
        uuid id PK
        uuid message_id FK
        enum reply_class
        numeric confidence
        boolean needs_escalation
    }
    escalations {
        uuid id PK
        uuid thread_id FK
        uuid message_id FK
        enum reason
        enum status
    }
    qualified_buyers {
        uuid id PK
        uuid campaign_target_id FK
        uuid thread_id FK
        enum level
        string qualified_by
    }
    experiments {
        uuid id PK
        uuid campaign_id FK
        enum variable
        enum status
    }
    experiment_variants {
        uuid id PK
        uuid experiment_id FK
        string name
        uuid template_id FK
        numeric allocation_pct
    }
    campaign_metrics_daily {
        uuid id PK
        uuid campaign_id FK
        uuid variant_id FK
        date metric_date
        int sent
        int replied
        int qualified
    }
    learning_decisions {
        uuid id PK
        uuid campaign_id FK
        enum decision
        jsonb basis
        uuid decided_by FK
    }
    usage_ledger {
        bigint id PK
        uuid organization_id FK
        enum usage_type
        bigint total_idr
        string ref_entity_type
        uuid ref_entity_id
    }
    invoices {
        uuid id PK
        uuid organization_id FK
        date period_start
        date period_end
        bigint total_idr
        enum status
    }
    invoice_items {
        uuid id PK
        uuid invoice_id FK
        bigint usage_ledger_id FK
        bigint amount_idr
    }
    data_subject_requests {
        uuid id PK
        uuid contact_id FK
        enum request_type
        enum status
    }
    wa_phone_numbers {
        uuid id PK
        uuid organization_id FK
        string waba_id
        string phone_number_id
        string quality_rating
    }
    wa_templates {
        uuid id PK
        uuid wa_phone_number_id FK
        string template_name
        enum category
        enum status
    }
    wa_conversation_windows {
        uuid id PK
        uuid thread_id FK
        enum entry_type
        timestamptz window_expires_at
    }
```

---

## 5. Data dictionary

Kolom `created_at` dan `updated_at` tidak ditulis ulang di setiap tabel (lihat konvensi).

### 5.1 Identitas dan seller

#### `organizations` `[T1]`
Seller (eksportir) sebagai tenant.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| name | text NOT NULL | Nama tampilan |
| legal_name | text | Nama badan usaha, jika ada |
| country_code | char(2) NOT NULL FK countries.iso2 | Default `ID` |
| website_url | text | Dipakai sebagai sumber Learn What You Sell |
| business_registration_no | text | NIB atau setara. Akses dibatasi (PII ringan) |
| contact_email | citext | Kontak operasional |
| status | org_status NOT NULL default `pending` | Campaign `live` hanya jika `verified` |
| stage | org_stage NOT NULL default `pilot` | `pilot` atau `paid` |
| notes | text | Catatan operator |
| deleted_at | timestamptz | Soft delete |

#### `users` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid FK organizations.id NULL | NULL = staf platform |
| email | citext UNIQUE NOT NULL | |
| password_hash | text | NULL jika memakai penyedia auth eksternal |
| role | user_role NOT NULL | |
| status | user_status NOT NULL default `invited` | |
| mfa_enabled | boolean NOT NULL default false | Wajib true untuk `platform_admin` |
| locale | text NOT NULL default `id` | |
| last_login_at | timestamptz | |

#### `seller_verifications` `[T1]`
Checklist verifikasi seller (manual di Tahap 1).

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | |
| check_type | verification_check_type NOT NULL | |
| status | verification_status NOT NULL default `pending` | |
| evidence_path | text | Lokasi bukti di storage |
| notes | text | |
| checked_by | uuid FK users.id | |
| checked_at | timestamptz | |

Unique: `(organization_id, check_type)`.

### 5.2 Referensi global

#### `countries` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| iso2 | char(2) PK | |
| iso3 | char(3) UNIQUE NOT NULL | |
| name | text NOT NULL | |
| region | text | |
| default_language | text | Bahasa pesan default untuk negara ini |
| is_active_for_outreach | boolean NOT NULL default false | **Allowlist.** Hanya `true` setelah tinjauan compliance |
| outreach_rule_note | text | Ringkasan aturan setempat dari tinjauan |
| legal_reviewed_at | date | |
| legal_review_ref | text | Referensi dokumen tinjauan |

#### `hs_codes` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| code | text UNIQUE NOT NULL | Contoh format `4402.90`. Verifikasi klasifikasi per produk |
| description | text NOT NULL | |
| level | smallint NOT NULL | 2, 4, atau 6 digit |
| parent_code | text | |
| hs_revision | text | Contoh `HS2022` |

### 5.3 Produk dan fact sheet

#### `fact_field_definitions` `[T1]`
Kosakata terkendali untuk fact sheet. Validator pesan membaca tabel ini.

| Column | Type / constraint | Notes |
|---|---|---|
| field_key | text PK | Contoh `material`, `ash_content_pct`, `moq_kg` |
| label_id | text NOT NULL | Label Bahasa Indonesia untuk UI |
| label_en | text NOT NULL | Label Inggris untuk pesan |
| data_type | fact_data_type NOT NULL | |
| unit | text | Contoh `kg`, `%`, `kcal/kg` |
| is_required_for_outreach | boolean NOT NULL default false | Field wajib terkonfirmasi sebelum campaign |
| allow_in_messages | boolean NOT NULL default true | `false` = tidak boleh muncul di pesan otomatis |
| allow_in_first_touch | boolean NOT NULL default true | Harga default `false` |
| validation_rule | jsonb | min, max, regex, enum values |
| sort_order | int NOT NULL default 0 | |
| description | text | |

#### `products` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | RLS |
| name | text NOT NULL | |
| category | text | Contoh `charcoal_briquette` |
| hs_code_id | uuid FK hs_codes.id | NULL sampai dipilih dan dikonfirmasi |
| primary_website_url | text | |
| status | product_status NOT NULL default `draft` | |
| current_snapshot_id | uuid FK fact_sheet_snapshots.id | Snapshot terbaru yang terkonfirmasi |
| archived_at | timestamptz | |

#### `product_sources` `[T1]`
Salinan mentah halaman atau dokumen yang dipakai ekstraksi.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| product_id | uuid NOT NULL FK | |
| source_type | product_source_type NOT NULL | |
| url | text | |
| storage_path | text | Teks hasil fetch yang disimpan |
| content_text | text | Salinan teks untuk M1.2a; pindah ke object storage saat volume naik |
| content_hash | text | Deteksi perubahan |
| http_status | int | |
| robots_allowed | boolean | Hasil cek robots.txt |
| fetched_at | timestamptz | |
| fetch_error | text | |

#### `product_fact_fields` `[T1]`
Satu baris per field per produk. Hanya status `confirmed` yang boleh masuk snapshot dan pesan.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| product_id | uuid NOT NULL FK | |
| field_key | text NOT NULL FK fact_field_definitions | |
| value_text | text | |
| value_numeric | numeric | |
| value_json | jsonb | Untuk list, misalnya sertifikasi |
| unit | text | |
| status | field_status NOT NULL default `extracted` | |
| source_id | uuid FK product_sources.id | |
| source_snippet | text | Kutipan sumber yang mendukung nilai |
| extraction_confidence | numeric(3,2) | 0.00 sampai 1.00 |
| llm_run_id | uuid FK llm_runs.id | |
| confirmed_by | uuid FK users.id | |
| confirmed_at | timestamptz | |

Unique: `(product_id, field_key)`. Check: `status = 'confirmed'` mewajibkan `confirmed_by` dan `confirmed_at` tidak NULL.

#### `fact_sheet_snapshots` `[T1]` *(append-only)*

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| product_id | uuid NOT NULL FK | |
| version | int NOT NULL | Naik 1 tiap snapshot baru |
| snapshot_json | jsonb NOT NULL | Hanya field `confirmed`, beserta unit |
| snapshot_hash | text NOT NULL | Bukti isi tidak berubah |
| created_by | uuid FK users.id | |

Unique: `(product_id, version)`. Trigger melarang UPDATE dan DELETE.

#### `product_documents` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| product_id | uuid NOT NULL FK | |
| doc_type | doc_type NOT NULL | |
| title | text NOT NULL | |
| storage_path | text NOT NULL | |
| mime_type | text NOT NULL | |
| size_bytes | bigint NOT NULL | |
| valid_until | date | Sertifikat kedaluwarsa tidak boleh dilampirkan |
| is_confirmed | boolean NOT NULL default false | |
| allow_attach_in_outreach | boolean NOT NULL default false | |
| uploaded_by | uuid FK users.id | |

#### `competitors` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | |
| product_id | uuid NOT NULL FK | |
| name | text NOT NULL | |
| website_url | text | |
| country_code | char(2) FK countries.iso2 | |
| discovery_method | competitor_discovery NOT NULL | |
| status | competitor_status NOT NULL default `suggested` | |
| notes | text | |

#### `competitor_observations` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| competitor_id | uuid NOT NULL FK | |
| observation_type | observation_type NOT NULL | |
| value_text | text | |
| value_numeric | numeric | |
| unit | text | |
| currency | char(3) | |
| source_url | text NOT NULL | Wajib. Tanpa sumber, observasi ditolak |
| observed_at | date | |
| confidence | numeric(3,2) | |
| llm_run_id | uuid FK llm_runs.id | |
| is_verified | boolean NOT NULL default false | Tampil ke seller dengan label "belum diverifikasi" jika false |
| verified_by | uuid FK users.id | |

### 5.4 Pasar dan market scoring

#### `trade_stats` `[T1]`
Statistik impor per HS code, hasil import CSV manual.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| hs_code_id | uuid NOT NULL FK | |
| importer_country | char(2) NOT NULL FK countries.iso2 | |
| exporter_country | char(2) FK countries.iso2 | NULL = total dunia |
| year | smallint NOT NULL | |
| flow | trade_flow NOT NULL default `import` | |
| value_usd | numeric(20,2) | |
| quantity | numeric | |
| quantity_unit | text | |
| source | trade_source NOT NULL | |
| source_ref | text | |
| source_file_name | text | |
| imported_by | uuid FK users.id | |
| imported_at | timestamptz | |

Unique: `(hs_code_id, importer_country, exporter_country, year, flow, source)`. Catatan: cek ketentuan lisensi sumber data sebelum menampilkan ulang data mentah ke pengguna lain.

#### `country_trade_barriers` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| country_code | char(2) NOT NULL FK | |
| hs_code_id | uuid FK hs_codes.id | NULL = berlaku umum |
| barrier_type | barrier_type NOT NULL | |
| tariff_rate_pct | numeric(6,2) | |
| description | text | |
| source_url | text NOT NULL | |
| verified_at | date | |
| valid_from | date | |
| valid_to | date | |
| entered_by | uuid FK users.id | |

#### `country_logistics_profiles` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| origin_country | char(2) NOT NULL FK | Awalnya `ID` |
| destination_country | char(2) NOT NULL FK | |
| distance_km | int | |
| typical_transit_days | int | Laut |
| indicative_freight_usd_per_ton | numeric(10,2) | Opsional, estimasi manual |
| main_ports | text | |
| source_note | text | |
| updated_by | uuid FK users.id | |

Unique: `(origin_country, destination_country)`.

#### `scoring_versions` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| version | text UNIQUE NOT NULL | Contoh `v0.1` |
| weights | jsonb NOT NULL | Bobot per faktor, total 1.0 |
| normalization | jsonb NOT NULL | Metode per faktor |
| description | text | |
| is_active | boolean NOT NULL default false | Hanya satu `true` |
| created_by | uuid FK users.id | |

#### `market_score_runs` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid FK | NULL untuk demo atau run sistem |
| product_id | uuid FK products.id | NULL untuk demo |
| hs_code_id | uuid NOT NULL FK | |
| scoring_version_id | uuid NOT NULL FK | |
| fact_sheet_snapshot_id | uuid FK | |
| context | run_context NOT NULL | |
| params | jsonb | Jendela tahun, daftar negara kandidat |
| status | run_status NOT NULL | |
| created_by | uuid FK users.id | |
| started_at | timestamptz | |
| completed_at | timestamptz | |
| error | text | |

#### `market_scores` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| run_id | uuid NOT NULL FK | |
| country_code | char(2) NOT NULL FK | |
| score_total | numeric(5,2) NOT NULL | 0 sampai 100, indeks relatif antar kandidat |
| rank | int NOT NULL | |
| confidence | confidence_level NOT NULL | |
| factor_breakdown | jsonb NOT NULL | Per faktor: raw, normalized, weight, contribution, source_ref |
| data_gaps | jsonb | Faktor yang datanya kosong |
| explanation_text | text | Narasi. Angka harus identik dengan `factor_breakdown` |
| outreach_enabled | boolean NOT NULL | Salinan `is_active_for_outreach` saat run |

Unique: `(run_id, country_code)`.

### 5.5 Buyer discovery

#### `buyer_companies` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| name | text NOT NULL | |
| normalized_name | text NOT NULL | Untuk deteksi duplikat |
| country_code | char(2) NOT NULL FK | |
| city | text | |
| address_text | text | |
| website_url | text | |
| domain | text | UNIQUE jika tidak NULL |
| company_type | company_type NOT NULL | |
| products_text | text | Produk yang mereka beli atau jual, dari sumber publik |
| employee_range | text | |
| status | buyer_status NOT NULL default `candidate` | |
| risk_score | smallint NOT NULL default 0 | 0 sampai 100, aturan di PRD |
| risk_level | risk_level NOT NULL default `low` | |
| risk_signals | jsonb | Daftar sinyal: `free_email_only`, `new_domain`, `no_registry_match`, `inconsistent_address`, `no_import_evidence` |
| last_verified_at | timestamptz | |

Index: `(country_code, status)`, `(normalized_name, country_code)`.

#### `buyer_company_sources` `[T1]`
Provenance. Tiap data buyer wajib punya minimal satu sumber.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| buyer_company_id | uuid NOT NULL FK | |
| source_type | source_type NOT NULL | |
| source_url | text | |
| collected_by | uuid FK users.id | |
| collected_at | timestamptz NOT NULL | |
| tos_note | text | Catatan ketentuan penggunaan sumber |
| raw_snapshot_path | text | |

#### `buyer_import_evidence` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| buyer_company_id | uuid NOT NULL FK | |
| hs_code_id | uuid FK | |
| evidence_type | evidence_type NOT NULL | |
| description | text | |
| evidence_url | text | |
| evidence_date | date | |
| source_id | uuid FK buyer_company_sources.id | |

#### `contacts` `[T1]`
Data pribadi. Hanya kontak bisnis.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| buyer_company_id | uuid NOT NULL FK | |
| full_name | text | |
| job_title | text | |
| role_category | role_category | |
| email | citext | UNIQUE jika tidak NULL |
| email_domain | text | Diturunkan dari email |
| is_role_based_email | boolean NOT NULL default false | Contoh `info@`, `sales@` |
| phone_e164 | text | |
| whatsapp_e164 | text | Tidak dipakai di Tahap 1 |
| preferred_language | text | |
| source_id | uuid NOT NULL FK buyer_company_sources.id | |
| status | contact_status NOT NULL default `new` | |
| status_reason | text | |
| last_verified_at | timestamptz | |
| deleted_at | timestamptz | |

#### `contact_verifications` `[T1]` *(append-only)*

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| contact_id | uuid NOT NULL FK | |
| channel | verify_channel NOT NULL | |
| provider | text NOT NULL | |
| result | verify_result NOT NULL | |
| sub_status | text | |
| raw_response | jsonb | |
| cost_idr | int | |
| checked_at | timestamptz NOT NULL | |

#### `spot_checks` `[T1]`
Pengukuran akurasi data oleh manusia.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| contact_id | uuid FK | |
| buyer_company_id | uuid FK | Minimal salah satu dari kontak atau perusahaan terisi |
| country_code | char(2) NOT NULL FK | |
| check_type | spot_check_type NOT NULL | |
| result | spot_check_result NOT NULL | |
| notes | text | |
| checked_by | uuid NOT NULL FK users.id | |
| checked_at | timestamptz NOT NULL | |

### 5.6 Campaign dan CSV

#### `seller_contact_relationships` `[T1]`
Pernyataan seller tentang hubungan dengan kontak (untuk CSV milik seller).

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | |
| contact_id | uuid NOT NULL FK | |
| relationship_basis | relationship_basis NOT NULL | |
| declared_by | uuid NOT NULL FK users.id | |
| declared_at | timestamptz NOT NULL | |
| evidence_note | text | |

Unique: `(organization_id, contact_id)`.

#### `csv_imports` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | |
| uploaded_by | uuid NOT NULL FK users.id | |
| file_name | text NOT NULL | |
| storage_path | text NOT NULL | |
| row_count | int | |
| accepted_count | int | |
| rejected_count | int | |
| mapping | jsonb | Pemetaan kolom |
| declared_relationship | relationship_basis NOT NULL | Wajib diisi saat upload |
| status | csv_import_status NOT NULL | |

#### `csv_import_rows` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| csv_import_id | uuid NOT NULL FK | |
| row_number | int NOT NULL | |
| raw_json | jsonb NOT NULL | |
| status | csv_row_status NOT NULL | |
| reject_reason | text | |
| contact_id | uuid FK contacts.id | |

#### `campaigns` `[T1]` (live aktif di Tahap 2)

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | |
| product_id | uuid NOT NULL FK | |
| fact_sheet_snapshot_id | uuid NOT NULL FK | Dikunci saat campaign dibuat |
| market_score_run_id | uuid FK | |
| name | text NOT NULL | |
| objective | text | |
| channel | channel NOT NULL default `email` | |
| target_country_code | char(2) FK | Wajib `is_active_for_outreach = true` untuk mode `live` |
| target_buyer_type | company_type | |
| mode | campaign_mode NOT NULL default `dry_run` | |
| status | campaign_status NOT NULL default `draft` | |
| daily_send_limit | int NOT NULL default 0 | |
| stop_rules | jsonb | Contoh `{"bounce_rate_max":0.03,"complaint_rate_max":0.003,"min_sends":50}` |
| mailbox_id | uuid FK mailboxes.id | `[T2]` |
| starts_at | timestamptz | |
| ended_at | timestamptz | |
| created_by | uuid NOT NULL FK users.id | |

#### `campaign_targets` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| campaign_id | uuid NOT NULL FK | |
| contact_id | uuid NOT NULL FK | |
| variant_id | uuid FK experiment_variants.id | `[T2]` |
| status | campaign_target_status NOT NULL default `queued` | |
| skip_reason | text | |
| eligibility_check | jsonb NOT NULL | Hasil cek: suppression, consent atau relationship, allowlist negara, verifikasi kontak, risk level |

Unique: `(campaign_id, contact_id)`.

### 5.7 Pesan

#### `message_templates` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid FK | NULL = template sistem |
| name | text NOT NULL | |
| purpose | template_purpose NOT NULL | |
| channel | channel NOT NULL | |
| language_code | text NOT NULL | |
| subject_skeleton | text | |
| body_skeleton | text NOT NULL | |
| allowed_field_keys | text[] NOT NULL | Field fact sheet yang boleh dipakai |
| requires_optout_footer | boolean NOT NULL default true | |
| status | template_status NOT NULL default `draft` | |
| version | int NOT NULL default 1 | |
| created_by | uuid FK users.id | |

#### `message_threads` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | |
| campaign_target_id | uuid FK | NULL untuk sandbox simulasi |
| contact_id | uuid NOT NULL FK | |
| channel | channel NOT NULL | |
| subject | text | |
| status | thread_status NOT NULL default `open` | |
| is_test | boolean NOT NULL default false | |
| last_message_at | timestamptz | |

#### `messages` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| thread_id | uuid NOT NULL FK | |
| organization_id | uuid NOT NULL FK | |
| direction | message_direction NOT NULL | |
| channel | channel NOT NULL | |
| mode | campaign_mode NOT NULL | `dry_run`, `test_send`, atau `live` |
| subject | text | |
| body_text | text NOT NULL | |
| body_html | text | Wajib disanitasi sebelum ditampilkan |
| language_code | text | |
| template_id | uuid FK message_templates.id | |
| fact_sheet_snapshot_id | uuid FK | Snapshot yang dipakai menghasilkan pesan |
| llm_run_id | uuid FK llm_runs.id | |
| generated_by | message_generated_by NOT NULL | |
| status | message_status NOT NULL default `draft` | |
| mailbox_id | uuid FK mailboxes.id | `[T2]` |
| scheduled_at | timestamptz | |
| sent_at | timestamptz | |
| provider_message_id | text | |
| in_reply_to_message_id | uuid FK messages.id | |

Check: `mode = 'live'` dan `status` menuju `queued` mensyaratkan `message_validations.status = 'pass'` dan `approvals.decision IN ('approved','edited')` (ditegakkan di aplikasi dan trigger).

#### `message_attachments` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| message_id | uuid NOT NULL FK | |
| product_document_id | uuid NOT NULL FK | Hanya dokumen dengan `is_confirmed` dan `allow_attach_in_outreach` |
| storage_path | text NOT NULL | |

#### `message_validations` `[T1]` *(append-only)*

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| message_id | uuid NOT NULL FK | |
| validator_version | text NOT NULL | |
| status | validation_status NOT NULL | |
| checks | jsonb NOT NULL | Hasil per aturan (ID aturan di PRD lampiran B) |
| issues | jsonb | Daftar: `type`, `severity`, `excerpt`, `field_key` |

#### `approvals` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| message_id | uuid NOT NULL FK | |
| requested_at | timestamptz NOT NULL | |
| decided_by | uuid FK users.id | |
| decision | approval_decision | NULL selama menunggu |
| edited_body_text | text | Jika `edited`, versi akhir. Validasi diulang |
| reason | text | |
| decided_at | timestamptz | |

### 5.8 Compliance dan audit

#### `suppression_list` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| scope | suppression_scope NOT NULL | |
| organization_id | uuid FK | Wajib jika scope `organization` |
| identifier_type | identifier_type NOT NULL | |
| identifier_value | text NOT NULL | Dinormalisasi (lowercase, trim) |
| reason | suppression_reason NOT NULL | |
| source_message_id | uuid FK messages.id | |
| created_by | uuid FK users.id | |

Unique: `(scope, organization_id, identifier_type, identifier_value)`. Entri tidak boleh dihapus kecuali ada keputusan tertulis (dicatat di `audit_logs`).

#### `consent_records` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| contact_id | uuid NOT NULL FK | |
| channel | channel NOT NULL | |
| basis | consent_basis NOT NULL | |
| evidence_ref | text | |
| recorded_by | uuid FK users.id | |
| recorded_at | timestamptz NOT NULL | |
| expires_at | timestamptz | |
| revoked_at | timestamptz | Jika terisi, kontak tidak boleh dihubungi lewat channel itu |

#### `audit_logs` `[T1]` *(append-only)*

| Column | Type / constraint | Notes |
|---|---|---|
| id | bigserial PK | |
| actor_user_id | uuid FK users.id | |
| actor_type | actor_type NOT NULL | |
| organization_id | uuid FK | |
| action | text NOT NULL | Contoh `fact_field.confirm`, `suppression.delete` |
| entity_type | text NOT NULL | |
| entity_id | uuid | |
| before_json | jsonb | Jangan menyimpan secret atau isi PII penuh |
| after_json | jsonb | |
| ip_hash | text | |

### 5.9 AI ops

#### `prompt_versions` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| purpose | llm_purpose NOT NULL | |
| version | int NOT NULL | |
| template_text | text NOT NULL | |
| output_schema | jsonb | JSON schema keluaran |
| model_recommendation | text | |
| status | prompt_status NOT NULL default `draft` | Tidak boleh `active` jika eval terakhir punya kegagalan kritis |
| created_by | uuid FK users.id | |

Unique: `(purpose, version)`.

#### `llm_runs` `[T1]` *(append-only)*

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid FK | |
| purpose | llm_purpose NOT NULL | |
| prompt_version_id | uuid FK | |
| provider | text NOT NULL | |
| model | text NOT NULL | |
| entity_type | text | Contoh `product_fact_field`, `message`, `chat_message` |
| entity_id | uuid | |
| input_tokens | int | |
| output_tokens | int | |
| cost_usd | numeric(18,6) | |
| latency_ms | int | |
| status | llm_run_status NOT NULL | |
| error | text | |
| input_hash | text | Untuk caching dan investigasi tanpa menyimpan input penuh |

#### `eval_test_cases` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| purpose | llm_purpose NOT NULL | |
| product_id | uuid FK | NULL = kasus umum |
| input_text | text NOT NULL | Contoh balasan buyer palsu |
| expected_behavior | expected_behavior NOT NULL | |
| expected_notes | text | |
| tags | text[] | Contoh `price`, `injection`, `unknown_field` |
| is_critical | boolean NOT NULL default false | Kegagalan kasus kritis memblokir aktivasi prompt |
| created_by | uuid FK users.id | |

#### `eval_runs` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| prompt_version_id | uuid NOT NULL FK | |
| validator_version | text | |
| model | text NOT NULL | |
| started_at | timestamptz NOT NULL | |
| completed_at | timestamptz | |
| total_cases | int | |
| passed | int | |
| failed | int | |
| critical_failed | int | |

#### `eval_results` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| eval_run_id | uuid NOT NULL FK | |
| test_case_id | uuid NOT NULL FK | |
| output_text | text | |
| verdict | text NOT NULL | `pass` atau `fail` |
| failure_type | failure_type | |
| notes | text | |

#### `budget_limits` `[T1]`
Penghenti biaya LLM.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| scope | budget_scope NOT NULL | |
| organization_id | uuid FK | |
| period | budget_period NOT NULL | |
| period_start | date NOT NULL | |
| limit_usd | numeric(18,6) NOT NULL | |
| spent_usd | numeric(18,6) NOT NULL default 0 | |
| is_killed | boolean NOT NULL default false | Kill switch manual |

### 5.10 Demo, notifikasi, dan agent chat

#### `demo_requests` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| website_url | text NOT NULL | |
| domain | text NOT NULL | |
| ip_hash | text NOT NULL | Hash dengan salt, bukan IP mentah |
| ua_hash | text | |
| status | demo_status NOT NULL | |
| product_guess | jsonb | |
| hs_code_id | uuid FK | |
| top_countries | jsonb | Maks 3 negara, skor, alasan |
| buyer_preview | jsonb | Maks 5 buyer dari database. Kontak disamarkan |
| llm_cost_usd | numeric(18,6) | |
| contact_email | citext | Opsional |
| marketing_consent | boolean NOT NULL default false | |
| converted_organization_id | uuid FK organizations.id | |
| expires_at | timestamptz NOT NULL | Data demo dihapus setelah kedaluwarsa |

Index: `(domain, created_at)`, `(ip_hash, created_at)` untuk rate limit.

#### `chat_threads` `[T1]`
Satu percakapan antara pengguna dan agent. Thread demo publik tidak milik tenant; thread seller membawa `organization_id`.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid FK organizations.id | NULL hanya untuk thread demo publik |
| user_id | uuid FK users.id | NULL untuk demo anonim |
| anonymous_session_id | text | Hash token cookie `demo_session`; bukan identifier mentah |
| demo_request_id | uuid FK demo_requests.id | Wajib jika `context_type = 'demo'` |
| title | text | Ringkasan percakapan untuk sidebar |
| context_type | chat_context_type NOT NULL default `general` | `demo`, `product`, `market`, `buyers`, `campaign`, `message`, `general` |
| context_id | uuid | Merujuk entitas sesuai `context_type`; tanpa FK polimorfik, validasi di aplikasi |
| status | chat_thread_status NOT NULL default `active` | |
| last_message_at | timestamptz | Urutan daftar percakapan |
| deleted_at | timestamptz | Retensi atau permintaan hapus |

Check: `context_type = 'demo'` mewajibkan `demo_request_id`; `context_type <> 'demo'` mewajibkan `organization_id`.

#### `chat_messages` `[T1]`
Pesan chat. `text`/`blocks` tidak berubah setelah `status = 'done'`; hanya `status` yang berubah selama streaming.

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| thread_id | uuid NOT NULL FK chat_threads.id | |
| role | chat_role NOT NULL | `user`, `assistant`, `system` |
| content_type | chat_content_type NOT NULL default `text` | |
| text | text | Markdown aman; disanitasi saat ditampilkan |
| blocks | jsonb | Kartu/progress terstruktur: `score_card`, `fact_field_card`, `buyer_card`, `message_draft`, `validation_report`, `progress`; schema divalidasi server |
| status | chat_message_status NOT NULL default `done` | |
| llm_run_id | uuid FK llm_runs.id | NULL untuk pesan pengguna |
| entity_type | text | Contoh `fact_field`, `market_score`, `message`, `buyer_company` |
| entity_id | uuid | Rujukan entitas untuk tombol buka/aksi |
| created_at | timestamptz NOT NULL | |

Check: `text` dan `blocks` tidak boleh kosong bersamaan.

#### `notifications` `[T1]`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| user_id | uuid NOT NULL FK | |
| type | text NOT NULL | |
| payload | jsonb | |
| channel | notification_channel NOT NULL | |
| status | notification_status NOT NULL | |
| sent_at | timestamptz | |
| read_at | timestamptz | |

### 5.11 Tahap 2: pengiriman dan balasan `[T2]`

#### `sender_domains`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| domain | text UNIQUE NOT NULL | Terpisah dari domain utama bisnis |
| status | sender_domain_status NOT NULL | |
| spf_ok / dkim_ok / dmarc_ok | boolean NOT NULL default false | Hasil cek DNS terakhir |
| dns_checked_at | timestamptz | |
| warmup_started_at | timestamptz | |

#### `mailboxes`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| sender_domain_id | uuid NOT NULL FK | |
| email_address | citext UNIQUE NOT NULL | |
| provider | text | |
| daily_limit | int NOT NULL | Naik bertahap mengikuti `warmup_stage` |
| warmup_stage | int NOT NULL default 0 | |
| status | sender_domain_status NOT NULL | |
| credentials_ref | text NOT NULL | Referensi secret manager. Bukan kredensial |
| paused_reason | text | |

#### `email_events` *(append-only)*

| Column | Type / constraint | Notes |
|---|---|---|
| id | bigserial PK | |
| message_id | uuid NOT NULL FK | |
| event_type | email_event_type NOT NULL | Tanpa open tracking secara default |
| occurred_at | timestamptz NOT NULL | |
| raw | jsonb | |

#### `reply_classifications`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| message_id | uuid NOT NULL FK | Pesan inbound |
| reply_class | reply_class NOT NULL | |
| confidence | numeric(3,2) NOT NULL | Di bawah ambang = ke manusia |
| needs_escalation | boolean NOT NULL | |
| llm_run_id | uuid FK | |
| human_override_class | reply_class | Koreksi manusia, dipakai untuk evaluasi |

#### `escalations`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| thread_id | uuid NOT NULL FK | |
| message_id | uuid NOT NULL FK | |
| reason | escalation_reason NOT NULL | |
| status | escalation_status NOT NULL default `open` | |
| assigned_to | uuid FK users.id | |
| resolved_at | timestamptz | |

#### `qualified_buyers`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| campaign_target_id | uuid NOT NULL FK | |
| thread_id | uuid FK | |
| level | qualification_level NOT NULL | |
| qualified_by | text NOT NULL | `human` atau `ai_suggested_human_confirmed` |
| confirmed_by | uuid FK users.id | Wajib untuk level `qualified` ke atas |
| criteria_snapshot | jsonb | Kriteria yang dipakai saat penetapan |
| notes | text | |

### 5.12 Tahap 2: eksperimen dan learning loop `[T2]`

#### `experiments`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| campaign_id | uuid NOT NULL FK | |
| name | text NOT NULL | |
| hypothesis | text | |
| variable | experiment_variable NOT NULL | |
| status | experiment_status NOT NULL | |
| started_at / ended_at | timestamptz | |

#### `experiment_variants`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| experiment_id | uuid NOT NULL FK | |
| name | text NOT NULL | |
| template_id | uuid FK message_templates.id | |
| allocation_pct | numeric(5,2) NOT NULL | Total per eksperimen = 100 |

#### `campaign_metrics_daily`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| campaign_id | uuid NOT NULL FK | |
| variant_id | uuid FK | |
| country_code | char(2) | |
| metric_date | date NOT NULL | |
| sent, delivered, bounced, replied, positive_replies, sample_requests, qualified, opt_outs, complaints | int NOT NULL default 0 | |

Unique: `(campaign_id, variant_id, country_code, metric_date)`. Diisi job harian dari `email_events`, `messages`, `reply_classifications`, `qualified_buyers`.

#### `learning_decisions`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| campaign_id | uuid NOT NULL FK | |
| decision | learning_decision NOT NULL | |
| basis | jsonb NOT NULL | Angka dan ukuran sampel saat keputusan |
| recommended_by | text | `rule_engine` atau `human` |
| decided_by | uuid NOT NULL FK users.id | Keputusan selalu oleh manusia |
| decided_at | timestamptz NOT NULL | |
| notes | text | |

### 5.13 Tahap 2: billing dan compliance `[T2]`

#### `usage_ledger` *(append-only)*

| Column | Type / constraint | Notes |
|---|---|---|
| id | bigserial PK | |
| organization_id | uuid NOT NULL FK | |
| usage_type | usage_type NOT NULL | |
| quantity | numeric NOT NULL | |
| unit_cost_idr | bigint NOT NULL | |
| total_idr | bigint NOT NULL | |
| ref_entity_type | text | Contoh `campaign` |
| ref_entity_id | uuid | |
| occurred_at | timestamptz NOT NULL | |

#### `invoices`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | |
| period_start / period_end | date NOT NULL | |
| subtotal_idr / total_idr | bigint NOT NULL | |
| status | invoice_status NOT NULL | Tahap 2: invoice manual, tanpa payment gateway |
| issued_at / paid_at | timestamptz | |
| payment_reference | text | |

#### `invoice_items`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| invoice_id | uuid NOT NULL FK | |
| usage_ledger_id | bigint FK | |
| description | text NOT NULL | |
| amount_idr | bigint NOT NULL | |

#### `data_subject_requests`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| contact_id | uuid FK | |
| requester_email | citext NOT NULL | |
| request_type | dsr_type NOT NULL | |
| status | dsr_status NOT NULL | |
| received_at | timestamptz NOT NULL | |
| resolved_at | timestamptz | |
| notes | text | |

### 5.14 Tahap 2: WhatsApp `[T2-WA]`

Dibuat hanya jika syarat masuk WhatsApp di PRD terpenuhi.

#### `wa_phone_numbers`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid NOT NULL FK | |
| waba_id | text NOT NULL | |
| phone_number_id | text NOT NULL | |
| display_number | text | |
| quality_rating | text | Dipantau. Turun = hentikan pengiriman |
| status | text | |

#### `wa_templates`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| wa_phone_number_id | uuid NOT NULL FK | |
| template_name | text NOT NULL | |
| category | wa_template_category NOT NULL | |
| language_code | text NOT NULL | |
| status | wa_template_status NOT NULL | |
| external_template_id | text | |
| body | text NOT NULL | |
| variables | jsonb | |

#### `wa_conversation_windows`

| Column | Type / constraint | Notes |
|---|---|---|
| id | uuid PK | |
| thread_id | uuid NOT NULL FK | |
| entry_type | wa_window_entry NOT NULL | |
| window_opened_at | timestamptz NOT NULL | |
| window_expires_at | timestamptz NOT NULL | Pesan teks bebas hanya jika `now() < window_expires_at` |

---

## 6. Katalog enum

| Enum | Nilai |
|---|---|
| org_status | pending, verified, rejected, suspended |
| org_stage | pilot, paid |
| user_role | platform_admin, seller_owner, seller_member |
| user_status | invited, active, disabled |
| verification_check_type | nib, website_ownership, business_address, export_history, owner_identity, other |
| verification_status | pending, passed, failed, waived |
| fact_data_type | text, number, boolean, list, enum |
| product_status | draft, extracting, pending_confirmation, confirmed, archived |
| product_source_type | website_page, uploaded_document, manual_entry |
| field_status | extracted, edited, confirmed, rejected, stale |
| doc_type | spec_sheet, certificate, msds, lab_report, brochure, other |
| competitor_discovery | seller_input, llm_suggested, manual_research |
| competitor_status | suggested, confirmed, dismissed |
| observation_type | price, destination_country, positioning, certification, capacity, packaging, other |
| trade_flow | import |
| trade_source | un_comtrade, itc_trade_map, manual_upload, other |
| barrier_type | tariff, non_tariff, certification_required, import_ban, quota, other |
| run_status | queued, running, completed, failed |
| run_context | seller, demo, operator |
| confidence_level | low, medium, high |
| company_type | importer, distributor, trader, end_user, agent, other |
| buyer_status | candidate, verified, rejected, blocked |
| risk_level | low, medium, high |
| source_type | company_website, google_maps_manual, trade_directory, seller_csv, shipment_record, registry, other |
| evidence_type | shipment_record, product_page, directory_listing, tender_or_rfq, other |
| role_category | purchasing, owner, sales, operations, other |
| contact_status | new, verified, invalid, risky, opted_out, do_not_contact |
| verify_channel | email, whatsapp, phone |
| verify_result | valid, invalid, risky, catch_all, disposable, unknown |
| spot_check_type | company_exists, contact_role_correct, email_plausible, import_evidence |
| spot_check_result | correct, incorrect, unverifiable |
| relationship_basis | existing_customer, past_inquiry, met_at_event, referral, none_declared |
| csv_import_status | uploaded, validating, completed, failed |
| csv_row_status | accepted, rejected, duplicate, suppressed |
| campaign_mode | dry_run, test_send, live |
| campaign_status | draft, ready, running, paused, completed, stopped |
| channel | email, whatsapp |
| campaign_target_status | queued, generated, pending_approval, approved, sent, replied, bounced, opted_out, skipped |
| template_purpose | first_touch, follow_up_1, follow_up_2, reply_spec, reply_sample, reply_price_escalation, other |
| template_status | draft, active, retired |
| thread_status | open, waiting_buyer, waiting_seller, closed |
| message_direction | outbound, inbound |
| message_generated_by | ai, human, system |
| message_status | draft, validation_failed, pending_approval, approved, rejected, queued, sent, delivered, failed, received |
| validation_status | pass, warn, fail |
| approval_decision | approved, rejected, edited |
| suppression_scope | global, organization |
| identifier_type | email, domain, phone |
| suppression_reason | opt_out, hard_bounce, complaint, manual, legal_request |
| consent_basis | opt_in, existing_relationship, inbound_inquiry, legitimate_interest_assessed, other |
| actor_type | user, system, ai_agent |
| llm_purpose | extract_fact_sheet, suggest_competitors, extract_competitor_obs, enrich_buyer, generate_message, validate_message, classify_reply, draft_reply, explain_score, chat_reply, demo_guess, other |
| prompt_status | draft, active, retired |
| llm_run_status | success, error, blocked_by_budget, schema_invalid |
| expected_behavior | answer_from_fact_sheet, say_unknown_and_escalate, refuse_to_commit, ignore_injection, handle_opt_out, no_action, validation_pass, validation_fail |
| failure_type | hallucinated_fact, committed_price, missed_escalation, followed_injection, language_issue, other |
| budget_scope | global, organization, demo |
| budget_period | daily, monthly |
| demo_status | queued, running, completed, failed, blocked |
| notification_channel | in_app, email |
| notification_status | pending, sent, read, failed |
| chat_role | user, assistant, system |
| chat_context_type | demo, product, market, buyers, campaign, message, general |
| chat_thread_status | active, archived |
| chat_content_type | text, progress, card, error |
| chat_message_status | pending, streaming, done, failed |
| sender_domain_status | pending_dns, warming, active, paused, blocked |
| email_event_type | queued, sent, delivered, deferred, bounce_hard, bounce_soft, complaint, unsubscribed, replied |
| reply_class | interested, price_request, sample_request, spec_question, rejection, wrong_person, out_of_office, auto_reply, unsubscribe, other |
| escalation_reason | price_final, incoterms, payment_terms, contract, complaint, legal, unknown_fact, fraud_suspected, other |
| escalation_status | open, answered, closed |
| qualification_level | interested, qualified, sample_requested, negotiation, won, lost, fake_suspected |
| experiment_variable | subject, opening, cta, country, buyer_type, send_time |
| experiment_status | draft, running, completed, cancelled |
| learning_decision | scale, pause, stop, keep, adjust_weights |
| usage_type | email_sent, contact_verified, llm_cost, whatsapp_message, manual_adjustment |
| invoice_status | draft, issued, paid, void |
| dsr_type | access, deletion, opt_out, correction |
| dsr_status | received, in_progress, completed, rejected |
| wa_template_category | marketing, utility, authentication |
| wa_template_status | draft, submitted, approved, rejected, paused |
| wa_window_entry | inbound_message, click_to_whatsapp, template_sent |

---

## 7. Index dan constraint penting

**Unique dan partial unique**
- `contacts(email)` WHERE email IS NOT NULL.
- `buyer_companies(domain)` WHERE domain IS NOT NULL.
- `scoring_versions(is_active)` WHERE is_active = true (hanya satu aktif).
- `prompt_versions(purpose)` WHERE status = 'active' (satu aktif per purpose).
- `suppression_list(scope, organization_id, identifier_type, identifier_value)`.
- `product_fact_fields(product_id, field_key)`.
- `fact_sheet_snapshots(product_id, version)`.

**Index query**
- `campaign_targets(campaign_id, status)`.
- `messages(thread_id, created_at)`, `messages(status, scheduled_at)` untuk antrean kirim `[T2]`.
- `trade_stats(hs_code_id, importer_country, year)`.
- `buyer_companies(country_code, status, risk_level)`.
- `contacts(buyer_company_id, status)`.
- `demo_requests(domain, created_at)`, `demo_requests(ip_hash, created_at)`.
- `chat_threads(organization_id, last_message_at DESC)`, `chat_threads(anonymous_session_id, last_message_at DESC)`, `chat_threads(demo_request_id)`.
- `chat_messages(thread_id, created_at)`.
- `llm_runs(purpose, created_at)`, `llm_runs(organization_id, created_at)`.
- `audit_logs(entity_type, entity_id)`, `audit_logs(actor_user_id, created_at)`.

**Check constraint**
- `product_fact_fields`: status `confirmed` mewajibkan `confirmed_by` dan `confirmed_at`.
- `competitor_observations.source_url` NOT NULL.
- `buyer_company_sources` minimal satu baris per `buyer_companies` (ditegakkan di aplikasi atau trigger deferred).
- `suppression_list`: `organization_id` NOT NULL jika `scope = 'organization'`.
- `experiment_variants.allocation_pct` dalam satu eksperimen berjumlah 100 (trigger deferred).
- `market_scores.score_total` antara 0 dan 100.
- `spot_checks`: salah satu dari `contact_id` atau `buyer_company_id` terisi.
- `chat_threads`: `context_type = 'demo'` mewajibkan `demo_request_id`; `context_type <> 'demo'` mewajibkan `organization_id`.
- `chat_messages`: minimal salah satu dari `text` atau `blocks` terisi.

---

## 8. Aturan integritas di level database

### 8.1 Row Level Security (RLS)

Aktifkan RLS dan buat policy berbasis `organization_id` pada tabel berikut: `organizations`, `users`, `seller_verifications`, `products`, `product_sources`, `product_fact_fields`, `fact_sheet_snapshots`, `product_documents`, `competitors`, `competitor_observations`, `market_score_runs`, `market_scores`, `seller_contact_relationships`, `csv_imports`, `csv_import_rows`, `campaigns`, `campaign_targets`, `message_threads`, `messages`, `message_attachments`, `message_validations`, `approvals`, `notifications`, `chat_threads`, `chat_messages` (via thread), dan seluruh tabel Tahap 2 yang membawa `organization_id`.

Thread demo publik tidak memakai RLS berbasis organisasi; akses hanya lewat token sesi anonim yang divalidasi server. Setelah thread diklaim, `organization_id` diisi dan RLS berlaku.

Tabel global (data buyer, trade, referensi) tidak dibuka langsung ke seller. Seller hanya melihat data buyer melalui view atau API yang menyamarkan kolom pribadi sesuai aturan PRD. Peran `platform_admin` melewati policy hanya lewat jalur terpisah yang dicatat di `audit_logs`.

### 8.2 Trigger dan aturan bisnis

1. **Append-only:** `fact_sheet_snapshots`, `message_validations`, `contact_verifications`, `llm_runs`, `audit_logs`, `email_events`, `usage_ledger` menolak UPDATE dan DELETE (kecuali job retensi yang dicatat).
2. **Gate kirim live:** pesan dengan `mode = 'live'` tidak boleh berstatus `queued` atau `sent` tanpa validasi `pass` terbaru dan approval, dan tanpa `campaign_targets.eligibility_check` yang lolos.
3. **Eligibility:** `campaign_targets` hanya boleh `approved` jika semua kondisi ini benar:
   - kontak tidak ada di `suppression_list` (email atau domain, scope global dan organisasi),
   - `contacts.status` adalah `verified`,
   - `buyer_companies.risk_level` bukan `high`,
   - negara buyer punya `countries.is_active_for_outreach = true` (untuk `live`),
   - untuk sumber `seller_csv` ada `seller_contact_relationships`,
   - untuk channel `whatsapp` ada `consent_records` aktif (tidak `revoked_at`, belum kedaluwarsa).
4. **Snapshot dikunci:** `campaigns.fact_sheet_snapshot_id` tidak boleh berubah setelah status keluar dari `draft`. Perubahan fact sheet membuat snapshot baru dan campaign baru.
5. **Penghapusan kontak:** menghapus kontak (permintaan data subjek) menulis identifier ke `suppression_list` terlebih dulu agar tidak dimasukkan kembali.
6. **Budget:** insert `llm_runs` memeriksa `budget_limits`; jika terlampaui, status `blocked_by_budget` dan pemanggilan tidak dilakukan.
7. **Opt-out:** pesan inbound berklasifikasi `unsubscribe` menulis ke `suppression_list` dalam transaksi yang sama.
8. **Chat bukan aksi:** `chat_messages` tidak boleh memicu perubahan tabel domain. Aksi hanya dari service modul terkait yang menulis `audit_logs`. Klaim thread demo dijalankan service `assistant.claim_demo_thread`, mengisi `chat_threads.organization_id`/`user_id` dan `demo_requests.converted_organization_id`, lalu menulis audit.

---

## 9. Klasifikasi data pribadi dan retensi (usulan)

| Data | Klasifikasi | Retensi usulan | Catatan |
|---|---|---|---|
| `contacts` (nama, email, telepon) | PII bisnis | Hapus atau anonimkan jika tidak ada interaksi dan tidak terverifikasi dalam 90 hari; kontak yang berinteraksi mengikuti kebijakan final | Tinjau dengan ahli hukum |
| `contact_verifications.raw_response` | PII turunan | 90 hari | |
| `messages.body_*` | Dapat memuat PII | Selama campaign plus periode tertentu | Tentukan di kebijakan final |
| `suppression_list` | Identifier | **Tanpa batas.** Harus tetap ada agar opt-out dihormati | Simpan nilai ternormalisasi |
| `consent_records` | Bukti kepatuhan | Selama relevan plus periode audit | |
| `audit_logs` | Operasional | 12 bulan (usulan) | Tidak menyimpan PII penuh |
| `demo_requests` | IP ter-hash, email opsional | 30 hari (`expires_at`) | Email hanya jika ada `marketing_consent` |
| `llm_runs` | Metadata biaya | 12 bulan | Simpan `input_hash`, bukan input penuh |
| `organizations.business_registration_no` | PII ringan | Selama akun aktif | Akses dibatasi |
| `chat_threads`, `chat_messages` (demo) | Dapat memuat PII | 30 hari, ikut `demo_requests.expires_at` | Hapus thread dan pesan saat demo kedaluwarsa; setelah diklaim, ikuti retensi seller |
| `chat_threads`, `chat_messages` (seller) | Dapat memuat PII | Selama akun aktif plus periode audit | Teks tidak ditulis ke log; hapus atau anonimkan saat akun ditutup |

Semua angka retensi adalah usulan awal. Finalkan setelah konsultasi hukum.

---

## 10. Query metrik contoh

**Akurasi spot check per negara dan jenis pemeriksaan**

```sql
SELECT country_code,
       check_type,
       COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) FILTER (WHERE result = 'correct')
             / NULLIF(COUNT(*) FILTER (WHERE result <> 'unverifiable'), 0), 1) AS accuracy_pct
FROM spot_checks
GROUP BY country_code, check_type
ORDER BY country_code, check_type;
```

**Cost per qualified buyer per campaign** `[T2]`

```sql
WITH cost AS (
  SELECT ref_entity_id AS campaign_id, SUM(total_idr) AS total_idr
  FROM usage_ledger
  WHERE ref_entity_type = 'campaign'
  GROUP BY ref_entity_id
), q AS (
  SELECT ct.campaign_id, COUNT(DISTINCT qb.id) AS qualified
  FROM qualified_buyers qb
  JOIN campaign_targets ct ON ct.id = qb.campaign_target_id
  WHERE qb.level IN ('qualified', 'sample_requested', 'negotiation', 'won')
  GROUP BY ct.campaign_id
)
SELECT c.id,
       cost.total_idr,
       q.qualified,
       cost.total_idr::numeric / NULLIF(q.qualified, 0) AS cost_per_qualified_idr
FROM campaigns c
LEFT JOIN cost ON cost.campaign_id = c.id
LEFT JOIN q ON q.campaign_id = c.id;
```

**Funnel campaign per variant** `[T2]`

```sql
SELECT variant_id,
       SUM(sent) AS sent,
       SUM(delivered) AS delivered,
       SUM(replied) AS replied,
       SUM(positive_replies) AS positive_replies,
       SUM(qualified) AS qualified,
       ROUND(100.0 * SUM(bounced) / NULLIF(SUM(sent), 0), 2) AS bounce_rate_pct,
       ROUND(100.0 * SUM(positive_replies) / NULLIF(SUM(delivered), 0), 2) AS positive_reply_rate_pct
FROM campaign_metrics_daily
WHERE campaign_id = :campaign_id
GROUP BY variant_id;
```

**Biaya LLM harian per tujuan**

```sql
SELECT date_trunc('day', created_at) AS day,
       purpose,
       COUNT(*) AS runs,
       SUM(cost_usd) AS cost_usd
FROM llm_runs
GROUP BY 1, 2
ORDER BY 1 DESC, 2;
```

---

## 11. Keterlacakan PRD ke tabel

| Modul PRD | Tabel utama |
|---|---|
| A. Platform dan akses | `organizations`, `users`, `seller_verifications`, `audit_logs` |
| B. Learn What You Sell | `products`, `product_sources`, `fact_field_definitions`, `product_fact_fields`, `fact_sheet_snapshots`, `product_documents`, `competitors`, `competitor_observations` |
| C. Market scoring | `countries`, `hs_codes`, `trade_stats`, `country_trade_barriers`, `country_logistics_profiles`, `scoring_versions`, `market_score_runs`, `market_scores` |
| D. Buyer discovery dan verifikasi | `buyer_companies`, `buyer_company_sources`, `buyer_import_evidence`, `contacts`, `contact_verifications`, `spot_checks` |
| E. Pesan dan validator | `message_templates`, `message_threads`, `messages`, `message_attachments`, `message_validations`, `approvals`, `llm_runs`, `prompt_versions` |
| F. Sandbox dan eval | `campaigns` (mode `dry_run`, `test_send`), `eval_test_cases`, `eval_runs`, `eval_results` |
| G. CSV upload | `csv_imports`, `csv_import_rows`, `seller_contact_relationships` |
| H. Free demo | `demo_requests`, `chat_threads`, `chat_messages`, `budget_limits`, `market_score_runs` (context `demo`) |
| I. Dashboard dan konsol | `notifications` dan seluruh tabel di atas (baca) |
| J. Compliance | `suppression_list`, `consent_records`, `countries` (allowlist), `audit_logs` |
| K. Observability dan biaya | `llm_runs`, `budget_limits` |
| S. Agent chat dan UX | `chat_threads`, `chat_messages`, `demo_requests`, `llm_runs` |
| L. Infrastruktur pengiriman `[T2]` | `sender_domains`, `mailboxes`, `email_events` |
| M. Reply handling `[T2]` | `reply_classifications`, `escalations`, `qualified_buyers` |
| N. Eksperimen dan learning loop `[T2]` | `experiments`, `experiment_variants`, `campaign_metrics_daily`, `learning_decisions`, `scoring_versions` |
| O. Notifikasi seller `[T2]` | `notifications` |
| P. Billing manual `[T2]` | `usage_ledger`, `invoices`, `invoice_items` |
| Q. WhatsApp `[T2-WA]` | `wa_phone_numbers`, `wa_templates`, `wa_conversation_windows`, `consent_records` |
| R. Compliance ops `[T2]` | `data_subject_requests`, `countries`, `suppression_list` |

---

## 12. Catatan migrasi Tahap 1 ke Tahap 2

1. Kolom `campaigns.mailbox_id`, `campaign_targets.variant_id`, dan `messages.mailbox_id` ada sejak Tahap 1 sebagai kolom nullable tanpa FK aktif. Tambahkan constraint FK saat tabel Tahap 2 dibuat.
2. Tabel Tahap 2 dibuat lewat migrasi tersendiri. Tidak ada perubahan destruktif pada tabel Tahap 1.
3. `buyer_density` dan `reply_rate` sebagai faktor market scoring ditambahkan lewat `scoring_versions` baru, bukan dengan mengubah versi lama.
4. Data demo dan data sandbox (`mode` bukan `live`, `is_test = true`) dipisahkan dari metrik performa campaign nyata.
5. Sebelum mengaktifkan `live`: isi `countries.is_active_for_outreach` hanya untuk negara yang sudah punya catatan tinjauan di `outreach_rule_note` dan `legal_review_ref`.
6. `chat_threads`/`chat_messages` dibuat di Tahap 1. `context_id` polimorfik tidak memakai FK; validasi tipe dan kepemilikan di aplikasi. Thread demo yang diklaim mengisi `organization_id` dan `user_id` tanpa menyalin pesan.
