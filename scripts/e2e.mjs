import { execFileSync, spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
const backend = path.join(root, "backend");
const frontend = path.join(root, "frontend");
const python = path.join(backend, ".venv", "Scripts", "python.exe");
const npm = process.platform === "win32" ? "npm.cmd" : "npm";
const base = "http://localhost:3000";

if (!existsSync(python)) throw new Error(`Python venv not found: ${python}`);
if (!existsSync(path.join(frontend, ".next", "BUILD_ID"))) {
  throw new Error("Run `npm run build` in frontend first.");
}

const children = [];

function start(command, args, cwd) {
  const child = spawn(command, args, {
    cwd,
    env: { ...process.env, BACKEND_INTERNAL_URL: "http://localhost:8000" },
    stdio: ["ignore", "pipe", "pipe"],
    shell: process.platform === "win32",
  });
  child.stdout.on("data", (data) => process.stdout.write(`[${path.basename(cwd)}] ${data}`));
  child.stderr.on("data", (data) => process.stderr.write(`[${path.basename(cwd)}] ${data}`));
  children.push(child);
  return child;
}

async function waitFor(url, attempts = 80) {
  for (let i = 0; i < attempts; i += 1) {
    try {
      const response = await fetch(url, { redirect: "manual" });
      if (response.status < 500) return;
    } catch {
      // not up yet
    }
    await sleep(500);
  }
  throw new Error(`Timed out waiting for ${url}`);
}

async function login(email, password) {
  const response = await fetch(`${base}/api/auth/sign-in/email`, {
    method: "POST",
    headers: { "content-type": "application/json", origin: base },
    body: JSON.stringify({ email, password }),
  });
  const body = await response.json();
  if (response.status !== 200) throw new Error(`Login failed: ${JSON.stringify(body)}`);
  const cookies = response.headers.getSetCookie().map((value) => value.split(";")[0]);
  const cookie = cookies.join("; ");
  const meResponse = await fetch(`${base}/api/backend/auth/me`, {
    headers: { cookie },
  });
  if (meResponse.status !== 200) {
    throw new Error(`Session bridge failed: ${await meResponse.text()}`);
  }
  const me = await meResponse.json();
  return { cookie, csrf: "", user: me.user };
}

function assert(condition, label) {
  if (!condition) throw new Error(`E2E failed: ${label}`);
  console.log(`ok - ${label}`);
}

try {
  execFileSync(npm, ["run", "seed:auth"], {
    cwd: frontend,
    env: process.env,
    stdio: "inherit",
    shell: process.platform === "win32",
  });
  start(python, ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"], backend);
  start(npm, ["run", "start", "--", "--port", "3000"], frontend);
  await waitFor("http://127.0.0.1:8000/health");
  await waitFor(base);

  const home = await fetch(base);
  const homeText = await home.text();
  assert(home.status === 200 && homeText.includes("Riset pasar ekspor"), "public chat shell loads");
  assert(home.headers.get("x-content-type-options") === "nosniff", "security headers present");

  const demoResponse = await fetch(`${base}/api/backend/public/demo-requests`, {
    method: "POST",
    headers: { "content-type": "application/json", origin: base },
    body: JSON.stringify({
      website_url: "https://example.com",
      captcha_token: "dev",
      consent: true,
    }),
  });
  const demoBody = await demoResponse.json();
  assert(
    demoResponse.status === 201 &&
      demoBody.status === "completed" &&
      demoBody.top_countries?.length === 3 &&
      Array.isArray(demoBody.buyer_preview) &&
      demoBody.buyer_preview.length === 0,
    "public demo returns three countries",
  );
  const demoFetched = await fetch(
    `${base}/api/backend/public/demo-requests/${demoBody.id}`,
  );
  assert(demoFetched.status === 200, "public demo result can be polled");

  const detailGated = await fetch(`${base}/demo/${demoBody.id}`, {
    redirect: "manual",
  });
  assert(
    [302, 307, 308].includes(detailGated.status) &&
      (detailGated.headers.get("location") ?? "").includes(`/login?next=/demo/${demoBody.id}`),
    "full demo detail requires login",
  );
  const pilot = await fetch(
    `${base}/api/backend/public/demo-requests/${demoBody.id}/pilot`,
    {
      method: "POST",
      headers: { "content-type": "application/json", origin: base },
      body: JSON.stringify({
        email: "pilot-e2e@example.com",
        marketing_consent: true,
      }),
    },
  );
  assert(pilot.status === 200, "public pilot lead is recorded");

  const gated = await fetch(`${base}/seller`, { redirect: "manual" });
  assert([302, 307, 308].includes(gated.status), "seller route redirects without session");

  const registerEmail = `e2e-${Date.now()}@example.com`;
  const registered = await fetch(`${base}/api/register`, {
    method: "POST",
    headers: { "content-type": "application/json", origin: base },
    body: JSON.stringify({
      company_name: "E2E Register Exporter",
      name: "E2E Register Exporter",
      email: registerEmail,
      password: "RegisterPassword123!",
      country_code: "ID",
    }),
  });
  assert(registered.status === 201, "seller registration succeeds");
  const registerCookie = registered.headers
    .getSetCookie()
    .map((value) => value.split(";")[0])
    .join("; ");
  const registerMe = await fetch(`${base}/api/backend/auth/me`, {
    headers: { cookie: registerCookie },
  });
  const registerBody = await registerMe.json();
  assert(
    registerMe.status === 200 &&
      registerBody.user.email === registerEmail &&
      registerBody.user.role === "seller_owner",
    "registration session reaches business API",
  );

  const weakPassword = await fetch(`${base}/api/register`, {
    method: "POST",
    headers: { "content-type": "application/json", origin: base },
    body: JSON.stringify({
      company_name: "Weak Password Exporter",
      email: `weak-${Date.now()}@example.com`,
      password: "weakpassword",
      country_code: "ID",
    }),
  });
  assert(weakPassword.status === 400, "weak registration password is rejected");

  const claim = await fetch(
    `${base}/api/backend/demo-requests/${demoBody.id}/claim`,
    {
      method: "POST",
      headers: { cookie: registerCookie, origin: base },
    },
  );
  const claimBody = await claim.json();
  const claimedCountries = claimBody.country_scores ?? claimBody.top_countries;
  assert(
    claim.status === 200 &&
      Array.isArray(claimedCountries) &&
      claimedCountries.length >= 3,
    "demo is claimed by the logged-in account",
  );
  const claimedPage = await fetch(`${base}/demo/${demoBody.id}`, {
    headers: { cookie: registerCookie },
  });
  const claimedPageText = await claimedPage.text();
  assert(
    claimedPage.status === 200 && claimedPageText.includes("Hasil demo tersimpan"),
    "claimed demo detail page loads",
  );
  const claimedList = await fetch(`${base}/api/backend/demo-requests`, {
    headers: { cookie: registerCookie },
  });
  const claimedRows = await claimedList.json();
  assert(
    claimedList.status === 200 &&
      claimedRows.some((row) => row.id === demoBody.id),
    "claimed demo appears in account list",
  );

  const directSignup = await fetch(`${base}/api/auth/sign-up/email`, {
    method: "POST",
    headers: { "content-type": "application/json", origin: base },
    body: JSON.stringify({
      email: "owner@example.com",
      password: "HijackPassword123!",
      name: "Hijack",
    }),
  });
  assert(directSignup.status === 403, "direct Better Auth signup is blocked");

  const owner = await login("owner@example.com", "OwnerDevPassword123!");
  const seller = await fetch(`${base}/seller`, { headers: { cookie: owner.cookie } });
  const sellerText = await seller.text();
  assert(seller.status === 200 && sellerText.includes("Demo Exporter"), "seller dashboard loads with session");
  const assistant = await fetch(`${base}/seller/assistant`, { headers: { cookie: owner.cookie } });
  assert(assistant.status === 200, "seller chat shell loads");

  const productResponse = await fetch(`${base}/api/backend/products`, {
    method: "POST",
    headers: {
      cookie: owner.cookie,
      "content-type": "application/json",
      "x-csrf-token": owner.csrf,
      origin: base,
    },
    body: JSON.stringify({ name: `E2E Briket ${Date.now()}` }),
  });
  const productDetail = await productResponse.json();
  assert(productResponse.status === 201, "seller creates product");
  const fields = Object.fromEntries(
    productDetail.fields.map((field) => [field.field_key, field]),
  );
  const values = {
    product_name: { value_text: "Briket E2E" },
    material: { value_json: ["coconut_shell"] },
    shape_size: { value_text: "Kubus 25 mm" },
    packaging: { value_text: "Karung 25 kg" },
    moq_kg: { value_numeric: 1000 },
    origin_country: { value_text: "Indonesia" },
  };
  for (const [key, payload] of Object.entries(values)) {
    const confirm = await fetch(
      `${base}/api/backend/fact-fields/${fields[key].id}/confirm`,
      {
        method: "POST",
        headers: {
          cookie: owner.cookie,
          "content-type": "application/json",
          "x-csrf-token": owner.csrf,
          origin: base,
        },
        body: JSON.stringify(payload),
      },
    );
    assert(confirm.status === 200, `confirm field ${key}`);
  }
  const snapshot = await fetch(
    `${base}/api/backend/products/${productDetail.product.id}/snapshots`,
    {
      method: "POST",
      headers: {
        cookie: owner.cookie,
        "x-csrf-token": owner.csrf,
        origin: base,
      },
    },
  );
  assert(snapshot.status === 201, "create fact sheet snapshot");
  const factSheetPage = await fetch(
    `${base}/seller/products/${productDetail.product.id}`,
    { headers: { cookie: owner.cookie } },
  );
  const factSheetHtml = await factSheetPage.text();
  assert(
    factSheetPage.status === 200 && factSheetHtml.includes("Briket E2E"),
    "fact sheet page loads",
  );

  const marketRun = await fetch(`${base}/api/backend/market-score-runs`, {
    method: "POST",
    headers: {
      cookie: owner.cookie,
      "content-type": "application/json",
      "x-csrf-token": owner.csrf,
      origin: base,
    },
    body: JSON.stringify({
      product_id: productDetail.product.id,
      hs_code: "4402.90",
    }),
  });
  const marketBody = await marketRun.json();
  assert(
    marketRun.status === 201 &&
      marketBody.status === "completed" &&
      marketBody.scores.length === 10 &&
      marketBody.scores[0].rank === 1,
    "market scoring returns ranked countries",
  );
  const marketPage = await fetch(`${base}/seller/markets`, {
    headers: { cookie: owner.cookie },
  });
  assert(marketPage.status === 200, "market page loads");

  const forbidden = await fetch(`${base}/api/backend/operator/sellers`, {
    headers: { cookie: owner.cookie },
  });
  assert(forbidden.status === 403, "seller cannot access operator API");

  const admin = await login("admin@example.com", "AdminDevPassword123!");
  const operator = await fetch(`${base}/operator`, { headers: { cookie: admin.cookie } });
  const operatorText = await operator.text();
  assert(
    operator.status === 200 && operatorText.includes("Ringkasan operasi"),
    "operator overview loads",
  );
  const operatorSellers = await fetch(`${base}/operator/sellers`, {
    headers: { cookie: admin.cookie },
  });
  assert(
    operatorSellers.status === 200 &&
      (await operatorSellers.text()).includes("Seller dan verifikasi"),
    "operator sellers page loads",
  );
  const operatorBudgets = await fetch(`${base}/operator/budgets`, {
    headers: { cookie: admin.cookie },
  });
  assert(
    operatorBudgets.status === 200 &&
      (await operatorBudgets.text()).includes("Budget LLM"),
    "operator budgets page loads",
  );
  const operatorAudit = await fetch(`${base}/operator/audit`, {
    headers: { cookie: admin.cookie },
  });
  assert(
    operatorAudit.status === 200 &&
      (await operatorAudit.text()).includes("Audit log"),
    "operator audit page loads",
  );

  const sellersResponse = await fetch(`${base}/api/backend/operator/sellers`, {
    headers: { cookie: admin.cookie },
  });
  const sellers = await sellersResponse.json();
  assert(sellersResponse.status === 200 && sellers.length > 0, "operator lists sellers");

  const budgetsResponse = await fetch(`${base}/api/backend/operator/budgets`, {
    headers: { cookie: admin.cookie },
  });
  const budgets = await budgetsResponse.json();
  assert(budgetsResponse.status === 200 && budgets.length > 0, "operator lists budgets");

  const evalRun = await fetch(`${base}/api/backend/operator/eval-runs`, {
    method: "POST",
    headers: {
      cookie: admin.cookie,
      "x-csrf-token": admin.csrf,
      origin: base,
    },
  });
  const evalBody = await evalRun.json();
  assert(
    evalRun.status === 201 &&
      evalBody.total_cases === 134 &&
      evalBody.failed === 0 &&
      evalBody.critical_failed === 0,
    "eval harness passes 134 cases",
  );

  const kill = await fetch(`${base}/api/backend/operator/budgets/${budgets[0].id}/kill`, {
    method: "POST",
    headers: {
      cookie: admin.cookie,
      "content-type": "application/json",
      "x-csrf-token": admin.csrf,
      origin: base,
    },
    body: JSON.stringify({ is_killed: true }),
  });
  assert(kill.status === 200 && (await kill.json()).is_killed === true, "kill switch works");

  const auditResponse = await fetch(`${base}/api/backend/operator/audit-logs`, {
    headers: { cookie: admin.cookie },
  });
  const audits = await auditResponse.json();
  assert(
    auditResponse.status === 200 && audits.some((row) => row.action === "budget.kill"),
    "audit log records kill switch",
  );

  const restore = await fetch(`${base}/api/backend/operator/budgets/${budgets[0].id}/kill`, {
    method: "POST",
    headers: {
      cookie: admin.cookie,
      "content-type": "application/json",
      "x-csrf-token": admin.csrf,
      origin: base,
    },
    body: JSON.stringify({ is_killed: false }),
  });
  assert(restore.status === 200 && (await restore.json()).is_killed === false, "kill switch restored");

  console.log("E2E PASS");
} finally {
  for (const child of children) {
    if (!child.pid) continue;
    if (process.platform === "win32") {
      try {
        execFileSync("taskkill", ["/PID", String(child.pid), "/T", "/F"], {
          stdio: "ignore",
        });
      } catch {
        // already exited
      }
    } else {
      child.kill("SIGTERM");
    }
  }
}
