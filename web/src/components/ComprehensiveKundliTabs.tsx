"use client";

import { useState } from "react";

import { KundliChartSvg } from "@/components/KundliChartSvg";
import type { ComprehensiveKundliExtras, PlanetPosition, RawKundliData } from "@/lib/types";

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
}: {
  title: string;
  planets: string[];
  matrix: Record<string, Record<string, string>>;
}) {
  return (
    <div className="glass-card overflow-x-auto rounded-2xl p-5">
      <h4 className="mb-3 text-sm font-bold text-goldSoft">{title}</h4>
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-gold/20 text-goldSoft">
            <th className="py-2 pr-2">Planet</th>
            {planets.map((p) => (
              <th key={p} className="px-2 py-2">
                {p}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-white/5">
          {planets.map((p1) => (
            <tr key={p1}>
              <td className="py-2 pr-2 font-semibold text-starlight">{p1}</td>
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
                    {v}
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
  const ext: ComprehensiveKundliExtras | null | undefined = raw.comprehensive_extras;
  const [selectedVarga, setSelectedVarga] = useState("D9");
  const [selectedBav, setSelectedBav] = useState("SAV");
  const [selectedFriendship, setSelectedFriendship] = useState<
    "permanent" | "temporal" | "composite"
  >("composite");

  if (!ext) {
    return (
      <div className="glass-card rounded-2xl p-6 text-sm text-mutedSlate">
        This saved report was generated before the comprehensive Vedic/KP/Ashtakvarga upgrade.
        Click <strong className="text-goldSoft">Regenerate</strong> above to compute Panchang,
        KP System, Ashtakvarga, Yogini/Chara Dashas, Sade Sati, and Gemstones.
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
            <h3 className="mb-3 text-sm font-bold text-goldSoft">Panchang Details</h3>
            <dl className="space-y-2">
              {[
                ["Tithi", `${ext.panchang.tithi} (${ext.panchang.paksha})`],
                ["Yog", ext.panchang.yog],
                ["Nakshatra", `${ext.panchang.nakshatra} (P${ext.panchang.nakshatra_pada})`],
                ["Karan", ext.panchang.karan],
                ["Vedic Vaara", ext.panchang.vaara],
                ["Hindu Month", ext.panchang.hindu_month],
                ["Lahiri Ayanamsa", ext.panchang.ayanamsa_dms],
                ["Sunrise / Sunset", `${ext.panchang.sunrise} / ${ext.panchang.sunset}`],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between gap-2 border-b border-white/5 pb-1">
                  <dt className="text-mutedSlate">{k}</dt>
                  <dd className="font-semibold text-starlight">{v}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="glass-card rounded-2xl p-5 text-xs">
            <h3 className="mb-3 text-sm font-bold text-goldSoft">Avakahada Chakra</h3>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2">
              {[
                ["Varna", ext.avakahada.varna],
                ["Vashya", ext.avakahada.vashya],
                ["Yoni", ext.avakahada.yoni],
                ["Gan", ext.avakahada.gan],
                ["Nadi", ext.avakahada.nadi],
                ["Rashi", ext.avakahada.sign],
                ["Rashi Lord", ext.avakahada.sign_lord],
                ["Yunja", ext.avakahada.yunja],
                ["Tatva", ext.avakahada.tatva],
                ["Paya", ext.avakahada.paya],
                ["Name Sound", ext.avakahada.name_alphabet],
                ["Charan", String(ext.avakahada.charan)],
              ].map(([k, v]) => (
                <div key={k} className="border-b border-white/5 pb-1">
                  <dt className="text-[11px] text-mutedSlate">{k}</dt>
                  <dd className="font-semibold text-starlight">{v}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="glass-card rounded-2xl p-5 text-xs">
            <h3 className="mb-3 text-sm font-bold text-goldSoft">Ghat Chakra (Caution Factors)</h3>
            <dl className="space-y-2">
              {[
                ["Month", ext.ghat_chakra.month],
                ["Tithi", ext.ghat_chakra.tithi],
                ["Day", ext.ghat_chakra.day],
                ["Nakshatra", ext.ghat_chakra.nakshatra],
                ["Yog", ext.ghat_chakra.yog],
                ["Karan", ext.ghat_chakra.karan],
                ["Prahar", ext.ghat_chakra.prahar],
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
          <h3 className="mb-3 text-sm font-bold text-goldSoft">Planetary Favorability Profile</h3>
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
                    <span className="font-bold text-starlight">{c.planet}</span>
                    <span className={`font-semibold ${badgeCls}`}>{c.status}</span>
                  </div>
                  <p className="mt-1 text-mutedSlate">
                    {c.sign} • {c.nakshatra} (H{c.house})
                  </p>
                  <p className="mt-0.5 text-[11px] text-goldSoft">{c.dignity}</p>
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
                18 Divisional Charts (Shodashvarga + D5, D8)
              </h3>
              <select
                value={selectedVarga}
                onChange={(e) => setSelectedVarga(e.target.value)}
                className="rounded-lg border border-gold/30 bg-obsidian px-2.5 py-1 text-xs text-starlight"
              >
                {ext.divisional_charts.map((d) => (
                  <option key={d.code} value={d.code}>
                    {d.code} — {d.name}
                  </option>
                ))}
              </select>
            </div>
            {activeDiv && (
              <>
                <p className="mb-3 text-xs text-mutedSlate">
                  Lagna: <span className="text-goldSoft">{activeDiv.ascendant_sign_name}</span> •{" "}
                  {activeDiv.significance}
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
              House Cusps &amp; Bhav Sandhi
            </h3>
            <p className="mb-3 text-xs text-mutedSlate">
              Midheaven (MC): {ext.midheaven_dms}
            </p>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-gold/20 text-goldSoft">
                  <th className="py-1.5">House</th>
                  <th>Madhya Sign</th>
                  <th>Bhav Madhya</th>
                  <th>Sandhi Sign</th>
                  <th>Bhav Sandhi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {ext.house_cusps_and_sandhi.map((hc) => (
                  <tr key={hc.house}>
                    <td className="py-1.5 font-semibold">H{hc.house}</td>
                    <td>{hc.madhya_sign}</td>
                    <td>{hc.madhya_deg_dms}</td>
                    <td>{hc.sandhi_sign}</td>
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
                ["composite", "Composite Five-Fold Friendship"],
                ["permanent", "Permanent Friendship"],
                ["temporal", "Temporal Friendship"],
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
                ? "Five-Fold Composite Friendship (Panchadha Maitri)"
                : selectedFriendship === "permanent"
                  ? "Permanent Friendship (Naisargika Maitri)"
                  : "Temporal Friendship (Tatkalika Maitri)"
            }
            planets={ext.friendships.planets}
            matrix={ext.friendships[selectedFriendship]}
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
              Krishnamurti Paddhati (KP System) — Planets &amp; Sub-Sub Lords
            </h3>
            <span className="text-xs text-nebulaTeal">
              KP Ayanamsa: {ext.kp_system.ayanamsa_dms}
            </span>
          </div>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-gold/20 text-goldSoft">
                <th className="py-2">Body</th>
                <th>R</th>
                <th>Sign &amp; Lon</th>
                <th>Sign Lord</th>
                <th>Nakshatra (Pad)</th>
                <th>Star Lord</th>
                <th>Sub Lord</th>
                <th>Sub-Sub</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {ext.kp_system.planets.map((kp) => (
                <tr key={kp.body}>
                  <td className="py-2 font-semibold">{kp.body}</td>
                  <td>{kp.is_retrograde ? "Yes" : "--"}</td>
                  <td>
                    {kp.sign} {kp.full_deg_dms}
                  </td>
                  <td>{kp.sign_lord}</td>
                  <td>
                    {kp.nakshatra} ({kp.charan})
                  </td>
                  <td>{kp.nakshatra_lord}</td>
                  <td className="font-semibold text-goldSoft">{kp.sub_lord}</td>
                  <td className="text-nebulaTeal">{kp.sub_sub_lord}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="glass-card overflow-x-auto rounded-2xl p-5">
          <h3 className="mb-3 text-sm font-bold text-goldSoft">
            KP Placidus House Cusps &amp; Cuspal Sub Lords
          </h3>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-gold/20 text-goldSoft">
                <th className="py-2">Cusp</th>
                <th>Sign</th>
                <th>Degrees</th>
                <th>Sign Lord</th>
                <th>Nakshatra</th>
                <th>Star Lord</th>
                <th>Sub Lord</th>
                <th>Sub-Sub</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {ext.kp_system.house_cusps.map((c) => (
                <tr key={c.house}>
                  <td className="py-2 font-semibold">House {c.house}</td>
                  <td>{c.sign}</td>
                  <td>{c.deg_dms}</td>
                  <td>{c.sign_lord}</td>
                  <td>{c.nakshatra}</td>
                  <td>{c.nakshatra_lord}</td>
                  <td className="font-semibold text-goldSoft">{c.sub_lord}</td>
                  <td className="text-nebulaTeal">{c.sub_sub_lord}</td>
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
                Ashtakvarga &amp; Sarvashtakvarga (Total Bindus: {av.grand_total})
              </h3>
              <p className="text-xs text-mutedSlate">
                {bavTable
                  ? bavTable.significance
                  : "Houses/Signs with 28+ SAV bindus confer elevated strength & opportunity."}
              </p>
            </div>
            <select
              value={selectedBav}
              onChange={(e) => setSelectedBav(e.target.value)}
              className="rounded-lg border border-gold/30 bg-obsidian px-3 py-1.5 text-xs text-starlight"
            >
              <option value="SAV">Sarvashtakvarga (SAV Total 337)</option>
              {Object.keys(av.bhinnashtakvarga).map((k) => (
                <option key={k} value={k}>
                  {k} Bhinnashtakvarga
                </option>
              ))}
            </select>
          </div>

          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-gold/20 text-goldSoft">
                <th className="py-2">Contributor \\ Sign</th>
                {av.signs.map((s) => (
                  <th key={s} className="px-1.5 text-center">
                    {s.slice(0, 3)}
                  </th>
                ))}
                <th className="px-2 text-right">Tot</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {selectedBav === "SAV"
                ? Object.entries(av.sarvashtakvarga_rows).map(([pname, vals]) => (
                    <tr key={pname}>
                      <td className="py-1.5 font-semibold">{pname}</td>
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
                        <td className="py-1.5 font-semibold">{contrib}</td>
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
                <td className="py-2">TOTAL BINDUS</td>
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
            Current Active Vimshottari Hierarchy (Including Sookshma Dasha)
          </h3>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ["Mahadasha", cd.mahadasha, cd.mahadasha_start, cd.mahadasha_end],
              ["Antardasha", cd.antardasha, cd.antardasha_start, cd.antardasha_end],
              ["Pratyantar Dasha", cd.pratyantardasha, cd.pratyantardasha_start, cd.pratyantardasha_end],
              ["Sookshma Dasha", cd.sookshma_dasha, cd.sookshma_start, cd.sookshma_end],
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
            5-Year Future Prediction (Tajika Varshaphal / Solar Return)
          </h3>
          <div className="grid gap-4 md:grid-cols-2">
            {ext.varshaphal_5_years.map((vy) => (
              <div
                key={vy.year_number}
                className="rounded-xl border border-white/10 bg-obsidian/60 p-4 text-xs"
              >
                <div className="flex items-center justify-between font-bold text-goldSoft">
                  <span>Age {vy.age} • {vy.varsha_lagna} Varsha Lagna</span>
                  <span className="text-nebulaTeal">Muntha: {vy.muntha_sign} (H{vy.muntha_house})</span>
                </div>
                <p className="mt-1 text-[11px] text-mutedSlate">
                  Solar Return: {vy.solar_return_date} • Year Lord: {vy.year_lord}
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
              Yogini Dasha Timeline (36-Year Cycle)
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
                      {yd.yogini} ({yd.years}y • {yd.planet_lord})
                      {yd.is_current ? " ★ ACTIVE" : ""}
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
              Jaimini Chara Dasha (12 Signs)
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
                      {cdItem.sign} ({cdItem.years} yrs)
                      {cdItem.is_current ? " ★ ACTIVE" : ""}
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
            <h3 className="text-sm font-bold text-goldSoft">Kaalsarp Dosha</h3>
            <span className={`font-bold ${ks.is_present ? "text-amber-300" : "text-emerald-300"}`}>
              {ks.is_present ? `${ks.kaalsarp_name}` : "Absent"}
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
            <h3 className="text-sm font-bold text-goldSoft">Manglik Analysis</h3>
            <span className="font-bold text-amber-300">
              {mg.total_percentage.toFixed(1)}% ({mg.severity})
            </span>
          </div>
          <p className="mt-2 leading-relaxed text-starlight/85">{mg.summary}</p>
          {mg.cancellations.length > 0 && (
            <p className="mt-2 text-emerald-300">✓ {mg.cancellations[0]}</p>
          )}
        </div>

        <div className="glass-card rounded-2xl p-5 text-xs">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-goldSoft">Pitra Dosha</h3>
            <span className={`font-bold ${pt.is_present ? "text-amber-300" : "text-emerald-300"}`}>
              {pt.is_present ? "Present" : "Absent"}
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
            Shani Sade Sati &amp; Dhaiya ({ss.natal_moon_sign} Moon • Current Saturn: {ss.current_saturn_sign})
          </h3>
          <span className={ss.is_present_now ? "font-bold text-amber-300" : "font-bold text-emerald-300"}>
            {ss.is_present_now ? `Active: ${ss.current_phase}` : "Not Currently Active"} • {ss.dhaiya_status}
          </span>
        </div>
        <div className="max-h-56 overflow-x-auto overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-gold/20 text-goldSoft">
                <th className="py-1.5">Date</th>
                <th>Saturn Sign</th>
                <th>Retro</th>
                <th>Phase Type</th>
                <th>Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {ss.events.map((ev, i) => (
                <tr key={`${ev.date}-${i}`}>
                  <td className="py-1.5 font-semibold">{ev.date}</td>
                  <td>{ev.saturn_sign}</td>
                  <td>{ev.saturn_retrograde ? "Yes" : "--"}</td>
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
            <div className="text-[11px] font-semibold text-nebulaTeal">{g.category}</div>
            <h4 className="mt-1 text-base font-bold text-goldSoft">{g.stone_name}</h4>
            <p className="mt-0.5 text-mutedSlate">Rules {g.house_ruled} ({g.planet})</p>
            <dl className="mt-3 space-y-1 border-t border-white/10 pt-2">
              <div className="flex justify-between"><dt className="text-mutedSlate">Weight</dt><dd>{g.weight_carats}</dd></div>
              <div className="flex justify-between"><dt className="text-mutedSlate">Metal / Finger</dt><dd>{g.metal} • {g.finger}</dd></div>
              <div className="flex justify-between"><dt className="text-mutedSlate">Day</dt><dd>{g.day}</dd></div>
            </dl>
            <p className="mt-2 font-mono text-[11px] text-goldSoft">{g.mantra}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="glass-card rounded-2xl p-5 text-xs">
          <h3 className="text-sm font-bold text-goldSoft">{rudraksha.title}</h3>
          <p className="mt-1 text-nebulaTeal">
            Deity: {rudraksha.ruling_deity} • Planet: {rudraksha.ruling_planet}
          </p>
          <p className="mt-2 font-mono text-goldSoft">{rudraksha.mantra}</p>
          <p className="mt-2 leading-relaxed text-starlight/85">{rudraksha.benefits}</p>
        </div>

        <div className="glass-card rounded-2xl p-5 text-xs">
          <h3 className="text-sm font-bold text-goldSoft">
            Numerology Profile (Radical {numerology.radical_number} • Destiny {numerology.destiny_number} • Name {numerology.name_number})
          </h3>
          <p className="mt-1 text-nebulaTeal">
            Ruler: {numerology.radical_ruler} • Lucky Stone: {numerology.favourable_stone} • Vastu: {numerology.vastu_direction}
          </p>
          <p className="mt-2 leading-relaxed text-starlight/85">{numerology.personality_summary}</p>
        </div>
      </div>
    </div>
  );
}
