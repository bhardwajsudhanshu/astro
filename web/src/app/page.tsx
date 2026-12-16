import Link from "next/link";
import {
  Sparkles,
  Compass,
  Hand,
  Grid3X3,
  MessageSquare,
  ShieldCheck,
  Cpu,
  Languages,
  CheckCircle2,
  ArrowRight,
} from "lucide-react";

const SAMPLE_LOSHU = [
  [4, 9, 2],
  [3, 5, 7],
  [8, 1, 6],
];

const FAQS = [
  {
    q: "Does AstroAI let AI guess planetary degrees or Nakshatras?",
    a: "Never. All sidereal longitudes, D1/D9/Bhava Chalit houses, Nakshatras, 120-year Vimshottari Dashas, and Lo Shu matrices are calculated deterministically in Python (Swiss Ephemeris with Lahiri Ayanamsa) before the AI writes a single word.",
  },
  {
    q: "How do credits sync between the Mobile App and Website?",
    a: "Your Flutter mobile app (Android/iOS) and Next.js web account share the exact same PostgreSQL user profile, saved Kundli/Palm/Numerology reports, and atomic credit wallet.",
  },
  {
    q: "What happens if my palm photo is blurry or dark?",
    a: "Our Gemini Vision quality gate evaluates clarity and lighting first. If a palm photo isn't legible, it rejects the scan with a clear retake reason instead of fabricating a reading.",
  },
  {
    q: "Can I read my reports in Hindi (Devanagari)?",
    a: "Yes. Switch your profile language between English (en) and हिन्दी (hi) at any time—every Kundli, Palmistry, Numerology, and follow-up chat reading adapts dynamically.",
  },
];

export default function HomePage() {
  const jsonLd = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "SoftwareApplication",
        name: "AstroAI",
        applicationCategory: "LifestyleApplication",
        operatingSystem: "Android, iOS, Web",
        description:
          "Deterministic Swiss Ephemeris Vedic Kundli, Multimodal Gemini Vision Palmistry, and Lo Shu Numerology platform.",
      },
      {
        "@type": "FAQPage",
        mainEntity: FAQS.map((f) => ({
          "@type": "Question",
          name: f.q,
          acceptedAnswer: {
            "@type": "Answer",
            text: f.a,
          },
        })),
      },
    ],
  };

  return (
    <div className="relative overflow-hidden">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      {/* Ambient Cosmic Glow */}
      <div className="pointer-events-none absolute -top-32 left-1/2 h-[420px] w-[720px] -translate-x-1/2 rounded-full bg-gold/10 blur-[140px]" />

      {/* HERO */}
      <section className="relative mx-auto max-w-7xl px-4 pb-16 pt-14 sm:px-6 lg:pt-20">
        <div className="mx-auto max-w-3xl text-center">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-gold/40 bg-indigoDeep px-4 py-1.5 text-xs font-semibold text-goldSoft">
            <Sparkles className="h-3.5 w-3.5 text-gold" />
            <span>Sidereal Lahiri Swiss Ephemeris • Gemini + GPT Dual-AI</span>
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight text-starlight sm:text-6xl">
            Vedic Jyotish & Palmistry,{" "}
            <span className="text-gold">Mathematically Grounded</span>
          </h1>
          <p className="mt-5 text-base leading-relaxed text-mutedSlate sm:text-lg">
            AstroAI computes exact planetary degrees, D9 Navamsa, 120-year
            Vimshottari Dashas, and Lo Shu matrices deterministically—then pairs
            them with multimodal palm vision and bilingual English / हिन्दी
            guidance.
          </p>

          <div className="mt-8 flex flex-wrap justify-center gap-3.5">
            <Link
              href="/free-kundli"
              className="inline-flex items-center gap-2 rounded-xl bg-gold px-6 py-3.5 text-sm font-bold text-obsidian transition hover:bg-goldSoft"
            >
              <span>Generate Free Kundli</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/numerology-calculator"
              className="rounded-xl border border-gold/40 bg-indigoDeep px-6 py-3.5 text-sm font-semibold text-goldSoft transition hover:border-gold"
            >
              Lo Shu Numerology Calculator
            </Link>
            <Link
              href="/palmistry"
              className="rounded-xl border border-white/15 px-6 py-3.5 text-sm font-semibold text-starlight transition hover:border-gold/50"
            >
              Explore AI Palmistry
            </Link>
          </div>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-6 text-xs text-mutedSlate">
            <span className="inline-flex items-center gap-1.5">
              <Cpu className="h-4 w-4 text-gold" /> Zero LLM Math Hallucinations
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Languages className="h-4 w-4 text-gold" /> English & हिन्दी Support
            </span>
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="h-4 w-4 text-gold" /> 10 Free Credits on Sign Up
            </span>
          </div>
        </div>
      </section>

      {/* CORE MODULES SHOWCASE */}
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          <Link
            href="/free-kundli"
            className="glass-card group rounded-2xl p-6 transition hover:border-gold/60"
          >
            <Compass className="h-7 w-7 text-gold" />
            <h2 className="mt-4 text-lg font-bold text-goldSoft">
              Sidereal Lahiri Kundli
            </h2>
            <p className="mt-2 text-sm text-mutedSlate">
              North & South Indian charts for D1, D9 Navamsa, Bhava Chalit,
              Nakshatra Padas, Yogas, and 120-year Vimshottari Dashas.
            </p>
            <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-gold group-hover:underline">
              Try Free Tool <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>

          <Link
            href="/palmistry"
            className="glass-card group rounded-2xl p-6 transition hover:border-gold/60"
          >
            <Hand className="h-7 w-7 text-gold" />
            <h2 className="mt-4 text-lg font-bold text-goldSoft">
              AI Palm Scanner
            </h2>
            <p className="mt-2 text-sm text-mutedSlate">
              Gemini Vision quality gate inspects Heart, Head, Life, Fate, Sun,
              and Marriage lines plus all 8 Palmar Mounts.
            </p>
            <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-gold group-hover:underline">
              Upload Palm Photo <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>

          <Link
            href="/numerology-calculator"
            className="glass-card group rounded-2xl p-6 transition hover:border-gold/60"
          >
            <Grid3X3 className="h-7 w-7 text-gold" />
            <h2 className="mt-4 text-lg font-bold text-goldSoft">
              Lo Shu & Chaldean Grid
            </h2>
            <p className="mt-2 text-sm text-mutedSlate">
              Instant Mulank, Bhagyank, Kua Number, Chaldean name vibration, and
              Raj Yog (4-5-6) / Business (2-5-8) plane analysis.
            </p>
            <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-gold group-hover:underline">
              Calculate Grid <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>

          <Link
            href="/dashboard"
            className="glass-card group rounded-2xl p-6 transition hover:border-gold/60"
          >
            <MessageSquare className="h-7 w-7 text-gold" />
            <h2 className="mt-4 text-lg font-bold text-goldSoft">
              Streaming AI Astrologer
            </h2>
            <p className="mt-2 text-sm text-mutedSlate">
              Real-time contextual Q&A grounded in your saved charts + branded
              PDF report downloads and unified mobile wallet.
            </p>
            <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-gold group-hover:underline">
              Open Dashboard <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>
        </div>
      </section>

      {/* VISUAL PREVIEW: DETERMINISTIC ARCHITECTURE + LO SHU */}
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="glass-card grid items-center gap-10 rounded-3xl p-8 lg:grid-cols-12 lg:p-12">
          <div className="lg:col-span-7">
            <span className="text-xs font-bold uppercase tracking-widest text-nebulaTeal">
              Enterprise Architecture
            </span>
            <h2 className="mt-2 text-2xl font-extrabold text-starlight sm:text-3xl">
              How AstroAI Combines Swiss Ephemeris with Dual-AI Reasoning
            </h2>
            <div className="mt-6 space-y-4 text-sm text-mutedSlate">
              <div className="flex gap-3">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-gold" />
                <p>
                  <strong className="text-starlight">1. Deterministic Engine:</strong>{" "}
                  Compute exact sidereal longitudes, Ashtakavarga/Dasha windows,
                  and Lo Shu matrices in Python first.
                </p>
              </div>
              <div className="flex gap-3">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-gold" />
                <p>
                  <strong className="text-starlight">2. Multimodal & Long-Context Gemini:</strong>{" "}
                  Generates structured JSON insights across personality, career,
                  marriage, health, and uplifting Vedic remedies.
                </p>
              </div>
              <div className="flex gap-3">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-gold" />
                <p>
                  <strong className="text-starlight">3. Resilient Follow-Up Q&A:</strong>{" "}
                  Low-latency OpenAI GPT streaming (with automatic Gemini
                  failover) referencing your compressed chart JSON.
                </p>
              </div>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-gold/30 bg-obsidian/90 p-5">
              <div className="mb-3 flex items-center justify-between text-xs">
                <span className="font-bold text-goldSoft">
                  Lo Shu Matrix Preview
                </span>
                <span className="text-nebulaTeal">Raj Yog 4-5-6 ★</span>
              </div>
              <div className="grid grid-cols-3 gap-2.5">
                {SAMPLE_LOSHU.flat().map((n) => {
                  const highlight = n === 4 || n === 5 || n === 6;
                  return (
                    <div
                      key={n}
                      className={`flex h-16 items-center justify-center rounded-xl border text-lg font-extrabold ${
                        highlight
                          ? "border-gold bg-gold/20 text-goldSoft"
                          : "border-white/10 bg-indigoDeep text-mutedSlate"
                      }`}
                    >
                      {n}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ SECTION */}
      <section className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
        <h2 className="text-center text-2xl font-extrabold text-goldSoft sm:text-3xl">
          Frequently Asked Questions
        </h2>
        <div className="mt-8 space-y-4">
          {FAQS.map((item) => (
            <div key={item.q} className="glass-card rounded-2xl p-5">
              <h3 className="text-sm font-bold text-starlight">{item.q}</h3>
              <p className="mt-2 text-sm text-mutedSlate">{item.a}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
