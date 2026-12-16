import type { MetadataRoute } from "next";

import { ZODIAC_SIGNS } from "@/lib/horoscopeData";

export default function sitemap(): MetadataRoute.Sitemap {
  const baseUrl = process.env.NEXT_PUBLIC_SITE_URL ?? "https://astroai.app";
  const staticRoutes = [
    "",
    "/free-kundli",
    "/numerology-calculator",
    "/palmistry",
    "/daily-horoscope",
    "/pricing",
    "/about",
    "/privacy",
    "/terms",
  ];

  const entries: MetadataRoute.Sitemap = staticRoutes.map((route) => ({
    url: `${baseUrl}${route}`,
    lastModified: new Date(),
    changeFrequency: route === "/daily-horoscope" ? "daily" : "weekly",
    priority: route === "" ? 1.0 : 0.8,
  }));

  for (const sign of ZODIAC_SIGNS) {
    entries.push({
      url: `${baseUrl}/daily-horoscope/${sign.slug}`,
      lastModified: new Date(),
      changeFrequency: "daily",
      priority: 0.75,
    });
  }

  return entries;
}
