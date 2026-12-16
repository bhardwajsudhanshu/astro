import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Methodology & Swiss Ephemeris Architecture",
  description:
    "Learn how AstroAI separates deterministic Lahiri astronomical calculations and Lo Shu numerology from Gemini & GPT natural-language interpretation.",
};

export default function AboutPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <h1 className="text-3xl font-extrabold text-goldSoft">
        AstroAI Methodology
      </h1>
      <div className="glass-card mt-6 space-y-4 rounded-2xl p-6 text-sm leading-relaxed text-starlight/90">
        <p>
          <strong>Deterministic Astronomy:</strong> Planetary longitudes,
          retrograde flags, combustion orbs, Nakshatra Padas (1–4), D1 Rashi,
          D9 Navamsa, Sripati Bhava Chalit cusps, and 120-year Vimshottari
          Mahadasha/Antardasha/Pratyantardasha timelines are calculated in Python
          using Swiss Ephemeris configured with Sidereal Lahiri Ayanamsa.
        </p>
        <p>
          <strong>Deterministic Numerology:</strong> Mulank, Bhagyank, Kua,
          Pythagorean Life Path/Expression/Soul Urge/Personality, Chaldean
          compound numbers, and the 3×3 Lo Shu Grid are computed identically on
          every run.
        </p>
        <p>
          <strong>Dual-AI Resilience:</strong> Google Gemini handles multimodal
          palmistry vision quality gating and structured JSON chart synthesis,
          while OpenAI GPT streams interactive follow-up Q&A with automatic
          Gemini fallback.
        </p>
      </div>
    </div>
  );
}
