import Link from "next/link";
import { Sparkles } from "lucide-react";

const FOOTER_SIGNS = [
  "aries",
  "taurus",
  "gemini",
  "cancer",
  "leo",
  "virgo",
  "libra",
  "scorpio",
  "sagittarius",
  "capricorn",
  "aquarius",
  "pisces",
];

export function Footer() {
  return (
    <footer className="mt-20 border-t border-gold/20 bg-indigoDeep/60">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="grid gap-10 md:grid-cols-4">
          <div>
            <Link href="/" className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-gold" />
              <span className="text-lg font-bold tracking-wider text-goldSoft">
                AstroAI
              </span>
            </Link>
            <p className="mt-3 text-xs leading-relaxed text-mutedSlate">
              Deterministic Swiss Ephemeris Sidereal Lahiri calculations paired
              with Gemini & OpenAI bilingual Jyotish, Samudrika Palmistry, and
              Lo Shu Numerology.
            </p>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-goldSoft">
              Free Cosmic Tools
            </h3>
            <ul className="mt-3 space-y-2 text-xs text-mutedSlate">
              <li>
                <Link href="/free-kundli" className="hover:text-goldSoft">
                  Free Janam Kundli
                </Link>
              </li>
              <li>
                <Link
                  href="/numerology-calculator"
                  className="hover:text-goldSoft"
                >
                  Lo Shu & Chaldean Calculator
                </Link>
              </li>
              <li>
                <Link href="/palmistry" className="hover:text-goldSoft">
                  AI Palm Scanner Guide
                </Link>
              </li>
              <li>
                <Link href="/daily-horoscope" className="hover:text-goldSoft">
                  Daily Vedic Rashifal
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-goldSoft">
              Daily Horoscopes
            </h3>
            <div className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1.5 text-xs text-mutedSlate">
              {FOOTER_SIGNS.map((slug) => (
                <Link
                  key={slug}
                  href={`/daily-horoscope/${slug}`}
                  className="capitalize hover:text-goldSoft"
                >
                  {slug}
                </Link>
              ))}
            </div>
          </div>

          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-goldSoft">
              Platform & Legal
            </h3>
            <ul className="mt-3 space-y-2 text-xs text-mutedSlate">
              <li>
                <Link href="/dashboard" className="hover:text-goldSoft">
                  Web Dashboard
                </Link>
              </li>
              <li>
                <Link href="/pricing" className="hover:text-goldSoft">
                  Credit Packs & Pricing
                </Link>
              </li>
              <li>
                <Link href="/about" className="hover:text-goldSoft">
                  Methodology & Swiss Ephemeris
                </Link>
              </li>
              <li>
                <Link href="/privacy" className="hover:text-goldSoft">
                  Privacy Policy
                </Link>
              </li>
              <li>
                <Link href="/terms" className="hover:text-goldSoft">
                  Terms of Service
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-center justify-between gap-3 border-t border-white/10 pt-6 text-[11px] text-mutedSlate sm:flex-row">
          <p>© {new Date().getFullYear()} AstroAI. All rights reserved.</p>
          <p>
            Insights are rooted in traditional Vedic Jyotish & Numerology for
            reflective guidance, not medical, legal, or financial advice.
          </p>
        </div>
      </div>
    </footer>
  );
}
