"use client";

import { useLanguage } from "@/components/LanguageProvider";
import { tPlanetAbbr, tRashiShort, tSign } from "@/lib/i18n";
import type { ChartData, LanguageCode, PlanetPosition } from "@/lib/types";

interface KundliChartSvgProps {
  chart: ChartData;
  planets: Record<string, PlanetPosition>;
  styleMode: "north" | "south";
  language?: LanguageCode;
}

const NORTH_CENTERS: Record<number, { x: number; y: number }> = {
  1: { x: 180, y: 90 },
  2: { x: 90, y: 42 },
  3: { x: 42, y: 90 },
  4: { x: 90, y: 180 },
  5: { x: 42, y: 270 },
  6: { x: 90, y: 318 },
  7: { x: 180, y: 270 },
  8: { x: 270, y: 318 },
  9: { x: 318, y: 270 },
  10: { x: 270, y: 180 },
  11: { x: 318, y: 90 },
  12: { x: 270, y: 42 },
};

const SOUTH_COORDS: Record<number, { row: number; col: number }> = {
  12: { row: 0, col: 0 },
  1: { row: 0, col: 1 },
  2: { row: 0, col: 2 },
  3: { row: 0, col: 3 },
  4: { row: 1, col: 3 },
  5: { row: 2, col: 3 },
  6: { row: 3, col: 3 },
  7: { row: 3, col: 2 },
  8: { row: 3, col: 1 },
  9: { row: 3, col: 0 },
  10: { row: 2, col: 0 },
  11: { row: 1, col: 0 },
};

export function KundliChartSvg({
  chart,
  planets,
  styleMode,
  language,
}: KundliChartSvgProps) {
  const { lang: ctxLang } = useLanguage();
  const activeLang = language ?? ctxLang;

  const formatPlanet = (name: string) => {
    const abbr = tPlanetAbbr(name, activeLang);
    const p = planets[name];
    if (!p) return abbr;
    return `${abbr}${p.is_retrograde ? "*" : ""}${p.is_combust ? "^" : ""}`;
  };

  if (styleMode === "north") {
    return (
      <svg
        viewBox="0 0 360 360"
        className="mx-auto w-full max-w-[360px] rounded-xl border border-gold/50 bg-obsidian shadow-lg"
      >
        <polygon
          points="180,0 270,90 180,180 90,90"
          fill="rgba(212,175,55,0.06)"
        />
        <rect
          x="1"
          y="1"
          width="358"
          height="358"
          fill="none"
          stroke="rgba(212,175,55,0.75)"
          strokeWidth="1.4"
        />
        <line
          x1="0"
          y1="0"
          x2="360"
          y2="360"
          stroke="rgba(212,175,55,0.75)"
          strokeWidth="1.2"
        />
        <line
          x1="360"
          y1="0"
          x2="0"
          y2="360"
          stroke="rgba(212,175,55,0.75)"
          strokeWidth="1.2"
        />
        <polygon
          points="180,0 360,180 180,360 0,180"
          fill="none"
          stroke="rgba(212,175,55,0.75)"
          strokeWidth="1.3"
        />

        {chart.houses.map((house) => {
          const pos = NORTH_CENTERS[house.house_number];
          const formatted = house.planets_in_house.map(formatPlanet);
          const line1 = formatted.slice(0, 3).join(" ");
          const line2 = formatted.slice(3, 6).join(" ");
          return (
            <g key={house.house_number}>
              <text
                x={pos.x}
                y={formatted.length > 0 ? pos.y - 10 : pos.y + 4}
                textAnchor="middle"
                fill="#F3D98B"
                fontSize="11"
                fontWeight="700"
              >
                {house.sign_index}
              </text>
              {line1 && (
                <text
                  x={pos.x}
                  y={pos.y + 7}
                  textAnchor="middle"
                  fill="#F4F6FB"
                  fontSize="10.5"
                  fontWeight="600"
                >
                  {line1}
                </text>
              )}
              {line2 && (
                <text
                  x={pos.x}
                  y={pos.y + 20}
                  textAnchor="middle"
                  fill="#F4F6FB"
                  fontSize="10.5"
                  fontWeight="600"
                >
                  {line2}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    );
  }

  const bySign = new Map<number, string[]>();
  for (const h of chart.houses) {
    const existing = bySign.get(h.sign_index) ?? [];
    bySign.set(h.sign_index, [...existing, ...h.planets_in_house]);
  }

  return (
    <svg
      viewBox="0 0 360 360"
      className="mx-auto w-full max-w-[360px] rounded-xl border border-gold/50 bg-obsidian shadow-lg"
    >
      {Object.entries(SOUTH_COORDS).map(([signKey, { row, col }]) => {
        const signIdx = Number(signKey);
        const housePlanets = bySign.get(signIdx) ?? [];
        const isAsc = signIdx === chart.ascendant_sign_index;
        const x = col * 90;
        const y = row * 90;
        const formatted = housePlanets.map(formatPlanet);
        const line1 = formatted.slice(0, 3).join(" ");
        const line2 = formatted.slice(3, 6).join(" ");

        return (
          <g key={signIdx}>
            <rect
              x={x}
              y={y}
              width="90"
              height="90"
              fill={isAsc ? "rgba(212,175,55,0.08)" : "none"}
              stroke="rgba(212,175,55,0.75)"
              strokeWidth="1.2"
            />
            {isAsc && (
              <>
                <line
                  x1={x}
                  y1={y + 14}
                  x2={x + 14}
                  y2={y}
                  stroke="#D4AF37"
                  strokeWidth="1.2"
                />
                <line
                  x1={x}
                  y1={y + 20}
                  x2={x + 20}
                  y2={y}
                  stroke="#D4AF37"
                  strokeWidth="1.2"
                />
              </>
            )}
            <text
              x={x + 45}
              y={y + 17}
              textAnchor="middle"
              fill={isAsc ? "#D4AF37" : "#9EA5C4"}
              fontSize="10"
              fontWeight="700"
            >
              {tRashiShort(signIdx, activeLang)}
              {isAsc ? (activeLang === "hi" ? " • लग्न" : " • Asc") : ""}
            </text>
            {line1 && (
              <text
                x={x + 45}
                y={line2 ? y + 44 : y + 52}
                textAnchor="middle"
                fill="#F4F6FB"
                fontSize="10.5"
                fontWeight="600"
              >
                {line1}
              </text>
            )}
            {line2 && (
              <text
                x={x + 45}
                y={y + 60}
                textAnchor="middle"
                fill="#F4F6FB"
                fontSize="10.5"
                fontWeight="600"
              >
                {line2}
              </text>
            )}
          </g>
        );
      })}
      <rect
        x="90"
        y="90"
        width="180"
        height="180"
        fill="none"
        stroke="rgba(212,175,55,0.75)"
        strokeWidth="1.2"
      />
      <text
        x="180"
        y="172"
        textAnchor="middle"
        fill="#F3D98B"
        fontSize="13"
        fontWeight="700"
      >
        {chart.chart_type} {activeLang === "hi" ? "चक्र" : "Chart"}
      </text>
      <text
        x="180"
        y="194"
        textAnchor="middle"
        fill="#9EA5C4"
        fontSize="12"
      >
        {activeLang === "hi" ? "लग्न" : "Lagna"}: {tSign(chart.ascendant_sign_name, activeLang)}
      </text>
    </svg>
  );
}
