import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { ZODIAC_SIGNS } from "@/lib/horoscopeData";

interface SignPageProps {
  params: { sign: string };
}

export function generateStaticParams() {
  return ZODIAC_SIGNS.map((s) => ({ sign: s.slug }));
}

export function generateMetadata({ params }: SignPageProps): Metadata {
  const sign = ZODIAC_SIGNS.find((s) => s.slug === params.sign.toLowerCase());
  if (!sign) return { title: "Horoscope Not Found" };

  return {
    title: `${sign.name} (${sign.sanskritName}) Daily Horoscope Today`,
    description: `Today's Vedic horoscope for ${sign.name}: ${sign.dailyGuidance} Lucky color: ${sign.luckyColor}.`,
  };
}

export default function SignHoroscopePage({ params }: SignPageProps) {
  const sign = ZODIAC_SIGNS.find((s) => s.slug === params.sign.toLowerCase());
  if (!sign) notFound();

  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <Link
        href="/daily-horoscope"
        className="text-xs text-goldSoft hover:underline"
      >
        ← All 12 Rashis
      </Link>

      <div className="glass-card mt-4 rounded-2xl p-8">
        <span className="text-xs font-semibold uppercase tracking-wider text-nebulaTeal">
          {sign.element} Sign • Ruled by {sign.ruler}
        </span>
        <h1 className="mt-2 text-3xl font-extrabold text-goldSoft">
          {sign.name} — {sign.sanskritName}
        </h1>
        <p className="mt-5 text-base leading-relaxed text-starlight">
          {sign.dailyGuidance}
        </p>

        <div className="mt-6 grid grid-cols-2 gap-4">
          <div className="rounded-xl border border-gold/20 bg-obsidian/70 p-4">
            <div className="text-xs text-mutedSlate">Lucky Color</div>
            <div className="mt-1 font-bold text-goldSoft">{sign.luckyColor}</div>
          </div>
          <div className="rounded-xl border border-gold/20 bg-obsidian/70 p-4">
            <div className="text-xs text-mutedSlate">Lucky Number</div>
            <div className="mt-1 font-bold text-goldSoft">{sign.luckyNumber}</div>
          </div>
        </div>

        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href="/free-kundli"
            className="rounded-xl bg-gold px-5 py-2.5 text-sm font-bold text-obsidian hover:bg-goldSoft"
          >
            Check Exact Moon & Lagna in Free Kundli
          </Link>
          <Link
            href="/dashboard"
            className="rounded-xl border border-gold/40 px-5 py-2.5 text-sm font-semibold text-goldSoft hover:border-gold"
          >
            Ask AI Astrologer
          </Link>
        </div>
      </div>
    </div>
  );
}
