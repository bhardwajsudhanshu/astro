"use client";

import { CalendarHeart, Compass, HeartHandshake, ShieldAlert, Sparkles, UserCheck } from "lucide-react";

import { useLanguage } from "@/components/LanguageProvider";
import type { MarriageReport } from "@/lib/types";

interface MarriageReportPanelProps {
  report?: MarriageReport | null;
}

export function MarriageReportPanel({ report }: MarriageReportPanelProps) {
  const { lang } = useLanguage();
  const isHi = lang === "hi";

  if (!report) {
    return (
      <div className="glass-card rounded-2xl p-6 text-sm text-mutedSlate">
        {isHi
          ? "विवाह विश्लेषण लोड हो रहा है या उपलब्ध नहीं है। कृपया कुण्डली पुनः जनरेट करें।"
          : "Marriage analysis is loading or unavailable. Please regenerate the chart."}
      </div>
    );
  }

  const score = report.relationship_trajectory.marital_happiness_score;
  const scoreTone =
    score >= 75
      ? "border-emerald-400/50 bg-emerald-500/15 text-emerald-200"
      : score >= 60
      ? "border-gold/50 bg-gold/15 text-goldSoft"
      : "border-amber-400/50 bg-amber-500/15 text-amber-200";

  return (
    <div className="space-y-6">
      {/* Executive Marriage Overview Banner */}
      <div className="glass-card rounded-2xl border border-gold/35 bg-gradient-to-br from-gold/10 via-obsidian/70 to-nebulaTeal/5 p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 rounded-full border border-gold/30 bg-gold/10 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-goldSoft">
              <HeartHandshake className="h-3.5 w-3.5" />
              {isHi
                ? "पूर्ण विवाह विश्लेषण (बृहत् पाराशर + दशा + दोहरा गोचर)"
                : "Complete Marriage Analysis (BPHS + Dasha + Double Transit)"}
            </div>
            <h3 className="text-lg font-bold text-starlight">{report.headline_summary}</h3>
            <p className="text-xs text-mutedSlate">
              <span className="font-semibold text-nebulaTeal">
                {isHi ? "संभावित विवाह प्रकार: " : "Union Mode: "}
              </span>
              {report.marriage_type} &nbsp;•&nbsp;{" "}
              <span className="font-semibold text-nebulaTeal">
                {isHi ? "समय क्षितिज: " : "Timing Horizon: "}
              </span>
              {report.timing_horizon}
            </p>
          </div>

          <div className={`rounded-2xl border px-4 py-3 text-center ${scoreTone}`}>
            <div className="text-[10px] font-bold uppercase tracking-wider opacity-85">
              {isHi ? "दांपत्य सुख स्कोर" : "Harmony Index"}
            </div>
            <div className="text-2xl font-extrabold">{score}/100</div>
          </div>
        </div>

        {report.primary_marriage_years.length > 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-goldSoft">
              {isHi ? "शीर्ष संभावित विवाह वर्ष:" : "Top Probable Marriage Years:"}
            </span>
            {report.primary_marriage_years.map((yr) => (
              <span
                key={yr}
                className="rounded-lg border border-gold/40 bg-gold/20 px-3 py-1 text-xs font-bold text-goldSoft"
              >
                {yr}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Year & Month-by-Month Windows */}
      <div className="glass-card rounded-2xl p-6">
        <div className="mb-4 flex items-center gap-2">
          <CalendarHeart className="h-5 w-5 text-goldSoft" />
          <h4 className="text-base font-bold text-goldSoft">
            {isHi
              ? "सटीक विवाह वर्ष एवं संभावित मास (7-वर्षीय दशा + गुरु-शनि दोहरा गोचर)"
              : "Exact Marriage Years & Month Windows (7-Year Dasha + Double Transit Scan)"}
          </h4>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          {report.best_month_windows.map((w) => (
            <div
              key={`${w.start_date}-${w.end_date}`}
              className="rounded-xl border border-white/10 bg-obsidian/65 p-4 text-xs"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-bold text-goldSoft">{w.month_window}</span>
                <span className="rounded-full border border-emerald-400/35 bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-200">
                  {w.probability_score}% • {w.confidence_tier}
                </span>
              </div>
              <div className="mt-2 space-y-1 text-starlight/85">
                <div>
                  <span className="font-semibold text-nebulaTeal">
                    {isHi ? "सक्रिय दशा: " : "Active Dasha: "}
                  </span>
                  {w.dasha_combination}
                </div>
                <div>
                  <span className="font-semibold text-nebulaTeal">
                    {isHi ? "गोचर स्थिति: " : "Transit Alignment: "}
                  </span>
                  {w.transit_alignment}
                </div>
                <p className="pt-1 leading-relaxed text-mutedSlate">{w.reasoning}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Spouse Profile: Looks, Nature, Career, Direction */}
      <div className="glass-card rounded-2xl p-6">
        <div className="mb-4 flex items-center gap-2">
          <UserCheck className="h-5 w-5 text-nebulaTeal" />
          <h4 className="text-base font-bold text-nebulaTeal">
            {isHi
              ? "जीवनसाथी का स्वरूप, स्वभाव, करियर व दिशा"
              : "Future Spouse Profile — Appearance, Temperament, Career & Direction"}
          </h4>
        </div>
        <div className="grid gap-4 md:grid-cols-2 text-xs">
          <div className="rounded-xl border border-white/10 bg-obsidian/60 p-4">
            <div className="mb-1.5 font-bold text-goldSoft">
              {isHi ? "शारीरिक रूप-रंग व आकर्षण" : "Physical Appearance & Demeanor"}
            </div>
            <p className="leading-relaxed text-starlight/90">
              {report.spouse_profile.physical_appearance}
            </p>
          </div>
          <div className="rounded-xl border border-white/10 bg-obsidian/60 p-4">
            <div className="mb-1.5 font-bold text-goldSoft">
              {isHi ? "स्वभाव, मूल्य एवं संस्कार" : "Temperament & Core Values"}
            </div>
            <p className="leading-relaxed text-starlight/90">
              {report.spouse_profile.temperament_and_values}
            </p>
          </div>
          <div className="rounded-xl border border-white/10 bg-obsidian/60 p-4">
            <div className="mb-1.5 font-bold text-goldSoft">
              {isHi ? "करियर व पारिवारिक पृष्ठभूमि" : "Career & Family Background"}
            </div>
            <p className="leading-relaxed text-starlight/90">
              {report.spouse_profile.career_and_background}
            </p>
          </div>
          <div className="rounded-xl border border-white/10 bg-obsidian/60 p-4">
            <div className="mb-1.5 flex items-center gap-1.5 font-bold text-goldSoft">
              <Compass className="h-3.5 w-3.5" />
              {isHi ? "दिशा एवं विवाह-मिलन विधि" : "Origin Direction & Union Mode"}
            </div>
            <p className="leading-relaxed text-starlight/90">
              {report.spouse_profile.partner_direction_hint}
            </p>
            <p className="mt-2 leading-relaxed text-nebulaTeal/90">
              {report.spouse_profile.meeting_and_union_mode}
            </p>
          </div>
        </div>
      </div>

      {/* How Relationship Will Go */}
      <div className="glass-card rounded-2xl p-6 text-xs">
        <div className="mb-3 flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-goldSoft" />
          <h4 className="text-base font-bold text-goldSoft">
            {isHi
              ? "विवाह के बाद संबंध कैसा चलेगा? (दांपत्य जीवन भविष्य)"
              : "How Your Married Life & Relationship Will Unfold"}
          </h4>
        </div>
        <p className="mb-4 rounded-xl border border-gold/20 bg-gold/5 p-3.5 leading-relaxed text-starlight/95">
          {report.relationship_trajectory.overall_bond_forecast}
        </p>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-emerald-400/25 bg-emerald-500/5 p-4">
            <div className="mb-2 font-bold text-emerald-300">
              {isHi ? "संबंध के मजबूत पक्ष" : "Relationship Strengths"}
            </div>
            <ul className="space-y-1.5 text-starlight/90">
              {report.relationship_trajectory.strengths.map((s) => (
                <li key={s}>+ {s}</li>
              ))}
            </ul>
          </div>
          <div className="rounded-xl border border-amber-400/25 bg-amber-500/5 p-4">
            <div className="mb-2 flex items-center gap-1.5 font-bold text-amber-300">
              <ShieldAlert className="h-3.5 w-3.5" />
              {isHi ? "सावधानी व संतुलन बिंदु" : "Watch Areas & Growth Focus"}
            </div>
            <ul className="space-y-1.5 text-starlight/90">
              {report.relationship_trajectory.watch_areas.map((w) => (
                <li key={w}>• {w}</li>
              ))}
            </ul>
          </div>
        </div>
        <p className="mt-4 rounded-xl border border-white/10 bg-obsidian/55 p-3 text-starlight/85">
          {report.relationship_trajectory.manglik_and_upapada_summary}
        </p>
      </div>

      {/* BPHS Chapter 18 Age Rules + Muhurta & Remedies */}
      <div className="grid gap-6 lg:grid-cols-2 text-xs">
        <div className="glass-card rounded-2xl p-5">
          <h4 className="mb-3 text-sm font-bold text-nebulaTeal">
            {isHi
              ? "बृहत् पाराशर अध्याय 18: विवाह आयु सूत्र जांच"
              : "BPHS Ch. 18 (Shlokas 28–34): Marriage Age Formulas"}
          </h4>
          <div className="space-y-2.5">
            {report.bphs_age_rules.map((r) => (
              <div
                key={r.bphs_ref}
                className={`rounded-xl border p-3 ${
                  r.applies_strongly
                    ? "border-gold/45 bg-gold/10"
                    : "border-white/10 bg-obsidian/50 opacity-75"
                }`}
              >
                <div className="flex items-center justify-between font-bold">
                  <span className="text-goldSoft">
                    {r.bphs_ref} — {r.indicated_age}
                  </span>
                  <span className="text-[10px] uppercase tracking-wider text-nebulaTeal">
                    {r.applies_strongly
                      ? isHi
                        ? "कुण्डली में लागू"
                        : "Active in Chart"
                      : isHi
                      ? "सामान्य संदर्भ"
                      : "Reference"}
                  </span>
                </div>
                <p className="mt-1 text-starlight/85">{r.rule_explanation}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h4 className="mb-3 text-sm font-bold text-goldSoft">
            {isHi
              ? "उपाय एवं शुद्ध विवाह मुहूर्त मार्गदर्शन"
              : "Remedies & Wedding Muhurta Guidance"}
          </h4>
          <ul className="space-y-2.5 text-starlight/90">
            {report.remedies_and_muhurta_guidance.map((tip) => (
              <li
                key={tip}
                className="rounded-xl border border-white/10 bg-obsidian/55 p-3 leading-relaxed"
              >
                {tip}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
