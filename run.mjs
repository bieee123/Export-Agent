import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";

const root = path.dirname(fileURLToPath(import.meta.url));
const backend = path.join(root, "backend");
const frontend = path.join(root, "frontend");
const win = process.platform === "win32";
const python = path.join(backend, ".venv", win ? "Scripts/python.exe" : "bin/python");
const npm = win ? "npm.cmd" : "npm";
const env = { ...process.env, BACKEND_INTERNAL_URL: "http://localhost:8000" };
const children = [];
let stopping = false;

function fail(message) {
  console.error(`\n[run] ${message}\n`);
  shutdown(1);
}

function shutdown(code = 0) {
  if (stopping) return;
  stopping = true;
  for (const child of children) {
    if (!child.pid) continue;
    if (win) {
      spawnSync("taskkill", ["/PID", String(child.pid), "/T", "/F"], { stdio: "ignore" });
    } else {
      child.kill("SIGTERM");
    }
  }
  process.exit(code);
}

async function waitForBackend() {
  for (let attempt = 0; attempt < 60; attempt += 1) {
    try {
      const response = await fetch("http://127.0.0.1:8000/health", {
        signal: AbortSignal.timeout(1000),
      });
      if (response.ok) return true;
    } catch {
      // backend still starting
    }
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  return false;
}

if (!existsSync(python)) fail(`Python venv tidak ditemukan: ${python}. Jalankan setup backend dulu.`);
if (!existsSync(path.join(backend, ".env"))) fail("backend/.env belum ada. Copy dari backend/.env.example.");
if (!existsSync(path.join(frontend, "node_modules"))) fail("frontend/node_modules belum ada. Jalankan npm install di frontend.");

console.log("[run] migrate database...");
const migrate = spawnSync(python, ["-m", "alembic", "upgrade", "head"], {
  cwd: backend,
  env,
  stdio: "inherit",
});
if (migrate.status !== 0) fail("Migrasi gagal. Pastikan PostgreSQL berjalan dan backend/.env benar.");

console.log("[run] start backend :8000");
const backendProcess = spawn(
  python,
  ["-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000"],
  { cwd: backend, env, stdio: "inherit" },
);
children.push(backendProcess);

const healthy = await waitForBackend();
if (!healthy) fail("Backend tidak siap dalam 30 detik. Cek log di atas.");

console.log("[run] seed Better Auth accounts...");
const authSeed = spawnSync(npm, ["run", "seed:auth"], {
  cwd: frontend,
  env,
  stdio: "inherit",
  shell: win,
});
if (authSeed.status !== 0) fail("Seed Better Auth gagal. Pastikan backend sudah di-seed.");

console.log("[run] start frontend :3000");
const frontendProcess = spawn(npm, ["run", "dev"], {
  cwd: frontend,
  env,
  stdio: "inherit",
  shell: win,
});
children.push(frontendProcess);

console.log("\n[run] siap:");
console.log("  Public   http://localhost:3000");
console.log("  Login    http://localhost:3000/login");
console.log("  Seller   http://localhost:3000/seller");
console.log("  Operator http://localhost:3000/operator");
console.log("  Ctrl+C untuk stop keduanya.\n");

process.on("SIGINT", () => shutdown(0));
process.on("SIGTERM", () => shutdown(0));

backendProcess.on("exit", (code) => {
  if (!stopping) {
    console.error(`\n[run] backend berhenti (${code ?? "signal"}).`);
    shutdown(code ?? 1);
  }
});
frontendProcess.on("exit", (code) => {
  if (!stopping) {
    console.error(`\n[run] frontend berhenti (${code ?? "signal"}).`);
    shutdown(code ?? 1);
  }
});
