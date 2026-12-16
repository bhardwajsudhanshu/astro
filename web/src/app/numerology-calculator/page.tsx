import type { Metadata } from "next";

import { NumerologyTool } from "@/components/NumerologyTool";

export const metadata: Metadata = {
  title: "Free Lo Shu Grid, Chaldean & Pythagorean Numerology Calculator",
  description:
    "Calculate your Vedic Mulank, Bhagyank, Kua Number, Chaldean compound name vibration, Raj Yog 4-5-6, Business Plane 2-5-8, and 3x3 Lo Shu Grid.",
  keywords: [
    "lo shu grid calculator",
    "chaldean numerology calculator",
    "mulank bhagyank calculator",
    "raj yog 456 numerology",
  ],
};

export default function NumerologyCalculatorPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <div className="mb-8 max-w-3xl">
        <h1 className="text-3xl font-extrabold text-goldSoft sm:text-4xl">
          Lo Shu Grid & Chaldean Numerology Calculator
        </h1>
        <p className="mt-2 text-sm text-mutedSlate">
          Deterministic calculations for Mulank, Bhagyank, Pythagorean Expression,
          Chaldean Compound Name Vibration, and all 8 Lo Shu Planes.
        </p>
      </div>
      <NumerologyTool />
    </div>
  );
}
