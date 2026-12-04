import { NextResponse } from "next/server";

import { auth } from "@/lib/auth";

const backend = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000";
const authUrl = process.env.BETTER_AUTH_URL ?? "http://localhost:3000";
const internalSecret = process.env.AUTH_BRIDGE_SECRET ?? "";

type RegisterBody = {
  company_name?: string;
  name?: string;
  email?: string;
  password?: string;
  country_code?: string;
  website_url?: string;
};

function bad(message: string, status = 400) {
  return NextResponse.json({ error: { message } }, { status });
}

export async function POST(request: Request) {
  const origin = request.headers.get("origin");
  if (origin !== authUrl) {
    return bad("Origin tidak diizinkan.", 403);
  }
  const payload = (await request.json().catch(() => null)) as RegisterBody | null;
  const company = payload?.company_name?.trim() ?? "";
  const name = payload?.name?.trim() || company;
  const email = payload?.email?.trim().toLowerCase() ?? "";
  const password = payload?.password ?? "";
  const country = (payload?.country_code ?? "ID").trim().toUpperCase();
  const website = payload?.website_url?.trim() || null;

  if (company.length < 2 || company.length > 200) {
    return bad("Nama perusahaan harus 2 sampai 200 karakter.");
  }
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email) || email.length > 320) {
    return bad("Email tidak valid.");
  }
  if (password.length < 12 || password.length > 128) {
    return bad("Password harus 12 sampai 128 karakter.");
  }
  if (
    !/[a-z]/.test(password) ||
    !/[A-Z]/.test(password) ||
    !/\d/.test(password) ||
    !/[^A-Za-z0-9]/.test(password)
  ) {
    return bad("Password harus memuat huruf kecil, huruf kapital, angka, dan simbol.");
  }
  if (!/^[A-Z]{2}$/.test(country)) {
    return bad("Kode negara harus 2 huruf.");
  }

  const registered = await fetch(`${backend}/api/v1/internal/register`, {
    method: "POST",
    headers: {
      "content-type": "application/json",
      "x-internal-secret": internalSecret,
    },
    body: JSON.stringify({
      company_name: company,
      email,
      country_code: country,
      website_url: website,
    }),
    cache: "no-store",
  });
  const business = await registered.json().catch(() => null);
  if (!registered.ok) {
    return bad(
      business?.error?.message ?? "Pendaftaran bisnis gagal.",
      registered.status,
    );
  }

  try {
    const { headers } = await auth.api.signUpEmail({
      body: { email, password, name },
      headers: request.headers,
      returnHeaders: true,
    });
    const response = NextResponse.json({ status: "registered" }, { status: 201 });
    for (const cookie of headers.getSetCookie()) {
      response.headers.append("set-cookie", cookie);
    }
    return response;
  } catch (error) {
    await fetch(`${backend}/api/v1/internal/register/rollback`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-internal-secret": internalSecret,
      },
      body: JSON.stringify({ user_id: business.user_id }),
      cache: "no-store",
    }).catch(() => undefined);
    const message =
      error instanceof Error ? error.message : "Pendaftaran akun gagal.";
    return bad(message, 400);
  }
}
