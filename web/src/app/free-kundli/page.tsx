import type { Metadata } from "next";

import { FreeKundliTool } from "@/components/FreeKundliTool";

export const metadata: Metadata = {
  title: "Free Online Kundli Calculator (Lahiri Swiss Ephemeris)",
  description:
    "Compute your exact Sidereal Lahiri Janam Kundli, D1 Rashi, D9 Navamsa, Bhava Chalit, Nakshatras, Yogas, and Vimshottari Dasha online for free.",
  keywords: [
    "free kundli",
    "janam kundali online",
    "lahiri ayanamsa chart",
    "d9 navamsa calculator",
    "vimshottari dasha",
  ],
};

export default function FreeKundliPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <div className="mb-8 max-w-3xl">
        <h1 className="text-3xl font-extrabold text-goldSoft sm:text-4xl">
          Free Deterministic Janam Kundli Calculator
        </h1>
        <p className="mt-2 text-sm text-mutedSlate">
          Powered by Swiss Ephemeris (Sidereal Lahiri Ayanamsa). Switch freely
          between North Indian Diamond and South Indian Square chart styles.
        </p>
      </div>
      <FreeKundliTool />
    </div>
  );
}
