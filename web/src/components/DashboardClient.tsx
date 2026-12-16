"use client";

import { DragEvent, FormEvent, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Download,
  UploadCloud,
  Sparkles,
  Send,
  MessageSquare,
  Plus,
  Coins,
  Trash2,
} from "lucide-react";

import {
  CityLocation,
  CityLocationPicker,
} from "@/components/CityLocationPicker";
import { KundliChartSvg } from "@/components/KundliChartSvg";
import { RazorpayCheckoutModal } from "@/components/RazorpayCheckoutModal";
import { API_BASE_URL, apiFetch, ApiError } from "@/lib/api";
import {
  downloadKundliPdf,
  downloadNumerologyPdf,
  downloadPalmistryPdf,
} from "@/lib/pdfExport";
import type {
  BirthProfile,
  ChatMessage,
  ChatSession,
  DominantHand,
  KundliReport,
  LanguageCode,
  NumerologyReport,
  PalmistryReport,
  User,
} from "@/lib/types";

interface DashboardClientProps {
  initialUser: User;
}

type DashboardTab = "kundli" | "palmistry" | "numerology";

export function DashboardClient({ initialUser }: DashboardClientProps) {
  const router = useRouter();
  const [user, setUser] = useState<User>(initialUser);
  const [activeTab, setActiveTab] = useState<DashboardTab>("kundli");

  const [profiles, setProfiles] = useState<BirthProfile[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState<string>("");
  const [showNewProfile, setShowNewProfile] = useState(false);

  const [kundliReport, setKundliReport] = useState<KundliReport | null>(null);
  const [chartStyle, setChartStyle] = useState<"north" | "south">("north");
  const [chartLayer, setChartLayer] = useState<"D1" | "D9" | "BHAVA_CHALIT">("D1");

  const [palmReports, setPalmReports] = useState<PalmistryReport[]>([]);
  const [activePalm, setActivePalm] = useState<PalmistryReport | null>(null);
  const [dominantHand, setDominantHand] = useState<DominantHand>("right");
  const [isDraggingPalm, setIsDraggingPalm] = useState(false);

  const [numerologyReport, setNumerologyReport] =
    useState<NumerologyReport | null>(null);

  const [busyMessage, setBusyMessage] = useState<string | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [paywallOpen, setPaywallOpen] = useState(false);

  // New Profile form state
  const [newName, setNewName] = useState("");
  const [newDob, setNewDob] = useState("1995-08-15");
  const [newTob, setNewTob] = useState("09:30");
  const [newPlace, setNewPlace] = useState("New Delhi, India");
  const [newLat, setNewLat] = useState("28.6139");
  const [newLon, setNewLon] = useState("77.2090");
  const [newTz, setNewTz] = useState("5.5");

  // Streaming AI Chat drawer
  const [chatSession, setChatSession] = useState<ChatSession | null>(null);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatStreaming, setChatStreaming] = useState(false);

  const loadWorkspace = useCallback(async () => {
    try {
      const [profList, palmList] = await Promise.all([
        apiFetch<BirthProfile[]>("/profiles"),
        apiFetch<PalmistryReport[]>("/palmistry"),
      ]);
      setProfiles(profList);
      if (profList.length > 0) {
        setSelectedProfileId((prev) => prev || profList[0].id);
      } else {
        setShowNewProfile(true);
      }
      setPalmReports(palmList);
      if (palmList.length > 0) {
        setActivePalm(palmList[0]);
      }
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Failed to load dashboard data"
      );
    }
  }, []);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const selectedProfile =
    profiles.find((p) => p.id === selectedProfileId) ?? null;

  function handleCitySelect(city: CityLocation) {
    setNewPlace(city.name);
    setNewLat(String(city.latitude));
    setNewLon(String(city.longitude));
    setNewTz(String(city.timezoneOffset));
  }

  async function handleLanguageToggle() {
    const nextLang: LanguageCode =
      user.preferred_language === "en" ? "hi" : "en";
    const updated = await apiFetch<User>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ preferred_language: nextLang }),
    });
    setUser(updated);
    router.refresh();
  }

  async function handleCreateProfile(e: FormEvent) {
    e.preventDefault();
    setBusyMessage("Saving birth profile...");
    setErrorBanner(null);
    try {
      const created = await apiFetch<BirthProfile>("/profiles", {
        method: "POST",
        body: JSON.stringify({
          profile_name: newName.trim(),
          dob: newDob,
          tob: `${newTob}:00`.slice(0, 8),
          place_name: newPlace.trim(),
          latitude: Number(newLat),
          longitude: Number(newLon),
          timezone_offset: Number(newTz),
          is_primary: profiles.length === 0,
        }),
      });
      setProfiles((prev) => [created, ...prev]);
      setSelectedProfileId(created.id);
      setShowNewProfile(false);
      setNewName("");
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to save profile");
    } finally {
      setBusyMessage(null);
    }
  }

  async function handleDeleteSelectedProfile() {
    if (!selectedProfileId) return;
    setBusyMessage("Deleting birth profile...");
    try {
      await apiFetch(`/profiles/${selectedProfileId}`, { method: "DELETE" });
      const remaining = profiles.filter((p) => p.id !== selectedProfileId);
      setProfiles(remaining);
      setSelectedProfileId(remaining[0]?.id ?? "");
      setKundliReport(null);
      setNumerologyReport(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Delete failed");
    } finally {
      setBusyMessage(null);
    }
  }

  async function handleGenerateKundli(force = false) {
    if (!selectedProfileId) return;
    setBusyMessage("Computing Swiss Ephemeris & Gemini Jyotish synthesis...");
    setErrorBanner(null);
    try {
      const report = await apiFetch<KundliReport>("/kundli/generate", {
        method: "POST",
        body: JSON.stringify({
          profile_id: selectedProfileId,
          language: user.preferred_language,
          force_regenerate: force,
        }),
      });
      setKundliReport(report);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Kundli generation failed"
      );
    } finally {
      setBusyMessage(null);
    }
  }

  async function handleGenerateNumerology(force = false) {
    if (!selectedProfileId) return;
    setBusyMessage("Computing Lo Shu Grid & Numerology reading...");
    setErrorBanner(null);
    try {
      const report = await apiFetch<NumerologyReport>("/numerology/generate", {
        method: "POST",
        body: JSON.stringify({
          profile_id: selectedProfileId,
          gender: user.gender ?? "male",
          language: user.preferred_language,
          force_regenerate: force,
        }),
      });
      setNumerologyReport(report);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Numerology generation failed"
      );
    } finally {
      setBusyMessage(null);
    }
  }

  async function uploadPalmFile(file: File) {
    setBusyMessage("Running Gemini Vision quality gate & palmistry analysis...");
    setErrorBanner(null);
    try {
      const form = new FormData();
      form.append("image", file);
      form.append("dominant_hand", dominantHand);
      form.append("language", user.preferred_language);

      const report = await apiFetch<PalmistryReport>("/palmistry/analyze", {
        method: "POST",
        body: form,
      });
      setPalmReports((prev) => [report, ...prev]);
      setActivePalm(report);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Palm upload failed");
    } finally {
      setBusyMessage(null);
    }
  }

  function handlePalmDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDraggingPalm(false);
    const file = e.dataTransfer.files?.[0];
    if (file) uploadPalmFile(file);
  }

  async function startChatForReport(
    reportType: "kundli" | "palmistry" | "numerology",
    reportId: string,
    title: string
  ) {
    setBusyMessage("Opening AI Astrologer consultation...");
    try {
      const session = await apiFetch<ChatSession>("/chat/sessions", {
        method: "POST",
        body: JSON.stringify({
          report_type: reportType,
          kundli_report_id: reportType === "kundli" ? reportId : undefined,
          palmistry_report_id: reportType === "palmistry" ? reportId : undefined,
          numerology_report_id: reportType === "numerology" ? reportId : undefined,
          title,
          language: user.preferred_language,
        }),
      });
      setChatSession(session);
      setChatMessages(session.messages);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Could not open chat session"
      );
    } finally {
      setBusyMessage(null);
    }
  }

  async function handleSendChat(e: FormEvent) {
    e.preventDefault();
    const content = chatInput.trim();
    if (!content || !chatSession || chatStreaming) return;

    if (user.wallet_credits <= 0) {
      setPaywallOpen(true);
      return;
    }

    setChatInput("");
    setChatStreaming(true);
    const tempAssistantId = `stream_${Date.now()}`;

    setChatMessages((prev) => [
      ...prev,
      {
        id: `u_${Date.now()}`,
        session_id: chatSession.id,
        role: "user",
        content,
        provider_used: null,
        credits_charged: 1,
      },
      {
        id: tempAssistantId,
        session_id: chatSession.id,
        role: "assistant",
        content: "",
        provider_used: null,
        credits_charged: 0,
      },
    ]);

    try {
      const resp = await fetch(
        `${API_BASE_URL}/chat/sessions/${chatSession.id}/messages/stream`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
          },
          credentials: "include",
          body: JSON.stringify({ content }),
        }
      );

      if (resp.status === 402) {
        setPaywallOpen(true);
        throw new ApiError(
          402,
          "You have 0 wallet credits remaining. Please top up your credits."
        );
      }
      if (!resp.ok || !resp.body) {
        throw new Error(`Chat stream failed (${resp.status})`);
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const frames = buffer.split("\n\n");
        buffer = frames.pop() ?? "";

        for (const frame of frames) {
          let eventName = "message";
          let dataLine = "";
          for (const line of frame.split("\n")) {
            if (line.startsWith("event:")) eventName = line.slice(6).trim();
            if (line.startsWith("data:")) dataLine += line.slice(5).trim();
          }
          if (!dataLine) continue;
          const payload = JSON.parse(dataLine) as Record<string, unknown>;

          if (eventName === "token") {
            const delta = String(payload.delta ?? "");
            const provider = String(payload.provider ?? "");
            setChatMessages((prev) =>
              prev.map((m) =>
                m.id === tempAssistantId
                  ? { ...m, content: m.content + delta, provider_used: provider }
                  : m
              )
            );
          } else if (eventName === "done") {
            const remaining = payload.remaining_credits;
            if (typeof remaining === "number") {
              setUser((u) => ({ ...u, wallet_credits: remaining }));
              router.refresh();
            }
          } else if (eventName === "error") {
            throw new Error(String(payload.detail ?? "Streaming error"));
          }
        }
      }
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Chat failed");
      setChatMessages((prev) => prev.filter((m) => m.id !== tempAssistantId));
    } finally {
      setChatStreaming(false);
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      {/* Top Toolbar */}
      <div className="glass-card mb-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedProfileId}
            onChange={(e) => {
              setSelectedProfileId(e.target.value);
              setKundliReport(null);
              setNumerologyReport(null);
            }}
            className="rounded-xl border border-gold/30 bg-obsidian px-3 py-2 text-sm text-goldSoft"
          >
            {profiles.length === 0 && <option value="">No profiles yet</option>}
            {profiles.map((p) => (
              <option key={p.id} value={p.id}>
                {p.profile_name} ({p.dob})
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => setShowNewProfile((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-gold/30 px-3 py-2 text-xs font-semibold text-goldSoft hover:border-gold"
          >
            <Plus className="h-3.5 w-3.5" />
            New Birth Profile
          </button>

          {selectedProfileId && (
            <button
              type="button"
              onClick={handleDeleteSelectedProfile}
              title="Delete selected profile"
              className="rounded-xl border border-white/10 p-2 text-mutedSlate hover:border-red-400/50 hover:text-red-300"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handleLanguageToggle}
            className="rounded-xl border border-gold/30 bg-obsidian px-3 py-1.5 text-xs font-bold text-goldSoft hover:border-gold"
          >
            Language: {user.preferred_language === "hi" ? "हिन्दी (HI)" : "English (EN)"}
          </button>
          <button
            type="button"
            onClick={() => setPaywallOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-gold/20 px-3 py-1.5 text-xs font-bold text-goldSoft hover:bg-gold/30"
          >
            <Coins className="h-3.5 w-3.5 text-gold" />
            Top Up ({user.wallet_credits})
          </button>
        </div>
      </div>

      {showNewProfile && (
        <form
          onSubmit={handleCreateProfile}
          className="glass-card mb-6 grid gap-3 rounded-2xl p-5 sm:grid-cols-2 lg:grid-cols-6"
        >
          <input
            required
            placeholder="Full Name"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            className="rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
          />
          <input
            type="date"
            required
            value={newDob}
            onChange={(e) => setNewDob(e.target.value)}
            className="rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
          />
          <input
            type="time"
            required
            value={newTob}
            onChange={(e) => setNewTob(e.target.value)}
            className="rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
          />
          <div className="lg:col-span-2">
            <CityLocationPicker
              value={newPlace}
              onSelect={handleCitySelect}
              onManualChange={setNewPlace}
            />
          </div>
          <button
            type="submit"
            className="rounded-xl bg-gold px-4 py-2 text-xs font-bold text-obsidian hover:bg-goldSoft"
          >
            Save Profile
          </button>
        </form>
      )}

      {busyMessage && (
        <div className="mb-4 rounded-xl border border-gold/40 bg-indigoDeep px-4 py-3 text-xs text-goldSoft">
          {busyMessage}
        </div>
      )}

      {errorBanner && (
        <div className="mb-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-300">
          {errorBanner}
        </div>
      )}

      {/* Multi-Tab Selector */}
      <div className="mb-6 flex gap-2 border-b border-white/10 pb-3">
        {(["kundli", "palmistry", "numerology"] as DashboardTab[]).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`rounded-xl px-4 py-2 text-sm font-semibold capitalize transition ${
              activeTab === tab
                ? "bg-gold text-obsidian"
                : "bg-indigoDeep text-mutedSlate hover:text-starlight"
            }`}
          >
            {tab === "numerology" ? "Lo Shu & Numerology" : tab}
          </button>
        ))}
      </div>

      {/* TAB 1: KUNDLI */}
      {activeTab === "kundli" && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex gap-2">
              <button
                type="button"
                disabled={!selectedProfileId}
                onClick={() => handleGenerateKundli(false)}
                className="inline-flex items-center gap-2 rounded-xl bg-gold px-5 py-2.5 text-sm font-bold text-obsidian hover:bg-goldSoft disabled:opacity-50"
              >
                <Sparkles className="h-4 w-4" />
                {kundliReport ? "Refresh Kundli" : "Generate Full AI Kundli"}
              </button>
              {kundliReport && (
                <button
                  type="button"
                  onClick={() => handleGenerateKundli(true)}
                  className="rounded-xl border border-gold/30 px-4 py-2.5 text-xs font-semibold text-goldSoft hover:border-gold"
                >
                  Regenerate in {user.preferred_language.toUpperCase()}
                </button>
              )}
            </div>

            {kundliReport && selectedProfile && (
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() =>
                    downloadKundliPdf(kundliReport, selectedProfile.profile_name)
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl border border-gold/40 px-4 py-2 text-xs font-semibold text-goldSoft hover:border-gold"
                >
                  <Download className="h-4 w-4" />
                  Download Branded PDF
                </button>
                <button
                  type="button"
                  onClick={() =>
                    startChatForReport(
                      "kundli",
                      kundliReport.id,
                      `Kundli • ${selectedProfile.profile_name}`
                    )
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl bg-cosmicPurple px-4 py-2 text-xs font-semibold text-white"
                >
                  <MessageSquare className="h-4 w-4" />
                  Ask AI Astrologer
                </button>
              </div>
            )}
          </div>

          {kundliReport && (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="glass-card rounded-2xl p-6 lg:col-span-5">
                <div className="mb-4 flex items-center justify-between">
                  <div className="inline-flex rounded-lg border border-gold/30 p-0.5 text-xs">
                    <button
                      type="button"
                      onClick={() => setChartStyle("north")}
                      className={`rounded-md px-3 py-1 ${
                        chartStyle === "north"
                          ? "bg-gold font-bold text-obsidian"
                          : "text-mutedSlate"
                      }`}
                    >
                      North
                    </button>
                    <button
                      type="button"
                      onClick={() => setChartStyle("south")}
                      className={`rounded-md px-3 py-1 ${
                        chartStyle === "south"
                          ? "bg-gold font-bold text-obsidian"
                          : "text-mutedSlate"
                      }`}
                    >
                      South
                    </button>
                  </div>
                  <select
                    value={chartLayer}
                    onChange={(e) =>
                      setChartLayer(
                        e.target.value as "D1" | "D9" | "BHAVA_CHALIT"
                      )
                    }
                    className="rounded-lg border border-gold/30 bg-obsidian px-3 py-1 text-xs text-goldSoft"
                  >
                    <option value="D1">D1 Rashi</option>
                    <option value="D9">D9 Navamsa</option>
                    <option value="BHAVA_CHALIT">Bhava Chalit</option>
                  </select>
                </div>
                <KundliChartSvg
                  chart={
                    chartLayer === "D9"
                      ? kundliReport.raw_astronomical_json.d9_chart
                      : chartLayer === "BHAVA_CHALIT"
                      ? kundliReport.raw_astronomical_json.bhava_chalit_chart
                      : kundliReport.raw_astronomical_json.d1_chart
                  }
                  planets={kundliReport.raw_astronomical_json.planets}
                  styleMode={chartStyle}
                />
              </div>

              <div className="space-y-4 lg:col-span-7">
                {[
                  [
                    "Executive Summary",
                    kundliReport.ai_interpretation_json.executive_summary,
                  ],
                  [
                    "Core Personality & Lagna",
                    kundliReport.ai_interpretation_json.core_personality_and_lagna,
                  ],
                  [
                    "Career & Financial Growth",
                    kundliReport.ai_interpretation_json.career_and_financial_growth,
                  ],
                  [
                    "Marriage & Relationships",
                    kundliReport.ai_interpretation_json.marriage_and_relationships,
                  ],
                  [
                    "Health Tendencies",
                    kundliReport.ai_interpretation_json.health_tendencies,
                  ],
                  [
                    "Active Dasha Forecast",
                    kundliReport.ai_interpretation_json.active_dasha_forecast,
                  ],
                ].map(([heading, text]) => (
                  <div key={heading} className="glass-card rounded-2xl p-5">
                    <h3 className="text-sm font-bold text-goldSoft">{heading}</h3>
                    <p className="mt-2 whitespace-pre-line text-sm text-starlight/90">
                      {text}
                    </p>
                  </div>
                ))}

                {kundliReport.ai_interpretation_json.traditional_vedic_remedies
                  .length > 0 && (
                  <div className="glass-card rounded-2xl p-5">
                    <h3 className="text-sm font-bold text-goldSoft">
                      Traditional Vedic Remedies
                    </h3>
                    <div className="mt-3 space-y-2.5 text-xs">
                      {kundliReport.ai_interpretation_json.traditional_vedic_remedies.map(
                        (r) => (
                          <div key={r.title}>
                            <span className="font-bold text-starlight">
                              • {r.title} ({r.category}):
                            </span>{" "}
                            <span className="text-mutedSlate">
                              {r.instruction}
                            </span>
                          </div>
                        )
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: PALMISTRY DRAG & DROP */}
      {activeTab === "palmistry" && (
        <div className="space-y-6">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDraggingPalm(true);
            }}
            onDragLeave={() => setIsDraggingPalm(false)}
            onDrop={handlePalmDrop}
            className={`glass-card flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-10 text-center transition ${
              isDraggingPalm ? "border-gold bg-gold/10" : "border-gold/30"
            }`}
          >
            <UploadCloud className="h-10 w-10 text-gold" />
            <h2 className="mt-3 text-lg font-bold text-goldSoft">
              Drag & Drop Your Palm Photograph
            </h2>
            <p className="mt-1 max-w-md text-xs text-mutedSlate">
              Gemini Vision checks lighting & clarity before analyzing Heart,
              Head, Life, Fate lines and all 8 Palmar Mounts.
            </p>

            <div className="mt-4 flex flex-wrap items-center justify-center gap-3">
              <select
                value={dominantHand}
                onChange={(e) => setDominantHand(e.target.value as DominantHand)}
                className="rounded-xl border border-gold/30 bg-obsidian px-3 py-2 text-xs text-goldSoft"
              >
                <option value="right">Right Hand (Dominant)</option>
                <option value="left">Left Hand (Dominant)</option>
              </select>

              <label className="cursor-pointer rounded-xl bg-gold px-5 py-2 text-xs font-bold text-obsidian hover:bg-goldSoft">
                Choose Palm Image
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) uploadPalmFile(file);
                  }}
                />
              </label>
            </div>
          </div>

          {activePalm && (
            <div className="glass-card space-y-5 rounded-2xl p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-lg font-bold text-goldSoft">
                    {activePalm.ai_reading_json.is_valid_palm
                      ? `${activePalm.ai_reading_json.hand_element_type} Hand (${activePalm.dominant_hand.toUpperCase()})`
                      : "Palm Quality Gate Rejected"}
                  </h3>
                  <p className="text-xs text-mutedSlate">
                    Image Quality Score:{" "}
                    {(activePalm.image_quality_score * 100).toFixed(0)}%
                  </p>
                </div>
                {activePalm.ai_reading_json.is_valid_palm && (
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => downloadPalmistryPdf(activePalm)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-gold/40 px-4 py-2 text-xs font-semibold text-goldSoft"
                    >
                      <Download className="h-4 w-4" />
                      Download PDF
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        startChatForReport(
                          "palmistry",
                          activePalm.id,
                          "Palmistry Consultation"
                        )
                      }
                      className="inline-flex items-center gap-1.5 rounded-xl bg-cosmicPurple px-4 py-2 text-xs font-semibold text-white"
                    >
                      <MessageSquare className="h-4 w-4" />
                      Ask AI Palmist
                    </button>
                  </div>
                )}
              </div>

              {!activePalm.ai_reading_json.is_valid_palm ? (
                <p className="rounded-xl bg-red-500/10 p-4 text-sm text-red-300">
                  {activePalm.ai_reading_json.rejection_reason}
                </p>
              ) : (
                <>
                  <p className="text-sm text-starlight/90">
                    {activePalm.ai_reading_json.overall_summary}
                  </p>
                  <div className="grid gap-4 md:grid-cols-2">
                    {[
                      ...activePalm.ai_reading_json.major_lines,
                      ...activePalm.ai_reading_json.minor_lines,
                    ].map((line) => (
                      <div
                        key={line.line_name}
                        className="rounded-xl border border-gold/20 bg-obsidian/60 p-4"
                      >
                        <div className="text-sm font-bold text-goldSoft">
                          {line.line_name} ({line.visibility})
                        </div>
                        <p className="mt-1 text-xs text-mutedSlate">
                          {line.shape_and_length}
                        </p>
                        <p className="mt-2 text-xs text-starlight/90">
                          {line.interpretation}
                        </p>
                      </div>
                    ))}
                  </div>

                  {activePalm.ai_reading_json.mounts.length > 0 && (
                    <div>
                      <h4 className="mb-3 text-sm font-bold text-goldSoft">
                        8 Palmar Mounts
                      </h4>
                      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                        {activePalm.ai_reading_json.mounts.map((mount) => (
                          <div
                            key={mount.mount_name}
                            className="rounded-xl border border-white/10 bg-obsidian/60 p-3.5 text-xs"
                          >
                            <div className="font-bold text-goldSoft">
                              {mount.mount_name}
                            </div>
                            <div className="text-[11px] capitalize text-nebulaTeal">
                              {mount.prominence.replace("_", " ")}
                            </div>
                            <p className="mt-1.5 text-starlight/85">
                              {mount.interpretation}
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}

              {palmReports.length > 1 && (
                <div className="border-t border-white/10 pt-3">
                  <span className="text-xs text-mutedSlate">Previous scans: </span>
                  {palmReports.map((r, idx) => (
                    <button
                      key={r.id}
                      type="button"
                      onClick={() => setActivePalm(r)}
                      className="mr-2 text-xs text-goldSoft hover:underline"
                    >
                      Scan #{idx + 1} ({r.dominant_hand})
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: NUMEROLOGY & LO SHU */}
      {activeTab === "numerology" && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <button
              type="button"
              disabled={!selectedProfileId}
              onClick={() => handleGenerateNumerology(false)}
              className="inline-flex items-center gap-2 rounded-xl bg-gold px-5 py-2.5 text-sm font-bold text-obsidian hover:bg-goldSoft disabled:opacity-50"
            >
              <Sparkles className="h-4 w-4" />
              Generate Lo Shu & AI Numerology
            </button>

            {numerologyReport && (
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => downloadNumerologyPdf(numerologyReport)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-gold/40 px-4 py-2 text-xs font-semibold text-goldSoft"
                >
                  <Download className="h-4 w-4" />
                  Download PDF
                </button>
                <button
                  type="button"
                  onClick={() =>
                    startChatForReport(
                      "numerology",
                      numerologyReport.id,
                      "Numerology Consultation"
                    )
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl bg-cosmicPurple px-4 py-2 text-xs font-semibold text-white"
                >
                  <MessageSquare className="h-4 w-4" />
                  Ask AI Numerologist
                </button>
              </div>
            )}
          </div>

          {numerologyReport && (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="glass-card rounded-2xl p-6 lg:col-span-5">
                <div className="grid grid-cols-3 gap-3">
                  {numerologyReport.raw_numbers_json.loshu_matrix
                    .flat()
                    .map((n) => {
                      const cell =
                        numerologyReport.raw_numbers_json.loshu_cells[
                          String(n)
                        ];
                      return (
                        <div
                          key={n}
                          className={`flex h-24 flex-col items-center justify-center rounded-xl border ${
                            cell?.is_present
                              ? "border-gold/50 bg-gold/15"
                              : "border-white/10 bg-obsidian/70"
                          }`}
                        >
                          <span className="text-xl font-extrabold text-goldSoft">
                            {cell?.is_present ? String(n).repeat(cell.count) : "—"}
                          </span>
                          <span className="text-[11px] text-mutedSlate">
                            #{n} • {cell?.planet_ruler}
                          </span>
                        </div>
                      );
                    })}
                </div>
              </div>

              <div className="glass-card space-y-4 rounded-2xl p-6 lg:col-span-7">
                <h3 className="text-base font-bold text-goldSoft">
                  Core Numbers & Personal Year{" "}
                  {numerologyReport.raw_numbers_json.personal_year}
                </h3>
                <p className="text-sm text-starlight/90">
                  {numerologyReport.ai_reading_json.core_number_synthesis}
                </p>
                <p className="text-sm text-starlight/90">
                  {numerologyReport.ai_reading_json.name_vibration_analysis}
                </p>
                <p className="text-sm text-starlight/90">
                  {numerologyReport.ai_reading_json.personal_year_forecast}
                </p>
                {numerologyReport.ai_reading_json.missing_number_remedies
                  .length > 0 && (
                  <div className="border-t border-white/10 pt-3 text-xs">
                    <div className="font-bold text-goldSoft">
                      Missing Number Remedies
                    </div>
                    {numerologyReport.ai_reading_json.missing_number_remedies.map(
                      (r) => (
                        <p key={r.title} className="mt-1 text-mutedSlate">
                          • <strong className="text-starlight">{r.title}:</strong>{" "}
                          {r.instruction}
                        </p>
                      )
                    )}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* EMBEDDED STREAMING AI CHAT DRAWER */}
      {chatSession && (
        <div className="glass-card fixed bottom-4 right-4 z-50 flex h-[480px] w-[360px] max-w-[92vw] flex-col rounded-2xl border border-gold/50 shadow-2xl">
          <div className="flex items-center justify-between border-b border-gold/20 px-4 py-3">
            <div>
              <div className="text-sm font-bold text-goldSoft">
                {chatSession.title}
              </div>
              <div className="text-[11px] text-mutedSlate">
                {user.wallet_credits} credits remaining (1 credit/question)
              </div>
            </div>
            <button
              type="button"
              onClick={() => setChatSession(null)}
              className="text-xs text-mutedSlate hover:text-starlight"
            >
              Close
            </button>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto p-4 text-xs">
            {chatMessages.length === 0 && (
              <p className="text-mutedSlate">
                Ask any follow-up question—your report context is loaded.
              </p>
            )}
            {chatMessages.map((msg) => (
              <div
                key={msg.id}
                className={`rounded-xl p-3 ${
                  msg.role === "user"
                    ? "ml-8 border border-gold/40 bg-gold/10"
                    : "mr-6 border border-white/10 bg-obsidian/80"
                }`}
              >
                <p className="whitespace-pre-line">{msg.content || "..."}</p>
                {msg.provider_used && (
                  <span className="mt-1 block text-[10px] text-mutedSlate">
                    via {msg.provider_used.toUpperCase()}
                  </span>
                )}
              </div>
            ))}
          </div>

          <form
            onSubmit={handleSendChat}
            className="flex gap-2 border-t border-gold/20 p-3"
          >
            <input
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Ask a follow-up question..."
              className="flex-1 rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-xs outline-none focus:border-gold"
            />
            <button
              disabled={chatStreaming}
              type="submit"
              className="rounded-xl bg-gold p-2 text-obsidian disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      )}

      <RazorpayCheckoutModal
        open={paywallOpen}
        onClose={() => setPaywallOpen(false)}
        onCreditsUpdated={(newBalance) => {
          setUser((u) => ({ ...u, wallet_credits: newBalance }));
          router.refresh();
        }}
        userEmail={user.email}
        userPhone={user.phone}
      />
    </div>
  );
}
