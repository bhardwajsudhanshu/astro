import type { Metadata } from "next";

import { PricingClient } from "@/components/PricingClient";
import { getServerSessionUser } from "@/lib/serverAuth";
import type { CreditPack } from "@/lib/types";

export const metadata: Metadata = {
  title: "Credit Packs & Pricing",
  description:
    "Flexible pay-as-you-go credit packs synced across AstroAI Mobile (Android/iOS) and Web via Razorpay and RevenueCat.",
};

const DEFAULT_PACKS: CreditPack[] = [
  { pack_id: "starter_15", credits: 15, price_inr: "199.00", price_usd: "2.99" },
  { pack_id: "seeker_50", credits: 50, price_inr: "499.00", price_usd: "6.99" },
  { pack_id: "master_150", credits: 150, price_inr: "1199.00", price_usd: "14.99" },
];

export default async function PricingPage() {
  const user = await getServerSessionUser();

  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
      <div className="mx-auto max-w-2xl text-center">
        <h1 className="text-3xl font-extrabold text-goldSoft sm:text-4xl">
          Simple, Transparent Cosmic Credits
        </h1>
        <p className="mt-3 text-sm text-mutedSlate">
          Start with 10 free credits on registration. Top up anytime—your
          balance syncs seamlessly between Flutter Mobile and the Web Dashboard.
        </p>
      </div>
      <PricingClient packs={DEFAULT_PACKS} user={user} />
    </div>
  );
}
