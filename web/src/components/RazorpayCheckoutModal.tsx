"use client";

import { useEffect, useState } from "react";
import { Coins, X } from "lucide-react";

import { apiFetch } from "@/lib/api";
import type { CreditPack } from "@/lib/types";

interface RazorpaySuccessPayload {
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}

interface RazorpayWindow extends Window {
  Razorpay?: new (options: Record<string, unknown>) => { open: () => void };
}

interface RazorpayCheckoutModalProps {
  open: boolean;
  onClose: () => void;
  onCreditsUpdated: (newBalance: number) => void;
  userEmail?: string | null;
  userPhone?: string | null;
}

export function RazorpayCheckoutModal({
  open,
  onClose,
  onCreditsUpdated,
  userEmail,
  userPhone,
}: RazorpayCheckoutModalProps) {
  const [packs, setPacks] = useState<CreditPack[]>([]);
  const [currency, setCurrency] = useState<"INR" | "USD">("INR");
  const [loading, setLoading] = useState(false);
  const [statusError, setStatusError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    apiFetch<CreditPack[]>("/payments/packs")
      .then(setPacks)
      .catch((err) =>
        setStatusError(err instanceof Error ? err.message : "Failed to load packs")
      );
  }, [open]);

  if (!open) return null;

  async function ensureRazorpayScript(): Promise<void> {
    const win = window as RazorpayWindow;
    if (win.Razorpay) return;
    await new Promise<void>((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.onload = () => resolve();
      script.onerror = () => reject(new Error("Failed to load Razorpay SDK"));
      document.body.appendChild(script);
    });
  }

  async function handleBuy(pack: CreditPack) {
    setLoading(true);
    setStatusError(null);
    try {
      await ensureRazorpayScript();
      const order = await apiFetch<{
        gateway_order_id: string;
        amount: string;
        currency: string;
        razorpay_key_id: string | null;
      }>("/payments/razorpay/order", {
        method: "POST",
        body: JSON.stringify({ pack_id: pack.pack_id, currency }),
      });

      const win = window as RazorpayWindow;
      if (!win.Razorpay) {
        throw new Error("Razorpay Checkout unavailable");
      }

      const rzp = new win.Razorpay({
        key:
          order.razorpay_key_id ||
          process.env.NEXT_PUBLIC_RAZORPAY_KEY_ID ||
          "",
        amount: Math.round(Number(order.amount) * 100),
        currency: order.currency,
        order_id: order.gateway_order_id,
        name: "AstroAI",
        description: `${pack.credits} Cosmic Credits`,
        prefill: {
          ...(userEmail ? { email: userEmail } : {}),
          ...(userPhone ? { contact: userPhone } : {}),
        },
        handler: async (resp: RazorpaySuccessPayload) => {
          try {
            const verified = await apiFetch<{ wallet_credits: number }>(
              "/payments/razorpay/verify",
              {
                method: "POST",
                body: JSON.stringify(resp),
              }
            );
            onCreditsUpdated(verified.wallet_credits);
            onClose();
          } catch (err) {
            setStatusError(
              err instanceof Error ? err.message : "Verification failed"
            );
          }
        },
      });
      rzp.open();
    } catch (err) {
      setStatusError(
        err instanceof Error ? err.message : "Could not initiate payment"
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="glass-card w-full max-w-md rounded-2xl border border-gold/40 p-6 shadow-2xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Coins className="h-5 w-5 text-gold" />
            <h2 className="text-lg font-bold text-goldSoft">
              Top Up Cosmic Credits
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-mutedSlate hover:text-starlight"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="mt-1 text-xs text-mutedSlate">
          Credits sync instantaneously across Web and Flutter Mobile apps.
        </p>

        <div className="mt-4 inline-flex rounded-lg border border-gold/30 p-0.5 text-xs">
          {(["INR", "USD"] as const).map((curr) => (
            <button
              key={curr}
              type="button"
              onClick={() => setCurrency(curr)}
              className={`rounded-md px-3 py-1 ${
                currency === curr
                  ? "bg-gold font-bold text-obsidian"
                  : "text-mutedSlate"
              }`}
            >
              {curr}
            </button>
          ))}
        </div>

        <div className="mt-4 space-y-3">
          {packs.map((pack) => (
            <div
              key={pack.pack_id}
              className="flex items-center justify-between rounded-xl border border-gold/25 bg-obsidian/70 p-3.5"
            >
              <div>
                <div className="text-sm font-bold text-goldSoft">
                  {pack.credits} Credits
                </div>
                <div className="text-xs text-mutedSlate">
                  {currency === "INR"
                    ? `₹${pack.price_inr}`
                    : `$${pack.price_usd}`}
                </div>
              </div>
              <button
                type="button"
                disabled={loading}
                onClick={() => handleBuy(pack)}
                className="rounded-xl bg-gold px-4 py-2 text-xs font-bold text-obsidian hover:bg-goldSoft disabled:opacity-50"
              >
                Buy via Razorpay
              </button>
            </div>
          ))}
        </div>

        {statusError && (
          <p className="mt-3 rounded-lg bg-red-500/10 p-2.5 text-xs text-red-300">
            {statusError}
          </p>
        )}
      </div>
    </div>
  );
}
