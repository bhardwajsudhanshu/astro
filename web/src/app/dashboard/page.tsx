import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { DashboardClient } from "@/components/DashboardClient";
import { getServerSessionUser } from "@/lib/serverAuth";

export const metadata: Metadata = {
  title: "Dashboard — Kundli, Palmistry & Lo Shu Reports",
  description:
    "Manage your saved birth profiles, upload palm photos, view AI reports, and download branded PDFs.",
};

export default async function DashboardPage() {
  const user = await getServerSessionUser();
  if (!user) {
    redirect("/login");
  }

  return <DashboardClient initialUser={user} />;
}
