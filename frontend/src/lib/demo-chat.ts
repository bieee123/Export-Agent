import { api, type DemoRequest } from "@/lib/api";

export type ChatMessage = {
  id: number;
  role: "user" | "assistant";
  text: string;
  result?: DemoRequest;
};

const FINAL = ["completed", "failed", "blocked"];

export function isFinal(status: DemoRequest["status"]) {
  return FINAL.includes(status);
}

export function demoSummary(row: DemoRequest) {
  if (row.status !== "completed") {
    return row.error ?? "Demo belum selesai. Coba lagi nanti.";
  }
  const guess = row.product_guess;
  const label = guess ? `${guess.name || "Produk"} (HS ${guess.hs_code}, perkiraan)` : "Produk";
  const cached = row.cached ? " Hasil ini diambil dari cache domain." : "";
  return `${label}. Berikut tiga negara tujuan teratas.${cached}`;
}

async function wait(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function pollDemo(id: string) {
  for (let attempt = 0; attempt < 30; attempt += 1) {
    await wait(2000);
    const row = await api.getDemoRequest(id);
    if (isFinal(row.status)) return row;
  }
  throw new Error("Demo masih berjalan. Muat ulang untuk melanjutkan.");
}

export function urlProblem(value: string): string | null {
  try {
    const url = new URL(value);
    if (!["http:", "https:"].includes(url.protocol)) throw new Error("protocol");
    return null;
  } catch {
    return "URL harus diawali http:// atau https://.";
  }
}

export function errorText(error: unknown) {
  return error instanceof Error ? error.message : "Demo gagal diproses. Coba lagi nanti.";
}
