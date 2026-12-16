import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Terms of Service",
  description: "Terms of service and spiritual guidance disclaimer for AstroAI.",
};

export default function TermsPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <h1 className="text-3xl font-extrabold text-goldSoft">
        Terms of Service
      </h1>
      <div className="glass-card mt-6 space-y-4 rounded-2xl p-6 text-sm leading-relaxed text-mutedSlate">
        <p>
          AstroAI provides Vedic astrology, palmistry, and numerology readings
          for educational, cultural, and personal-reflection purposes. Readings do
          not constitute medical, legal, psychological, or financial advice.
        </p>
        <p>
          Wallet credits purchased via Razorpay or RevenueCat are non-expiring
          and deducted atomically (1 credit per AI Astrologer follow-up
          question).
        </p>
      </div>
    </div>
  );
}
