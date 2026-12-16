"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { apiFetch } from "@/lib/api";
import type { LanguageCode } from "@/lib/types";

export default function LoginPage() {
  const router = useRouter();
  const [isRegister, setIsRegister] = useState(false);
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [language, setLanguage] = useState<LanguageCode>("en");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      if (isRegister) {
        await apiFetch("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            email: identifier.trim(),
            password,
            full_name: fullName.trim(),
            preferred_language: language,
          }),
        });
      } else {
        await apiFetch("/auth/login", {
          method: "POST",
          body: JSON.stringify({
            identifier: identifier.trim(),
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
    <div className="mx-auto flex min-h-[80vh] max-w-md items-center px-4 py-12">
      <div className="glass-card w-full rounded-2xl p-8">
        <h1 className="text-center text-2xl font-bold text-goldSoft">
          {isRegister ? "Create AstroAI Account" : "Sign In to AstroAI"}
        </h1>
        <p className="mt-2 text-center text-xs text-mutedSlate">
          Synced via HttpOnly session with your Flutter mobile wallet & reports.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          {isRegister && (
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
              <div>
                <label className="mb-1 block text-xs text-mutedSlate">
                  Preferred Language
                </label>
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                  className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm outline-none focus:border-gold"
                >
                  <option value="en">English</option>
                  <option value="hi">हिन्दी (Hindi - Devanagari)</option>
                </select>
              </div>
            </>
          )}

          <div>
            <label className="mb-1 block text-xs text-mutedSlate">
              {isRegister ? "Email Address" : "Email or Phone"}
            </label>
            <input
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm outline-none focus:border-gold"
              placeholder="you@example.com"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs text-mutedSlate">Password</label>
            <input
              required
              type="password"
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-gold/25 bg-obsidian px-3.5 py-2.5 text-sm outline-none focus:border-gold"
              placeholder="Minimum 8 characters"
            />
          </div>

          {error && (
            <p className="rounded-lg bg-red-500/10 p-2.5 text-xs text-red-400">
              {error}
            </p>
          )}

          <button
            disabled={loading}
            type="submit"
            className="w-full rounded-xl bg-gold py-3 text-sm font-bold text-obsidian transition hover:bg-goldSoft disabled:opacity-60"
          >
            {loading
              ? "Please wait..."
              : isRegister
              ? "Create Account (10 Free Credits)"
              : "Sign In"}
          </button>
        </form>

        <button
          type="button"
          onClick={() => setIsRegister((v) => !v)}
          className="mt-4 w-full text-center text-xs text-goldSoft hover:underline"
        >
          {isRegister
            ? "Already registered? Sign In"
            : "New to AstroAI? Create Account"}
        </button>
      </div>
    </div>
  );
}
