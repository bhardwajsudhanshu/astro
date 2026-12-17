import type { Metadata } from "next";

import { FreeKundliTool } from "@/components/FreeKundliTool";

export const metadata: Metadata = {
  title: "Free Online Kundli Calculator (Lahiri Swiss Ephemeris)",
  description:
    "Compute your exact Sidereal Lahiri Janam Kundli, D1 Rashi, D9 Navamsa, Bhava Chalit, Nakshatras, Yogas, and Vimshottari Dasha online in English or Hindi.",
  keywords: [
    "free kundli",
    "janam kundali online",
    "hindi kundli calculator",
    "lahiri ayanamsa chart",
    "d9 navamsa calculator",
    "vimshottari dasha",
  ],
};

export default function FreeKundliPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <FreeKundliTool />
    </div>
  );
}
