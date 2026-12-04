import { headers } from "next/headers";
import { redirect } from "next/navigation";

import type { Me, Role } from "@/lib/api";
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

async function authHeaders(): Promise<Headers | null> {
  try {
    const session = await auth.api.getSession({ headers: await headers() });
    const user = session?.user as BridgeUser | undefined;
    if (!user?.businessUserId || !user.role || !user.email || !user.status) {
      return null;
    }
    return new Headers({
      authorization: `Bearer ${await createBridgeToken({
        businessUserId: user.businessUserId,
        organizationId: user.organizationId,
        role: user.role,
        email: user.email,
        status: user.status,
      })}`,
    });
  } catch {
    return null;
  }
}

export async function getMe(): Promise<Me | null> {
  const requestHeaders = await authHeaders();
  if (!requestHeaders) return null;
  try {
    const response = await fetch(`${backend}/api/v1/auth/me`, {
      headers: requestHeaders,
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as Me;
  } catch {
    return null;
  }
}

export async function requireUser(roles: Role[]): Promise<Me> {
  const me = await getMe();
  if (!me) redirect("/login");
  if (!roles.includes(me.user.role)) {
    redirect(me.user.role === "platform_admin" ? "/operator" : "/seller");
  }
  return me;
}

export async function backendGet<T>(path: string): Promise<T | null> {
  const requestHeaders = await authHeaders();
  if (!requestHeaders) return null;
  try {
    const response = await fetch(`${backend}/api/v1${path}`, {
      headers: requestHeaders,
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as T;
  } catch {
    return null;
  }
}

export async function backendPost<T>(path: string): Promise<T | null> {
  const requestHeaders = await authHeaders();
  if (!requestHeaders) return null;
  try {
    const response = await fetch(`${backend}/api/v1${path}`, {
      method: "POST",
      headers: requestHeaders,
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as T;
  } catch {
    return null;
  }
}
