import { Sidebar } from "@/components/Sidebar";
import { requireUser } from "@/lib/server-auth";

export const dynamic = "force-dynamic";

export default async function OperatorLayout({ children }: { children: React.ReactNode }) {
  const me = await requireUser(["platform_admin"]);
  return (
    <div className="app-shell">
      <Sidebar role={me.user.role} name={me.user.email} />
      <main className="main">{children}</main>
    </div>
  );
}
