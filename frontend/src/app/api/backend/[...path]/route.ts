import { NextResponse } from "next/server";

import { auth } from "@/lib/auth";
import { createBridgeToken } from "@/lib/auth-bridge";

const backend = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000";

type BridgeUser = {
  businessUserId?: string;
  organizationId?: string | null;
  role?: string;
  email?: string;
  status?: string;
};

async function handler(request: Request): Promise<Response> {
  const url = new URL(request.url);
  const path = url.pathname.replace(/^\/api\/backend/, "");
  const target = `${backend}/api/v1${path}${url.search}`;
  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("cookie");
  headers.delete("authorization");
  headers.delete("content-length");

  try {
    const session = await auth.api.getSession({ headers: request.headers });
    const user = session?.user as BridgeUser | undefined;
    if (user) {
      if (!user.businessUserId || !user.role || !user.email || !user.status) {
        return NextResponse.json(
          { error: { code: "AUTH-001", message: "Sesi belum terhubung ke akun bisnis." } },
          { status: 401 },
        );
      }
      headers.set(
        "authorization",
        `Bearer ${await createBridgeToken({
          businessUserId: user.businessUserId,
          organizationId: user.organizationId,
          role: user.role,
          email: user.email,
          status: user.status,
        })}`,
      );
    }
  } catch {
    // Anonymous public requests still work when the auth check fails.
  }

  const body =
    request.method === "GET" || request.method === "HEAD"
      ? undefined
      : await request.arrayBuffer();
  try {
    const response = await fetch(target, {
      method: request.method,
      headers,
      body,
      redirect: "manual",
      cache: "no-store",
    });
    const responseHeaders = new Headers(response.headers);
    responseHeaders.delete("content-encoding");
    responseHeaders.delete("content-length");
    return new NextResponse(await response.arrayBuffer(), {
      status: response.status,
      headers: responseHeaders,
    });
  } catch {
    return NextResponse.json(
      { error: { code: "NETWORK", message: "Backend tidak dapat dihubungi." } },
      { status: 502 },
    );
  }
}

export const GET = handler;
export const POST = handler;
export const PUT = handler;
export const PATCH = handler;
export const DELETE = handler;
