"use client";

import { useEffect, useMemo, useState } from "react";
import { Loader2, MapPin, Search } from "lucide-react";

import { resolveApiBaseUrl } from "@/lib/api";

export interface CityLocation {
  name: string;
  latitude: number;
  longitude: number;
  timezoneOffset: number;
  timezoneName: string;
  placeType?: string;
}

interface BackendLocationItem {
  name: string;
  place_type: string;
  latitude: number;
  longitude: number;
  timezone_offset: number;
  timezone_name: string;
}

const PRESET_CITIES: CityLocation[] = [
  { name: "New Delhi, Delhi, India", latitude: 28.6139, longitude: 77.209, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Mumbai, Maharashtra, India", latitude: 19.076, longitude: 72.8777, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Bengaluru, Karnataka, India", latitude: 12.9716, longitude: 77.5946, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Hyderabad, Telangana, India", latitude: 17.385, longitude: 78.4867, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Chennai, Tamil Nadu, India", latitude: 13.0827, longitude: 80.2707, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Kolkata, West Bengal, India", latitude: 22.5726, longitude: 88.3639, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Kanpur, Uttar Pradesh, India", latitude: 26.4499, longitude: 80.3319, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Lucknow, Uttar Pradesh, India", latitude: 26.8467, longitude: 80.9462, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Varanasi, Uttar Pradesh, India", latitude: 25.3176, longitude: 82.9739, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Jaipur, Rajasthan, India", latitude: 26.9124, longitude: 75.7873, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Patna, Bihar, India", latitude: 25.5941, longitude: 85.1376, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "Pune, Maharashtra, India", latitude: 18.5204, longitude: 73.8567, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata", placeType: "city" },
  { name: "London, UK", latitude: 51.5074, longitude: -0.1278, timezoneOffset: 0.0, timezoneName: "Europe/London", placeType: "city" },
  { name: "New York, USA", latitude: 40.7128, longitude: -74.006, timezoneOffset: -5.0, timezoneName: "America/New_York", placeType: "city" },
];

interface CityLocationPickerProps {
  value: string;
  onSelect: (city: CityLocation) => void;
  onManualChange?: (name: string) => void;
}

export function CityLocationPicker({
  value,
  onSelect,
  onManualChange,
}: CityLocationPickerProps) {
  const [open, setOpen] = useState(false);
  const [searching, setSearching] = useState(false);
  const [remoteResults, setRemoteResults] = useState<CityLocation[]>([]);
  const [selectedExact, setSelectedExact] = useState(false);

  useEffect(() => {
    const q = value.trim();
    if (!open || selectedExact || q.length < 2) {
      setRemoteResults([]);
      setSearching(false);
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(async () => {
      setSearching(true);
      try {
        const base = resolveApiBaseUrl();
        const resp = await fetch(
          `${base}/locations/search?q=${encodeURIComponent(q)}&limit=12`,
          { signal: controller.signal }
        );
        if (!resp.ok) {
          setRemoteResults([]);
          return;
        }
        const rows = (await resp.json()) as BackendLocationItem[];
        setRemoteResults(
          rows.map((r) => ({
            name: r.name,
            latitude: r.latitude,
            longitude: r.longitude,
            timezoneOffset: r.timezone_offset,
            timezoneName: r.timezone_name,
            placeType: r.place_type,
          }))
        );
      } catch {
        if (!controller.signal.aborted) {
          setRemoteResults([]);
        }
      } finally {
        if (!controller.signal.aborted) {
          setSearching(false);
        }
      }
    }, 280);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [value, open, selectedExact]);

  const localMatches = useMemo(() => {
    const q = value.trim().toLowerCase();
    if (!q) return PRESET_CITIES.slice(0, 8);
    return PRESET_CITIES.filter((c) => c.name.toLowerCase().includes(q)).slice(
      0,
      6
    );
  }, [value]);

  const displayedMatches = useMemo(() => {
    if (remoteResults.length > 0) {
      return remoteResults;
    }
    return localMatches;
  }, [remoteResults, localMatches]);

  return (
    <div className="relative">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-mutedSlate" />
        <input
          type="text"
          value={value}
          onFocus={() => {
            setOpen(true);
            setSelectedExact(false);
          }}
          onBlur={() => setTimeout(() => setOpen(false), 200)}
          onChange={(e) => {
            setSelectedExact(false);
            setOpen(true);
            onManualChange?.(e.target.value);
          }}
          placeholder="Search ANY village, town, PIN or city (e.g., Bithoor, Chauri Chaura, Patna, London)..."
          className="w-full rounded-xl border border-gold/25 bg-obsidian py-2 pl-9 pr-8 text-sm outline-none focus:border-gold"
        />
        {searching && (
          <Loader2 className="absolute right-3 top-2.5 h-4 w-4 animate-spin text-gold" />
        )}
      </div>

      {open && (searching || displayedMatches.length > 0) && (
        <ul className="absolute z-30 mt-1 max-h-64 w-full overflow-y-auto rounded-xl border border-gold/30 bg-indigoDeep py-1 shadow-2xl">
          {searching && remoteResults.length === 0 && (
            <li className="flex items-center gap-2 px-3 py-2 text-[11px] text-goldSoft">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Searching all villages, towns &amp; cities in India &amp; worldwide...
            </li>
          )}
          {displayedMatches.map((city, idx) => (
            <li key={`${city.name}-${city.latitude}-${idx}`}>
              <button
                type="button"
                onMouseDown={(e) => {
                  e.preventDefault();
                  setSelectedExact(true);
                  onSelect(city);
                  setOpen(false);
                }}
                className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs hover:bg-gold/15"
              >
                <span className="flex min-w-0 items-center gap-2 font-medium text-starlight">
                  <MapPin className="h-3.5 w-3.5 shrink-0 text-gold" />
                  <span className="truncate">{city.name}</span>
                </span>
                <span className="shrink-0 text-[10px] text-mutedSlate">
                  {city.latitude.toFixed(2)}, {city.longitude.toFixed(2)} • UTC
                  {city.timezoneOffset >= 0 ? "+" : ""}
                  {city.timezoneOffset}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
