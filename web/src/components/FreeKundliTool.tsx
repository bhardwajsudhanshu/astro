"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Languages } from "lucide-react";

import {
  CityLocation,
  CityLocationPicker,
} from "@/components/CityLocationPicker";
import {
  ComprehensiveKundliTabs,
  ComprehensiveTabKey,
} from "@/components/ComprehensiveKundliTabs";
import { DirectResultsPanel } from "@/components/DirectResultsPanel";
import { KundliChartSvg } from "@/components/KundliChartSvg";
import { MarriageReportPanel } from "@/components/MarriageReportPanel";
import { useLanguage } from "@/components/LanguageProvider";
import { apiFetch } from "@/lib/api";
import {
  getUiText,
  tNakshatra,
  tPlanet,
  tSign,
  tVedic,
} from "@/lib/i18n";
import type { LanguageCode, RawKundliData } from "@/lib/types";

type ResultTab =
  | "chart"
  | "direct_results"
  | "panchang"
  | "planets"
  | "kp_ashtak"
  | "dasha"
  | "dashas_adv"
  | "yogas"
  | "marriage"
  | "doshas_remedies";

export function FreeKundliTool() {
  const { lang, setLanguage } = useLanguage();
  const isHi = lang === "hi";
  const ui = getUiText(lang);

  const [dob, setDob] = useState("1995-08-15");
  const [tob, setTob] = useState("09:30");
  const [cityName, setCityName] = useState("New Delhi, India");
  const [latitude, setLatitude] = useState("28.6139");
  const [longitude, setLongitude] = useState("77.2090");
  const [timezoneOffset, setTimezoneOffset] = useState("5.5");
  const [showManualCoords, setShowManualCoords] = useState(false);

  const [styleMode, setStyleMode] = useState<"north" | "south">("north");
  const [chartTab, setChartTab] = useState<"D1" | "D9" | "BHAVA_CHALIT">("D1");
  const [resultTab, setResultTab] = useState<ResultTab>("chart");
  const [data, setData] = useState<RawKundliData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const loadedLangRef = useRef<LanguageCode | null>(null);

  function handleCitySelect(city: CityLocation) {
    setCityName(city.name);
    setLatitude(String(city.latitude));
    setLongitude(String(city.longitude));
    setTimezoneOffset(String(city.timezoneOffset));
  }

  const computeKundli = useCallback(
    async (targetLang: LanguageCode) => {
      setLoading(true);
      setError(null);
      try {
        const result = await apiFetch<RawKundliData>("/kundli/public-free", {
          method: "POST",
          body: JSON.stringify({
            dob,
            tob: `${tob}:00`.slice(0, 8),
            latitude: Number(latitude),
            longitude: Number(longitude),
            timezone_offset: Number(timezoneOffset),
            language: targetLang,
          }),
        });
        setData(result);
        loadedLangRef.current = targetLang;
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : targetLang === "hi"
              ? "कुण्डली गणना विफल रही"
              : "Failed to compute Kundli"
        );
      } finally {
        setLoading(false);
      }
    },
    [dob, tob, latitude, longitude, timezoneOffset]
  );

  useEffect(() => {
    if (data && loadedLangRef.current && loadedLangRef.current !== lang) {
      void computeKundli(lang);
    }
  }, [lang, data, computeKundli]);

  async function handleGenerate(e: FormEvent) {
    e.preventDefault();
    await computeKundli(lang);
  }

  const activeChart =
    data == null
      ? null
      : chartTab === "D9"
      ? data.d9_chart
      : chartTab === "BHAVA_CHALIT"
      ? data.bhava_chalit_chart
      : data.d1_chart;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="max-w-3xl">
          <h1 className="text-3xl font-extrabold text-goldSoft sm:text-4xl">
            {ui.freePage.title}
          </h1>
          <p className="mt-2 text-sm text-mutedSlate">{ui.freePage.subtitle}</p>
        </div>

        <div className="inline-flex items-center gap-1 rounded-xl border border-gold/35 bg-obsidian p-1 text-xs">
          <Languages className="ml-2 mr-1 h-4 w-4 text-gold" />
          <button
            type="button"
            onClick={() => void setLanguage("en")}
            className={`rounded-lg px-3 py-1.5 font-bold transition ${
              lang === "en" ? "bg-gold text-obsidian" : "text-mutedSlate hover:text-starlight"
            }`}
          >
            English
          </button>
          <button
            type="button"
            onClick={() => void setLanguage("hi")}
            className={`rounded-lg px-3 py-1.5 font-bold transition ${
              lang === "hi" ? "bg-gold text-obsidian" : "text-mutedSlate hover:text-starlight"
            }`}
          >
            हिन्दी
          </button>
        </div>
      </div>

      <form
        onSubmit={handleGenerate}
        className="glass-card space-y-4 rounded-2xl p-6"
      >
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs text-mutedSlate">
              {ui.common.dob}
            </label>
            <input
              type="date"
              required
              value={dob}
              onChange={(e) => setDob(e.target.value)}
              className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-mutedSlate">
              {ui.common.tob}
            </label>
            <input
              type="time"
              required
              value={tob}
              onChange={(e) => setTob(e.target.value)}
              className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
            />
            {tob && (
              <p className="mt-1 text-[11px] text-nebulaTeal">
                24h: {tob} (
                {(() => {
                  const [hh, mm] = tob.split(":").map(Number);
                  const ap = hh >= 12 ? "PM" : "AM";
                  const h12 = hh % 12 === 0 ? 12 : hh % 12;
                  return `${h12}:${String(mm || 0).padStart(2, "0")} ${ap}`;
                })()}
                )
              </p>
            )}
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs text-mutedSlate">
              {ui.common.birthCity}
            </label>
            <CityLocationPicker
              value={cityName}
              onSelect={handleCitySelect}
              onManualChange={setCityName}
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3 text-xs text-mutedSlate">
            <span>
              {isHi ? "अक्षांश/देशांतर:" : "Lat/Lon:"} {latitude}, {longitude} (UTC
              {Number(timezoneOffset) >= 0 ? "+" : ""}
              {timezoneOffset})
            </span>
            <button
              type="button"
              onClick={() => setShowManualCoords((v) => !v)}
              className="text-goldSoft hover:underline"
            >
              {showManualCoords ? ui.common.hideCoords : ui.common.editCoords}
            </button>
          </div>

          <button
            disabled={loading}
            type="submit"
            className="rounded-xl bg-gold px-6 py-2.5 text-sm font-bold text-obsidian hover:bg-goldSoft disabled:opacity-60"
          >
            {loading ? ui.freeTool.computingBtn : ui.freeTool.generateBtn}
          </button>
        </div>

        {showManualCoords && (
          <div className="grid gap-3 border-t border-white/10 pt-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs text-mutedSlate">{ui.common.lat}</label>
              <input
                type="number"
                step="0.0001"
                required
                value={latitude}
                onChange={(e) => setLatitude(e.target.value)}
                className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-mutedSlate">{ui.common.lon}</label>
              <input
                type="number"
                step="0.0001"
                required
                value={longitude}
                onChange={(e) => setLongitude(e.target.value)}
                className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-mutedSlate">{ui.common.tzOffset}</label>
              <input
                type="number"
                step="0.25"
                required
                value={timezoneOffset}
                onChange={(e) => setTimezoneOffset(e.target.value)}
                className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
              />
            </div>
          </div>
        )}
      </form>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      {data && activeChart && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              {(
                [
                  ["chart", ui.tabs.chart],
                  ["direct_results", ui.tabs.direct_results],
                  ["panchang", ui.tabs.panchang],
                  ["planets", ui.tabs.planets],
                  ["kp_ashtak", ui.tabs.kp_ashtak],
                  ["dasha", ui.tabs.dasha],
                  ["dashas_adv", ui.tabs.dashas_adv],
                  ["yogas", ui.tabs.yogas],
                  ["marriage", ui.tabs.marriage],
                  ["doshas_remedies", ui.tabs.doshas_remedies],
                ] as [ResultTab, string][]
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setResultTab(key)}
                  className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                    resultTab === key
                      ? "bg-gold text-obsidian"
                      : "bg-indigoDeep text-mutedSlate hover:text-starlight"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <Link
              href="/dashboard"
              className="rounded-xl border border-gold/40 px-4 py-2 text-xs font-semibold text-goldSoft hover:border-gold"
            >
              {ui.freeTool.unlockBtn}
            </Link>
          </div>

          {resultTab === "chart" && (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="glass-card rounded-2xl p-6 lg:col-span-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div className="inline-flex rounded-lg border border-gold/30 p-0.5 text-xs">
                    <button
                      type="button"
                      onClick={() => setStyleMode("north")}
                      className={`rounded-md px-3 py-1 ${
                        styleMode === "north"
                          ? "bg-gold font-bold text-obsidian"
                          : "text-mutedSlate"
                      }`}
                    >
                      {ui.common.north}
                    </button>
                    <button
                      type="button"
                      onClick={() => setStyleMode("south")}
                      className={`rounded-md px-3 py-1 ${
                        styleMode === "south"
                          ? "bg-gold font-bold text-obsidian"
                          : "text-mutedSlate"
                      }`}
                    >
                      {ui.common.south}
                    </button>
                  </div>

                  <select
                    value={chartTab}
                    onChange={(e) =>
                      setChartTab(e.target.value as "D1" | "D9" | "BHAVA_CHALIT")
                    }
                    className="rounded-lg border border-gold/30 bg-obsidian px-3 py-1 text-xs text-goldSoft"
                  >
                    <option value="D1">{ui.common.d1}</option>
                    <option value="D9">{ui.common.d9}</option>
                    <option value="BHAVA_CHALIT">{ui.common.chalit}</option>
                  </select>
                </div>

                <KundliChartSvg
                  chart={activeChart}
                  planets={data.planets}
                  styleMode={styleMode}
                />
                <p className="mt-3 text-center text-xs text-mutedSlate">
                  {ui.common.legendNote} {data.ayanamsa_value.toFixed(4)}°
                </p>
              </div>

              <div className="glass-card space-y-4 rounded-2xl p-6 lg:col-span-7">
                <h2 className="text-lg font-bold text-goldSoft">
                  {ui.freeTool.summaryHeading}
                </h2>
                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="rounded-xl border border-gold/20 bg-obsidian/70 p-3.5">
                    <div className="text-[11px] text-mutedSlate">{ui.common.lagna}</div>
                    <div className="mt-1 font-bold text-goldSoft">
                      {tSign(data.ascendant.sign_name, lang)} ({data.ascendant.formatted_degree})
                    </div>
                  </div>
                  <div className="rounded-xl border border-gold/20 bg-obsidian/70 p-3.5">
                    <div className="text-[11px] text-mutedSlate">{ui.common.nakshatra}</div>
                    <div className="mt-1 font-bold text-goldSoft">
                      {tNakshatra(data.vimshottari_dasha.birth_nakshatra, lang)} (
                      {ui.common.pada} {data.planets.Moon.nakshatra.pada})
                    </div>
                  </div>
                  <div className="rounded-xl border border-gold/20 bg-obsidian/70 p-3.5">
                    <div className="text-[11px] text-mutedSlate">{ui.common.activeDasha}</div>
                    <div className="mt-1 font-bold text-nebulaTeal">
                      {tPlanet(data.vimshottari_dasha.current_active.mahadasha, lang)} →{" "}
                      {tPlanet(data.vimshottari_dasha.current_active.antardasha, lang)} →{" "}
                      {tPlanet(data.vimshottari_dasha.current_active.pratyantardasha, lang)}
                    </div>
                  </div>
                </div>
                <p className="text-xs leading-relaxed text-mutedSlate">
                  Mode: {data.ephemeris_mode} • Birth UTC:{" "}
                  {data.birth_datetime_utc} • Julian Day:{" "}
                  {data.julian_day_ut.toFixed(4)}
                </p>
              </div>
            </div>
          )}

          {resultTab === "planets" && (
            <div className="glass-card overflow-x-auto rounded-2xl p-6">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-gold/20 text-goldSoft">
                    <th className="py-2.5">{ui.planetTable.graha}</th>
                    <th>{ui.planetTable.signDeg}</th>
                    <th>{ui.planetTable.nakshatra}</th>
                    <th>{ui.planetTable.d1House}</th>
                    <th>{ui.planetTable.bhavaHouse}</th>
                    <th>{ui.planetTable.d9Navamsa}</th>
                    <th>{ui.planetTable.dignity}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {[data.ascendant, ...Object.values(data.planets)].map((p) => (
                    <tr key={p.name}>
                      <td className="py-2.5 font-semibold">
                        {tPlanet(p.name, lang)}{" "}
                        {!isHi && `(${p.sanskrit_name})`}
                        {p.is_retrograde ? ` ${ui.planetTable.retroTag}` : ""}
                        {p.is_combust ? ` ${ui.planetTable.combustTag}` : ""}
                      </td>
                      <td>
                        {tSign(p.sign_name, lang)} {p.formatted_degree}
                      </td>
                      <td>
                        {tNakshatra(p.nakshatra.name, lang)} ({isHi ? "च" : "P"}
                        {p.nakshatra.pada})
                      </td>
                      <td>{ui.common.housePrefix}{p.whole_sign_house}</td>
                      <td>{ui.common.housePrefix}{p.bhava_chalit_house}</td>
                      <td>
                        {tSign(p.navamsa_sign_name, lang)} ({ui.common.housePrefix}
                        {p.navamsa_house})
                      </td>
                      <td className="capitalize text-goldSoft">
                        {tVedic(p.dignity, lang)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {resultTab === "dasha" && (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {data.vimshottari_dasha.mahadashas.map((m) => {
                const isCurrent =
                  m.planet === data.vimshottari_dasha.current_active.mahadasha;
                return (
                  <div
                    key={`${m.planet}-${m.start_date}`}
                    className={`glass-card rounded-2xl p-4 ${
                      isCurrent ? "border-gold" : ""
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-goldSoft">
                        {tPlanet(m.planet, lang)} {ui.common.mahadasha}
                      </span>
                      <span className="text-xs text-mutedSlate">
                        {m.years.toFixed(1)} {ui.common.yrs}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-nebulaTeal">
                      {m.start_date} → {m.end_date}
                    </p>
                    <div className="mt-3 space-y-1 border-t border-white/10 pt-2 text-[11px] text-mutedSlate">
                      {m.antardashas.map((a) => (
                        <div
                          key={`${a.planet}-${a.start_date}`}
                          className="flex justify-between"
                        >
                          <span>
                            {tPlanet(m.planet, lang)}-{tPlanet(a.planet, lang)}
                          </span>
                          <span>
                            {a.start_date} → {a.end_date}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {resultTab === "direct_results" && (
            <DirectResultsPanel report={data.direct_results} />
          )}

          {resultTab === "marriage" && (
            <MarriageReportPanel report={data.marriage_report} />
          )}

          {(resultTab === "panchang" ||
            resultTab === "kp_ashtak" ||
            resultTab === "dashas_adv" ||
            resultTab === "doshas_remedies") && (
            <ComprehensiveKundliTabs
              tab={resultTab as ComprehensiveTabKey}
              raw={data}
              styleMode={styleMode}
            />
          )}

          {resultTab === "yogas" && (
            <div className="grid gap-4 md:grid-cols-2">
              {data.yogas.map((y) => (
                <div
                  key={y.code}
                  className={`glass-card rounded-2xl p-5 ${
                    y.is_present ? "border-gold/50" : "opacity-65"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-goldSoft">
                      {isHi ? y.sanskrit_name : `${y.name} (${y.sanskrit_name})`}
                    </h3>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                        y.is_present
                          ? y.category === "auspicious"
                            ? "bg-nebulaTeal/20 text-nebulaTeal"
                            : "bg-amber-500/20 text-amber-300"
                          : "bg-white/10 text-mutedSlate"
                      }`}
                    >
                      {y.is_present ? tVedic(y.severity, lang) : tVedic("Not Present", lang)}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-starlight/85">{y.details}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
