"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { CheckCircle2, Coins } from "lucide-react";

import { RazorpayCheckoutModal } from "@/components/RazorpayCheckoutModal";
import type { CreditPack, User } from "@/lib/types";

interface PricingClientProps {
  packs: CreditPack[];
  user: User | null;
}

export function PricingClient({ packs, user }: PricingClientProps) {
  const router = useRouter();
  const [currency, setCurrency] = useState<"INR" | "USD">("INR");
  const [checkoutOpen, setCheckoutOpen] = useState(false);

  return (
    <div>
      <div className="mt-6 flex items-center justify-center">
        <div className="inline-flex rounded-xl border border-gold/30 bg-indigoDeep p-1 text-xs">
          {(["INR", "USD"] as const).map((curr) => (
            <button
              key={curr}
              type="button"
              onClick={() => setCurrency(curr)}
              className={`rounded-lg px-4 py-1.5 font-semibold ${
                currency === curr
                  ? "bg-gold text-obsidian"
                  : "text-mutedSlate hover:text-starlight"
              }`}
            >
              {curr}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-10 grid gap-6 md:grid-cols-3">
        {packs.map((pack, idx) => {
          const popular = idx === 1;
          return (
            <div
              key={pack.pack_id}
              className={`glass-card flex flex-col justify-between rounded-2xl p-7 ${
                popular ? "border-gold shadow-xl shadow-gold/10" : ""
              }`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-goldSoft">
                    {pack.pack_id.replace("_", " ")}
                  </span>
                  {popular && (
                    <span className="rounded-full bg-gold/20 px-2.5 py-0.5 text-[11px] font-bold text-goldSoft">
                      Most Popular
                    </span>
                  )}
                </div>

                <div className="mt-4 flex items-baseline gap-2">
                  <span className="text-4xl font-extrabold text-starlight">
                    {currency === "INR" ? `₹${pack.price_inr}` : `$${pack.price_usd}`}
                  </span>
                </div>
                <p className="mt-1 flex items-center gap-1.5 text-sm font-semibold text-goldSoft">
                  <Coins className="h-4 w-4 text-gold" />
                  {pack.credits} Cosmic Credits
                </p>

                <ul className="mt-6 space-y-2.5 text-xs text-mutedSlate">
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 text-nebulaTeal" />1 credit
                    per AI Astrologer follow-up Q&A
                  </li>
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 text-nebulaTeal" />
                    Synced across Android, iOS & Web
                  </li>
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="h-4 w-4 text-nebulaTeal" />
                    Never expires • Atomic wallet ledger
                  </li>
                </ul>
              </div>

              <div className="mt-8">
                {user ? (
                  <button
                    type="button"
                    onClick={() => setCheckoutOpen(true)}
                    className="w-full rounded-xl bg-gold py-3 text-sm font-bold text-obsidian transition hover:bg-goldSoft"
                  >
                    Purchase Credits
                  </button>
                ) : (
                  <Link
                    href="/login"
                    className="block w-full rounded-xl bg-gold py-3 text-center text-sm font-bold text-obsidian transition hover:bg-goldSoft"
                  >
                    Sign In to Purchase
                  </Link>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {user && (
        <RazorpayCheckoutModal
          open={checkoutOpen}
          onClose={() => setCheckoutOpen(false)}
          onCreditsUpdated={() => router.refresh()}
          userEmail={user.email}
          userPhone={user.phone}
        />
      )}
    </div>
  );
}
