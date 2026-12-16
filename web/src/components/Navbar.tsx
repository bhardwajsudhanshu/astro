"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { Sparkles, Coins, LogOut, Menu, X } from "lucide-react";

import { apiFetch } from "@/lib/api";
import type { User } from "@/lib/types";

interface NavbarProps {
  user: User | null;
}

const NAV_LINKS = [
  { href: "/free-kundli", label: "Free Kundli" },
  { href: "/palmistry", label: "Palmistry" },
  { href: "/numerology-calculator", label: "Lo Shu Numerology" },
  { href: "/daily-horoscope", label: "Horoscope" },
  { href: "/pricing", label: "Pricing" },
];

export function Navbar({ user }: NavbarProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  async function handleLogout() {
    await apiFetch("/auth/logout", { method: "POST" });
    setMobileOpen(false);
    router.push("/login");
    router.refresh();
  }

  return (
    <header className="sticky top-0 z-40 border-b border-gold/20 bg-obsidian/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-gold" />
          <span className="text-lg font-bold tracking-wider text-goldSoft">
            AstroAI
          </span>
        </Link>

        <nav className="hidden items-center gap-5 text-sm lg:flex">
          {NAV_LINKS.map((item) => {
            const active =
              pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`transition ${
                  active
                    ? "font-semibold text-goldSoft"
                    : "text-mutedSlate hover:text-starlight"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
          {user && (
            <Link
              href="/dashboard"
              className={`rounded-lg px-3 py-1.5 font-semibold transition ${
                pathname === "/dashboard"
                  ? "bg-gold/20 text-goldSoft"
                  : "text-goldSoft hover:bg-gold/10"
              }`}
            >
              Dashboard
            </Link>
          )}
        </nav>

        <div className="flex items-center gap-2.5">
          {user ? (
            <>
              <Link
                href="/pricing"
                className="flex items-center gap-1.5 rounded-full border border-gold/40 bg-cardSurface px-3 py-1 text-xs font-semibold text-goldSoft hover:border-gold"
              >
                <Coins className="h-3.5 w-3.5 text-gold" />
                <span>{user.wallet_credits} Credits</span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="hidden items-center gap-1 rounded-lg border border-white/10 px-2.5 py-1.5 text-xs text-mutedSlate hover:border-gold/40 hover:text-starlight sm:inline-flex"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>Logout</span>
              </button>
            </>
          ) : (
            <Link
              href="/login"
              className="rounded-xl bg-gold px-4 py-2 text-xs font-bold text-obsidian transition hover:bg-goldSoft"
            >
              Sign In
            </Link>
          )}

          <button
            type="button"
            aria-label="Toggle Menu"
            onClick={() => setMobileOpen((v) => !v)}
            className="rounded-lg border border-white/10 p-2 text-starlight lg:hidden"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-gold/15 bg-indigoDeep px-4 py-4 lg:hidden">
          <div className="flex flex-col space-y-2.5 text-sm">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-lg px-2 py-1.5 text-starlight hover:bg-obsidian/60 hover:text-goldSoft"
              >
                {item.label}
              </Link>
            ))}
            {user && (
              <>
                <Link
                  href="/dashboard"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg bg-gold/15 px-2 py-2 font-semibold text-goldSoft"
                >
                  Open Dashboard
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-left text-xs text-mutedSlate hover:text-red-300"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Logout
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
