"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { apiFetch } from "@/lib/api";
import type { LanguageCode, User } from "@/lib/types";

interface LanguageContextValue {
  lang: LanguageCode;
  setLanguage: (next: LanguageCode) => Promise<void>;
  updating: boolean;
}

const LanguageContext = createContext<LanguageContextValue>({
  lang: "en",
  setLanguage: async () => {},
  updating: false,
});

const STORAGE_KEY = "astroai_lang";

export function LanguageProvider({
  initialLanguage = "en",
  isAuthenticated = false,
  children,
}: {
  initialLanguage?: LanguageCode;
  isAuthenticated?: boolean;
  children: ReactNode;
}) {
  const [lang, setLang] = useState<LanguageCode>(initialLanguage);
  const [updating, setUpdating] = useState(false);

  useEffect(() => {
    if (isAuthenticated) {
      setLang(initialLanguage);
      try {
        localStorage.setItem(STORAGE_KEY, initialLanguage);
      } catch {
        // Ignore storage errors in restricted contexts
      }
      return;
    }
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved === "hi" || saved === "en") {
        setLang(saved);
      }
    } catch {
      // Ignore storage errors
    }
  }, [initialLanguage, isAuthenticated]);

  const setLanguage = useCallback(
    async (next: LanguageCode) => {
      setLang(next);
      try {
        localStorage.setItem(STORAGE_KEY, next);
        document.cookie = `${STORAGE_KEY}=${next}; path=/; max-age=31536000; SameSite=Lax`;
      } catch {
        // Ignore storage errors
      }
      if (isAuthenticated) {
        setUpdating(true);
        try {
          await apiFetch<User>("/auth/me", {
            method: "PATCH",
            body: JSON.stringify({ preferred_language: next }),
          });
        } catch {
          // Non-fatal if session expired; UI state still reflects customer's click
        } finally {
          setUpdating(false);
        }
      }
    },
    [isAuthenticated]
  );

  return (
    <LanguageContext.Provider value={{ lang, setLanguage, updating }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage(): LanguageContextValue {
  return useContext(LanguageContext);
}
