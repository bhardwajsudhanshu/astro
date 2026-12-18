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
  Calendar,
  Clock,
  MapPin,
  User as UserIcon,
  Compass,
} from "lucide-react";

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
import { RazorpayCheckoutModal } from "@/components/RazorpayCheckoutModal";
import {
  API_BASE_URL,
  apiFetch,
  ApiError,
  resolveApiBaseUrl,
} from "@/lib/api";
import {
  getUiText,
  tNakshatra,
  tPlanet,
  tSign,
  tVedic,
} from "@/lib/i18n";
import {
  downloadKundliPdf,
  downloadNumerologyPdf,
  downloadPalmistryPdf,
} from "@/lib/pdfExport";
import type {
  BPHSMatchedDossier,
  BirthProfile,
  ChatMessage,
  ChatSession,
  DominantHand,
  KundliReport,
  LanguageCode,
  MarriageReport,
  NumerologyReport,
  PalmistryReport,
  User,
} from "@/lib/types";

interface DashboardClientProps {
  initialUser: User;
}

type DashboardTab = "kundli" | "palmistry" | "numerology";
type KundliSubTab =
  | "overview"
  | "direct_results"
  | "planets"
  | "panchang"
  | "kp_ashtak"
  | "dasha"
  | "dashas_adv"
  | "yogas"
  | "marriage"
  | "doshas_remedies"
  | "bphs";

export function DashboardClient({ initialUser }: DashboardClientProps) {
  const router = useRouter();
  const { lang: activeLang, setLanguage } = useLanguage();
  const isHi = activeLang === "hi";
  const ui = getUiText(activeLang);

  const [user, setUser] = useState<User>(initialUser);
  const [activeTab, setActiveTab] = useState<DashboardTab>("kundli");
  const [kundliSubTab, setKundliSubTab] = useState<KundliSubTab>("overview");

  const [profiles, setProfiles] = useState<BirthProfile[]>([]);
  const [profilesLoaded, setProfilesLoaded] = useState(false);
  const [selectedProfileId, setSelectedProfileId] = useState<string>("");
  const [showNewProfile, setShowNewProfile] = useState(false);

  const [kundliReport, setKundliReport] = useState<KundliReport | null>(null);
  const [bphsDossier, setBphsDossier] = useState<BPHSMatchedDossier | null>(null);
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

  // Birth Profile form state
  const [newName, setNewName] = useState(initialUser.full_name || "");
  const [newDob, setNewDob] = useState("1995-08-15");
  const [newTob, setNewTob] = useState("09:30");
  const [newPlace, setNewPlace] = useState("New Delhi, India");
  const [newLat, setNewLat] = useState("28.6139");
  const [newLon, setNewLon] = useState("77.2090");
  const [newTz, setNewTz] = useState("5.5");
  const [showManualCoords, setShowManualCoords] = useState(false);

  // Streaming AI Chat drawer
  const [chatSession, setChatSession] = useState<ChatSession | null>(null);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatStreaming, setChatStreaming] = useState(false);

  const [bphsDossierLang, setBphsDossierLang] = useState<LanguageCode | null>(null);
  const [marriageReportFallback, setMarriageReportFallback] = useState<MarriageReport | null>(null);
  const [marriageLang, setMarriageLang] = useState<LanguageCode | null>(null);

  const generateKundliForProfile = useCallback(
    async (profileId: string, lang: LanguageCode, force = false) => {
      setBusyMessage(
        lang === "hi"
          ? "स्विस एफेमेरिस गणना एवं वैदिक कुण्डली विश्लेषण तैयार हो रहा है..."
          : "Computing Swiss Ephemeris positions & BPHS Kundli synthesis..."
      );
      setErrorBanner(null);
      try {
        const report = await apiFetch<KundliReport>("/kundli/generate", {
          method: "POST",
          body: JSON.stringify({
            profile_id: profileId,
            language: lang,
            force_regenerate: force,
          }),
        });
        setKundliReport(report);
        setBphsDossier(null);
        setBphsDossierLang(null);
        setMarriageReportFallback(null);
        setMarriageLang(null);
      } catch (err) {
        setErrorBanner(
          err instanceof Error ? err.message : "Kundli generation failed"
        );
      } finally {
        setBusyMessage(null);
      }
    },
    []
  );

  const loadMarriageReport = useCallback(
    async (reportId: string, targetLang: LanguageCode = activeLang) => {
      if (marriageReportFallback && marriageLang === targetLang) return;
      try {
        const res = await apiFetch<MarriageReport>(
          `/kundli/${reportId}/marriage?language=${targetLang}`
        );
        setMarriageReportFallback(res);
        setMarriageLang(targetLang);
      } catch {
        // fallback gracefully to embedded report if available
      }
    },
    [activeLang, marriageLang, marriageReportFallback]
  );

  const loadBphsDossier = useCallback(
    async (reportId: string, targetLang: LanguageCode = activeLang) => {
      if (bphsDossier && bphsDossierLang === targetLang) return;
      setBusyMessage(
        targetLang === "hi"
          ? "बृहत् पाराशर होरा शास्त्र नियम लोड हो रहे हैं..."
          : "Fetching BPHS Vol. 1 rules from PostgreSQL..."
      );
      try {
        const dossier = await apiFetch<BPHSMatchedDossier>(
          `/kundli/${reportId}/bphs-dossier?language=${targetLang}`
        );
        setBphsDossier(dossier);
        setBphsDossierLang(targetLang);
      } catch (err) {
        setErrorBanner(
          err instanceof Error ? err.message : "Could not load BPHS dossier"
        );
      } finally {
        setBusyMessage(null);
      }
    },
    [activeLang, bphsDossier, bphsDossierLang]
  );

  async function handleDownloadCompleteBphsPdf() {
    if (!kundliReport || !selectedProfile) return;
    setBusyMessage(
      isHi
        ? "संपूर्ण हिंदी वैदिक कुण्डली PDF तैयार हो रही है..."
        : "Building Complete BPHS Vol. 1 PDF Dossier..."
    );
    try {
      const resp = await fetch(
        `${resolveApiBaseUrl()}/kundli/${kundliReport.id}/pdf?chart_style=${chartStyle}&language=${activeLang}`,
        { credentials: "include" }
      );
      if (!resp.ok) {
        throw new Error(`PDF download failed (${resp.status})`);
      }
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      const suffix = activeLang === "hi" ? "_HI" : "";
      anchor.download = `AstroAI_BPHS_Kundli_${selectedProfile.profile_name.replace(/\s+/g, "_")}${suffix}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch {
      downloadKundliPdf(kundliReport, selectedProfile.profile_name);
    } finally {
      setBusyMessage(null);
    }
  }

  const loadWorkspace = useCallback(async () => {
    try {
      const [profList, palmList] = await Promise.all([
        apiFetch<BirthProfile[]>("/profiles"),
        apiFetch<PalmistryReport[]>("/palmistry"),
      ]);
      setProfiles(profList);
      setProfilesLoaded(true);

      if (profList.length > 0) {
        const primary = profList.find((p) => p.is_primary) ?? profList[0];
        setSelectedProfileId(primary.id);
        setShowNewProfile(false);
        // Auto-load/generate Kundli for the returning customer immediately
        void generateKundliForProfile(
          primary.id,
          initialUser.preferred_language,
          false
        );
      } else {
        setShowNewProfile(true);
      }

      setPalmReports(palmList);
      if (palmList.length > 0) {
        setActivePalm(palmList[0]);
      }
    } catch (err) {
      setProfilesLoaded(true);
      setErrorBanner(
        err instanceof Error ? err.message : "Failed to load dashboard data"
      );
    }
  }, [generateKundliForProfile, initialUser.preferred_language]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  useEffect(() => {
    if (
      selectedProfileId &&
      activeTab === "kundli" &&
      kundliReport &&
      kundliReport.language !== activeLang &&
      !busyMessage
    ) {
      void generateKundliForProfile(selectedProfileId, activeLang, false);
    }
  }, [
    activeLang,
    selectedProfileId,
    activeTab,
    kundliReport,
    busyMessage,
    generateKundliForProfile,
  ]);

  useEffect(() => {
    if (
      kundliReport &&
      kundliReport.language === activeLang &&
      (kundliSubTab === "bphs" || kundliSubTab === "direct_results") &&
      bphsDossierLang !== activeLang
    ) {
      void loadBphsDossier(kundliReport.id, activeLang);
    }
  }, [
    activeLang,
    kundliReport,
    kundliSubTab,
    bphsDossierLang,
    loadBphsDossier,
  ]);

  const selectedProfile =
    profiles.find((p) => p.id === selectedProfileId) ?? null;

  function handleCitySelect(city: CityLocation) {
    setNewPlace(city.name);
    setNewLat(String(city.latitude));
    setNewLon(String(city.longitude));
    setNewTz(String(city.timezoneOffset));
  }

  async function handleLanguageToggle() {
    const nextLang: LanguageCode = activeLang === "en" ? "hi" : "en";
    await setLanguage(nextLang);
    setUser((prev) => ({ ...prev, preferred_language: nextLang }));
    router.refresh();
  }

  async function handleCreateProfileAndGenerate(e: FormEvent) {
    e.preventDefault();
    setBusyMessage(
      isHi ? "जन्म विवरण सहेजा जा रहा है..." : "Saving your birth details..."
    );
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
      setActiveTab("kundli");
      setKundliSubTab("overview");
      // Immediately generate their Kundli right after entering birth details!
      await generateKundliForProfile(created.id, activeLang, false);
    } catch (err) {
      setBusyMessage(null);
      setErrorBanner(err instanceof Error ? err.message : "Failed to save profile");
    }
  }

  async function handleDeleteSelectedProfile() {
    if (!selectedProfileId) return;
    setBusyMessage("Deleting birth profile...");
    try {
      await apiFetch(`/profiles/${selectedProfileId}`, { method: "DELETE" });
      const remaining = profiles.filter((p) => p.id !== selectedProfileId);
      setProfiles(remaining);
      setKundliReport(null);
      setNumerologyReport(null);
      if (remaining.length > 0) {
        setSelectedProfileId(remaining[0].id);
        await generateKundliForProfile(remaining[0].id, activeLang, false);
      } else {
        setSelectedProfileId("");
        setShowNewProfile(true);
      }
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Delete failed");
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
          language: activeLang,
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
      form.append("language", activeLang);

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
    if (file) void uploadPalmFile(file);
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
          language: activeLang,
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
      {/* Top Customer Header & Profile Switcher */}
      <div className="glass-card mb-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div>
            <p className="text-[11px] uppercase tracking-wider text-mutedSlate">
              {ui.dashboard.namaste}, {user.full_name}
            </p>
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <select
                value={selectedProfileId}
                onChange={(e) => {
                  const id = e.target.value;
                  setSelectedProfileId(id);
                  setKundliReport(null);
                  setNumerologyReport(null);
                  if (id && activeTab === "kundli") {
                    void generateKundliForProfile(id, activeLang, false);
                  }
                }}
                className="rounded-xl border border-gold/30 bg-obsidian px-3 py-2 text-sm font-semibold text-goldSoft"
              >
                {profiles.length === 0 && (
                  <option value="">
                    {isHi
                      ? "नीचे अपना जन्म विवरण दर्ज करें"
                      : "Enter your birth details below"}
                  </option>
                )}
                {profiles.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.profile_name} • {p.dob} ({p.place_name})
                  </option>
                ))}
              </select>

              <button
                type="button"
                onClick={() => setShowNewProfile((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-gold/30 px-3 py-2 text-xs font-semibold text-goldSoft hover:border-gold"
              >
                <Plus className="h-3.5 w-3.5" />
                {showNewProfile ? ui.dashboard.closeForm : ui.dashboard.addChart}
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
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handleLanguageToggle}
            className="rounded-xl border border-gold/30 bg-obsidian px-3 py-2 text-xs font-bold text-goldSoft hover:border-gold"
          >
            {ui.common.languageLabel}:{" "}
            {activeLang === "hi" ? "हिन्दी (HI)" : "English (EN)"}
          </button>
          <button
            type="button"
            onClick={() => setPaywallOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-gold/20 px-3.5 py-2 text-xs font-bold text-goldSoft hover:bg-gold/30"
          >
            <Coins className="h-3.5 w-3.5 text-gold" />
            {user.wallet_credits} {ui.nav.credits} • {ui.dashboard.topUp}
          </button>
        </div>
      </div>

      {/* Prominent Customer Birth-Details Onboarding / Add Chart Form */}
      {showNewProfile && (
        <div className="glass-card mb-8 rounded-3xl border border-gold/35 p-6 sm:p-8">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-nebulaTeal">
                <Compass className="h-3.5 w-3.5" />
                {ui.dashboard.step1}
              </span>
              <h2 className="mt-1 text-2xl font-extrabold text-goldSoft">
                {profiles.length === 0
                  ? ui.dashboard.revealTitleFirst
                  : ui.dashboard.revealTitleNew}
              </h2>
              <p className="mt-1 text-xs text-mutedSlate">
                {ui.dashboard.revealSub}
              </p>
            </div>
          </div>

          <form onSubmit={handleCreateProfileAndGenerate} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label className="mb-1 flex items-center gap-1.5 text-xs text-mutedSlate">
                  <UserIcon className="h-3.5 w-3.5 text-gold" />
                  {ui.common.fullName}
                </label>
                <input
                  required
                  placeholder={isHi ? "उदा. आरव शर्मा" : "e.g., Aarav Sharma"}
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm outline-none focus:border-gold"
                />
              </div>

              <div>
                <label className="mb-1 flex items-center gap-1.5 text-xs text-mutedSlate">
                  <Calendar className="h-3.5 w-3.5 text-gold" />
                  {ui.common.dob}
                </label>
                <input
                  type="date"
                  required
                  value={newDob}
                  onChange={(e) => setNewDob(e.target.value)}
                  className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm outline-none focus:border-gold"
                />
              </div>

              <div>
                <label className="mb-1 flex items-center gap-1.5 text-xs text-mutedSlate">
                  <Clock className="h-3.5 w-3.5 text-gold" />
                  {ui.common.tob}
                </label>
                <input
                  type="time"
                  required
                  value={newTob}
                  onChange={(e) => setNewTob(e.target.value)}
                  className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm outline-none focus:border-gold"
                />
                {newTob && (
                  <p className="mt-1 text-[11px] text-nebulaTeal">
                    24h: {newTob} (
                    {(() => {
                      const [hh, mm] = newTob.split(":").map(Number);
                      const ap = hh >= 12 ? "PM" : "AM";
                      const h12 = hh % 12 === 0 ? 12 : hh % 12;
                      return `${h12}:${String(mm || 0).padStart(2, "0")} ${ap}`;
                    })()}
                    )
                  </p>
                )}
              </div>

              <div>
                <label className="mb-1 flex items-center gap-1.5 text-xs text-mutedSlate">
                  <MapPin className="h-3.5 w-3.5 text-gold" />
                  {ui.common.birthCity}
                </label>
                <CityLocationPicker
                  value={newPlace}
                  onSelect={handleCitySelect}
                  onManualChange={setNewPlace}
                />
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="flex items-center gap-3 text-xs text-mutedSlate">
                <span>
                  {isHi ? "निर्देशांक:" : "Coordinates:"} {newLat}, {newLon} (UTC
                  {Number(newTz) >= 0 ? "+" : ""}
                  {newTz})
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
                type="submit"
                disabled={Boolean(busyMessage)}
                className="inline-flex items-center gap-2 rounded-xl bg-gold px-6 py-3 text-sm font-bold text-obsidian transition hover:bg-goldSoft disabled:opacity-60"
              >
                <Sparkles className="h-4 w-4" />
                {ui.dashboard.submitBtn}
              </button>
            </div>

            {showManualCoords && (
              <div className="grid gap-3 border-t border-white/10 pt-4 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-xs text-mutedSlate">
                    {ui.common.lat}
                  </label>
                  <input
                    type="number"
                    step="0.0001"
                    required
                    value={newLat}
                    onChange={(e) => setNewLat(e.target.value)}
                    className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-mutedSlate">
                    {ui.common.lon}
                  </label>
                  <input
                    type="number"
                    step="0.0001"
                    required
                    value={newLon}
                    onChange={(e) => setNewLon(e.target.value)}
                    className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-mutedSlate">
                    {ui.common.tzOffset}
                  </label>
                  <input
                    type="number"
                    step="0.25"
                    required
                    value={newTz}
                    onChange={(e) => setNewTz(e.target.value)}
                    className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2 text-sm"
                  />
                </div>
              </div>
            )}
          </form>
        </div>
      )}

      {busyMessage && (
        <div className="mb-5 flex items-center gap-3 rounded-2xl border border-gold/40 bg-indigoDeep px-5 py-3.5 text-xs font-medium text-goldSoft">
          <Sparkles className="h-4 w-4 animate-pulse text-gold" />
          <span>{busyMessage}</span>
        </div>
      )}

      {errorBanner && (
        <div className="mb-5 rounded-2xl border border-red-500/40 bg-red-500/10 px-5 py-3.5 text-xs text-red-300">
          {errorBanner}
        </div>
      )}

      {/* Primary Domain Tabs */}
      <div className="mb-6 flex flex-wrap gap-2 border-b border-white/10 pb-3">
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
            {tab === "kundli"
              ? ui.dashboard.tabKundli
              : tab === "palmistry"
                ? ui.dashboard.tabPalmistry
                : ui.dashboard.tabNumerology}
          </button>
        ))}
      </div>

      {/* TAB 1: KUNDLI */}
      {activeTab === "kundli" && (
        <div className="space-y-6">
          {profilesLoaded && selectedProfileId && (
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-2">
                {!kundliReport && (
                  <button
                    type="button"
                    onClick={() =>
                      generateKundliForProfile(
                        selectedProfileId,
                        activeLang,
                        false
                      )
                    }
                    className="inline-flex items-center gap-2 rounded-xl bg-gold px-5 py-2.5 text-sm font-bold text-obsidian hover:bg-goldSoft"
                  >
                    <Sparkles className="h-4 w-4" />
                    {ui.dashboard.generateKundli}
                  </button>
                )}
                {kundliReport && (
                  <>
                    {(
                      [
                        ["overview", ui.tabs.overview],
                        ["direct_results", ui.tabs.direct_results],
                        ["panchang", ui.tabs.panchang],
                        ["planets", ui.tabs.planets],
                        ["kp_ashtak", ui.tabs.kp_ashtak],
                        ["dasha", ui.tabs.dasha],
                        ["dashas_adv", ui.tabs.dashas_adv],
                        ["yogas", ui.tabs.yogas],
                        ["marriage", ui.tabs.marriage],
                        ["doshas_remedies", ui.tabs.doshas_remedies],
                        ["bphs", ui.tabs.bphs],
                      ] as [KundliSubTab, string][]
                    ).map(([key, label]) => (
                      <button
                        key={key}
                        type="button"
                        onClick={() => {
                          setKundliSubTab(key);
                          if ((key === "bphs" || key === "direct_results") && kundliReport) {
                            void loadBphsDossier(kundliReport.id, activeLang);
                          } else if (key === "marriage" && kundliReport && !kundliReport.raw_astronomical_json.marriage_report) {
                            void loadMarriageReport(kundliReport.id, activeLang);
                          }
                        }}
                        className={`rounded-xl border px-3.5 py-2 text-xs font-semibold transition ${
                          kundliSubTab === key
                            ? "border-gold bg-gold/20 text-goldSoft"
                            : "border-white/10 bg-obsidian/50 text-mutedSlate hover:text-starlight"
                        }`}
                      >
                        {label}
                      </button>
                    ))}
                    <button
                      type="button"
                      onClick={() =>
                        generateKundliForProfile(
                          selectedProfileId,
                          activeLang,
                          true
                        )
                      }
                      className="rounded-xl border border-gold/25 px-3.5 py-2 text-xs text-mutedSlate hover:border-gold hover:text-goldSoft"
                    >
                      {ui.dashboard.regenerate} ({activeLang.toUpperCase()})
                    </button>
                  </>
                )}
              </div>

              {kundliReport && selectedProfile && (
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => void handleDownloadCompleteBphsPdf()}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-gold/40 px-4 py-2 text-xs font-semibold text-goldSoft hover:border-gold"
                  >
                    <Download className="h-4 w-4" />
                    {ui.dashboard.downloadPdf}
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
                    className="inline-flex items-center gap-1.5 rounded-xl bg-cosmicPurple px-4 py-2 text-xs font-semibold text-white hover:opacity-95"
                  >
                    <MessageSquare className="h-4 w-4" />
                    {ui.dashboard.askAstrologer}
                  </button>
                </div>
              )}
            </div>
          )}

          {kundliReport && kundliSubTab === "overview" && (
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="space-y-4 lg:col-span-5">
                <div className="glass-card rounded-2xl p-6">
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
                        {ui.common.north}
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
                        {ui.common.south}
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
                      <option value="D1">{ui.common.d1}</option>
                      <option value="D9">{ui.common.d9}</option>
                      <option value="BHAVA_CHALIT">{ui.common.chalit}</option>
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

                  <div className="mt-4 grid grid-cols-3 gap-2 text-center text-[11px]">
                    <div className="rounded-xl border border-gold/20 bg-obsidian/70 p-2.5">
                      <div className="text-mutedSlate">{ui.common.lagna}</div>
                      <div className="mt-0.5 font-bold text-goldSoft">
                        {tSign(kundliReport.raw_astronomical_json.ascendant.sign_name, activeLang)}
                      </div>
                    </div>
                    <div className="rounded-xl border border-gold/20 bg-obsidian/70 p-2.5">
                      <div className="text-mutedSlate">{ui.common.nakshatra}</div>
                      <div className="mt-0.5 font-bold text-goldSoft">
                        {tNakshatra(
                          kundliReport.raw_astronomical_json.vimshottari_dasha
                            .birth_nakshatra,
                          activeLang
                        )}
                      </div>
                    </div>
                    <div className="rounded-xl border border-gold/20 bg-obsidian/70 p-2.5">
                      <div className="text-mutedSlate">{ui.common.activeDasha}</div>
                      <div className="mt-0.5 font-bold text-nebulaTeal">
                        {tPlanet(
                          kundliReport.raw_astronomical_json.vimshottari_dasha
                            .current_active.mahadasha,
                          activeLang
                        )}
                        /
                        {tPlanet(
                          kundliReport.raw_astronomical_json.vimshottari_dasha
                            .current_active.antardasha,
                          activeLang
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="space-y-4 lg:col-span-7">
                {[
                  [
                    ui.dashboard.aiHeadings.exec,
                    kundliReport.ai_interpretation_json.executive_summary,
                  ],
                  [
                    ui.dashboard.aiHeadings.lagna,
                    kundliReport.ai_interpretation_json.core_personality_and_lagna,
                  ],
                  [
                    ui.dashboard.aiHeadings.career,
                    kundliReport.ai_interpretation_json.career_and_financial_growth,
                  ],
                  [
                    ui.dashboard.aiHeadings.marriage,
                    kundliReport.ai_interpretation_json.marriage_and_relationships,
                  ],
                  [
                    ui.dashboard.aiHeadings.health,
                    kundliReport.ai_interpretation_json.health_tendencies,
                  ],
                  [
                    ui.dashboard.aiHeadings.dasha,
                    kundliReport.ai_interpretation_json.active_dasha_forecast,
                  ],
                ].map(([heading, text]) => (
                  <div key={heading} className="glass-card rounded-2xl p-5">
                    <h3 className="text-sm font-bold text-goldSoft">{heading}</h3>
                    <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-starlight/90">
                      {text}
                    </p>
                  </div>
                ))}

                {kundliReport.ai_interpretation_json.traditional_vedic_remedies
                  .length > 0 && (
                  <div className="glass-card rounded-2xl p-5">
                    <h3 className="text-sm font-bold text-goldSoft">
                      {ui.dashboard.aiHeadings.remedies}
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

          {kundliReport && kundliSubTab === "planets" && (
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
                  {[
                    kundliReport.raw_astronomical_json.ascendant,
                    ...Object.values(kundliReport.raw_astronomical_json.planets),
                  ].map((p) => (
                    <tr key={p.name}>
                      <td className="py-2.5 font-semibold">
                        {tPlanet(p.name, activeLang)}{" "}
                        {!isHi && `(${p.sanskrit_name})`}
                        {p.is_retrograde ? ` ${ui.planetTable.retroTag}` : ""}
                        {p.is_combust ? ` ${ui.planetTable.combustTag}` : ""}
                      </td>
                      <td>
                        {tSign(p.sign_name, activeLang)} {p.formatted_degree}
                      </td>
                      <td>
                        {tNakshatra(p.nakshatra.name, activeLang)} (
                        {isHi ? "च" : "P"}
                        {p.nakshatra.pada})
                      </td>
                      <td>{ui.common.housePrefix}{p.whole_sign_house}</td>
                      <td>{ui.common.housePrefix}{p.bhava_chalit_house}</td>
                      <td>
                        {tSign(p.navamsa_sign_name, activeLang)} (
                        {ui.common.housePrefix}
                        {p.navamsa_house})
                      </td>
                      <td className="capitalize text-goldSoft">
                        {tVedic(p.dignity, activeLang)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {kundliReport && kundliSubTab === "dasha" && (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {kundliReport.raw_astronomical_json.vimshottari_dasha.mahadashas.map(
                (m) => {
                  const isCurrent =
                    m.planet ===
                    kundliReport.raw_astronomical_json.vimshottari_dasha
                      .current_active.mahadasha;
                  return (
                    <div
                      key={`${m.planet}-${m.start_date}`}
                      className={`glass-card rounded-2xl p-4 ${
                        isCurrent ? "border-gold" : ""
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-goldSoft">
                          {tPlanet(m.planet, activeLang)} {ui.common.mahadasha}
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
                              {tPlanet(m.planet, activeLang)}-{tPlanet(a.planet, activeLang)}
                            </span>
                            <span>
                              {a.start_date} → {a.end_date}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                }
              )}
            </div>
          )}

          {kundliReport && kundliSubTab === "yogas" && (
            <div className="grid gap-4 md:grid-cols-2">
              {kundliReport.raw_astronomical_json.yogas.map((y) => (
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
                      {y.is_present
                        ? tVedic(y.severity, activeLang)
                        : tVedic("Not Present", activeLang)}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-starlight/85">{y.details}</p>
                </div>
              ))}
            </div>
          )}

          {kundliReport && kundliSubTab === "direct_results" && (
            <DirectResultsPanel
              report={
                bphsDossier?.direct_results ??
                kundliReport.raw_astronomical_json.direct_results
              }
            />
          )}

          {kundliReport && kundliSubTab === "marriage" && (
            <MarriageReportPanel
              report={
                kundliReport.raw_astronomical_json.marriage_report ??
                marriageReportFallback
              }
            />
          )}

          {kundliReport &&
            (kundliSubTab === "panchang" ||
              kundliSubTab === "kp_ashtak" ||
              kundliSubTab === "dashas_adv" ||
              kundliSubTab === "doshas_remedies") && (
              <ComprehensiveKundliTabs
                tab={kundliSubTab as ComprehensiveTabKey}
                raw={kundliReport.raw_astronomical_json}
                styleMode={chartStyle}
              />
            )}

          {kundliReport && kundliSubTab === "bphs" && (
            <div className="space-y-6">
              {kundliReport.raw_astronomical_json.bphs_extended && (
                <div className="grid gap-6 lg:grid-cols-2">
                  <div className="glass-card overflow-x-auto rounded-2xl p-5">
                    <h3 className="mb-3 text-sm font-bold text-goldSoft">
                      {ui.dashboard.bphsShadbalaTitle}
                    </h3>
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-gold/20 text-goldSoft">
                          <th className="py-2">{ui.dashboard.planet}</th>
                          <th>{ui.dashboard.rupasReq}</th>
                          <th>{ui.dashboard.ishtaKashta}</th>
                          <th>{ui.dashboard.status}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-white/5">
                        {Object.values(
                          kundliReport.raw_astronomical_json.bphs_extended.shadbala
                        ).map((sb) => (
                          <tr key={sb.planet}>
                            <td className="py-2 font-semibold">
                              {tPlanet(sb.planet, activeLang)}
                            </td>
                            <td>
                              {sb.total_rupas.toFixed(2)} ({sb.required_rupas.toFixed(1)})
                            </td>
                            <td>
                              {sb.ishta_bala.toFixed(1)} / {sb.kashta_bala.toFixed(1)}
                            </td>
                            <td
                              className={
                                sb.is_strong
                                  ? "text-nebulaTeal"
                                  : "text-amber-300"
                              }
                            >
                              {sb.is_strong
                                ? tVedic("Strong", activeLang)
                                : tVedic("Moderate", activeLang)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div className="glass-card overflow-x-auto rounded-2xl p-5">
                    <h3 className="mb-3 text-sm font-bold text-goldSoft">
                      {isHi
                        ? "बृहत् पाराशर अध्याय 45: ग्रह अवस्थाएं"
                        : "BPHS Ch. 45: Planetary Avasthas"}
                    </h3>
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-gold/20 text-goldSoft">
                          <th className="py-2">{ui.dashboard.planet}</th>
                          <th>{isHi ? "बालादि" : "Baladi"}</th>
                          <th>{isHi ? "दीप्तादि" : "Deeptadi"}</th>
                          <th>{isHi ? "शयनादि" : "Sayanadi"}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-white/5">
                        {Object.values(
                          kundliReport.raw_astronomical_json.bphs_extended.avasthas
                        ).map((av) => (
                          <tr key={av.planet}>
                            <td className="py-2 font-semibold">
                              {tPlanet(av.planet, activeLang)}
                            </td>
                            <td>{av.baladi}</td>
                            <td>{av.deeptadi}</td>
                            <td className="text-goldSoft">{av.sayanadi}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {bphsDossier && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-base font-bold text-goldSoft">
                      {isHi
                        ? `बृहत् पाराशर होरा शास्त्र नियम (${bphsDossier.total_rules_matched} नियम)`
                        : `Matched BPHS Vol. 1 Shlokas (${bphsDossier.total_rules_matched} Rules)`}
                    </h3>
                    <button
                      type="button"
                      onClick={() => void handleDownloadCompleteBphsPdf()}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-gold px-4 py-2 text-xs font-bold text-obsidian"
                    >
                      <Download className="h-3.5 w-3.5" />
                      {ui.dashboard.downloadPdf}
                    </button>
                  </div>

                  {(isHi
                    ? [
                        ["1. लग्न एवं योगकारक प्रकृति", bphsDossier.lagna_and_functional_nature],
                        ["2. द्वादश भावेश फल (अध्याय 24)", bphsDossier.bhava_lord_effects],
                        ["3. भाव-वार शास्त्रीय फल (अध्याय 12–23)", bphsDossier.house_by_house_effects],
                        ["4. सक्रिय योग एवं दोष (अध्याय 35–42)", bphsDossier.active_yogas_and_doshas],
                        ["5. ग्रह अवस्थाएं (अध्याय 45)", bphsDossier.planetary_avasthas],
                        ["6. कारकांश एवं आरूढ़ पद (अध्याय 29–33)", bphsDossier.karakamsa_and_padas],
                        ["7. उपग्रह फल (अध्याय 25)", bphsDossier.upagraha_effects],
                        ["8. षड्बल एवं मारक सिद्धांत", bphsDossier.strength_and_longevity_principles],
                      ]
                    : [
                        ["1. Ascendant & Functional Nature", bphsDossier.lagna_and_functional_nature],
                        ["2. 12 Bhava Lord Placements (Ch. 24)", bphsDossier.bhava_lord_effects],
                        ["3. House-by-House Effects (Ch. 12–23)", bphsDossier.house_by_house_effects],
                        ["4. Active Yogas & Doshas (Ch. 35–42)", bphsDossier.active_yogas_and_doshas],
                        ["5. Planetary Avasthas (Ch. 45)", bphsDossier.planetary_avasthas],
                        ["6. Karakamsa & Arudha Padas (Ch. 29–33)", bphsDossier.karakamsa_and_padas],
                        ["7. Upagrahas (Ch. 25)", bphsDossier.upagraha_effects],
                        ["8. Strength & Maraka Principles", bphsDossier.strength_and_longevity_principles],
                      ]
                  ).map(([title, rules]) =>
                    (rules as typeof bphsDossier.bhava_lord_effects).length > 0 ? (
                      <div key={String(title)} className="glass-card space-y-3 rounded-2xl p-5">
                        <h4 className="text-sm font-bold text-nebulaTeal">
                          {String(title)}
                        </h4>
                        {(rules as typeof bphsDossier.bhava_lord_effects).map((r) => (
                          <div
                            key={r.rule_code}
                            className="rounded-xl border border-white/10 bg-obsidian/60 p-3.5 text-xs"
                          >
                            <div className="font-bold text-goldSoft">
                              {r.title} • {r.match_reason} —{" "}
                              {isHi
                                ? `बृहत् पाराशर अध्याय ${r.chapter_number}, श्लोक ${r.shloka_range} (पृ.${r.page_number})`
                                : `BPHS Ch.${r.chapter_number} S.${r.shloka_range} (p.${r.page_number})`}
                            </div>
                            <p className="mt-1.5 whitespace-pre-line font-medium text-starlight/95">
                              {r.shloka_text}
                            </p>
                            {r.commentary_notes && (
                              <div className="mt-2.5 rounded-lg border border-gold/20 bg-white/[0.03] p-3">
                                <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-nebulaTeal">
                                  {isHi
                                    ? "विस्तृत बहु-आयामी विश्लेषण (सभी दिशाएं)"
                                    : "Detailed Multi-Directional Chart Analysis"}
                                </div>
                                <p className="whitespace-pre-line text-[11.5px] leading-relaxed text-starlight/85">
                                  {r.commentary_notes}
                                </p>
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : null
                  )}
                </div>
              )}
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
              Drag &amp; Drop Your Palm Photograph
            </h2>
            <p className="mt-1 max-w-md text-xs text-mutedSlate">
              Gemini Vision checks lighting &amp; clarity before analyzing Heart,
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
                    if (file) void uploadPalmFile(file);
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
              Generate Lo Shu &amp; AI Numerology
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
                  Core Numbers &amp; Personal Year{" "}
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
