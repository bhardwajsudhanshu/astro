"use client";

import { useState } from "react";

import { KundliChartSvg } from "@/components/KundliChartSvg";
import { useLanguage } from "@/components/LanguageProvider";
import {
  tNakshatra,
  tPlanet,
  tSign,
  tVargaLabel,
  tVedic,
} from "@/lib/i18n";
import type {
  ComprehensiveKundliExtras,
  LanguageCode,
  PlanetPosition,
  RawKundliData,
} from "@/lib/types";

export type ComprehensiveTabKey =
  | "panchang"
  | "kp_ashtak"
  | "dashas_adv"
  | "doshas_remedies";

interface Props {
  tab: ComprehensiveTabKey;
  raw: RawKundliData;
  styleMode: "north" | "south";
}

function FriendshipTable({
  title,
  planets,
  matrix,
  lang,
}: {
  title: string;
  planets: string[];
  matrix: Record<string, Record<string, string>>;
  lang: LanguageCode;
}) {
  return (
    <div className="glass-card overflow-x-auto rounded-2xl p-5">
      <h4 className="mb-3 text-sm font-bold text-goldSoft">{title}</h4>
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-gold/20 text-goldSoft">
            <th className="py-2 pr-2">{lang === "hi" ? "ग्रह" : "Planet"}</th>
            {planets.map((p) => (
              <th key={p} className="px-2 py-2">
                {tPlanet(p, lang)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-white/5">
          {planets.map((p1) => (
            <tr key={p1}>
              <td className="py-2 pr-2 font-semibold text-starlight">
                {tPlanet(p1, lang)}
              </td>
              {planets.map((p2) => {
                const v = matrix[p1]?.[p2] ?? "--";
                const cls =
                  v === "Intimate" || v === "Friend"
                    ? "text-emerald-300"
                    : v === "Bitter" || v === "Enemy"
                      ? "text-rose-300"
                      : "text-mutedSlate";
                return (
                  <td key={p2} className={`px-2 py-2 ${cls}`}>
                    {tVedic(v, lang)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ComprehensiveKundliTabs({ tab, raw, styleMode }: Props) {
  const { lang } = useLanguage();
  const isHi = lang === "hi";
  const ext: ComprehensiveKundliExtras | null | undefined = raw.comprehensive_extras;
  const [selectedVarga, setSelectedVarga] = useState("D9");
  const [selectedBav, setSelectedBav] = useState("SAV");
  const [selectedFriendship, setSelectedFriendship] = useState<
    "permanent" | "temporal" | "composite"
  >("composite");

  if (!ext) {
    return (
      <div className="glass-card rounded-2xl p-6 text-sm text-mutedSlate">
        {isHi ? (
          <>
            यह सहेजी गई रिपोर्ट पुराने प्रारूप में है। पंचांग, KP पद्धति, अष्टकवर्ग,
            योगिनी/चर दशा, साढ़ेसाती और रत्न देखने के लिए ऊपर{" "}
            <strong className="text-goldSoft">पुनः बनाएं</strong> पर क्लिक करें।
          </>
        ) : (
          <>
            This saved report was generated before the comprehensive Vedic/KP/Ashtakvarga upgrade.
            Click <strong className="text-goldSoft">Regenerate</strong> above to compute Panchang,
            KP System, Ashtakvarga, Yogini/Chara Dashas, Sade Sati, and Gemstones.
          </>
        )}
      </div>
    );
  }

  const planets: Record<string, PlanetPosition> = raw.planets;

  if (tab === "panchang") {
    const activeDiv =
      ext.divisional_charts.find((d) => d.code === selectedVarga) ??
      ext.divisional_charts[0];
    return (
      <div className="space-y-6">
        <div className="grid gap-6 md:grid-cols-3">
          <div className="glass-card rounded-2xl p-5 text-xs">
            <h3 className="mb-3 text-sm font-bold text-goldSoft">
              {isHi ? "पंचांग विवरण" : "Panchang Details"}
            </h3>
            <dl className="space-y-2">
              {[
                [isHi ? "तिथि" : "Tithi", `${ext.panchang.tithi} (${tVedic(ext.panchang.paksha, lang)})`],
                [isHi ? "योग" : "Yog", ext.panchang.yog],
                [isHi ? "नक्षत्र" : "Nakshatra", `${tNakshatra(ext.panchang.nakshatra, lang)} (${isHi ? "चरण" : "P"}${ext.panchang.nakshatra_pada})`],
                [isHi ? "करण" : "Karan", ext.panchang.karan],
                [isHi ? "वार" : "Vedic Vaara", tVedic(ext.panchang.vaara, lang)],
                [isHi ? "हिन्दू मास" : "Hindu Month", ext.panchang.hindu_month],
                [isHi ? "लाहिड़ी अयनांश" : "Lahiri Ayanamsa", ext.panchang.ayanamsa_dms],
                [isHi ? "सूर्योदय / सूर्यास्त" : "Sunrise / Sunset", `${ext.panchang.sunrise} / ${ext.panchang.sunset}`],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between gap-2 border-b border-white/5 pb-1">
                  <dt className="text-mutedSlate">{k}</dt>
                  <dd className="font-semibold text-starlight">{v}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="glass-card rounded-2xl p-5 text-xs">
            <h3 className="mb-3 text-sm font-bold text-goldSoft">
              {isHi ? "अवकहड़ा चक्र" : "Avakahada Chakra"}
            </h3>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2">
              {[
                [isHi ? "वर्ण" : "Varna", tVedic(ext.avakahada.varna, lang)],
                [isHi ? "वश्य" : "Vashya", tVedic(ext.avakahada.vashya, lang)],
                [isHi ? "योनि" : "Yoni", ext.avakahada.yoni],
                [isHi ? "गण" : "Gan", tVedic(ext.avakahada.gan, lang)],
                [isHi ? "नाड़ी" : "Nadi", tVedic(ext.avakahada.nadi, lang)],
                [isHi ? "राशि" : "Rashi", tSign(ext.avakahada.sign, lang)],
                [isHi ? "राशि स्वामी" : "Rashi Lord", tPlanet(ext.avakahada.sign_lord, lang)],
                [isHi ? "युंजा" : "Yunja", ext.avakahada.yunja],
                [isHi ? "तत्व" : "Tatva", tVedic(ext.avakahada.tatva, lang)],
                [isHi ? "पाया" : "Paya", tVedic(ext.avakahada.paya, lang)],
                [isHi ? "नामाक्षर" : "Name Sound", ext.avakahada.name_alphabet],
                [isHi ? "चरण" : "Charan", String(ext.avakahada.charan)],
              ].map(([k, v]) => (
                <div key={k} className="border-b border-white/5 pb-1">
                  <dt className="text-[11px] text-mutedSlate">{k}</dt>
                  <dd className="font-semibold text-starlight">{v}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="glass-card rounded-2xl p-5 text-xs">
            <h3 className="mb-3 text-sm font-bold text-goldSoft">
              {isHi ? "घात चक्र (सावधानी विचार)" : "Ghat Chakra (Caution Factors)"}
            </h3>
            <dl className="space-y-2">
              {[
                [isHi ? "मास" : "Month", ext.ghat_chakra.month],
                [isHi ? "तिथि" : "Tithi", ext.ghat_chakra.tithi],
                [isHi ? "वार" : "Day", tVedic(ext.ghat_chakra.day, lang)],
                [isHi ? "नक्षत्र" : "Nakshatra", tNakshatra(ext.ghat_chakra.nakshatra, lang)],
                [isHi ? "योग" : "Yog", ext.ghat_chakra.yog],
                [isHi ? "करण" : "Karan", ext.ghat_chakra.karan],
                [isHi ? "प्रहर" : "Prahar", ext.ghat_chakra.prahar],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between gap-2 border-b border-white/5 pb-1">
                  <dt className="text-mutedSlate">{k}</dt>
                  <dd className="font-semibold text-amber-200">{v}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>

        {/* Planet Favorability Cards */}
        <div className="glass-card rounded-2xl p-5">
          <h3 className="mb-3 text-sm font-bold text-goldSoft">
            {isHi ? "ग्रह शुभता स्थिति" : "Planetary Favorability Profile"}
          </h3>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {ext.favorability_cards.map((c) => {
              const badgeCls =
                c.status.includes("Highly") || c.status === "Favorable"
                  ? "text-emerald-300"
                  : c.status === "Neutral"
                    ? "text-sky-300"
                    : "text-rose-300";
              return (
                <div
                  key={c.planet}
                  className="rounded-xl border border-white/10 bg-obsidian/60 p-3.5 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-starlight">
                      {tPlanet(c.planet, lang)}
                    </span>
                    <span className={`font-semibold ${badgeCls}`}>
                      {tVedic(c.status, lang)}
                    </span>
                  </div>
                  <p className="mt-1 text-mutedSlate">
                    {tSign(c.sign, lang)} • {tNakshatra(c.nakshatra, lang)} ({isHi ? `भाव ${c.house}` : `H${c.house}`})
                  </p>
                  <p className="mt-0.5 text-[11px] text-goldSoft">{tVedic(c.dignity, lang)}</p>
                </div>
              );
            })}
          </div>
        </div>

        {/* Shodashvarga Divisional Chart Switcher + House Cusps */}
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="glass-card rounded-2xl p-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-goldSoft">
                {isHi ? "षोडशवर्ग एवं विभागीय कुण्डलियाँ (18 वर्ग)" : "18 Divisional Charts (Shodashvarga + D5, D8)"}
              </h3>
              <select
                value={selectedVarga}
                onChange={(e) => setSelectedVarga(e.target.value)}
                className="rounded-lg border border-gold/30 bg-obsidian px-2.5 py-1 text-xs text-starlight"
              >
                {ext.divisional_charts.map((d) => (
                  <option key={d.code} value={d.code}>
                    {tVargaLabel(d.code, d.name, lang)}
                  </option>
                ))}
              </select>
            </div>
            {activeDiv && (
              <>
                <p className="mb-3 text-xs text-mutedSlate">
                  {isHi ? "वर्ग लग्न:" : "Lagna:"}{" "}
                  <span className="text-goldSoft">
                    {tSign(activeDiv.ascendant_sign_name, lang)}
                  </span>{" "}
                  • {activeDiv.significance}
                </p>
                <div className="mx-auto max-w-[330px]">
                  <KundliChartSvg
                    chart={{
                      chart_type: activeDiv.code,
                      ascendant_sign_index: activeDiv.ascendant_sign_index,
                      ascendant_sign_name: activeDiv.ascendant_sign_name,
                      houses: activeDiv.houses,
                    }}
                    planets={planets}
                    styleMode={styleMode}
                  />
                </div>
              </>
            )}
          </div>

          <div className="glass-card overflow-x-auto rounded-2xl p-5">
            <h3 className="mb-1 text-sm font-bold text-goldSoft">
              {isHi ? "भाव मध्य एवं भाव संधि तालिका" : "House Cusps & Bhav Sandhi"}
            </h3>
            <p className="mb-3 text-xs text-mutedSlate">
              {isHi ? "दशम मध्य (MC):" : "Midheaven (MC):"} {ext.midheaven_dms}
            </p>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-gold/20 text-goldSoft">
                  <th className="py-1.5">{isHi ? "भाव" : "House"}</th>
                  <th>{isHi ? "मध्य राशि" : "Madhya Sign"}</th>
                  <th>{isHi ? "भाव मध्य" : "Bhav Madhya"}</th>
                  <th>{isHi ? "संधि राशि" : "Sandhi Sign"}</th>
                  <th>{isHi ? "भाव संधि" : "Bhav Sandhi"}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {ext.house_cusps_and_sandhi.map((hc) => (
                  <tr key={hc.house}>
                    <td className="py-1.5 font-semibold">
                      {isHi ? `भाव ${hc.house}` : `H${hc.house}`}
                    </td>
                    <td>{tSign(hc.madhya_sign, lang)}</td>
                    <td>{hc.madhya_deg_dms}</td>
                    <td>{tSign(hc.sandhi_sign, lang)}</td>
                    <td>{hc.sandhi_deg_dms}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Panchadha Maitri Friendship Matrix Switcher */}
        <div className="space-y-3">
          <div className="flex flex-wrap gap-2">
            {(
              [
                ["composite", isHi ? "पंचधा मैत्री (संयुक्त)" : "Composite Five-Fold Friendship"],
                ["permanent", isHi ? "नैसर्गिक मैत्री (स्थायी)" : "Permanent Friendship"],
                ["temporal", isHi ? "तात्कालिक मैत्री" : "Temporal Friendship"],
              ] as const
            ).map(([k, lbl]) => (
              <button
                key={k}
                type="button"
                onClick={() => setSelectedFriendship(k)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                  selectedFriendship === k
                    ? "border-gold bg-gold/20 text-goldSoft"
                    : "border-white/10 bg-obsidian/50 text-mutedSlate"
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>
          <FriendshipTable
            title={
              selectedFriendship === "composite"
                ? isHi
                  ? "पंचधा मैत्री चक्र (पांच-स्तरीय संयुक्त मैत्री)"
                  : "Five-Fold Composite Friendship (Panchadha Maitri)"
                : selectedFriendship === "permanent"
                  ? isHi
                    ? "नैसर्गिक मैत्री चक्र"
                    : "Permanent Friendship (Naisargika Maitri)"
                  : isHi
                    ? "तात्कालिक मैत्री चक्र"
                    : "Temporal Friendship (Tatkalika Maitri)"
            }
            planets={ext.friendships.planets}
            matrix={ext.friendships[selectedFriendship]}
            lang={lang}
          />
        </div>
      </div>
    );
  }

  if (tab === "kp_ashtak") {
    const av = ext.ashtakvarga;
    const bavTable =
      selectedBav === "SAV" ? null : av.bhinnashtakvarga[selectedBav];

    return (
      <div className="space-y-6">
        <div className="glass-card overflow-x-auto rounded-2xl p-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-goldSoft">
              {isHi
                ? "कृष्णमूर्ति पद्धति (KP System) — ग्रह एवं उप-उप स्वामी"
                : "Krishnamurti Paddhati (KP System) — Planets & Sub-Sub Lords"}
            </h3>
            <span className="text-xs text-nebulaTeal">
              {isHi ? "KP अयनांश:" : "KP Ayanamsa:"} {ext.kp_system.ayanamsa_dms}
            </span>
          </div>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-gold/20 text-goldSoft">
                <th className="py-2">{isHi ? "ग्रह" : "Body"}</th>
                <th>{isHi ? "व" : "R"}</th>
                <th>{isHi ? "राशि व अंश" : "Sign & Lon"}</th>
                <th>{isHi ? "राशिपति" : "Sign Lord"}</th>
                <th>{isHi ? "नक्षत्र (चरण)" : "Nakshatra (Pad)"}</th>
                <th>{isHi ? "नक्षत्र स्वामी" : "Star Lord"}</th>
                <th>{isHi ? "उप-स्वामी" : "Sub Lord"}</th>
                <th>{isHi ? "उप-उप" : "Sub-Sub"}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {ext.kp_system.planets.map((kp) => (
                <tr key={kp.body}>
                  <td className="py-2 font-semibold">{tPlanet(kp.body, lang)}</td>
                  <td>{kp.is_retrograde ? (isHi ? "हाँ" : "Yes") : "--"}</td>
                  <td>
                    {tSign(kp.sign, lang)} {kp.full_deg_dms}
                  </td>
                  <td>{tPlanet(kp.sign_lord, lang)}</td>
                  <td>
                    {tNakshatra(kp.nakshatra, lang)} ({kp.charan})
                  </td>
                  <td>{tPlanet(kp.nakshatra_lord, lang)}</td>
                  <td className="font-semibold text-goldSoft">{tPlanet(kp.sub_lord, lang)}</td>
                  <td className="text-nebulaTeal">{tPlanet(kp.sub_sub_lord, lang)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="glass-card overflow-x-auto rounded-2xl p-5">
          <h3 className="mb-3 text-sm font-bold text-goldSoft">
            {isHi ? "KP भाव संधि एवं कस्पल उप-स्वामी" : "KP Placidus House Cusps & Cuspal Sub Lords"}
          </h3>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-gold/20 text-goldSoft">
                <th className="py-2">{isHi ? "भाव" : "Cusp"}</th>
                <th>{isHi ? "राशि" : "Sign"}</th>
                <th>{isHi ? "अंश" : "Degrees"}</th>
                <th>{isHi ? "राशिपति" : "Sign Lord"}</th>
                <th>{isHi ? "नक्षत्र" : "Nakshatra"}</th>
                <th>{isHi ? "नक्षत्र स्वामी" : "Star Lord"}</th>
                <th>{isHi ? "उप-स्वामी" : "Sub Lord"}</th>
                <th>{isHi ? "उप-उप" : "Sub-Sub"}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {ext.kp_system.house_cusps.map((c) => (
                <tr key={c.house}>
                  <td className="py-2 font-semibold">
                    {isHi ? `भाव ${c.house}` : `House ${c.house}`}
                  </td>
                  <td>{tSign(c.sign, lang)}</td>
                  <td>{c.deg_dms}</td>
                  <td>{tPlanet(c.sign_lord, lang)}</td>
                  <td>{tNakshatra(c.nakshatra, lang)}</td>
                  <td>{tPlanet(c.nakshatra_lord, lang)}</td>
                  <td className="font-semibold text-goldSoft">{tPlanet(c.sub_lord, lang)}</td>
                  <td className="text-nebulaTeal">{tPlanet(c.sub_sub_lord, lang)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Ashtakvarga Explorer */}
        <div className="glass-card overflow-x-auto rounded-2xl p-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-goldSoft">
                {isHi
                  ? `अष्टकवर्ग एवं सर्वाष्टकवर्ग (कुल बिंदु: ${av.grand_total})`
                  : `Ashtakvarga & Sarvashtakvarga (Total Bindus: ${av.grand_total})`}
              </h3>
              <p className="text-xs text-mutedSlate">
                {bavTable
                  ? bavTable.significance
                  : isHi
                    ? "जिन भावों/राशियों में 28+ SAV बिंदु होते हैं वे विशेष शुभ और फलदायी होते हैं।"
                    : "Houses/Signs with 28+ SAV bindus confer elevated strength & opportunity."}
              </p>
            </div>
            <select
              value={selectedBav}
              onChange={(e) => setSelectedBav(e.target.value)}
              className="rounded-lg border border-gold/30 bg-obsidian px-3 py-1.5 text-xs text-starlight"
            >
              <option value="SAV">
                {isHi ? "सर्वाष्टकवर्ग (SAV कुल 337)" : "Sarvashtakvarga (SAV Total 337)"}
              </option>
              {Object.keys(av.bhinnashtakvarga).map((k) => (
                <option key={k} value={k}>
                  {tPlanet(k, lang)} {isHi ? "भिन्नाष्टकवर्ग" : "Bhinnashtakvarga"}
                </option>
              ))}
            </select>
          </div>

          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-gold/20 text-goldSoft">
                <th className="py-2">{isHi ? "दाता ग्रह \\ राशि" : "Contributor \\ Sign"}</th>
                {av.signs.map((s) => (
                  <th key={s} className="px-1.5 text-center">
                    {isHi ? tSign(s, lang).slice(0, 4) : s.slice(0, 3)}
                  </th>
                ))}
                <th className="px-2 text-right">{isHi ? "योग" : "Tot"}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {selectedBav === "SAV"
                ? Object.entries(av.sarvashtakvarga_rows).map(([pname, vals]) => (
                    <tr key={pname}>
                      <td className="py-1.5 font-semibold">{tPlanet(pname, lang)}</td>
                      {vals.map((v, i) => (
                        <td key={i} className="px-1.5 text-center">
                          {v}
                        </td>
                      ))}
                      <td className="px-2 text-right font-semibold text-goldSoft">
                        {vals.reduce((a, b) => a + b, 0)}
                      </td>
                    </tr>
                  ))
                : bavTable?.contributors.map((contrib) => {
                    const row = bavTable.rows[contrib] ?? [];
                    return (
                      <tr key={contrib}>
                        <td className="py-1.5 font-semibold">{tPlanet(contrib, lang)}</td>
                        {row.map((v, i) => (
                          <td
                            key={i}
                            className={`px-1.5 text-center ${
                              v === 1 ? "text-emerald-300" : "text-mutedSlate/60"
                            }`}
                          >
                            {v}
                          </td>
                        ))}
                        <td className="px-2 text-right font-semibold text-goldSoft">
                          {row.reduce((a, b) => a + b, 0)}
                        </td>
                      </tr>
                    );
                  })}
              <tr className="border-t border-gold/30 bg-gold/10 font-bold text-goldSoft">
                <td className="py-2">{isHi ? "कुल बिंदु" : "TOTAL BINDUS"}</td>
                {(selectedBav === "SAV"
                  ? av.sarvashtakvarga_totals
                  : bavTable?.totals_by_sign ?? []
                ).map((tot, idx) => (
                  <td
                    key={idx}
                    className={`px-1.5 text-center ${
                      selectedBav === "SAV" && tot >= 28 ? "text-emerald-300" : ""
                    }`}
                  >
                    {tot}
                  </td>
                ))}
                <td className="px-2 text-right">
                  {selectedBav === "SAV" ? av.grand_total : bavTable?.total_bindus ?? 0}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  if (tab === "dashas_adv") {
    const cd = ext.current_dasha;
    return (
      <div className="space-y-6">
        <div className="glass-card rounded-2xl p-5">
          <h3 className="mb-3 text-sm font-bold text-goldSoft">
            {isHi
              ? "वर्तमान सक्रिय विंशोत्तरी दशा स्तर (सूक्ष्म दशा सहित)"
              : "Current Active Vimshottari Hierarchy (Including Sookshma Dasha)"}
          </h3>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              [isHi ? "महादशा" : "Mahadasha", tPlanet(cd.mahadasha, lang), cd.mahadasha_start, cd.mahadasha_end],
              [isHi ? "अंतर्दशा" : "Antardasha", tPlanet(cd.antardasha, lang), cd.antardasha_start, cd.antardasha_end],
              [isHi ? "प्रत्यंतर दशा" : "Pratyantar Dasha", tPlanet(cd.pratyantardasha, lang), cd.pratyantardasha_start, cd.pratyantardasha_end],
              [isHi ? "सूक्ष्म दशा" : "Sookshma Dasha", tPlanet(cd.sookshma_dasha, lang), cd.sookshma_start, cd.sookshma_end],
            ].map(([lvl, pl, st, en]) => (
              <div key={lvl} className="rounded-xl border border-gold/25 bg-obsidian/60 p-3.5 text-xs">
                <div className="text-[11px] uppercase text-mutedSlate">{lvl}</div>
                <div className="mt-1 text-base font-bold text-goldSoft">{pl}</div>
                <div className="mt-1 text-[11px] text-nebulaTeal">
                  {st} → {en}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 5-Year Annual Varshaphal */}
        <div className="glass-card rounded-2xl p-5">
          <h3 className="mb-3 text-sm font-bold text-goldSoft">
            {isHi
              ? "5-वर्षीय भविष्यफल (ताजिक वर्षफल / वार्षिक कुण्डली)"
              : "5-Year Future Prediction (Tajika Varshaphal / Solar Return)"}
          </h3>
          <div className="grid gap-4 md:grid-cols-2">
            {ext.varshaphal_5_years.map((vy) => (
              <div
                key={vy.year_number}
                className="rounded-xl border border-white/10 bg-obsidian/60 p-4 text-xs"
              >
                <div className="flex items-center justify-between font-bold text-goldSoft">
                  <span>
                    {isHi ? `आयु ${vy.age} वर्ष` : `Age ${vy.age}`} • {tSign(vy.varsha_lagna, lang)}{" "}
                    {isHi ? "वर्ष लग्न" : "Varsha Lagna"}
                  </span>
                  <span className="text-nebulaTeal">
                    {isHi ? "मुंथा:" : "Muntha:"} {tSign(vy.muntha_sign, lang)} (
                    {isHi ? `भाव ${vy.muntha_house}` : `H${vy.muntha_house}`})
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-mutedSlate">
                  {isHi ? "वर्ष प्रवेश:" : "Solar Return:"} {vy.solar_return_date} •{" "}
                  {isHi ? "वर्षेश:" : "Year Lord:"} {tPlanet(vy.year_lord, lang)}
                </p>
                <p className="mt-2 font-semibold text-starlight">{vy.key_theme}</p>
                <p className="mt-1 leading-relaxed text-starlight/85">{vy.prediction}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Yogini & Chara Dashas */}
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="glass-card rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold text-goldSoft">
              {isHi ? "योगिनी दशा (36-वर्षीय चक्र)" : "Yogini Dasha Timeline (36-Year Cycle)"}
            </h3>
            <div className="max-h-96 space-y-2.5 overflow-y-auto pr-1 text-xs">
              {ext.yogini_dasha.slice(0, 16).map((yd) => (
                <div
                  key={`${yd.yogini}-${yd.start_date}`}
                  className={`rounded-xl border p-3 ${
                    yd.is_current
                      ? "border-gold bg-gold/10"
                      : "border-white/10 bg-obsidian/50"
                  }`}
                >
                  <div className="flex justify-between font-bold">
                    <span className="text-goldSoft">
                      {tVedic(yd.yogini, lang)} ({yd.years}{isHi ? "व" : "y"} •{" "}
                      {tPlanet(yd.planet_lord, lang)})
                      {yd.is_current ? (isHi ? " ★ सक्रिय" : " ★ ACTIVE") : ""}
                    </span>
                    <span className="text-nebulaTeal">
                      {yd.start_date} → {yd.end_date}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5">
            <h3 className="mb-3 text-sm font-bold text-goldSoft">
              {isHi ? "जैमिनी चर दशा (12 राशियाँ)" : "Jaimini Chara Dasha (12 Signs)"}
            </h3>
            <div className="max-h-96 space-y-2.5 overflow-y-auto pr-1 text-xs">
              {ext.chara_dasha.map((cdItem) => (
                <div
                  key={`${cdItem.sign}-${cdItem.start_date}`}
                  className={`rounded-xl border p-3 ${
                    cdItem.is_current
                      ? "border-gold bg-gold/10"
                      : "border-white/10 bg-obsidian/50"
                  }`}
                >
                  <div className="flex justify-between font-bold">
                    <span className="text-goldSoft">
                      {tSign(cdItem.sign, lang)} ({cdItem.years}{" "}
                      {isHi ? "वर्ष" : "yrs"})
                      {cdItem.is_current ? (isHi ? " ★ सक्रिय" : " ★ ACTIVE") : ""}
                    </span>
                    <span className="text-nebulaTeal">
                      {cdItem.start_date} → {cdItem.end_date}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // tab === "doshas_remedies"
  const { kaalsarp_dosha: ks, manglik_dosha: mg, pitra_dosha: pt, sade_sati: ss, gemstones, rudraksha, numerology } = ext;
  return (
    <div className="space-y-6">
      <div className="grid gap-6 md:grid-cols-3">
        <div className="glass-card rounded-2xl p-5 text-xs">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-goldSoft">
              {isHi ? "कालसर्प दोष" : "Kaalsarp Dosha"}
            </h3>
            <span className={`font-bold ${ks.is_present ? "text-amber-300" : "text-emerald-300"}`}>
              {ks.is_present ? `${ks.kaalsarp_name}` : tVedic("Absent", lang)}
            </span>
          </div>
          <p className="mt-2 leading-relaxed text-starlight/85">{ks.summary}</p>
          <ul className="mt-2 space-y-1 text-mutedSlate">
            {ks.remedies.slice(0, 3).map((r) => (
              <li key={r}>• {r}</li>
            ))}
          </ul>
        </div>

        <div className="glass-card rounded-2xl p-5 text-xs">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-goldSoft">
              {isHi ? "मांगलिक दोष विचार" : "Manglik Analysis"}
            </h3>
            <span className="font-bold text-amber-300">
              {mg.total_percentage.toFixed(1)}% ({tVedic(mg.severity, lang)})
            </span>
          </div>
          <p className="mt-2 leading-relaxed text-starlight/85">{mg.summary}</p>
          {mg.cancellations.length > 0 && (
            <p className="mt-2 text-emerald-300">✓ {mg.cancellations[0]}</p>
          )}
        </div>

        <div className="glass-card rounded-2xl p-5 text-xs">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-goldSoft">
              {isHi ? "पितृ दोष" : "Pitra Dosha"}
            </h3>
            <span className={`font-bold ${pt.is_present ? "text-amber-300" : "text-emerald-300"}`}>
              {pt.is_present ? (isHi ? "उपस्थित" : "Present") : tVedic("Absent", lang)}
            </span>
          </div>
          <p className="mt-2 leading-relaxed text-starlight/85">{pt.summary}</p>
          <ul className="mt-2 space-y-1 text-mutedSlate">
            {pt.remedies.slice(0, 2).map((r) => (
              <li key={r}>• {r}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* Sade Sati */}
      <div className="glass-card rounded-2xl p-5 text-xs">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-goldSoft">
            {isHi
              ? `शनि साढ़ेसाती एवं ढैय्या (${tSign(ss.natal_moon_sign, lang)} चन्द्र • वर्तमान शनि: ${tSign(ss.current_saturn_sign, lang)})`
              : `Shani Sade Sati & Dhaiya (${ss.natal_moon_sign} Moon • Current Saturn: ${ss.current_saturn_sign})`}
          </h3>
          <span className={ss.is_present_now ? "font-bold text-amber-300" : "font-bold text-emerald-300"}>
            {ss.is_present_now
              ? `${isHi ? "सक्रिय:" : "Active:"} ${ss.current_phase}`
              : isHi
                ? "वर्तमान में साढ़ेसाती नहीं है"
                : "Not Currently Active"}{" "}
            • {ss.dhaiya_status}
          </span>
        </div>
        <div className="max-h-56 overflow-x-auto overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-gold/20 text-goldSoft">
                <th className="py-1.5">{isHi ? "तिथि" : "Date"}</th>
                <th>{isHi ? "शनि राशि" : "Saturn Sign"}</th>
                <th>{isHi ? "वक्री" : "Retro"}</th>
                <th>{isHi ? "चरण" : "Phase Type"}</th>
                <th>{isHi ? "विवरण" : "Summary"}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {ss.events.map((ev, i) => (
                <tr key={`${ev.date}-${i}`}>
                  <td className="py-1.5 font-semibold">{ev.date}</td>
                  <td>{tSign(ev.saturn_sign, lang)}</td>
                  <td>{ev.saturn_retrograde ? (isHi ? "हाँ" : "Yes") : "--"}</td>
                  <td className="text-goldSoft">{ev.phase_type}</td>
                  <td className="text-mutedSlate">{ev.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Gemstones, Rudraksha & Vedic Numerology */}
      <div className="grid gap-4 md:grid-cols-3">
        {gemstones.map((g) => (
          <div key={g.category} className="glass-card rounded-2xl p-5 text-xs">
            <div className="text-[11px] font-semibold text-nebulaTeal">
              {tVedic(g.category, lang)}
            </div>
            <h4 className="mt-1 text-base font-bold text-goldSoft">
              {tVedic(g.stone_name, lang)}
            </h4>
            <p className="mt-0.5 text-mutedSlate">
              {g.house_ruled} ({tPlanet(g.planet, lang)})
            </p>
            <dl className="mt-3 space-y-1 border-t border-white/10 pt-2">
              <div className="flex justify-between">
                <dt className="text-mutedSlate">{isHi ? "वजन" : "Weight"}</dt>
                <dd>{g.weight_carats}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-mutedSlate">{isHi ? "धातु / अंगुली" : "Metal / Finger"}</dt>
                <dd>{g.metal} • {g.finger}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-mutedSlate">{isHi ? "वार" : "Day"}</dt>
                <dd>{tVedic(g.day, lang)}</dd>
              </div>
            </dl>
            <p className="mt-2 font-mono text-[11px] text-goldSoft">{g.mantra}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="glass-card rounded-2xl p-5 text-xs">
          <h3 className="text-sm font-bold text-goldSoft">{rudraksha.title}</h3>
          <p className="mt-1 text-nebulaTeal">
            {isHi ? "देवता:" : "Deity:"} {rudraksha.ruling_deity} •{" "}
            {isHi ? "ग्रह:" : "Planet:"} {rudraksha.ruling_planet}
          </p>
          <p className="mt-2 font-mono text-goldSoft">{rudraksha.mantra}</p>
          <p className="mt-2 leading-relaxed text-starlight/85">{rudraksha.benefits}</p>
        </div>

        <div className="glass-card rounded-2xl p-5 text-xs">
          <h3 className="text-sm font-bold text-goldSoft">
            {isHi
              ? `अंक ज्योतिष (मूलांक ${numerology.radical_number} • भाग्यांक ${numerology.destiny_number} • नामांक ${numerology.name_number})`
              : `Numerology Profile (Radical ${numerology.radical_number} • Destiny ${numerology.destiny_number} • Name ${numerology.name_number})`}
          </h3>
          <p className="mt-1 text-nebulaTeal">
            {isHi ? "स्वामी:" : "Ruler:"} {tPlanet(numerology.radical_ruler, lang)} •{" "}
            {isHi ? "शुभ रत्न:" : "Lucky Stone:"} {tVedic(numerology.favourable_stone, lang)} •{" "}
            {isHi ? "वास्तु:" : "Vastu:"} {numerology.vastu_direction}
          </p>
          <p className="mt-2 leading-relaxed text-starlight/85">{numerology.personality_summary}</p>
        </div>
      </div>
    </div>
  );
}
