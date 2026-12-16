"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";

import { apiFetch } from "@/lib/api";
import type { GenderType, RawNumerologyData } from "@/lib/types";

export function NumerologyTool() {
  const [fullName, setFullName] = useState("Aarav Sharma");
  const [dob, setDob] = useState("1995-08-15");
  const [gender, setGender] = useState<GenderType>("male");
  const [data, setData] = useState<RawNumerologyData | null>(null);
  const [activePlaneCode, setActivePlaneCode] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<RawNumerologyData>(
        "/numerology/public-calculator",
        {
          method: "POST",
          body: JSON.stringify({
            full_name: fullName.trim(),
            dob,
            gender,
          }),
        }
      );
      setData(res);
      const active = res.planes.find((p) => p.is_active);
      setActivePlaneCode(active?.code ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Calculation failed");
    } finally {
      setLoading(false);
    }
  }

  const highlightedNums = new Set(
    data?.planes.find((p) => p.code === activePlaneCode)?.numbers ?? []
  );

  return (
    <div className="space-y-8">
      <form
        onSubmit={handleSubmit}
        className="glass-card grid gap-4 rounded-2xl p-6 sm:grid-cols-4"
      >
        <div>
          <label className="mb-1 block text-xs text-mutedSlate">Full Name</label>
          <input
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-mutedSlate">Date of Birth</label>
          <input
            type="date"
            required
            value={dob}
            onChange={(e) => setDob(e.target.value)}
            className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs text-mutedSlate">Gender (for Kua)</label>
          <select
            value={gender}
            onChange={(e) => setGender(e.target.value as GenderType)}
            className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
          >
            <option value="male">Male</option>
            <option value="female">Female</option>
          </select>
        </div>
        <div className="flex items-end">
          <button
            disabled={loading}
            type="submit"
            className="w-full rounded-xl bg-gold px-4 py-2.5 text-sm font-bold text-obsidian hover:bg-goldSoft"
          >
            {loading ? "Calculating..." : "Calculate Lo Shu Grid"}
          </button>
        </div>
      </form>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      {data && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="glass-card rounded-2xl p-6 lg:col-span-5">
            <h2 className="mb-4 text-center text-lg font-bold text-goldSoft">
              3×3 Lo Shu Grid
            </h2>
            <div className="grid grid-cols-3 gap-3">
              {data.loshu_matrix.flat().map((numVal) => {
                const cell = data.loshu_cells[String(numVal)];
                const isPresent = cell?.is_present ?? false;
                const highlighted = highlightedNums.has(numVal);

                return (
                  <div
                    key={numVal}
                    className={`flex h-24 flex-col items-center justify-center rounded-xl border transition ${
                      highlighted
                        ? "border-gold bg-gold/20"
                        : isPresent
                        ? "border-gold/40 bg-gold/10"
                        : "border-white/10 bg-obsidian/70"
                    }`}
                  >
                    <span
                      className={`text-2xl font-extrabold ${
                        isPresent ? "text-goldSoft" : "text-mutedSlate/30"
                      }`}
                    >
                      {isPresent ? String(numVal).repeat(cell.count) : "—"}
                    </span>
                    <span className="mt-1 text-[11px] text-mutedSlate">
                      #{numVal} • {cell?.planet_ruler}
                    </span>
                  </div>
                );
              })}
            </div>

            <div className="mt-5 flex flex-wrap justify-between gap-2 border-t border-white/10 pt-4 text-xs text-mutedSlate">
              <span>
                Present: <strong className="text-starlight">{data.present_numbers.join(", ")}</strong>
              </span>
              <span>
                Missing: <strong className="text-amber-300">{data.missing_numbers.join(", ") || "None"}</strong>
              </span>
            </div>
          </div>

          <div className="glass-card space-y-5 rounded-2xl p-6 lg:col-span-7">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[
                ["Mulank", data.mulank],
                ["Bhagyank", data.bhagyank],
                ["Kua Number", data.kua_number],
                ["Life Path", data.life_path_number],
                ["Expression", data.pythagorean_expression],
                ["Soul Urge", data.pythagorean_soul_urge],
                ["Personality", data.pythagorean_personality],
                [
                  "Chaldean",
                  `${data.chaldean_compound_number} → ${data.chaldean_name_number}`,
                ],
              ].map(([label, val]) => (
                <div
                  key={String(label)}
                  className="rounded-xl border border-gold/20 bg-obsidian/70 p-3"
                >
                  <div className="text-[11px] text-mutedSlate">{label}</div>
                  <div className="mt-0.5 text-lg font-bold text-goldSoft">{val}</div>
                </div>
              ))}
            </div>

            <div>
              <h3 className="mb-2 text-sm font-bold text-goldSoft">
                8 Lo Shu Planes (Click to Highlight)
              </h3>
              <div className="grid gap-2 sm:grid-cols-2">
                {data.planes.map((plane) => (
                  <button
                    key={plane.code}
                    type="button"
                    onClick={() => setActivePlaneCode(plane.code)}
                    className={`rounded-xl border p-3 text-left text-xs transition ${
                      activePlaneCode === plane.code
                        ? "border-gold bg-gold/15 text-goldSoft"
                        : plane.is_active
                        ? "border-nebulaTeal/50 bg-nebulaTeal/10 text-nebulaTeal"
                        : "border-white/10 bg-obsidian/50 text-mutedSlate"
                    }`}
                  >
                    <div className="flex items-center justify-between font-semibold">
                      <span>
                        {plane.name} ({plane.numbers.join("-")})
                      </span>
                      <span>{Math.round(plane.completion_ratio * 100)}%</span>
                    </div>
                  </button>
                ))}
              </div>
            </div>

            <div className="flex justify-end">
              <Link
                href="/dashboard"
                className="rounded-xl bg-gold px-5 py-2.5 text-xs font-bold text-obsidian hover:bg-goldSoft"
              >
                Get AI Remedies & Personal Year {data.personal_year} Report →
              </Link>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
