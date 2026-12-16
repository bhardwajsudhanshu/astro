export interface ZodiacDailyInfo {
  slug: string;
  name: string;
  sanskritName: string;
  element: string;
  ruler: string;
  luckyColor: string;
  luckyNumber: number;
  dailyGuidance: string;
}

export const ZODIAC_SIGNS: ZodiacDailyInfo[] = [
  {
    slug: "aries",
    name: "Aries",
    sanskritName: "Mesha (मेष)",
    element: "Fire",
    ruler: "Mars",
    luckyColor: "Crimson Gold",
    luckyNumber: 9,
    dailyGuidance:
      "Channel Mars energy into decisive execution at work while keeping dialogue patient in close relationships.",
  },
  {
    slug: "taurus",
    name: "Taurus",
    sanskritName: "Vrishabha (वृषभ)",
    element: "Earth",
    ruler: "Venus",
    luckyColor: "Emerald Cream",
    luckyNumber: 6,
    dailyGuidance:
      "Financial clarity improves through steady budgeting; creative collaborations bring quiet satisfaction.",
  },
  {
    slug: "gemini",
    name: "Gemini",
    sanskritName: "Mithuna (मिथुन)",
    element: "Air",
    ruler: "Mercury",
    luckyColor: "Mint Green",
    luckyNumber: 5,
    dailyGuidance:
      "Clear communication resolves pending negotiations; prioritize focused rest over multitasking.",
  },
  {
    slug: "cancer",
    name: "Cancer",
    sanskritName: "Karka (कर्क)",
    element: "Water",
    ruler: "Moon",
    luckyColor: "Pearl White",
    luckyNumber: 2,
    dailyGuidance:
      "Intuition runs strong—trust grounded instincts in family decisions and protect emotional peace.",
  },
  {
    slug: "leo",
    name: "Leo",
    sanskritName: "Simha (सिंह)",
    element: "Fire",
    ruler: "Sun",
    luckyColor: "Saffron Gold",
    luckyNumber: 1,
    dailyGuidance:
      "Leadership opportunities surface naturally; pair confidence with generosity toward teammates.",
  },
  {
    slug: "virgo",
    name: "Virgo",
    sanskritName: "Kanya (कन्या)",
    element: "Earth",
    ruler: "Mercury",
    luckyColor: "Olive Jade",
    luckyNumber: 5,
    dailyGuidance:
      "Analytical precision uncovers hidden value in ongoing projects; avoid over-critiquing minor delays.",
  },
  {
    slug: "libra",
    name: "Libra",
    sanskritName: "Tula (तुला)",
    element: "Air",
    ruler: "Venus",
    luckyColor: "Ivory Rose",
    luckyNumber: 6,
    dailyGuidance:
      "Balanced diplomacy strengthens partnerships; aesthetic and legal matters progress smoothly.",
  },
  {
    slug: "scorpio",
    name: "Scorpio",
    sanskritName: "Vrishchika (वृश्चिक)",
    element: "Water",
    ruler: "Mars",
    luckyColor: "Deep Maroon",
    luckyNumber: 9,
    dailyGuidance:
      "Deep research and strategic focus pay off; release old resentment to welcome renewal.",
  },
  {
    slug: "sagittarius",
    name: "Sagittarius",
    sanskritName: "Dhanu (धनु)",
    element: "Fire",
    ruler: "Jupiter",
    luckyColor: "Turmeric Yellow",
    luckyNumber: 3,
    dailyGuidance:
      "Higher learning, mentorship, and travel planning receive Jupiter's expansive support.",
  },
  {
    slug: "capricorn",
    name: "Capricorn",
    sanskritName: "Makara (मकर)",
    element: "Earth",
    ruler: "Saturn",
    luckyColor: "Sapphire Navy",
    luckyNumber: 8,
    dailyGuidance:
      "Consistent discipline builds lasting authority; honor physical boundaries and steady pacing.",
  },
  {
    slug: "aquarius",
    name: "Aquarius",
    sanskritName: "Kumbha (कुंभ)",
    element: "Air",
    ruler: "Saturn",
    luckyColor: "Electric Indigo",
    luckyNumber: 8,
    dailyGuidance:
      "Innovative community ideas gain traction; collaborate with peers who share long-term vision.",
  },
  {
    slug: "pisces",
    name: "Pisces",
    sanskritName: "Meena (मीन)",
    element: "Water",
    ruler: "Jupiter",
    luckyColor: "Seafoam Gold",
    luckyNumber: 3,
    dailyGuidance:
      "Spiritual reflection and creative expression flourish; keep financial commitments well documented.",
  },
];
