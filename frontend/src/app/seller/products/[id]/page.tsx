import { notFound } from "next/navigation";

import { FactSheetClient } from "@/components/FactSheetClient";
import type { ProductDetail } from "@/lib/api";
import { backendGet, requireUser } from "@/lib/server-auth";

export const dynamic = "force-dynamic";

export default async function FactSheetPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  await requireUser(["seller_owner", "seller_member"]);
  const { id } = await params;
  const detail = await backendGet<ProductDetail>(`/products/${id}`);
  if (!detail) notFound();
  return <FactSheetClient initialDetail={detail} />;
}
