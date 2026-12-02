export type Role = "platform_admin" | "seller_owner" | "seller_member";

export type User = {
  id: string;
  email: string;
  role: Role;
  status: string;
  organization_id: string | null;
};

export type Organization = {
  id: string;
  name: string;
  country_code: string;
  status: string;
  stage: string;
};

export type Me = {
  user: User;
  organization: Organization | null;
};

export type Verification = {
  id: string;
  check_type: string;
  status: string;
  notes: string | null;
  checked_at: string | null;
};

export type Seller = {
  id: string;
  name: string;
  country_code: string;
  status: string;
  stage: string;
  user_count: number;
  verifications: Verification[];
};

export type Budget = {
  id: string;
  scope: string;
  organization_id: string | null;
  period: string;
  period_start: string;
  limit_usd: string;
  spent_usd: string;
  is_killed: boolean;
};

export type AuditLog = {
  id: number;
  actor_user_id: string | null;
  actor_type: string;
  organization_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  before_json: Record<string, unknown> | null;
  after_json: Record<string, unknown> | null;
  created_at: string;
};

export type LlmRun = {
  id: string;
  purpose: string;
  provider: string;
  model: string;
  input_tokens: number | null;
  output_tokens: number | null;
  cost_usd: string | null;
  status: string;
  error: string | null;
  created_at: string;
};

export type ProductSummary = {
  id: string;
  name: string;
  status: string;
  primary_website_url: string | null;
  current_snapshot_id: string | null;
  created_at: string;
};

export type FactField = {
  id: string | null;
  field_key: string;
  label_id: string;
  label_en: string;
  data_type: string;
  unit: string | null;
  is_required_for_outreach: boolean;
  allow_in_messages: boolean;
  allow_in_first_touch: boolean;
  value_text: string | null;
  value_numeric: string | null;
  value_json: unknown;
  status: string;
  source_snippet: string | null;
  extraction_confidence: string | null;
};

export type ProductDetail = {
  product: ProductSummary;
  fields: FactField[];
};

export type Snapshot = {
  id: string;
  product_id: string;
  version: number;
  snapshot_hash: string;
  created_at: string;
};

export type MarketScore = {
  country_code: string;
  score_total: string;
  rank: number;
  confidence: string;
  factor_breakdown: Record<string, unknown>;
  data_gaps: { factors?: string[] } | null;
  explanation_text: string | null;
  outreach_enabled: boolean;
};

export type MarketRun = {
  id: string;
  product_id: string | null;
  status: string;
  context: string;
  created_at: string;
  scores: MarketScore[];
};

export type DemoCountry = {
  country_code: string;
  country_name: string;
  score_total: number;
  confidence: string;
  explanation_text: string;
  outreach_enabled: boolean;
};

export type DemoRequest = {
  id: string;
  status: "queued" | "running" | "completed" | "failed" | "blocked";
  website_url: string;
  domain: string;
  product_guess: {
    name: string;
    hs_code: string;
    confidence: number;
    label: string;
  } | null;
  top_countries: DemoCountry[] | null;
  buyer_preview: unknown[] | null;
  error: string | null;
  cached: boolean;
  created_at: string;
  expires_at: string;
};

export type HsCodeOption = { code: string; description: string };
export type CountryOption = {
  iso2: string;
  name: string;
  is_active_for_outreach: boolean;
};

export class ApiError extends Error {
  code: string;
  status: number;
  correlationId: string;

  constructor(message: string, code: string, status: number, correlationId = "") {
    super(message);
    this.code = code;
    this.status = status;
    this.correlationId = correlationId;
  }
}

function cookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = init.method ?? "GET";
  const headers = new Headers(init.headers);
  if (init.body) headers.set("content-type", "application/json");
  if (!["GET", "HEAD"].includes(method)) {
    const csrf = cookie("csrf_token");
    if (csrf) headers.set("x-csrf-token", csrf);
  }
  const response = await fetch(`/api/backend${path}`, {
    ...init,
    method,
    headers,
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) {
    let payload: { error?: { message?: string; code?: string; correlation_id?: string } } = {};
    try {
      payload = await response.json();
    } catch {
      // non-JSON error
    }
    throw new ApiError(
      payload.error?.message ?? `Request failed (${response.status})`,
      payload.error?.code ?? "NETWORK",
      response.status,
      payload.error?.correlation_id ?? "",
    );
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  login: (email: string, password: string) =>
    request<{ user: User; csrf_token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  logout: () => request<void>("/auth/logout", { method: "POST" }),
  me: () => request<Me>("/auth/me"),
  listSellers: () => request<Seller[]>("/operator/sellers"),
  listBudgets: () => request<Budget[]>("/operator/budgets"),
  listAudits: () => request<AuditLog[]>("/operator/audit-logs?limit=50"),
  listLlmRuns: () => request<LlmRun[]>("/operator/llm-runs?limit=50"),
  updateVerification: (id: string, status: string, notes?: string) =>
    request<Verification>(`/operator/verification-checks/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status, notes: notes ?? null }),
    }),
  setBudgetKilled: (id: string, isKilled: boolean) =>
    request<Budget>(`/operator/budgets/${id}/kill`, {
      method: "POST",
      body: JSON.stringify({ is_killed: isKilled }),
    }),
  listProducts: () => request<ProductSummary[]>("/products"),
  createProduct: (name: string, websiteUrl?: string) =>
    request<ProductDetail>("/products", {
      method: "POST",
      body: JSON.stringify({ name, website_url: websiteUrl || null }),
    }),
  getProduct: (id: string) => request<ProductDetail>(`/products/${id}`),
  extractProduct: (id: string) =>
    request<ProductDetail>(`/products/${id}/extract`, { method: "POST" }),
  confirmField: (
    id: string,
    payload: {
      value_text?: string | null;
      value_numeric?: string | number | null;
      value_json?: unknown;
      unit?: string | null;
    },
  ) =>
    request<ProductDetail>(`/fact-fields/${id}/confirm`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  rejectField: (id: string) =>
    request<ProductDetail>(`/fact-fields/${id}/reject`, { method: "POST" }),
  createSnapshot: (id: string) =>
    request<Snapshot>(`/products/${id}/snapshots`, { method: "POST" }),
  listHsCodes: () => request<HsCodeOption[]>("/market-data/hs-codes"),
  listCountries: () => request<CountryOption[]>("/market-data/countries"),
  runMarketScore: (productId: string, hsCode: string, countryCodes?: string[]) =>
    request<MarketRun>("/market-score-runs", {
      method: "POST",
      body: JSON.stringify({
        product_id: productId,
        hs_code: hsCode,
        country_codes: countryCodes || null,
      }),
    }),
  getMarketRun: (id: string) => request<MarketRun>(`/market-score-runs/${id}`),
  createDemoRequest: (websiteUrl: string, captchaToken: string, consent: boolean) =>
    request<DemoRequest>("/public/demo-requests", {
      method: "POST",
      body: JSON.stringify({
        website_url: websiteUrl,
        captcha_token: captchaToken,
        consent,
      }),
    }),
  getDemoRequest: (id: string) => request<DemoRequest>(`/public/demo-requests/${id}`),
  requestPilot: (id: string, email: string, consent: boolean) =>
    request<{ status: string }>(`/public/demo-requests/${id}/pilot`, {
      method: "POST",
      body: JSON.stringify({ email, marketing_consent: consent }),
    }),
};
