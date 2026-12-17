"use client";

import { useLanguage } from "@/components/LanguageProvider";
import { tPlanet, tSign, tVedic } from "@/lib/i18n";
import type { DirectResultsReport } from "@/lib/types";

interface DirectResultsPanelProps {
  report: DirectResultsReport | null | undefined;
}

export function DirectResultsPanel({ report }: DirectResultsPanelProps) {
  const { lang } = useLanguage();
  const isHi = lang === "hi";

  if (!report) {
    return (
      <div className="glass-card rounded-2xl p-6 text-sm text-mutedSlate">
        {isHi ? (
          <>
            प्रत्यक्ष अंतिम फलादेश लोड हो रहे हैं या पुनः गणना आवश्यक है।{" "}
            <strong className="text-goldSoft">पुनः बनाएं (Regenerate)</strong> पर क्लिक करें।
          </>
        ) : (
          <>
            Direct Final Results are loading or need recalculation. Click{" "}
            <strong className="text-goldSoft">Regenerate</strong> or refresh the tab to
            evaluate all cross-checked planetary outcomes against live Gochar &amp; BPHS rules.
          </>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-2xl border border-gold/40 p-6">
        <div className="text-xs font-bold uppercase tracking-wider text-gold">
          {isHi
            ? "क्रॉस-चेक फलादेश — प्रत्यक्ष अंतिम परिणाम"
            : "Cross-Checked Phaladesh — Final Direct Results"}
        </div>
        <p className="mt-2 text-sm leading-relaxed text-starlight">
          {report.executive_verdict}
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-white/10 bg-obsidian/60 p-4 text-xs">
            <h4 className="mb-2 font-bold text-goldSoft">
              {isHi
                ? "लग्न, अक्षांश/देशांतर एवं कुण्डली आधार"
                : "Lagna, Latitude/Longitude & Chart Backbone"}
            </h4>
            <ul className="space-y-1.5 text-starlight/85">
              {report.lagna_and_chart_backbone.map((line) => (
                <li key={line}>• {line}</li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl border border-gold/25 bg-gold/5 p-4 text-xs">
            <h4 className="mb-2 font-bold text-goldSoft">
              {isHi
                ? "वर्तमान सक्रिय दशा फल स्थिति (आज)"
                : "Active Dasha Delivery Status (Today)"}
            </h4>
            <p className="leading-relaxed text-starlight/90">
              {report.current_dasha_trigger_verdict}
            </p>
          </div>
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="glass-card rounded-2xl border border-emerald-500/30 p-5 text-xs">
          <h3 className="mb-3 text-sm font-bold text-emerald-300">
            {isHi ? "✓ प्रत्यक्ष प्रबल शुभ फल" : "✓ Direct Guaranteed Strengths"}
          </h3>
          <ul className="space-y-2 text-starlight/90">
            {report.top_guaranteed_strengths.map((s) => (
              <li key={s} className="rounded-lg bg-emerald-500/5 p-2.5">
                {s}
              </li>
            ))}
          </ul>
        </div>

        <div className="glass-card rounded-2xl border border-rose-500/30 p-5 text-xs">
          <h3 className="mb-3 text-sm font-bold text-rose-300">
            {isHi ? "! प्रत्यक्ष सावधानियाँ एवं अवरोध" : "! Direct Cautions & Restrictions"}
          </h3>
          <ul className="space-y-2 text-starlight/90">
            {report.top_critical_cautions.map((c) => (
              <li key={c} className="rounded-lg bg-rose-500/5 p-2.5">
                {c}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="glass-card overflow-x-auto rounded-2xl p-5">
        <h3 className="mb-1 text-sm font-bold text-goldSoft">
          {isHi
            ? "आज का लाइव ग्रह गोचर — जन्म कुण्डली बनाम वर्तमान आकाश"
            : "Live Sky Gochar — Where Planets Reside Today vs Your Natal Chart"}
        </h3>
        <p className="mb-3 text-xs text-mutedSlate">
          {isHi
            ? "स्विस एफेमेरिस लाहिड़ी अयनांश द्वारा जन्म लग्न, चन्द्र राशि एवं भिन्नाष्टकवर्ग बिंदु के आधार पर मूल्यांकन।"
            : "Real-time Swiss Ephemeris Lahiri sidereal positions evaluated against your Natal Lagna, Natal Moon & Bhinnashtakvarga bindus."}
        </p>
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-gold/20 text-goldSoft">
              <th className="py-2">{isHi ? "ग्रह" : "Planet"}</th>
              <th>{isHi ? "गोचर राशि व अंश" : "Transit Sign & Deg"}</th>
              <th>{isHi ? "गति" : "Motion"}</th>
              <th>{isHi ? "लग्न से" : "From Lagna"}</th>
              <th>{isHi ? "चन्द्र से" : "From Moon"}</th>
              <th>{isHi ? "बिंदु" : "BAV"}</th>
              <th>{isHi ? "प्रत्यक्ष गोचर प्रभाव" : "Direct Transit Effect"}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {report.live_transits.map((t) => (
              <tr key={t.planet}>
                <td className="py-2 font-semibold">{tPlanet(t.planet, lang)}</td>
                <td>
                  {tSign(t.transit_sign, lang)} {t.formatted_degree}
                </td>
                <td className={t.is_vakri ? "text-amber-300" : "text-mutedSlate"}>
                  {t.is_vakri ? (isHi ? "वक्री" : "Vakri") : isHi ? "मार्गी" : "Direct"}
                </td>
                <td>{isHi ? `भाव ${t.house_from_lagna}` : `H${t.house_from_lagna}`}</td>
                <td>{isHi ? `भाव ${t.house_from_moon}` : `H${t.house_from_moon}`}</td>
                <td>{t.bav_bindus ?? "-"}</td>
                <td
                  className={
                    t.transit_effect.startsWith("FAVORABLE") ||
                    t.transit_effect.startsWith("शुभ")
                      ? "font-medium text-emerald-300"
                      : t.transit_effect.startsWith("TESTING") ||
                          t.transit_effect.startsWith("चुनौतीपूर्ण")
                        ? "text-amber-300"
                        : "text-sky-300"
                  }
                >
                  {t.transit_effect}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="space-y-4">
        <h3 className="text-base font-bold text-goldSoft">
          {isHi
            ? "प्रत्येक ग्रह का निर्णायक फल (वक्री, युति, दृष्टि, षड्बल, नवांश एवं BPHS जांच सहित)"
            : "Per-Planet Definitive Verdicts (Cross-Checked: Vakri, Yuti, Drishti, Shadbala, D9 & BPHS)"}
        </h3>
        {report.planet_verdicts.map((pv) => {
          const verdictColor =
            pv.net_verdict === "Strong Positive"
              ? "border-emerald-400/50 bg-emerald-500/15 text-emerald-200"
              : pv.net_verdict === "Positive"
                ? "border-nebulaTeal/50 bg-nebulaTeal/15 text-nebulaTeal"
                : pv.net_verdict === "Mixed (Conditioned)"
                  ? "border-amber-400/50 bg-amber-500/15 text-amber-200"
                  : "border-rose-400/50 bg-rose-500/15 text-rose-200";
          return (
            <div
              key={pv.planet}
              className="glass-card space-y-3 rounded-2xl p-5 text-xs"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3">
                <div>
                  <h4 className="text-sm font-bold text-goldSoft">{pv.headline}</h4>
                  <p className="mt-0.5 text-[11px] text-mutedSlate">
                    {pv.functional_role} • D9 {tSign(pv.navamsa_sign, lang)} •{" "}
                    {pv.avastha_summary} • {pv.shadbala_status} •{" "}
                    {pv.ashtakvarga_summary}
                  </p>
                </div>
                <span
                  className={`rounded-full border px-3 py-1 text-[11px] font-bold uppercase ${verdictColor}`}
                >
                  {tVedic(pv.net_verdict, lang)}
                </span>
              </div>

              <div className="flex flex-wrap gap-2 text-[11px]">
                <span className="rounded-lg bg-obsidian/70 px-2.5 py-1 text-starlight/85">
                  {isHi ? "गति" : "Motion"}:{" "}
                  <strong>
                    {pv.is_vakri
                      ? isHi
                        ? "वक्री (Retrograde)"
                        : "Vakri (Retrograde)"
                      : isHi
                        ? "मार्गी (Direct)"
                        : "Margi (Direct)"}
                  </strong>
                  {pv.is_combust ? (isHi ? " • अस्त" : " • Combust") : ""}
                </span>
                <span className="rounded-lg bg-obsidian/70 px-2.5 py-1 text-starlight/85">
                  {isHi ? "युति" : "Conjunction"}:{" "}
                  <strong>
                    {pv.conjunctions.length > 0
                      ? pv.conjunctions.map((c) => tPlanet(c, lang)).join(", ")
                      : isHi
                        ? "अकेला (कोई युति नहीं)"
                        : "Solo"}
                  </strong>
                </span>
                <span className="rounded-lg bg-obsidian/70 px-2.5 py-1 text-starlight/85">
                  {isHi ? "आने वाली दृष्टियाँ" : "Incoming Aspects"}:{" "}
                  <strong>{pv.incoming_aspects.join("; ")}</strong>
                </span>
              </div>

              {pv.cross_check_factors.length > 0 && (
                <div className="rounded-xl bg-obsidian/50 p-3 text-[11px] text-mutedSlate">
                  <strong className="text-starlight">
                    {isHi ? "शास्त्रीय नियम जांच:" : "Rulebook Cross-Checks Applied:"}
                  </strong>{" "}
                  {pv.cross_check_factors.join(" ")}
                </div>
              )}

              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-3.5">
                  <div className="mb-1.5 font-bold text-emerald-300">
                    {isHi ? "प्रत्यक्ष शुभ परिणाम" : "Direct Positive Results"}
                  </div>
                  <ul className="space-y-1.5 leading-relaxed text-starlight/90">
                    {pv.positive_results.map((pr) => (
                      <li key={pr}>+ {pr}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-xl border border-rose-500/25 bg-rose-500/5 p-3.5">
                  <div className="mb-1.5 font-bold text-rose-300">
                    {isHi
                      ? "प्रत्यक्ष नकारात्मक परिणाम / सावधानी"
                      : "Direct Negative Results / Cautions"}
                  </div>
                  <ul className="space-y-1.5 leading-relaxed text-starlight/90">
                    {pv.negative_results.map((nr) => (
                      <li key={nr}>- {nr}</li>
                    ))}
                  </ul>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-2.5 text-[11px]">
                <span className="text-nebulaTeal">
                  <strong>{isHi ? "दशा एवं गोचर:" : "Dasha & Transit:"}</strong>{" "}
                  {pv.dasha_activation} | {pv.live_transit_summary}
                </span>
              </div>
              <p className="text-[11px] text-goldSoft">
                <strong>{isHi ? "प्रभावी उपाय:" : "Direct Remedy:"}</strong>{" "}
                {pv.remedy_action}
              </p>
              {pv.bphs_citations.length > 0 && (
                <p className="text-[11px] text-mutedSlate">
                  <strong>{isHi ? "बृहत् पाराशर संदर्भ:" : "BPHS Citation:"}</strong>{" "}
                  {pv.bphs_citations[0]}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
