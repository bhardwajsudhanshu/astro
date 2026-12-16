import type { Metadata } from "next";
import "./globals.css";
import { Footer } from "@/components/Footer";
import { Navbar } from "@/components/Navbar";
import { getServerSessionUser } from "@/lib/serverAuth";

export const metadata: Metadata = {
  title: {
    default: "AstroAI — Deterministic Vedic Kundli, AI Palmistry & Lo Shu Numerology",
    template: "%s | AstroAI",
  },
  description:
    "Precision Swiss Ephemeris Lahiri Kundli, Gemini Vision Palmistry, Lo Shu Grid Numerology, and bilingual Vedic AI Astrologer.",
  openGraph: {
    title: "AstroAI — Precision Vedic Jyotish, Palmistry & Numerology",
    description:
      "Generate your Sidereal Lahiri Kundli, scan your palm lines & 8 mounts, and explore your Lo Shu Grid.",
    type: "website",
  },
};

export default async function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const user = await getServerSessionUser();

  return (
    <html lang="en">
      <body className="flex min-h-screen flex-col bg-obsidian text-starlight antialiased">
        <Navbar user={user} />
        <main className="flex-1">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
