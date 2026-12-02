import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import type { Me, Role } from "@/lib/api";

const backend = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000";

export async function getMe(): Promise<Me | null> {
  const jar = await cookies();
  const cookieHeader = jar
    .getAll()
    .map((item) => `${item.name}=${item.value}`)
    .join("; ");
  if (!cookieHeader) return null;
  try {
    const response = await fetch(`${backend}/api/v1/auth/me`, {
      headers: { cookie: cookieHeader },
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
  const jar = await cookies();
  const cookieHeader = jar
    .getAll()
    .map((item) => `${item.name}=${item.value}`)
    .join("; ");
  if (!cookieHeader) return null;
  try {
    const response = await fetch(`${backend}/api/v1${path}`, {
      headers: { cookie: cookieHeader },
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as T;
  } catch {
    return null;
  }
}
