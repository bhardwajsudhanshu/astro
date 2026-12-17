"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Sparkles,
  Eye,
  EyeOff,
  CheckCircle2,
  Compass,
  ShieldCheck,
} from "lucide-react";

import { apiFetch } from "@/lib/api";
import type { GenderType, LanguageCode } from "@/lib/types";

export default function LoginPage() {
  const router = useRouter();
  const [isRegister, setIsRegister] = useState(false);
  const [forgotStep, setForgotStep] = useState<"none" | "request" | "verify">("none");
  const [resetCode, setResetCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [infoMessage, setInfoMessage] = useState<string | null>(null);
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [fullName, setFullName] = useState("");
  const [gender, setGender] = useState<GenderType>("male");
  const [language, setLanguage] = useState<LanguageCode>("en");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setInfoMessage(null);
    try {
      const trimmedIdent = identifier.trim();
      if (forgotStep === "request") {
        const res = await apiFetch<{ message: string }>("/auth/forgot-password", {
          method: "POST",
          body: JSON.stringify({ identifier: trimmedIdent }),
        });
        setInfoMessage(res.message);
        setForgotStep("verify");
        return;
      }
      if (forgotStep === "verify") {
        const res = await apiFetch<{ message: string }>("/auth/reset-password", {
          method: "POST",
          body: JSON.stringify({
            identifier: trimmedIdent,
            code: resetCode.trim(),
            new_password: newPassword,
          }),
        });
        setInfoMessage(res.message);
        setPassword("");
        setResetCode("");
        setNewPassword("");
        setForgotStep("none");
        setIsRegister(false);
        return;
      }

      if (isRegister) {
        const isEmail = trimmedIdent.includes("@");
        await apiFetch("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            ...(isEmail ? { email: trimmedIdent } : { phone: trimmedIdent }),
            password,
            full_name: fullName.trim(),
            gender,
            preferred_language: language,
          }),
        });
      } else {
        await apiFetch("/auth/login", {
          method: "POST",
          body: JSON.stringify({
            identifier: trimmedIdent,
            password,
          }),
        });
      }
      router.push("/dashboard");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-[82vh] max-w-6xl items-center px-4 py-12 sm:px-6">
      <div className="grid w-full items-center gap-10 lg:grid-cols-12">
        {/* Left Brand Showcase */}
        <div className="space-y-6 lg:col-span-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-gold/40 bg-indigoDeep px-4 py-1.5 text-xs font-semibold text-goldSoft">
            <Sparkles className="h-3.5 w-3.5 text-gold" />
            <span>Personal Cosmic Workspace</span>
          </div>

          <h1 className="text-3xl font-extrabold leading-tight text-starlight sm:text-5xl">
            Sign in &amp; reveal your{" "}
            <span className="text-gold">Lahiri Janam Kundli</span> in seconds
          </h1>

          <p className="text-sm leading-relaxed text-mutedSlate sm:text-base">
            Enter your birth date, time, and city once—get your North &amp; South
            Indian Kundli charts, D9 Navamsa, 120-year Vimshottari Dasha, AI
            Jyotish predictions, Lo Shu Grid, and live AI Astrologer Q&amp;A.
          </p>

          <div className="grid gap-3 sm:grid-cols-2">
            {[
              [Compass, "Swiss Ephemeris Sidereal Lahiri accuracy"],
              [ShieldCheck, "10 Free AI Consultation Credits included"],
              [CheckCircle2, "Downloadable Branded PDF Reports"],
              [Sparkles, "English & हिन्दी (Devanagari) readings"],
            ].map(([Icon, label]) => (
              <div
                key={String(label)}
                className="glass-card flex items-center gap-3 rounded-xl p-3.5 text-xs text-starlight/90"
              >
                <Icon className="h-4 w-4 shrink-0 text-gold" />
                <span>{String(label)}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Right Auth Card */}
        <div className="glass-card rounded-3xl border border-gold/30 p-7 sm:p-9 lg:col-span-6">
          <div className="mb-6 flex rounded-xl border border-gold/25 bg-obsidian/70 p-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => {
                setIsRegister(false);
                setForgotStep("none");
                setError(null);
                setInfoMessage(null);
              }}
              className={`flex-1 rounded-lg py-2.5 transition ${
                !isRegister && forgotStep === "none"
                  ? "bg-gold text-obsidian"
                  : "text-mutedSlate hover:text-starlight"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setIsRegister(true);
                setForgotStep("none");
                setError(null);
                setInfoMessage(null);
              }}
              className={`flex-1 rounded-lg py-2.5 transition ${
                isRegister && forgotStep === "none"
                  ? "bg-gold text-obsidian"
                  : "text-mutedSlate hover:text-starlight"
              }`}
            >
              Create Account
            </button>
          </div>

          <h2 className="text-xl font-bold text-goldSoft">
            {forgotStep !== "none"
              ? "Reset Your Password"
              : isRegister
              ? "Start Your Cosmic Journey"
              : "Welcome Back"}
          </h2>
          <p className="mt-1 text-xs text-mutedSlate">
            {forgotStep === "request"
              ? "Enter your registered email to receive a 6-digit password reset code."
              : forgotStep === "verify"
              ? "Enter the 6-digit code sent to your email and choose a new password."
              : isRegister
              ? "Get 10 free credits immediately—synced across Web & Mobile."
              : "Access your saved birth charts, Kundli, Palm scans, and credits."}
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {isRegister && forgotStep === "none" && (
              <>
                <div>
                  <label className="mb-1 block text-xs text-mutedSlate">
                    Full Name
                  </label>
                  <input
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm outline-none focus:border-gold"
                    placeholder="Aarav Sharma"
                  />
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs text-mutedSlate">
                      Gender
                    </label>
                    <select
                      value={gender}
                      onChange={(e) => setGender(e.target.value as GenderType)}
                      className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2.5 text-sm outline-none focus:border-gold"
                    >
                      <option value="male">Male</option>
                      <option value="female">Female</option>
                      <option value="non_binary">Non-Binary</option>
                      <option value="prefer_not_to_say">Prefer not to say</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-mutedSlate">
                      Reading Language
                    </label>
                    <select
                      value={language}
                      onChange={(e) =>
                        setLanguage(e.target.value as LanguageCode)
                      }
                      className="w-full rounded-xl border border-gold/25 bg-obsidian px-3 py-2.5 text-sm outline-none focus:border-gold"
                    >
                      <option value="en">English</option>
                      <option value="hi">हिन्दी (Hindi)</option>
                    </select>
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="mb-1 block text-xs text-mutedSlate">
                Email Address or Phone
              </label>
              <input
                required
                autoComplete="username"
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm outline-none focus:border-gold"
                placeholder="you@example.com or +919876543210"
              />
            </div>

            {forgotStep === "none" && (
              <div>
                <div className="mb-1 flex items-center justify-between">
                  <label className="block text-xs text-mutedSlate">
                    Password
                  </label>
                  {!isRegister && (
                    <button
                      type="button"
                      onClick={() => {
                        setForgotStep("request");
                        setError(null);
                        setInfoMessage(null);
                      }}
                      className="text-xs font-medium text-goldSoft hover:text-gold hover:underline"
                    >
                      Forgot password?
                    </button>
                  )}
                </div>
                <div className="relative">
                  <input
                    required
                    type={showPassword ? "text" : "password"}
                    autoComplete={isRegister ? "new-password" : "current-password"}
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full rounded-xl border border-gold/25 bg-obsidian py-2.5 pl-3.5 pr-10 text-sm outline-none focus:border-gold"
                    placeholder="Minimum 8 characters"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-2.5 text-mutedSlate hover:text-starlight"
                    aria-label="Toggle password visibility"
                  >
                    {showPassword ? (
                      <EyeOff className="h-4 w-4" />
                    ) : (
                      <Eye className="h-4 w-4" />
                    )}
                  </button>
                </div>
              </div>
            )}

            {forgotStep === "verify" && (
              <>
                <div>
                  <label className="mb-1 block text-xs text-mutedSlate">
                    6-Digit Reset Code
                  </label>
                  <input
                    required
                    inputMode="numeric"
                    pattern="\d{6}"
                    maxLength={6}
                    value={resetCode}
                    onChange={(e) => setResetCode(e.target.value)}
                    className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm tracking-widest outline-none focus:border-gold"
                    placeholder="123456"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-mutedSlate">
                    New Password
                  </label>
                  <div className="relative">
                    <input
                      required
                      type={showPassword ? "text" : "password"}
                      autoComplete="new-password"
                      minLength={8}
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      className="w-full rounded-xl border border-gold/25 bg-obsidian py-2.5 pl-3.5 pr-10 text-sm outline-none focus:border-gold"
                      placeholder="Minimum 8 characters"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      className="absolute right-3 top-2.5 text-mutedSlate hover:text-starlight"
                      aria-label="Toggle password visibility"
                    >
                      {showPassword ? (
                        <EyeOff className="h-4 w-4" />
                      ) : (
                        <Eye className="h-4 w-4" />
                      )}
                    </button>
                  </div>
                </div>
              </>
            )}

            {infoMessage && (
              <p className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">
                {infoMessage}
              </p>
            )}

            {error && (
              <div className="space-y-2 rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-300">
                <p>{error}</p>
                {isRegister && error.toLowerCase().includes("already exists") && (
                  <button
                    type="button"
                    onClick={() => {
                      setIsRegister(false);
                      setError(null);
                    }}
                    className="font-semibold text-goldSoft underline hover:text-gold"
                  >
                    Switch to Sign In with {identifier.trim() || "this account"} →
                  </button>
                )}
                {!isRegister &&
                  forgotStep === "none" &&
                  error.toLowerCase().includes("invalid credentials") && (
                    <button
                      type="button"
                      onClick={() => {
                        setForgotStep("request");
                        setError(null);
                      }}
                      className="font-semibold text-goldSoft underline hover:text-gold"
                    >
                      Forgot password? Reset via Email →
                    </button>
                  )}
              </div>
            )}

            <button
              disabled={loading}
              type="submit"
              className="w-full rounded-xl bg-gold py-3.5 text-sm font-bold text-obsidian transition hover:bg-goldSoft disabled:opacity-60"
            >
              {loading
                ? "Processing..."
                : forgotStep === "request"
                ? "Send 6-Digit Reset Code"
                : forgotStep === "verify"
                ? "Verify Code & Update Password"
                : isRegister
                ? "Create Account & Enter Birth Details"
                : "Sign In & View My Kundli"}
            </button>

            {forgotStep !== "none" && (
              <button
                type="button"
                onClick={() => {
                  setForgotStep("none");
                  setError(null);
                  setInfoMessage(null);
                }}
                className="w-full text-center text-xs text-mutedSlate hover:text-goldSoft"
              >
                ← Back to Sign In
              </button>
            )}
          </form>
        </div>
      </div>
    </div>
  );
}
