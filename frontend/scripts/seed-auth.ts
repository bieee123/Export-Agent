import { Pool } from "pg";

import { auth } from "../src/lib/auth";

const pool = new Pool({ connectionString: process.env.AUTH_DATABASE_URL });

const accounts = [
  {
    email: "admin@example.com",
    name: "Operator",
    password: process.env.SEED_ADMIN_PASSWORD,
  },
  {
    email: "owner@example.com",
    name: "Demo Exporter",
    password: process.env.SEED_OWNER_PASSWORD,
  },
];

async function main() {
  for (const account of accounts) {
    if (!account.password) {
      throw new Error(`Password seed untuk ${account.email} belum diatur.`);
    }
    const existing = await pool.query("SELECT 1 FROM auth_users WHERE email = $1", [
      account.email,
    ]);
    if (existing.rowCount) {
      console.log(`skip ${account.email}: sudah ada`);
      continue;
    }
    await auth.api.signUpEmail({
      body: {
        email: account.email,
        password: account.password,
        name: account.name,
      },
    });
    console.log(`created ${account.email}`);
  }
  await pool.end();
}

main().catch(async (error) => {
  console.error(error);
  await pool.end();
  process.exit(1);
});
