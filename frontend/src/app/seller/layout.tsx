import { Sidebar } from "@/components/Sidebar";
import { requireUser } from "@/lib/server-auth";

export const dynamic = "force-dynamic";

export default async function SellerLayout({ children }: { children: React.ReactNode }) {
  const me = await requireUser(["seller_owner", "seller_member"]);
  return (
    <div className="app-shell">
      <Sidebar role={me.user.role} name={me.user.email} />
      <main className="main">{children}</main>
    </div>
  );
}
