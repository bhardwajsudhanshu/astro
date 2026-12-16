import { cookies } from "next/headers";

import { API_BASE_URL } from "./api";
import type { User } from "./types";

/**
 * Server-only helper for Next.js SSR pages/layouts to verify HttpOnly JWT session.
 */
export async function getServerSessionUser(): Promise<User | null> {
  const cookieStore = cookies();
  const cookieHeader = cookieStore
    .getAll()
    .map((c) => `${c.name}=${c.value}`)
    .join("; ");

  if (!cookieHeader) return null;

  try {
    const resp = await fetch(`${API_BASE_URL}/auth/me`, {
      headers: { Cookie: cookieHeader },
      cache: "no-store",
    });
    if (!resp.ok) return null;
    return (await resp.json()) as User;
  } catch {
    return null;
  }
}
