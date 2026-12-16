import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  const baseUrl = process.env.NEXT_PUBLIC_SITE_URL ?? "https://astroai.app";
  return {
    rules: [
      {
        userAgent: "*",
        allow: ["/", "/free-kundli", "/numerology-calculator", "/palmistry", "/daily-horoscope", "/pricing"],
        disallow: ["/dashboard", "/login"],
      },
    ],
    sitemap: `${baseUrl}/sitemap.xml`,
  };
}
