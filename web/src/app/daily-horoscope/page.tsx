import type { Metadata } from "next";
import Link from "next/link";

import { ZODIAC_SIGNS } from "@/lib/horoscopeData";

export const metadata: Metadata = {
  title: "Daily Vedic Horoscope (Rashifal) for All 12 Signs",
  description:
    "Read today's Vedic Rashifal guidance, planetary rulers, lucky colors, and personalized Kundli insights across all 12 Rashis.",
};

export default function DailyHoroscopeIndexPage() {
  const today = new Date().toLocaleDateString("en-US", {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  });

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <h1 className="text-3xl font-extrabold text-goldSoft sm:text-4xl">
        Daily Vedic Horoscope (Rashifal)
      </h1>
      <p className="mt-2 text-sm text-mutedSlate">
        {today} • Select your Moon or Lagna Rashi below for today&apos;s Vedic
        guidance.
      </p>

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {ZODIAC_SIGNS.map((sign) => (
          <Link
            key={sign.slug}
            href={`/daily-horoscope/${sign.slug}`}
            className="glass-card rounded-2xl p-5 transition hover:border-gold/60"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-goldSoft">{sign.name}</h2>
              <span className="text-xs text-mutedSlate">{sign.sanskritName}</span>
            </div>
            <p className="mt-2 text-xs text-nebulaTeal">
              Ruler: {sign.ruler} • Element: {sign.element}
            </p>
            <p className="mt-3 text-sm text-starlight/90">{sign.dailyGuidance}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
