"use client";

import { useMemo, useState } from "react";
import { MapPin, Search } from "lucide-react";

export interface CityLocation {
  name: string;
  latitude: number;
  longitude: number;
  timezoneOffset: number;
  timezoneName: string;
}

const PRESET_CITIES: CityLocation[] = [
  { name: "New Delhi, India", latitude: 28.6139, longitude: 77.209, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Mumbai, India", latitude: 19.076, longitude: 72.8777, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Bengaluru, India", latitude: 12.9716, longitude: 77.5946, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Hyderabad, India", latitude: 17.385, longitude: 78.4867, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Chennai, India", latitude: 13.0827, longitude: 80.2707, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Kolkata, India", latitude: 22.5726, longitude: 88.3639, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Pune, India", latitude: 18.5204, longitude: 73.8567, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Ahmedabad, India", latitude: 23.0225, longitude: 72.5714, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Jaipur, India", latitude: 26.9124, longitude: 75.7873, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Lucknow, India", latitude: 26.8467, longitude: 80.9462, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Varanasi, India", latitude: 25.3176, longitude: 82.9739, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Chandigarh, India", latitude: 30.7333, longitude: 76.7794, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Kochi, India", latitude: 9.9312, longitude: 76.2673, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Indore, India", latitude: 22.7196, longitude: 75.8577, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Bhopal, India", latitude: 23.2599, longitude: 77.4126, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Patna, India", latitude: 25.5941, longitude: 85.1376, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Guwahati, India", latitude: 26.1445, longitude: 91.7362, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Ujjain, India", latitude: 23.1765, longitude: 75.7885, timezoneOffset: 5.5, timezoneName: "Asia/Kolkata" },
  { name: "Kathmandu, Nepal", latitude: 27.7172, longitude: 85.324, timezoneOffset: 5.75, timezoneName: "Asia/Kathmandu" },
  { name: "London, UK", latitude: 51.5074, longitude: -0.1278, timezoneOffset: 0.0, timezoneName: "Europe/London" },
  { name: "New York, USA", latitude: 40.7128, longitude: -74.006, timezoneOffset: -5.0, timezoneName: "America/New_York" },
  { name: "San Francisco, USA", latitude: 37.7749, longitude: -122.4194, timezoneOffset: -8.0, timezoneName: "America/Los_Angeles" },
  { name: "Chicago, USA", latitude: 41.8781, longitude: -87.6298, timezoneOffset: -6.0, timezoneName: "America/Chicago" },
  { name: "Toronto, Canada", latitude: 43.6532, longitude: -79.3832, timezoneOffset: -5.0, timezoneName: "America/Toronto" },
  { name: "Dubai, UAE", latitude: 25.2048, longitude: 55.2708, timezoneOffset: 4.0, timezoneName: "Asia/Dubai" },
  { name: "Singapore", latitude: 1.3521, longitude: 103.8198, timezoneOffset: 8.0, timezoneName: "Asia/Singapore" },
  { name: "Sydney, Australia", latitude: -33.8688, longitude: 151.2093, timezoneOffset: 10.0, timezoneName: "Australia/Sydney" },
  { name: "Tokyo, Japan", latitude: 35.6762, longitude: 139.6503, timezoneOffset: 9.0, timezoneName: "Asia/Tokyo" },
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

  const matches = useMemo(() => {
    const q = value.trim().toLowerCase();
    if (!q) return PRESET_CITIES.slice(0, 8);
    return PRESET_CITIES.filter((c) => c.name.toLowerCase().includes(q)).slice(
      0,
      8
    );
  }, [value]);

  return (
    <div className="relative">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-mutedSlate" />
        <input
          type="text"
          value={value}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 180)}
          onChange={(e) => {
            setOpen(true);
            onManualChange?.(e.target.value);
          }}
          placeholder="Search birth city (e.g., Delhi, Mumbai, London)..."
          className="w-full rounded-xl border border-gold/25 bg-obsidian py-2 pl-9 pr-3 text-sm outline-none focus:border-gold"
        />
      </div>

      {open && matches.length > 0 && (
        <ul className="absolute z-30 mt-1 max-h-56 w-full overflow-y-auto rounded-xl border border-gold/30 bg-indigoDeep py-1 shadow-2xl">
          {matches.map((city) => (
            <li key={city.name}>
              <button
                type="button"
                onMouseDown={(e) => {
                  e.preventDefault();
                  onSelect(city);
                  setOpen(false);
                }}
                className="flex w-full items-center justify-between px-3 py-2 text-left text-xs hover:bg-gold/15"
              >
                <span className="flex items-center gap-2 font-medium text-starlight">
                  <MapPin className="h-3.5 w-3.5 text-gold" />
                  {city.name}
                </span>
                <span className="text-[11px] text-mutedSlate">
                  UTC{city.timezoneOffset >= 0 ? "+" : ""}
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
