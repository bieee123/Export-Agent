import { betterAuth } from "better-auth";
import { APIError } from "better-auth/api";
import { nextCookies } from "better-auth/next-js";
import { PostgresDialect } from "kysely";
import { Pool } from "pg";

const pool = new Pool({
  connectionString: process.env.AUTH_DATABASE_URL,
  max: 5,
});

type BusinessUser = {
  id: string;
  organization_id: string | null;
  role: string;
  status: string;
};

async function businessUserByEmail(email: string): Promise<BusinessUser | null> {
  const result = await pool.query<BusinessUser>(
    "SELECT id::text, organization_id::text, role, status FROM auth_find_business_user($1)",
    [email.toLowerCase()],
  );
  return result.rows[0] ?? null;
}

export const auth = betterAuth({
  database: {
    dialect: new PostgresDialect({ pool }),
    type: "postgres",
  },
  secret: process.env.BETTER_AUTH_SECRET,
  baseURL: process.env.BETTER_AUTH_URL ?? "http://localhost:3000",
  trustedOrigins: [process.env.BETTER_AUTH_URL ?? "http://localhost:3000"],
  session: {
    modelName: "auth_sessions",
    fields: {
      userId: "user_id",
      expiresAt: "expires_at",
      createdAt: "created_at",
      updatedAt: "updated_at",
      ipAddress: "ip_address",
      userAgent: "user_agent",
    },
    expiresIn: 60 * 60 * 24 * 7,
  },
  user: {
    modelName: "auth_users",
    fields: {
      emailVerified: "email_verified",
      createdAt: "created_at",
      updatedAt: "updated_at",
    },
    additionalFields: {
      businessUserId: {
        type: "string",
        required: false,
        input: false,
        fieldName: "business_user_id",
      },
      organizationId: {
        type: "string",
        required: false,
        input: false,
        fieldName: "organization_id",
      },
      role: { type: "string", required: false, input: false },
      status: { type: "string", required: false, input: false },
    },
  },
  account: {
    modelName: "auth_accounts",
    fields: {
      userId: "user_id",
      accountId: "account_id",
      providerId: "provider_id",
      accessToken: "access_token",
      refreshToken: "refresh_token",
      idToken: "id_token",
      accessTokenExpiresAt: "access_token_expires_at",
      refreshTokenExpiresAt: "refresh_token_expires_at",
      createdAt: "created_at",
      updatedAt: "updated_at",
    },
  },
  verification: {
    modelName: "auth_verifications",
    fields: {
      expiresAt: "expires_at",
      createdAt: "created_at",
      updatedAt: "updated_at",
    },
  },
  emailAndPassword: {
    enabled: true,
    minPasswordLength: 12,
    maxPasswordLength: 128,
  },
  advanced: {
    database: { generateId: () => crypto.randomUUID() },
  },
  databaseHooks: {
    user: {
      create: {
        before: async (user) => {
          const business = await businessUserByEmail(user.email);
          if (!business) {
            throw new APIError("BAD_REQUEST", {
              message: "Akun bisnis belum disiapkan.",
            });
          }
          return {
            data: {
              ...user,
              businessUserId: business.id,
              organizationId: business.organization_id,
              role: business.role,
              status: business.status,
            },
          };
        },
      },
    },
  },
  plugins: [nextCookies()],
});
