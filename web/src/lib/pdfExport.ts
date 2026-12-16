import { jsPDF } from "jspdf";

import type {
  KundliReport,
  NumerologyReport,
  PalmistryReport,
} from "./types";

function initBrandedDoc(title: string, subtitle: string): { doc: jsPDF; y: number } {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const pageWidth = doc.internal.pageSize.getWidth();

  // Branded Cosmic Header Band
  doc.setFillColor(11, 13, 23);
  doc.rect(0, 0, pageWidth, 86, "F");
  doc.setDrawColor(212, 175, 55);
  doc.setLineWidth(1.5);
  doc.line(0, 86, pageWidth, 86);

  doc.setTextColor(212, 175, 55);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(20);
  doc.text("AstroAI", 40, 38);

  doc.setTextColor(244, 246, 251);
  doc.setFontSize(13);
  doc.text(title, 40, 58);

  doc.setTextColor(158, 165, 196);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9.5);
  doc.text(subtitle, 40, 74);

  return { doc, y: 114 };
}

function appendSection(
  doc: jsPDF,
  y: number,
  heading: string,
  body: string
): number {
  const pageHeight = doc.internal.pageSize.getHeight();
  const maxWidth = doc.internal.pageSize.getWidth() - 80;

  if (y > pageHeight - 90) {
    doc.addPage();
    y = 48;
  }

  doc.setFont("helvetica", "bold");
  doc.setFontSize(11.5);
  doc.setTextColor(168, 128, 18);
  doc.text(heading, 40, y);
  y += 16;

  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.setTextColor(35, 38, 55);
  const lines = doc.splitTextToSize(body, maxWidth) as string[];
  for (const line of lines) {
    if (y > pageHeight - 44) {
      doc.addPage();
      y = 48;
    }
    doc.text(line, 40, y);
    y += 14;
  }
  return y + 12;
}

export function downloadKundliPdf(
  report: KundliReport,
  profileName: string
): void {
  const raw = report.raw_astronomical_json;
  const ai = report.ai_interpretation_json;
  const { doc, y: startY } = initBrandedDoc(
    `Vedic Kundli Report — ${profileName}`,
    `Lahiri Ayanamsa (${raw.ayanamsa_value.toFixed(4)}°) • Lagna: ${raw.ascendant.sign_name} • Moon Nakshatra: ${raw.vimshottari_dasha.birth_nakshatra}`
  );

  let y = startY;
  y = appendSection(doc, y, "Executive Summary", ai.executive_summary);
  y = appendSection(
    doc,
    y,
    "Core Personality & Lagna",
    ai.core_personality_and_lagna
  );
  y = appendSection(
    doc,
    y,
    "Career & Financial Growth",
    ai.career_and_financial_growth
  );
  y = appendSection(
    doc,
    y,
    "Marriage & Relationships",
    ai.marriage_and_relationships
  );
  y = appendSection(doc, y, "Health Tendencies", ai.health_tendencies);
  y = appendSection(
    doc,
    y,
    `Active Dasha (${raw.vimshottari_dasha.current_active.mahadasha} / ${raw.vimshottari_dasha.current_active.antardasha})`,
    ai.active_dasha_forecast
  );

  const planetSummary = Object.values(raw.planets)
    .map(
      (p) =>
        `${p.name}: ${p.sign_name} ${p.formatted_degree} | H${p.whole_sign_house} | ${p.nakshatra.name} P${p.nakshatra.pada} | ${p.dignity}${p.is_retrograde ? " (R)" : ""}`
    )
    .join("\n");
  y = appendSection(doc, y, "Sidereal Planetary Positions", planetSummary);

  const remediesText = ai.traditional_vedic_remedies
    .map((r) => `• ${r.title} (${r.category}): ${r.instruction}`)
    .join("\n");
  appendSection(doc, y, "Traditional Vedic Remedies", remediesText);

  doc.save(`AstroAI_Kundli_${profileName.replace(/\s+/g, "_")}.pdf`);
}

export function downloadPalmistryPdf(report: PalmistryReport): void {
  const ai = report.ai_reading_json;
  const { doc, y: startY } = initBrandedDoc(
    `Palmistry Reading (${report.dominant_hand.toUpperCase()} Hand)`,
    `Element: ${ai.hand_element_type} • Quality Score: ${(report.image_quality_score * 100).toFixed(0)}%`
  );

  let y = startY;
  if (ai.overall_summary) {
    y = appendSection(doc, y, "Overall Palm Summary", ai.overall_summary);
  }
  const linesText = [...ai.major_lines, ...ai.minor_lines]
    .map((l) => `${l.line_name} (${l.visibility}): ${l.interpretation}`)
    .join("\n\n");
  y = appendSection(doc, y, "Major & Minor Lines", linesText);

  const mountsText = ai.mounts
    .map((m) => `${m.mount_name} (${m.prominence}): ${m.interpretation}`)
    .join("\n\n");
  appendSection(doc, y, "8 Palmar Mounts", mountsText);

  doc.save(`AstroAI_Palmistry_${report.id.slice(0, 8)}.pdf`);
}

export function downloadNumerologyPdf(report: NumerologyReport): void {
  const raw = report.raw_numbers_json;
  const ai = report.ai_reading_json;
  const { doc, y: startY } = initBrandedDoc(
    `Lo Shu & Numerology Report — ${raw.full_name}`,
    `Mulank: ${raw.mulank} • Bhagyank: ${raw.bhagyank} • Kua: ${raw.kua_number} • Personal Year: ${raw.personal_year}`
  );

  let y = startY;
  y = appendSection(doc, y, "Core Numbers Synthesis", ai.core_number_synthesis);
  y = appendSection(doc, y, "Name Vibration Analysis", ai.name_vibration_analysis);
  y = appendSection(
    doc,
    y,
    `Personal Year ${raw.personal_year} Forecast`,
    ai.personal_year_forecast
  );

  const planesText = raw.planes
    .map(
      (p) =>
        `${p.name} [${p.numbers.join("-")}]: ${p.is_active ? "ACTIVE" : `${Math.round(p.completion_ratio * 100)}%`}`
    )
    .join("\n");
  appendSection(doc, y, "Lo Shu Grid Planes", planesText);

  doc.save(`AstroAI_Numerology_${raw.full_name.replace(/\s+/g, "_")}.pdf`);
}
