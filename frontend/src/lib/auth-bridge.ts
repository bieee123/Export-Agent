import { SignJWT } from "jose";

export type BridgeUser = {
  businessUserId: string;
  organizationId?: string | null;
  role: string;
  email: string;
  status: string;
};

export async function createBridgeToken(user: BridgeUser): Promise<string> {
  const secret = process.env.AUTH_BRIDGE_SECRET;
  if (!secret) throw new Error("AUTH_BRIDGE_SECRET belum diatur.");
  return new SignJWT({
    org: user.organizationId ?? null,
    role: user.role,
    email: user.email,
    status: user.status,
  })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(user.businessUserId)
    .setIssuedAt()
    .setExpirationTime("5m")
    .sign(new TextEncoder().encode(secret));
}
