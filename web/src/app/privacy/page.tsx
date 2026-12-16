import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description: "AstroAI data handling, birth profile privacy, and palm image security.",
};

export default function PrivacyPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <h1 className="text-3xl font-extrabold text-goldSoft">Privacy Policy</h1>
      <div className="glass-card mt-6 space-y-4 rounded-2xl p-6 text-sm leading-relaxed text-mutedSlate">
        <p>
          AstroAI collects only the account credentials, birth profiles (date,
          time, coordinates), and optional palm photographs you explicitly submit
          to generate your personalized Vedic Jyotish, Palmistry, and Numerology
          reports.
        </p>
        <p>
          Authentication sessions use signed JWT tokens (stored in HttpOnly
          cookies on web and encrypted secure storage on mobile). You can delete
          saved birth profiles at any time from your dashboard.
        </p>
      </div>
    </div>
  );
}
