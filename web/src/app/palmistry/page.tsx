import type { Metadata } from "next";
import Link from "next/link";
import { Hand, ShieldCheck, Sparkles, Camera } from "lucide-react";

export const metadata: Metadata = {
  title: "AI Palmistry Reader (Samudrika Shastra + Gemini Vision)",
  description:
    "Upload your palm photo for automated quality-gate checking and deep AI analysis of Heart, Head, Life, Fate, Sun, Marriage lines and all 8 Palmar Mounts.",
};

const PALM_MOUNTS = [
  { name: "Mount of Jupiter", domain: "Leadership, ambition, wisdom & dharma" },
  { name: "Mount of Saturn", domain: "Discipline, karma, endurance & focus" },
  { name: "Mount of Apollo (Sun)", domain: "Creativity, recognition & inner radiance" },
  { name: "Mount of Mercury", domain: "Communication, commerce & wit" },
  { name: "Upper Mars", domain: "Moral courage & resilience under pressure" },
  { name: "Lower Mars", domain: "Vital drive, initiative & assertiveness" },
  { name: "Mount of Venus", domain: "Affection, harmony, vitality & grace" },
  { name: "Mount of Moon (Luna)", domain: "Imagination, intuition & travel" },
];

export default function PalmistryInfoPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
      <div className="max-w-3xl">
        <span className="inline-flex items-center gap-2 rounded-full border border-gold/40 bg-indigoDeep px-3 py-1 text-xs font-semibold text-goldSoft">
          <Hand className="h-3.5 w-3.5 text-gold" />
          Samudrika Shastra × Gemini Vision
        </span>
        <h1 className="mt-4 text-3xl font-extrabold text-starlight sm:text-4xl">
          AI Palm Reading with Built-In{" "}
          <span className="text-gold">Photo Quality Gate</span>
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-mutedSlate sm:text-base">
          Unlike generic apps that guess over blurry uploads, AstroAI inspects
          palm sharpness, lighting, and line visibility first—then evaluates your
          Hand Element (Earth, Air, Fire, Water), Finger Ratios, 6 Lines, and all
          8 Palmar Mounts.
        </p>

        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 rounded-xl bg-gold px-6 py-3 text-sm font-bold text-obsidian hover:bg-goldSoft"
          >
            <Camera className="h-4 w-4" />
            Upload Palm Photo on Dashboard
          </Link>
        </div>
      </div>

      <div className="mt-12 grid gap-6 md:grid-cols-3">
        <div className="glass-card rounded-2xl p-6">
          <ShieldCheck className="h-6 w-6 text-gold" />
          <h2 className="mt-3 text-base font-bold text-goldSoft">
            1. Quality Gate Verification
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-mutedSlate">
            Automatically detects dark, out-of-focus, or non-palm photos and
            gives clear retake guidance before generating a reading.
          </p>
        </div>
        <div className="glass-card rounded-2xl p-6">
          <Sparkles className="h-6 w-6 text-gold" />
          <h2 className="mt-3 text-base font-bold text-goldSoft">
            2. Major & Minor Lines
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-mutedSlate">
            Heart, Head, Life, Fate, Sun/Apollo, and Marriage lines analyzed for
            depth, curvature, and clarity in English or हिन्दी.
          </p>
        </div>
        <div className="glass-card rounded-2xl p-6">
          <Hand className="h-6 w-6 text-gold" />
          <h2 className="mt-3 text-base font-bold text-goldSoft">
            3. All 8 Palmar Mounts
          </h2>
          <p className="mt-2 text-xs leading-relaxed text-mutedSlate">
            Evaluates prominence and special markings across Jupiter, Saturn,
            Apollo, Mercury, Upper/Lower Mars, Venus, and Moon mounts.
          </p>
        </div>
      </div>

      <h2 className="mt-14 text-2xl font-bold text-goldSoft">
        The 8 Palmar Mounts Analyzed
      </h2>
      <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {PALM_MOUNTS.map((m) => (
          <div key={m.name} className="glass-card rounded-2xl p-5">
            <h3 className="text-sm font-bold text-starlight">{m.name}</h3>
            <p className="mt-1.5 text-xs text-mutedSlate">{m.domain}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
