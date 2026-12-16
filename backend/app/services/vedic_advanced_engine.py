"""Deterministic Advanced Vedic, KP, Ashtakvarga, Dasha, Dosha & Remedial Engine."""

from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta, timezone
from typing import Final

import swisseph as swe

from app.models import GenderType
from app.schemas import (
    AshtakvargaData,
    AvakahadaDetails,
    BhinnashtakvargaTable,
    CharaDashaPeriod,
    ChartData,
    HousePlacement,
    ComprehensiveKundliExtras,
    CurrentUndergoingDasha,
    DashaSubPeriod,
    DashaTimeline,
    DivisionalChartData,
    FriendshipMatrices,
    GemstoneCard,
    GhatChakraDetails,
    HouseCuspSandhiItem,
    KaalsarpDoshaReport,
    KPHouseCusp,
    KPPlanetPosition,
    KPSystemData,
    KundliNumerologySummary,
    ManglikDoshaReport,
    PanchangDetails,
    PitraDoshaReport,
    PlanetFavorabilityCard,
    PlanetPosition,
    RudrakshaRecommendation,
    SadeSatiPhaseEvent,
    SadeSatiReport,
    VarshaphalYear,
    YoginiDashaPeriod,
)
from app.services.numerology_engine import NumerologyEngine

RASHI_NAMES: Final[tuple[str, ...]] = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)

RASHI_LORDS: Final[dict[int, str]] = {
    1: "Mars",
    2: "Venus",
    3: "Mercury",
    4: "Moon",
    5: "Sun",
    6: "Mercury",
    7: "Venus",
    8: "Mars",
    9: "Jupiter",
    10: "Saturn",
    11: "Saturn",
    12: "Jupiter",
}

PLANET_CODES: Final[dict[str, str]] = {
    "Sun": "Su",
    "Moon": "Mo",
    "Mars": "Ma",
    "Mercury": "Me",
    "Jupiter": "Ju",
    "Venus": "Ve",
    "Saturn": "Sa",
    "Rahu": "Ra",
    "Ketu": "Ke",
    "Ascendant": "As",
}

SEVEN_PLANETS: Final[tuple[str, ...]] = (
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
)

NINE_PLANETS: Final[tuple[str, ...]] = SEVEN_PLANETS + ("Rahu", "Ketu")

NAKSHATRAS: Final[tuple[tuple[str, str], ...]] = (
    ("Ashwini", "Ketu"),
    ("Bharani", "Venus"),
    ("Krittika", "Sun"),
    ("Rohini", "Moon"),
    ("Mrigashira", "Mars"),
    ("Ardra", "Rahu"),
    ("Punarvasu", "Jupiter"),
    ("Pushya", "Saturn"),
    ("Ashlesha", "Mercury"),
    ("Magha", "Ketu"),
    ("Purva Phalguni", "Venus"),
    ("Uttara Phalguni", "Sun"),
    ("Hasta", "Moon"),
    ("Chitra", "Mars"),
    ("Swati", "Rahu"),
    ("Vishakha", "Jupiter"),
    ("Anuradha", "Saturn"),
    ("Jyeshtha", "Mercury"),
    ("Mula", "Ketu"),
    ("Purva Ashadha", "Venus"),
    ("Uttara Ashadha", "Sun"),
    ("Shravana", "Moon"),
    ("Dhanishta", "Mars"),
    ("Shatabhisha", "Rahu"),
    ("Purva Bhadrapada", "Jupiter"),
    ("Uttara Bhadrapada", "Saturn"),
    ("Revati", "Mercury"),
)

# Standard Parashari Vimshottari cycle starting from Ketu (120 years total)
VIMSHOTTARI_CYCLE: Final[tuple[tuple[str, float], ...]] = (
    ("Ketu", 7.0),
    ("Venus", 20.0),
    ("Sun", 6.0),
    ("Moon", 10.0),
    ("Mars", 7.0),
    ("Rahu", 18.0),
    ("Jupiter", 16.0),
    ("Saturn", 19.0),
    ("Mercury", 17.0),
)
VIMSHOTTARI_YEARS: Final[dict[str, float]] = dict(VIMSHOTTARI_CYCLE)
VIMSHOTTARI_NAMES: Final[tuple[str, ...]] = tuple(p for p, _ in VIMSHOTTARI_CYCLE)

# Panchang constants
SHUKLA_TITHIS: Final[tuple[str, ...]] = (
    "Shukla Pratipada", "Shukla Dwitiya", "Shukla Tritiya", "Shukla Chaturthi", "Shukla Panchami",
    "Shukla Shashthi", "Shukla Saptami", "Shukla Ashtami", "Shukla Navami", "Shukla Dashami",
    "Shukla Ekadashi", "Shukla Dwadashi", "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
)
KRISHNA_TITHIS: Final[tuple[str, ...]] = (
    "Krishna Pratipada", "Krishna Dwitiya", "Krishna Tritiya", "Krishna Chaturthi", "Krishna Panchami",
    "Krishna Shashthi", "Krishna Saptami", "Krishna Ashtami", "Krishna Navami", "Krishna Dashami",
    "Krishna Ekadashi", "Krishna Dwadashi", "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya",
)
NITYA_YOGAS: Final[tuple[str, ...]] = (
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma", "Dhriti",
    "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshan", "Vajra", "Siddhi", "Vyatipata",
    "Variyan", "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti",
)
MOVABLE_KARANAS: Final[tuple[str, ...]] = (
    "Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti",
)
HINDU_MONTHS_SOLAR: Final[tuple[str, ...]] = (
    "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada",
    "Ashwin", "Kartik", "Margashirsha", "Pausha", "Magha", "Phalguna",
)
VAARA_NAMES: Final[tuple[str, ...]] = (
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
)

# Avakahada Chakra mappings
YONI_BY_NAKSHATRA: Final[tuple[str, ...]] = (
    "Ashwa", "Gaja", "Mesha", "Sarpa", "Sarpa", "Shwaan", "Marjar", "Mesha", "Marjar",
    "Mushaka", "Mushaka", "Gau", "Mahisha", "Vyaghra", "Mahisha", "Vyaghra", "Mriga", "Mriga",
    "Shwaan", "Vanara", "Nakul", "Vanara", "Simha", "Ashwa", "Simha", "Gau", "Gaja",
)
GANA_BY_NAKSHATRA: Final[tuple[str, ...]] = (
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya", "Deva", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Deva", "Rakshasa", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya", "Deva",
)
NADI_BY_NAKSHATRA: Final[tuple[str, ...]] = (
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya",
    "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya",
)
PADA_SYLLABLES_108: Final[tuple[str, ...]] = (
    "Chu", "Che", "Cho", "La",       # Ashwini
    "Li", "Lu", "Le", "Lo",          # Bharani
    "A", "I", "U", "E",              # Krittika
    "O", "Va", "Vi", "Vu",           # Rohini
    "Ve", "Vo", "Ka", "Ki",          # Mrigashira
    "Ku", "Gha", "Ng", "Chha",       # Ardra
    "Ke", "Ko", "Ha", "Hi",          # Punarvasu
    "Hu", "He", "Ho", "Da",          # Pushya
    "Di", "Du", "De", "Do",          # Ashlesha
    "Ma", "Mi", "Mu", "Me",          # Magha
    "Mo", "Ta", "Ti", "Tu",          # Purva Phalguni
    "Te", "To", "Pa", "Pi",          # Uttara Phalguni
    "Pu", "Sha", "Na", "Tha",        # Hasta
    "Pe", "Po", "Ra", "Ri",          # Chitra
    "Ru", "Re", "Ro", "Ta",          # Swati
    "Ti", "Tu", "Te", "To",          # Vishakha
    "Na", "Ni", "Nu", "Ne",          # Anuradha
    "No", "Ya", "Yi", "Yu",          # Jyeshtha
    "Ye", "Yo", "Bha", "Bhee",       # Mula
    "Bhu", "Dha", "Pha", "Dha",      # Purva Ashadha
    "Bhe", "Bho", "Ja", "Ji",        # Uttara Ashadha
    "Khi", "Khu", "Khe", "Kho",      # Shravana
    "Ga", "Gi", "Gu", "Ge",          # Dhanishta
    "Go", "Sa", "Si", "Su",          # Shatabhisha
    "Se", "So", "Da", "Di",          # Purva Bhadrapada
    "Du", "Tha", "Jha", "Da",        # Uttara Bhadrapada
    "De", "Do", "Cha", "Chi",        # Revati
)

# Classical Ghat Chakra lookup by Moon Rashi (1..12)
GHAT_CHAKRA_TABLE: Final[dict[int, dict[str, str]]] = {
    1: {"month": "Kartik", "tithi": "1,6,11", "day": "Sunday", "nakshatra": "Magha", "yog": "Vishkambha", "karan": "Bava", "prahar": "1"},
    2: {"month": "Margashirsha", "tithi": "5,10,15", "day": "Saturday", "nakshatra": "Hasta", "yog": "Atiganda", "karan": "Taitila", "prahar": "4"},
    3: {"month": "Ashadha", "tithi": "2,7,12", "day": "Monday", "nakshatra": "Swati", "yog": "Shula", "karan": "Garaja", "prahar": "2"},
    4: {"month": "Pausha", "tithi": "2,7,12", "day": "Wednesday", "nakshatra": "Anuradha", "yog": "Dhriti", "karan": "Vanija", "prahar": "3"},
    5: {"month": "Jyeshtha", "tithi": "3,8,13", "day": "Saturday", "nakshatra": "Mula", "yog": "Ganda", "karan": "Vishti", "prahar": "1"},
    6: {"month": "Bhadrapada", "tithi": "5,10,15", "day": "Saturday", "nakshatra": "Shravana", "yog": "Vriddhi", "karan": "Kaulava", "prahar": "1"},
    7: {"month": "Magha", "tithi": "4,9,14", "day": "Thursday", "nakshatra": "Shatabhisha", "yog": "Vyaghata", "karan": "Balava", "prahar": "4"},
    8: {"month": "Ashwin", "tithi": "1,6,11", "day": "Friday", "nakshatra": "Revati", "yog": "Harshan", "karan": "Kinstughna", "prahar": "2"},
    9: {"month": "Shraavan", "tithi": "3,8,13", "day": "Venus", "nakshatra": "Bharani", "yog": "Vajra", "karan": "Taitila", "prahar": "1"},
    10: {"month": "Vaishakha", "tithi": "4,9,14", "day": "Tuesday", "nakshatra": "Rohini", "yog": "Vyatipata", "karan": "Gara", "prahar": "4"},
    11: {"month": "Chaitra", "tithi": "3,8,13", "day": "Thursday", "nakshatra": "Ardra", "yog": "Parigha", "karan": "Bava", "prahar": "3"},
    12: {"month": "Phalguna", "tithi": "5,10,15", "day": "Friday", "nakshatra": "Ashlesha", "yog": "Vaidhriti", "karan": "Kaulava", "prahar": "4"},
}

# Naisargika (Permanent) Friendship per BPHS
NAISARGIKA_FRIENDS: Final[dict[str, set[str]]] = {
    "Sun": {"Moon", "Mars", "Jupiter"},
    "Moon": {"Sun", "Mercury"},
    "Mars": {"Sun", "Moon", "Jupiter"},
    "Mercury": {"Sun", "Venus"},
    "Jupiter": {"Sun", "Moon", "Mars"},
    "Venus": {"Mercury", "Saturn"},
    "Saturn": {"Mercury", "Venus"},
}
NAISARGIKA_ENEMIES: Final[dict[str, set[str]]] = {
    "Sun": {"Venus", "Saturn"},
    "Moon": set(),
    "Mars": {"Mercury"},
    "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus"},
    "Venus": {"Sun", "Moon"},
    "Saturn": {"Sun", "Moon", "Mars"},
}

# Parashari Prastarashtakvarga benefic house offsets (1-based relative house from contributor)
# Verified sums: Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52, Saturn 39 -> SAV Total = 337!
ASHTAKVARGA_BINDUS: Final[dict[str, dict[str, tuple[int, ...]]]] = {
    "Sun": {
        "Sun": (1, 2, 4, 7, 8, 9, 10, 11),
        "Moon": (3, 6, 10, 11),
        "Mars": (1, 2, 4, 7, 8, 9, 10, 11),
        "Mercury": (3, 5, 6, 9, 10, 11, 12),
        "Jupiter": (5, 6, 9, 11),
        "Venus": (6, 7, 12),
        "Saturn": (1, 2, 4, 7, 8, 9, 10, 11),
        "Ascendant": (3, 4, 6, 10, 11, 12),
    },
    "Moon": {
        "Sun": (3, 6, 7, 8, 10, 11),
        "Moon": (1, 3, 6, 7, 10, 11),
        "Mars": (2, 3, 5, 6, 9, 10, 11),
        "Mercury": (1, 3, 4, 5, 7, 8, 10, 11),
        "Jupiter": (1, 4, 7, 8, 10, 11, 12),
        "Venus": (3, 4, 5, 7, 9, 10, 11),
        "Saturn": (3, 5, 6, 11),
        "Ascendant": (3, 6, 10, 11),
    },
    "Mars": {
        "Sun": (3, 5, 6, 10, 11),
        "Moon": (3, 6, 11),
        "Mars": (1, 2, 4, 7, 8, 10, 11),
        "Mercury": (3, 5, 6, 11),
        "Jupiter": (6, 10, 11, 12),
        "Venus": (6, 8, 11, 12),
        "Saturn": (1, 4, 7, 8, 9, 10, 11),
        "Ascendant": (1, 3, 6, 10, 11),
    },
    "Mercury": {
        "Sun": (5, 6, 9, 11, 12),
        "Moon": (2, 4, 6, 8, 10, 11),
        "Mars": (1, 2, 4, 7, 8, 9, 10, 11),
        "Mercury": (1, 3, 5, 6, 9, 10, 11, 12),
        "Jupiter": (6, 8, 11, 12),
        "Venus": (1, 2, 3, 4, 5, 8, 9, 11),
        "Saturn": (1, 2, 4, 7, 8, 9, 10, 11),
        "Ascendant": (1, 2, 4, 6, 8, 10, 11),
    },
    "Jupiter": {
        "Sun": (1, 2, 3, 4, 7, 8, 9, 10, 11),
        "Moon": (2, 5, 7, 9, 11),
        "Mars": (1, 2, 4, 7, 8, 10, 11),
        "Mercury": (1, 2, 4, 5, 6, 9, 10, 11),
        "Jupiter": (1, 2, 3, 4, 7, 8, 10, 11),
        "Venus": (2, 5, 6, 9, 10, 11),
        "Saturn": (3, 5, 6, 12),
        "Ascendant": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    },
    "Venus": {
        "Sun": (8, 11, 12),
        "Moon": (1, 2, 3, 4, 5, 8, 9, 11, 12),
        "Mars": (3, 5, 6, 9, 11, 12),
        "Mercury": (3, 5, 6, 9, 11),
        "Jupiter": (5, 8, 9, 10, 11),
        "Venus": (1, 2, 3, 4, 5, 8, 9, 10, 11),
        "Saturn": (3, 4, 5, 8, 9, 10, 11),
        "Ascendant": (1, 2, 3, 4, 5, 8, 9, 11),
    },
    "Saturn": {
        "Sun": (1, 2, 4, 7, 8, 10, 11),
        "Moon": (3, 6, 11),
        "Mars": (3, 5, 6, 10, 11, 12),
        "Mercury": (6, 8, 9, 10, 11, 12),
        "Jupiter": (5, 6, 11, 12),
        "Venus": (6, 11, 12),
        "Saturn": (3, 5, 6, 11),
        "Ascendant": (1, 3, 4, 6, 10, 11),
    },
    "Ascendant": {
        "Sun": (3, 4, 6, 10, 11, 12),
        "Moon": (3, 6, 10, 11, 12),
        "Mars": (1, 3, 6, 10, 11),
        "Mercury": (1, 2, 4, 6, 8, 10, 11),
        "Jupiter": (1, 2, 4, 5, 6, 7, 9, 10, 11),
        "Venus": (1, 2, 3, 4, 5, 8, 9),
        "Saturn": (1, 3, 4, 6, 10, 11),
        "Ascendant": (3, 6, 10, 11),
    },
}

ASHTAKVARGA_SIGNIFICANCES: Final[dict[str, str]] = {
    "Sun": "Father, Personal Influence, Royal Favours, Vitality & Authority",
    "Moon": "Mother, Mind, Emotions, Intelligence & Mental Peace",
    "Mars": "Siblings, Landed Property, Courage, Disputes & Accidence",
    "Mercury": "Relatives, Speech, Power of Discrimination & Education",
    "Jupiter": "Children, Honour, Religious Deeds, Learning & Fortune",
    "Venus": "Spouse, Marriage, Conveyances, Comforts & Jewellery",
    "Saturn": "Employees, Livelihood, Longevity, Sorrow & Endurance",
    "Ascendant": "Health, Body, Overall Strength & Self-Effort",
}

YOGINI_ORDER: Final[tuple[tuple[str, str, int], ...]] = (
    ("Mangala", "Moon", 1),
    ("Pingala", "Sun", 2),
    ("Dhanya", "Jupiter", 3),
    ("Bhramari", "Mars", 4),
    ("Bhadrika", "Mercury", 5),
    ("Ulka", "Saturn", 6),
    ("Siddha", "Venus", 7),
    ("Sankata", "Rahu", 8),
)

KAALSARP_TYPES: Final[dict[int, str]] = {
    1: "Anant",
    2: "Kulik",
    3: "Vasuki",
    4: "Shankhpal",
    5: "Padma",
    6: "Mahapadma",
    7: "Takshak",
    8: "Karkotak",
    9: "Shankhchoor",
    10: "Ghatak",
    11: "Vishdhar",
    12: "Sheshnaag",
}

GEMSTONE_LIBRARY: Final[dict[str, dict[str, str]]] = {
    "Sun": {
        "stone": "Ruby (Manikya)",
        "substitutes": "Red Garnet, Red Spinel, Star Ruby, Red Tourmaline",
        "finger": "Ring finger",
        "weight": "3 - 4.25 Carat",
        "day": "Sunday",
        "deity": "Sun (Surya)",
        "metal": "Gold or Copper",
        "description": "Ruby is the gemstone ruled by the Sun. Wearing a natural, unblemished Ruby enhances vitality, authority, willpower, leadership, wealth, and social standing.",
        "time": "Sunday morning within 1 hour after sunrise during Shukla Paksha.",
        "mantra": "|| Om Hram Hreem Hraum Sah Suryaya Namah || (108 times)",
        "rituals": "Immerse the ring in unboiled milk or Ganga jal before energizing with incense, flowers, and mantra japa.",
        "caution": "Avoid wearing Ruby alongside Diamond, Blue Sapphire, Hessonite (Gomedh), or Cat's Eye without expert guidance.",
    },
    "Moon": {
        "stone": "Natural Pearl (Moti)",
        "substitutes": "Moonstone, White Agate, South Sea Pearl",
        "finger": "Little finger",
        "weight": "4 - 6.25 Carat",
        "day": "Monday",
        "deity": "Moon (Chandra)",
        "metal": "Silver",
        "description": "Pearl pacifies emotional turbulence, strengthens memory, brings peace of mind, nurtures maternal bonds, and supports domestic harmony.",
        "time": "Monday morning or evening during Shukla Paksha.",
        "mantra": "|| Om Shram Shreem Shraum Sah Chandramase Namah || (108 times)",
        "rituals": "Cleanse in raw cow milk and Ganga water, offer white flowers, and wear on the little finger.",
        "caution": "Avoid wearing alongside Emerald, Diamond, Hessonite, or Cat's Eye unless specifically indicated.",
    },
    "Mars": {
        "stone": "Red Coral (Moonga)",
        "substitutes": "Red Agate, Carnelian, Red Jasper",
        "finger": "Ring or Index finger",
        "weight": "6 - 10.25 Carat",
        "day": "Tuesday",
        "deity": "Mars (Mangal / Kartikeya)",
        "metal": "Gold mixed with Copper",
        "description": "Red Coral strengthens courage, determination, property gains, physical energy, and overcomes hidden enemies, debts, and lethargy.",
        "time": "Tuesday morning 1 hour after sunrise during the bright half (Shukla Paksha) of the lunar month.",
        "mantra": "|| Om Kram Kreem Kraum Sah Bhaumaya Namah || (108 times)",
        "rituals": "Keep immersed in unboiled milk and Ganga jal prior to wearing; ensure the bottom of the stone touches skin.",
        "caution": "Do not combine Red Coral with Emerald, Diamond, Blue Sapphire, Gomedha, or Cat's Eye.",
    },
    "Mercury": {
        "stone": "Emerald (Panna)",
        "substitutes": "Peridot, Green Onyx, Green Tourmaline, Jade",
        "finger": "Little finger",
        "weight": "3 - 5.25 Carat",
        "day": "Wednesday",
        "deity": "Mercury (Budha)",
        "metal": "Gold",
        "description": "Emerald sharpens intellect, eloquence, business acumen, analytical judgment, academic mastery, and nervous-system steadiness.",
        "time": "Wednesday morning within 2 hours of sunrise during Shukla Paksha.",
        "mantra": "|| Om Bram Breem Braum Sah Budhaya Namah || (108 times)",
        "rituals": "Cleanse in Ganga water and tulsi leaves, worship Lord Vishnu/Budha, and wear on the little finger of the right hand.",
        "caution": "Avoid combining Emerald with Red Coral or Pearl unless balanced in the natal chart.",
    },
    "Jupiter": {
        "stone": "Yellow Sapphire (Pukhraj)",
        "substitutes": "Yellow Topaz, Citrine, Yellow Zircon, Yellow Tourmaline",
        "finger": "Index finger",
        "weight": "4 - 5.25 Carat",
        "day": "Thursday",
        "deity": "Jupiter (Brihaspati)",
        "metal": "Gold",
        "description": "Yellow Sapphire is ruled by Jupiter. It brings higher wisdom, dharmic fortune, marriage harmony, progeny blessings, wealth, and respected status.",
        "time": "Thursday morning during Shukla Paksha.",
        "mantra": "|| Om Gram Greem Graum Sah Gurave Namah || (108 times)",
        "rituals": "Immerse in unboiled milk and Ganga water before worship with yellow flowers and mantra recitation.",
        "caution": "Avoid wearing Yellow Sapphire with Diamond, Blue Sapphire, Gomedha, or Cat's Eye unless specifically prescribed.",
    },
    "Venus": {
        "stone": "Diamond / White Sapphire (Heera)",
        "substitutes": "White Zircon, Opal, White Topaz, Quartz Crystal",
        "finger": "Middle or Little finger",
        "weight": "0.5 - 1.5 Carat (Diamond) / 4 - 6 Carat (White Sapphire)",
        "day": "Friday",
        "deity": "Venus (Shukra)",
        "metal": "Platinum, White Gold or Silver",
        "description": "Diamond/White Sapphire amplifies creative charisma, marital bliss, artistic success, refined comforts, and financial prosperity.",
        "time": "Friday morning after sunrise during Shukla Paksha.",
        "mantra": "|| Om Dram Dreem Draum Sah Shukraya Namah || (108 times)",
        "rituals": "Purify with rose water, milk, and white flowers while meditating on Goddess Lakshmi and Shukracharya.",
        "caution": "Do not wear with Ruby, Pearl, Red Coral, or Yellow Sapphire without chart verification.",
    },
    "Saturn": {
        "stone": "Blue Sapphire (Neelam)",
        "substitutes": "Amethyst, Blue Spinel, Iolite (Neeli)",
        "finger": "Middle finger",
        "weight": "4 - 6.25 Carat",
        "day": "Saturday",
        "deity": "Saturn (Shani)",
        "metal": "Panchdhatu, Iron or Silver",
        "description": "Blue Sapphire confers disciplined focus, administrative stability, protection against chronic delays, and rapid karmic clarity when Saturn is auspicious.",
        "time": "Saturday evening or morning after 3-day trial under the pillow/arm.",
        "mantra": "|| Om Pram Preem Praum Sah Shanaischaraya Namah || (108 times)",
        "rituals": "Always trial Blue Sapphire before permanent setting; bathe in sesame oil water / Ganga jal and recite Shani mantra.",
        "caution": "Must never be worn alongside Ruby, Pearl, or Red Coral.",
    },
}

DIVISIONAL_META: Final[tuple[tuple[str, str, str], ...]] = (
    ("D1", "Lagna Chart (Rashi)", "Physical body, overall destiny, and planetary placements."),
    ("D2", "Hora Chart", "Wealth, financial accumulation, and resources."),
    ("D3", "Drekkana Chart", "Siblings, courage, initiative, and short journeys."),
    ("D4", "Chaturthamsa Chart", "Fixed assets, home, land, vehicles, and contentment."),
    ("D5", "Panchamamsa Chart", "Power, spiritual merit, authority, and followers."),
    ("D7", "Saptamsa Chart", "Children, progeny, creativity, and lineage."),
    ("D8", "Ashtamamsa Chart", "Longevity, sudden gains/losses, and transformative events."),
    ("D9", "Navamsa Chart", "Marriage, spouse, dharma, and inner strength of planets."),
    ("D10", "Dashamsa Chart", "Career, profession, status, fame, and public honor."),
    ("D12", "Dwadashamsa Chart", "Parents, ancestral lineage, and hereditary traits."),
    ("D16", "Shodashamsa Chart", "Vehicles, conveyances, luxuries, and accident protection."),
    ("D20", "Vimshamsa Chart", "Spiritual progress, upasana, and devotional depth."),
    ("D24", "Chaturvimshamsa Chart", "Higher education, academic degrees, and knowledge."),
    ("D27", "Bhamsha / Saptavimshamsa", "Physical stamina, innate strengths, and weaknesses."),
    ("D30", "Trimshamsa Chart", "Misfortunes, hidden obstacles, and disease vulnerabilities."),
    ("D40", "Khavedamsha Chart", "Auspicious/inauspicious karmic balance from maternal lineage."),
    ("D45", "Akshavedamsha Chart", "General character, moral conduct, and paternal legacy."),
    ("D60", "Shashtiamsha Chart", "Subtlest past-life karma and root destiny verification."),
)

RADICAL_INFO: Final[dict[int, dict[str, object]]] = {
    1: {
        "ruler": "Sun", "friendly": [1, 2, 3, 9], "neutral": [4, 5, 7], "evil": [6, 8],
        "days": ["Sunday", "Monday"], "stone": "Ruby", "substone": "Red Garnet, Star Ruby",
        "god": "Lord Surya / Lord Rama", "metal": "Gold", "color": "Orange / Saffron / Gold",
        "mantra": "|| Om Ghrini Suryaya Namah ||", "vastu": "East",
    },
    2: {
        "ruler": "Moon", "friendly": [1, 2, 3, 5], "neutral": [6, 7, 8], "evil": [4, 9],
        "days": ["Monday", "Sunday"], "stone": "Pearl", "substone": "Moonstone, White Agate",
        "god": "Lord Shiva", "metal": "Silver", "color": "White / Cream / Silver",
        "mantra": "|| Om Som Somaya Namah ||", "vastu": "North-West",
    },
    3: {
        "ruler": "Jupiter", "friendly": [1, 2, 3, 9], "neutral": [4, 7, 8], "evil": [5, 6],
        "days": ["Thursday", "Tuesday"], "stone": "Yellow Sapphire", "substone": "Yellow Topaz, Citrine",
        "god": "Lord Vishnu / Dattatreya", "metal": "Gold", "color": "Yellow / Saffron",
        "mantra": "|| Om Brim Brihaspataye Namah ||", "vastu": "North-East",
    },
    4: {
        "ruler": "Rahu", "friendly": [1, 5, 6, 7], "neutral": [2, 3], "evil": [4, 8, 9],
        "days": ["Saturday", "Sunday", "Monday"], "stone": "Hessonite (Gomedh)", "substone": "Spessartite Garnet",
        "god": "Goddess Durga / Ganesha", "metal": "Panchdhatu / Silver", "color": "Smoky Blue / Grey",
        "mantra": "|| Om Ram Rahave Namah ||", "vastu": "South-West",
    },
    5: {
        "ruler": "Mercury", "friendly": [1, 4, 5, 6], "neutral": [3, 7, 8, 9], "evil": [2],
        "days": ["Wednesday", "Friday"], "stone": "Emerald", "substone": "Peridot, Green Tourmaline",
        "god": "Lord Vishnu / Ganesha", "metal": "Gold / Bronze", "color": "Green / Turquoise",
        "mantra": "|| Om Bum Budhaya Namah ||", "vastu": "North",
    },
    6: {
        "ruler": "Venus", "friendly": [4, 5, 6, 8], "neutral": [7, 9], "evil": [1, 2, 3],
        "days": ["Friday", "Wednesday"], "stone": "Diamond / Opal", "substone": "White Zircon, Quartz",
        "god": "Goddess Lakshmi", "metal": "Silver / Platinum", "color": "White / Pastel Pink",
        "mantra": "|| Om Shum Shukraya Namah ||", "vastu": "South-East",
    },
    7: {
        "ruler": "Ketu", "friendly": [2, 6, 7], "neutral": [1, 3, 4, 5], "evil": [8, 9],
        "days": ["Monday", "Thursday"], "stone": "Cat's Eye (Lehsunia)", "substone": "Tiger Eye",
        "god": "Lord Ganesha / Matsya Avatara", "metal": "Silver / Gold", "color": "Light Green / White",
        "mantra": "|| Om Kem Ketave Namah ||", "vastu": "North-East",
    },
    8: {
        "ruler": "Saturn", "friendly": [2, 1, 4], "neutral": [3, 7, 9], "evil": [3, 6],
        "days": ["Sunday", "Monday", "Saturday"], "stone": "Blue Sapphire", "substone": "Amethyst, Blue Tourmaline",
        "god": "Bhairav / Hanuman / Shani", "metal": "Iron", "color": "Black / Dark Blue",
        "mantra": "|| Om Shang Shanaishcharay Namah ||", "vastu": "West",
    },
    9: {
        "ruler": "Mars", "friendly": [1, 2, 3, 9], "neutral": [4, 6, 7], "evil": [5, 8],
        "days": ["Tuesday", "Thursday"], "stone": "Red Coral", "substone": "Carnelian, Red Agate",
        "god": "Lord Hanuman", "metal": "Copper / Gold", "color": "Crimson / Red",
        "mantra": "|| Om Ang Angarakaya Namah ||", "vastu": "South",
    },
}


def format_dms(deg: float, pad_deg: int = 2) -> str:
    """Format decimal degree as DD:MM:SS string."""
    total_sec = int(round((deg % 360.0) * 3600))
    d = total_sec // 3600
    rem = total_sec % 3600
    m = rem // 60
    s = rem % 60
    return f"{d:0{pad_deg}d}:{m:02d}:{s:02d}"


def format_hms_from_jd(jd_ut: float, tz_offset: float) -> str:
    """Convert UT Julian Day into local H:MM:SS string."""
    year, month, day, ut_hour = swe.revjul(jd_ut, 1)
    dt_utc = datetime(year, month, day, tzinfo=timezone.utc) + timedelta(hours=ut_hour)
    dt_local = dt_utc + timedelta(hours=tz_offset)
    return f"{dt_local.hour}:{dt_local.minute:02d}:{dt_local.second:02d}"


def _revjul_local(jd_ut: float, tz_offset: float) -> datetime:
    """Convert Julian Day UT into local datetime cleanly."""
    y, m, d, hour = swe.revjul(jd_ut, 1)
    dt_utc = datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=hour)
    return (dt_utc + timedelta(hours=tz_offset)).replace(tzinfo=None)


def _format_ddmmyyyy_hhmm(dt: datetime) -> str:
    return dt.strftime("%d-%m-%Y %H:%M")


def _sub_sub_lord_from_longitude(sid_lon: float) -> tuple[str, int, str, str, str]:
    """Return (nakshatra_name, pada, star_lord, sub_lord, sub_sub_lord) for any longitude."""
    lon = sid_lon % 360.0
    nak_span = 360.0 / 27.0  # 13.333333... deg
    nak_idx = int(lon // nak_span) % 27
    nak_name, star_lord = NAKSHATRAS[nak_idx]
    deg_in_nak = lon - (nak_idx * nak_span)
    pada = int(deg_in_nak // (nak_span / 4.0)) + 1

    # Sub-Lord division inside Nakshatra ordered starting from star_lord
    start_idx = VIMSHOTTARI_NAMES.index(star_lord)
    ordered = VIMSHOTTARI_CYCLE[start_idx:] + VIMSHOTTARI_CYCLE[:start_idx]

    sub_lord = star_lord
    sub_start = 0.0
    sub_span = 0.0
    acc = 0.0
    for lord_name, years in ordered:
        span = nak_span * (years / 120.0)
        if deg_in_nak <= acc + span + 1e-12:
            sub_lord = lord_name
            sub_start = acc
            sub_span = span
            break
        acc += span

    # Sub-Sub-Lord division inside Sub-Lord ordered starting from sub_lord
    deg_in_sub = max(0.0, deg_in_nak - sub_start)
    ss_start_idx = VIMSHOTTARI_NAMES.index(sub_lord)
    ss_ordered = VIMSHOTTARI_CYCLE[ss_start_idx:] + VIMSHOTTARI_CYCLE[:ss_start_idx]
    sub_sub_lord = sub_lord
    acc_ss = 0.0
    for lord_name, years in ss_ordered:
        ss_span = sub_span * (years / 120.0)
        if deg_in_sub <= acc_ss + ss_span + 1e-12:
            sub_sub_lord = lord_name
            break
        acc_ss += ss_span

    return nak_name, min(4, max(1, pada)), star_lord, sub_lord, sub_sub_lord


def _build_chart_from_signs(
    chart_name: str,
    asc_sign: int,
    planet_signs: dict[str, int],
    planet_retro: dict[str, bool],
) -> ChartData:
    houses: list[HousePlacement] = []
    for h in range(1, 13):
        sign_num = ((asc_sign - 1 + (h - 1)) % 12) + 1
        occupants = [
            f"{PLANET_CODES.get(p, p[:2])}{'(R)' if planet_retro.get(p) else ''}"
            for p, s in planet_signs.items()
            if s == sign_num
        ]
        houses.append(
            HousePlacement(
                house_number=h,
                sign_index=sign_num,
                sign_name=RASHI_NAMES[sign_num - 1],
                sign_lord=RASHI_LORDS[sign_num],
                cusp_longitude=float((sign_num - 1) * 30.0),
                planets_in_house=occupants,
            )
        )
    return ChartData(
        chart_type=chart_name,  # type: ignore[arg-type]
        ascendant_sign_index=asc_sign,
        ascendant_sign_name=RASHI_NAMES[asc_sign - 1],
        houses=houses,
    )


def _varga_sign(sid_lon: float, division: int) -> int:
    """Compute Parashari varga sign (1..12) for any divisional chart including D5 & D8."""
    lon = sid_lon % 360.0
    sign_num = int(lon // 30.0) + 1
    deg_in_sign = lon % 30.0
    is_odd = sign_num % 2 == 1
    is_movable = sign_num in (1, 4, 7, 10)
    is_fixed = sign_num in (2, 5, 8, 11)

    if division == 1:
        return sign_num
    if division == 2:
        # Parashara Hora: Odd 0-15 Leo(5), 15-30 Cancer(4); Even 0-15 Cancer(4), 15-30 Leo(5)
        first_half = deg_in_sign < 15.0
        if is_odd:
            return 5 if first_half else 4
        return 4 if first_half else 5
    if division == 3:
        part = int(deg_in_sign // 10.0)
        return ((sign_num - 1 + part * 4) % 12) + 1
    if division == 4:
        part = int(deg_in_sign // 7.5)
        return ((sign_num - 1 + part * 3) % 12) + 1
    if division == 5:
        # Parashari Panchamamsa: Odd signs Aries,Aquarius,Sagittarius,Gemini,Libra; Even signs reverse/Taurus..
        part = min(4, int(deg_in_sign // 6.0))
        odd_seq = (1, 11, 9, 3, 7)
        even_seq = (2, 6, 12, 10, 8)
        return odd_seq[part] if is_odd else even_seq[part]
    if division == 7:
        part = int(deg_in_sign // (30.0 / 7.0))
        start = sign_num if is_odd else ((sign_num + 5) % 12) + 1
        return ((start - 1 + part) % 12) + 1
    if division == 8:
        # Ashtamamsa: Movable starts from Aries(1), Fixed from Sagittarius(9), Dual from Leo(5)
        part = min(7, int(deg_in_sign // 3.75))
        start = 1 if is_movable else (9 if is_fixed else 5)
        return ((start - 1 + part) % 12) + 1
    if division == 9:
        part = int(deg_in_sign // (30.0 / 9.0))
        mod = (sign_num - 1) % 4
        start = (1, 10, 7, 4)[mod]
        return ((start - 1 + part) % 12) + 1
    if division == 10:
        part = int(deg_in_sign // 3.0)
        start = sign_num if is_odd else ((sign_num + 7) % 12) + 1
        return ((start - 1 + part) % 12) + 1
    if division == 12:
        part = int(deg_in_sign // 2.5)
        return ((sign_num - 1 + part) % 12) + 1
    if division == 16:
        part = int(deg_in_sign // (30.0 / 16.0))
        start = 1 if is_movable else (5 if is_fixed else 9)
        return ((start - 1 + part) % 12) + 1
    if division == 20:
        part = int(deg_in_sign // 1.5)
        start = 1 if is_movable else (9 if is_fixed else 5)
        return ((start - 1 + part) % 12) + 1
    if division == 24:
        part = int(deg_in_sign // 1.25)
        start = 5 if is_odd else 4
        return ((start - 1 + part) % 12) + 1
    if division == 27:
        part = int(deg_in_sign // (30.0 / 27.0))
        elem = (sign_num - 1) % 4
        start = (1, 4, 7, 10)[elem]
        return ((start - 1 + part) % 12) + 1
    if division == 30:
        # Parashari Trimshamsha
        if is_odd:
            if deg_in_sign < 5.0:
                return 1
            if deg_in_sign < 10.0:
                return 11
            if deg_in_sign < 18.0:
                return 9
            if deg_in_sign < 25.0:
                return 3
            return 7
        else:
            if deg_in_sign < 5.0:
                return 2
            if deg_in_sign < 12.0:
                return 6
            if deg_in_sign < 20.0:
                return 12
            if deg_in_sign < 25.0:
                return 10
            return 8
    if division == 40:
        part = int(deg_in_sign // 0.75)
        start = 1 if is_odd else 7
        return ((start - 1 + part) % 12) + 1
    if division == 45:
        part = int(deg_in_sign // (30.0 / 45.0))
        start = 1 if is_movable else (5 if is_fixed else 9)
        return ((start - 1 + part) % 12) + 1
    # D60 Shashtiamsha
    part = int(deg_in_sign // 0.5)
    return ((sign_num - 1 + part) % 12) + 1


class VedicAdvancedEngine:
    """Computes complete deterministic Vedic, KP, Ashtakvarga, Dasha & Dosha data."""

    @staticmethod
    def compute_all(
        dob: date,
        tob: time,
        latitude: float,
        longitude: float,
        timezone_offset: float,
        jd_ut: float,
        ayanamsa_val: float,
        ephe_flag: int,
        ascendant: PlanetPosition,
        planets: dict[str, PlanetPosition],
        vimshottari: DashaTimeline,
        full_name: str,
        gender: GenderType,
    ) -> ComprehensiveKundliExtras:
        """Assemble the entire comprehensive Vedic & KP dataset deterministically."""
        sunrise_str, sunset_str = VedicAdvancedEngine._compute_sunrise_sunset(
            dob, latitude, longitude, timezone_offset, ephe_flag
        )
        panchang = VedicAdvancedEngine._compute_panchang(
            dob, tob, planets["Sun"], planets["Moon"], sunrise_str, sunset_str, ayanamsa_val
        )
        avakahada = VedicAdvancedEngine._compute_avakahada(planets["Moon"])
        ghat_chakra = VedicAdvancedEngine._compute_ghat_chakra(planets["Moon"].sign_index)
        friendships = VedicAdvancedEngine._compute_friendships(planets)
        favorability = VedicAdvancedEngine._compute_favorability_cards(ascendant, planets)
        house_cusps, midheaven_dms = VedicAdvancedEngine._compute_house_cusps_and_sandhi(
            jd_ut, latitude, longitude, ephe_flag
        )

        # Retrograde map
        retro_map = {p: pos.is_retrograde for p, pos in planets.items()}
        d1_signs = {p: pos.sign_index for p, pos in planets.items()}

        moon_chart = _build_chart_from_signs(
            "MOON", planets["Moon"].sign_index, d1_signs, retro_map
        )
        sun_chart = _build_chart_from_signs(
            "SUN", planets["Sun"].sign_index, d1_signs, retro_map
        )

        # All 18 Divisional Charts (D1, D2..D60)
        divisional_charts: list[DivisionalChartData] = []
        for code, name, sig in DIVISIONAL_META:
            div_num = int(code[1:])
            div_asc = _varga_sign(ascendant.longitude, div_num)
            div_signs = {p: _varga_sign(pos.longitude, div_num) for p, pos in planets.items()}
            c = _build_chart_from_signs(code, div_asc, div_signs, retro_map)
            divisional_charts.append(
                DivisionalChartData(
                    code=code,
                    name=name,
                    significance=sig,
                    ascendant_sign_index=c.ascendant_sign_index,
                    ascendant_sign_name=c.ascendant_sign_name,
                    houses=c.houses,
                )
            )

        kp_system = VedicAdvancedEngine._compute_kp_system(
            jd_ut, latitude, longitude, ephe_flag
        )
        ashtakvarga = VedicAdvancedEngine._compute_ashtakvarga(ascendant, planets)
        current_dasha = VedicAdvancedEngine._compute_current_dasha_sookshma(
            vimshottari, timezone_offset
        )
        birth_local = datetime.combine(dob, tob)
        yogini_dasha = VedicAdvancedEngine._compute_yogini_dasha(
            planets["Moon"], birth_local
        )
        chara_dasha = VedicAdvancedEngine._compute_chara_dasha(
            ascendant, planets, birth_local
        )
        kaalsarp = VedicAdvancedEngine._compute_kaalsarp_dosha(ascendant, planets)
        manglik = VedicAdvancedEngine._compute_manglik_dosha(ascendant, planets)
        pitra = VedicAdvancedEngine._compute_pitra_dosha(ascendant, planets)
        sade_sati = VedicAdvancedEngine._compute_sade_sati(
            dob, jd_ut, planets["Moon"], timezone_offset, ephe_flag
        )
        gemstones = VedicAdvancedEngine._compute_gemstones(ascendant)
        rudraksha = VedicAdvancedEngine._compute_rudraksha(ascendant, planets["Moon"])
        numerology = VedicAdvancedEngine._compute_numerology_summary(
            full_name, dob, gender
        )
        varshaphal = VedicAdvancedEngine._compute_varshaphal_5_years(
            dob, jd_ut, latitude, longitude, timezone_offset, ascendant, planets["Sun"], ephe_flag
        )

        return ComprehensiveKundliExtras(
            panchang=panchang,
            avakahada=avakahada,
            ghat_chakra=ghat_chakra,
            friendships=friendships,
            favorability_cards=favorability,
            house_cusps_and_sandhi=house_cusps,
            midheaven_dms=midheaven_dms,
            moon_chart=moon_chart,
            sun_chart=sun_chart,
            divisional_charts=divisional_charts,
            kp_system=kp_system,
            ashtakvarga=ashtakvarga,
            current_dasha=current_dasha,
            yogini_dasha=yogini_dasha,
            chara_dasha=chara_dasha,
            kaalsarp_dosha=kaalsarp,
            manglik_dosha=manglik,
            pitra_dosha=pitra,
            sade_sati=sade_sati,
            gemstones=gemstones,
            rudraksha=rudraksha,
            numerology=numerology,
            varshaphal_5_years=varshaphal,
        )

    @staticmethod
    def _compute_sunrise_sunset(
        dob: date,
        lat: float,
        lon: float,
        tz_offset: float,
        ephe_flag: int,
    ) -> tuple[str, str]:
        try:
            local_midnight = datetime.combine(dob, time(0, 0))
            utc_midnight = local_midnight - timedelta(hours=tz_offset)
            jd_start = swe.julday(
                utc_midnight.year,
                utc_midnight.month,
                utc_midnight.day,
                utc_midnight.hour + utc_midnight.minute / 60.0,
            )
            geopos = (lon, lat, 0.0)
            res_rise = swe.rise_trans(
                jd_start,
                swe.SUN,
                swe.CALC_RISE | swe.BIT_DISC_CENTER,
                geopos,
                0.0,
                0.0,
                ephe_flag,
            )
            rise_jd = float(res_rise[1][0])
            res_set = swe.rise_trans(
                rise_jd,
                swe.SUN,
                swe.CALC_SET | swe.BIT_DISC_CENTER,
                geopos,
                0.0,
                0.0,
                ephe_flag,
            )
            set_jd = float(res_set[1][0])
            return (
                _revjul_local(rise_jd, tz_offset).strftime("%H:%M:%S").lstrip("0"),
                _revjul_local(set_jd, tz_offset).strftime("%H:%M:%S"),
            )
        except Exception:
            return ("6:00:00", "18:00:00")

    @staticmethod
    def _compute_panchang(
        dob: date,
        tob: time,
        sun: PlanetPosition,
        moon: PlanetPosition,
        sunrise: str,
        sunset: str,
        ayanamsa_val: float,
    ) -> PanchangDetails:
        diff = (moon.longitude - sun.longitude) % 360.0
        tithi_idx = int(diff // 12.0) % 30
        tithi_num = tithi_idx + 1
        if tithi_idx < 15:
            paksha = "Shukla Paksha"
            tithi_name = SHUKLA_TITHIS[tithi_idx]
        else:
            paksha = "Krishna Paksha"
            tithi_name = KRISHNA_TITHIS[tithi_idx - 15]

        yog_sum = (moon.longitude + sun.longitude) % 360.0
        yog_idx = int(yog_sum // (360.0 / 27.0)) % 27
        yog_name = NITYA_YOGAS[yog_idx]

        karana_idx = int(diff // 6.0) % 60
        if karana_idx == 0:
            karan_name = "Kimstughna"
        elif karana_idx == 57:
            karan_name = "Shakuni"
        elif karana_idx == 58:
            karan_name = "Chatushpada"
        elif karana_idx == 59:
            karan_name = "Nagava"
        else:
            karan_name = MOVABLE_KARANAS[(karana_idx - 1) % 7]

        # Hindu solar/lunar month approximation from Sun's sidereal sign
        hindu_month = HINDU_MONTHS_SOLAR[(sun.sign_index - 1 + 11) % 12]
        # Vedic day (Sunrise to Sunrise)
        vaara_idx = dob.weekday()
        try:
            rh, rm, rs = [int(x) for x in sunrise.split(":")]
            if tob < time(rh, rm, rs):
                vaara_idx = (vaara_idx - 1) % 7
        except Exception:
            pass

        return PanchangDetails(
            tithi=tithi_name,
            tithi_number=tithi_num,
            paksha=paksha,
            yog=yog_name,
            nakshatra=moon.nakshatra.name,
            nakshatra_pada=moon.nakshatra.pada,
            karan=karan_name,
            vaara=VAARA_NAMES[vaara_idx],
            hindu_month=hindu_month,
            sunrise=sunrise,
            sunset=sunset,
            ayanamsa_dms=format_dms(ayanamsa_val),
        )

    @staticmethod
    def _compute_avakahada(moon: PlanetPosition) -> AvakahadaDetails:
        sign_num = moon.sign_index
        if sign_num in (4, 8, 12):
            varna = "Brahmin"
        elif sign_num in (1, 5, 9):
            varna = "Kshatriya"
        elif sign_num in (2, 6, 10):
            varna = "Vaishya"
        else:
            varna = "Shudra"

        if sign_num in (1, 2):
            vashya = "Chatushpad"
        elif sign_num in (3, 6, 7, 11):
            vashya = "Maanav"
        elif sign_num in (4, 12):
            vashya = "Jalachar"
        elif sign_num == 5:
            vashya = "Vanachara"
        elif sign_num == 8:
            vashya = "Keet"
        elif sign_num == 9:
            vashya = "Maanav" if moon.degree_in_sign < 15.0 else "Chatushpad"
        else:  # Capricorn
            vashya = "Chatushpad" if moon.degree_in_sign < 15.0 else "Jalachar"

        nak_names = [n for n, _ in NAKSHATRAS]
        nak_idx = nak_names.index(moon.nakshatra.name) if moon.nakshatra.name in nak_names else 0
        pada = moon.nakshatra.pada
        syllable_idx = (nak_idx * 4 + (pada - 1)) % 108

        elem_mod = (sign_num - 1) % 4
        tatva = ("Fire", "Earth", "Air", "Water")[elem_mod]

        yunja_mod = (nak_idx % 3)
        yunja = ("Parbhaag", "Madhyabhaag", "Antyabhaag")[yunja_mod]

        # Paya by Nakshatra traditional classification (1,6,11.. = Gold/Silver/Copper/Iron)
        if sign_num in (2, 5, 9):
            paya = "Silver"
        elif sign_num in (1, 6, 11):
            paya = "Gold"
        elif sign_num in (3, 7, 10):
            paya = "Copper"
        else:
            paya = "Iron"

        return AvakahadaDetails(
            varna=varna,
            vashya=vashya,
            yoni=YONI_BY_NAKSHATRA[nak_idx],
            gan=GANA_BY_NAKSHATRA[nak_idx],
            nadi=NADI_BY_NAKSHATRA[nak_idx],
            sign=moon.sign_name,
            sign_lord=RASHI_LORDS[sign_num],
            nakshatra=moon.nakshatra.name,
            nakshatra_lord=moon.nakshatra.lord,
            charan=pada,
            yunja=yunja,
            tatva=tatva,
            name_alphabet=PADA_SYLLABLES_108[syllable_idx],
            paya=paya,
        )

    @staticmethod
    def _compute_ghat_chakra(moon_sign_number: int) -> GhatChakraDetails:
        row = GHAT_CHAKRA_TABLE.get(moon_sign_number, GHAT_CHAKRA_TABLE[1])
        return GhatChakraDetails(**row)

    @staticmethod
    def _compute_friendships(planets: dict[str, PlanetPosition]) -> FriendshipMatrices:
        perm: dict[str, dict[str, str]] = {}
        temp: dict[str, dict[str, str]] = {}
        comp: dict[str, dict[str, str]] = {}

        for p1 in SEVEN_PLANETS:
            perm[p1] = {}
            temp[p1] = {}
            comp[p1] = {}
            s1 = planets[p1].sign_index
            for p2 in SEVEN_PLANETS:
                if p1 == p2:
                    perm[p1][p2] = "--"
                    temp[p1][p2] = "--"
                    comp[p1][p2] = "--"
                    continue

                # Permanent
                if p2 in NAISARGIKA_FRIENDS[p1]:
                    p_rel = "Friend"
                elif p2 in NAISARGIKA_ENEMIES[p1]:
                    p_rel = "Enemy"
                else:
                    p_rel = "Neutral"
                perm[p1][p2] = p_rel

                # Temporal (2,3,4,10,11,12 from p1 = Friend)
                s2 = planets[p2].sign_index
                rel_house = ((s2 - s1) % 12) + 1
                t_rel = "Friend" if rel_house in (2, 3, 4, 10, 11, 12) else "Enemy"
                temp[p1][p2] = t_rel

                # Composite (Panchadha Maitri)
                if p_rel == "Friend" and t_rel == "Friend":
                    c_rel = "Intimate"
                elif p_rel == "Friend" and t_rel == "Enemy":
                    c_rel = "Neutral"
                elif p_rel == "Neutral" and t_rel == "Friend":
                    c_rel = "Friend"
                elif p_rel == "Neutral" and t_rel == "Enemy":
                    c_rel = "Enemy"
                elif p_rel == "Enemy" and t_rel == "Friend":
                    c_rel = "Neutral"
                else:
                    c_rel = "Bitter"
                comp[p1][p2] = c_rel

        return FriendshipMatrices(
            planets=list(SEVEN_PLANETS),
            permanent=perm,
            temporal=temp,
            composite=comp,
        )

    @staticmethod
    def _compute_favorability_cards(
        ascendant: PlanetPosition,
        planets: dict[str, PlanetPosition],
    ) -> list[PlanetFavorabilityCard]:
        """Compute deterministic favorability status for planets based on lordship, house, and dignity."""
        lagna_sign = ascendant.sign_index
        lord_houses: dict[str, list[int]] = {p: [] for p in NINE_PLANETS}
        for h in range(1, 13):
            s = ((lagna_sign - 1 + (h - 1)) % 12) + 1
            lord_houses[RASHI_LORDS[s]].append(h)

        exalt = {"Sun": 1, "Moon": 2, "Mars": 10, "Mercury": 6, "Jupiter": 4, "Venus": 12, "Saturn": 7}
        debil = {"Sun": 7, "Moon": 8, "Mars": 4, "Mercury": 12, "Jupiter": 10, "Venus": 6, "Saturn": 1}
        own = {"Sun": {5}, "Moon": {4}, "Mars": {1, 8}, "Mercury": {3, 6}, "Jupiter": {9, 12}, "Venus": {2, 7}, "Saturn": {10, 11}}

        cards: list[PlanetFavorabilityCard] = []
        for pname in SEVEN_PLANETS:
            pos = planets[pname]
            ruled = lord_houses.get(pname, [])
            score = 0.0
            dignity = "Neutral"

            if pos.sign_index == exalt.get(pname):
                score += 2.5
                dignity = "Exalted"
            elif pos.sign_index == debil.get(pname):
                score -= 2.5
                dignity = "Debilitated"
            elif pos.sign_index in own.get(pname, set()):
                score += 2.0
                dignity = "Own Sign"
            elif pos.sign_index in (NAISARGIKA_FRIENDS.get(pname, set()) and {s for s, l in RASHI_LORDS.items() if l in NAISARGIKA_FRIENDS[pname]}):
                score += 0.75
                dignity = "Friendly"

            # Functional benefic check (Trikona lords 1, 5, 9 vs Dusthana lords 6, 8, 12)
            if any(h in (1, 5, 9) for h in ruled):
                score += 2.0
            if any(h in (6, 8, 12) for h in ruled) and 1 not in ruled and 5 not in ruled and 9 not in ruled:
                score -= 1.8
            elif 6 in ruled or 11 in ruled:
                if pname == "Venus" and lagna_sign == 9:
                    score -= 1.5

            # Placement check
            if pos.whole_sign_house in (1, 2, 4, 5, 7, 9, 10, 11):
                score += 0.8
            elif pos.whole_sign_house in (6, 8, 12):
                score -= 1.0

            if score >= 2.0:
                status = "Highly Favorable"
            elif score >= 0.8:
                status = "Favorable"
            elif score >= -0.4:
                status = "Neutral"
            else:
                status = "Unfavorable"

            cards.append(
                PlanetFavorabilityCard(
                    planet=pname,
                    sign=pos.sign_name,
                    nakshatra=pos.nakshatra.name,
                    house=pos.whole_sign_house,
                    dignity=dignity,
                    status=status,  # type: ignore[arg-type]
                    score=round(score, 2),
                )
            )
        return cards

    @staticmethod
    def _compute_house_cusps_and_sandhi(
        jd_ut: float,
        lat: float,
        lon: float,
        ephe_flag: int,
    ) -> tuple[list[HouseCuspSandhiItem], str]:
        """Compute Shripati/Porphyry Bhava Madhya and Bhava Sandhi degrees."""
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b"O", swe.FLG_SIDEREAL | ephe_flag)
        # Note: Swiss Ephemeris C cusps array returns 12 elements (index 0..11) in pyswisseph >=2.10 or 13 elements
        if len(cusps) == 13:
            c_list = [float(cusps[i]) % 360.0 for i in range(1, 13)]
        else:
            c_list = [float(cusps[i]) % 360.0 for i in range(12)]

        # C_list[i] in Porphyry represents house start or cusps; in Vedic Shripati Bhava Madhya:
        # We compute Bhava Madhya at each house cusp and Bhava Sandhi as midpoint to next Madhya
        items: list[HouseCuspSandhiItem] = []
        for idx in range(12):
            m_lon = c_list[idx]
            next_lon = c_list[(idx + 1) % 12]
            diff = (next_lon - m_lon) % 360.0
            s_lon = (m_lon + diff / 2.0) % 360.0

            m_sign_num = int(m_lon // 30.0) + 1
            s_sign_num = int(s_lon // 30.0) + 1
            items.append(
                HouseCuspSandhiItem(
                    house=idx + 1,
                    madhya_sign=RASHI_NAMES[m_sign_num - 1],
                    madhya_deg_dms=format_dms(m_lon % 30.0),
                    madhya_longitude=round(m_lon, 4),
                    sandhi_sign=RASHI_NAMES[s_sign_num - 1],
                    sandhi_deg_dms=format_dms(s_lon % 30.0),
                    sandhi_longitude=round(s_lon, 4),
                )
            )

        mc_lon = float(ascmc[1]) % 360.0
        mc_dms = format_dms(mc_lon % 30.0)
        return items, mc_dms

    @staticmethod
    def _compute_kp_system(
        jd_ut: float,
        lat: float,
        lon: float,
        ephe_flag: int,
    ) -> KPSystemData:
        """Compute Krishnamurti Paddhati (KP) Planets, Placidus House Cusps, and Sub/Sub-Sub Lords."""
        swe.set_sid_mode(swe.SIDM_KRISHNAMURTI, 0, 0)
        try:
            kp_ayan = float(swe.get_ayanamsa_ut(jd_ut))
            cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b"P", swe.FLG_SIDEREAL | ephe_flag)
            c_list = [float(cusps[i]) % 360.0 for i in (range(1, 13) if len(cusps) == 13 else range(12))]

            kp_cusps: list[KPHouseCusp] = []
            for h_idx, c_lon in enumerate(c_list):
                sign_num = int(c_lon // 30.0) + 1
                nak, _, star_l, sub_l, ss_l = _sub_sub_lord_from_longitude(c_lon)
                kp_cusps.append(
                    KPHouseCusp(
                        house=h_idx + 1,
                        longitude=round(c_lon, 6),
                        sign=RASHI_NAMES[sign_num - 1],
                        deg_dms=format_dms(c_lon, pad_deg=3),
                        sign_lord=RASHI_LORDS[sign_num],
                        nakshatra=nak,
                        nakshatra_lord=star_l,
                        sub_lord=sub_l,
                        sub_sub_lord=ss_l,
                    )
                )

            def _kp_house_of(p_lon: float) -> int:
                for i in range(12):
                    start = c_list[i]
                    end = c_list[(i + 1) % 12]
                    if start <= end:
                        if start <= p_lon < end:
                            return i + 1
                    else:
                        if p_lon >= start or p_lon < end:
                            return i + 1
                return 1

            swe_map = {
                "Sun": swe.SUN,
                "Moon": swe.MOON,
                "Mars": swe.MARS,
                "Mercury": swe.MERCURY,
                "Jupiter": swe.JUPITER,
                "Venus": swe.VENUS,
                "Saturn": swe.SATURN,
                "Rahu": swe.MEAN_NODE,
            }

            kp_planets: list[KPPlanetPosition] = []
            kp_signs_for_chart: dict[str, int] = {}
            kp_retro: dict[str, bool] = {}

            for pname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
                if pname == "Ketu":
                    rahu_pos = kp_planets[-1]
                    p_lon = (rahu_pos.longitude + 180.0) % 360.0
                    is_retro = True
                else:
                    xx, _ = swe.calc_ut(jd_ut, swe_map[pname], swe.FLG_SIDEREAL | swe.FLG_SPEED | ephe_flag)
                    p_lon = float(xx[0]) % 360.0
                    is_retro = True if pname == "Rahu" else (float(xx[3]) < 0.0)

                sign_num = int(p_lon // 30.0) + 1
                nak, charan, star_l, sub_l, ss_l = _sub_sub_lord_from_longitude(p_lon)
                house_num = _kp_house_of(p_lon)
                kp_signs_for_chart[pname] = house_num  # Place in KP House chart relative to Lagna
                kp_retro[pname] = is_retro

                kp_planets.append(
                    KPPlanetPosition(
                        body=pname,
                        is_retrograde=is_retro,
                        longitude=round(p_lon, 6),
                        sign=RASHI_NAMES[sign_num - 1],
                        deg_in_sign_dms=format_dms(p_lon % 30.0),
                        full_deg_dms=format_dms(p_lon, pad_deg=3),
                        sign_lord=RASHI_LORDS[sign_num],
                        house=house_num,
                        nakshatra=nak,
                        nakshatra_lord=star_l,
                        charan=charan,
                        sub_lord=sub_l,
                        sub_sub_lord=ss_l,
                    )
                )

            # Ascendant entry in KP table
            asc_lon = float(ascmc[0]) % 360.0
            asc_sign = int(asc_lon // 30.0) + 1
            anak, acharan, astar, asub, assub = _sub_sub_lord_from_longitude(asc_lon)
            kp_planets.append(
                KPPlanetPosition(
                    body="Ascendant",
                    is_retrograde=False,
                    longitude=round(asc_lon, 6),
                    sign=RASHI_NAMES[asc_sign - 1],
                    deg_in_sign_dms=format_dms(asc_lon % 30.0),
                    full_deg_dms=format_dms(asc_lon, pad_deg=3),
                    sign_lord=RASHI_LORDS[asc_sign],
                    house=1,
                    nakshatra=anak,
                    nakshatra_lord=astar,
                    charan=acharan,
                    sub_lord=asub,
                    sub_sub_lord=assub,
                )
            )

            # Build KP Chart using Placidus cusp house placements mapped from Ascendant sign
            kp_houses: list[HousePlacement] = []
            for h_idx in range(12):
                h_num = h_idx + 1
                c_sign_num = int(c_list[h_idx] // 30.0) + 1
                occ = [
                    f"{PLANET_CODES[kp.body]} ({RASHI_NAMES.index(kp.sign) + 1})"
                    for kp in kp_planets[:-1]
                    if kp.house == h_num
                ]
                kp_houses.append(
                    HousePlacement(
                        house_number=h_num,
                        sign_index=c_sign_num,
                        sign_name=RASHI_NAMES[c_sign_num - 1],
                        sign_lord=RASHI_LORDS[c_sign_num],
                        cusp_longitude=round(c_list[h_idx], 4),
                        planets_in_house=occ,
                    )
                )
            kp_chart = ChartData(
                chart_type="KP",
                ascendant_sign_index=asc_sign,
                ascendant_sign_name=RASHI_NAMES[asc_sign - 1],
                houses=kp_houses,
            )

            return KPSystemData(
                ayanamsa_type="KP (Krishnamurti)",
                ayanamsa_dms=format_dms(kp_ayan),
                planets=kp_planets,
                house_cusps=kp_cusps,
                kp_chart=kp_chart,
            )
        finally:
            # Always restore Lahiri sidereal mode
            swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)

    @staticmethod
    def _compute_ashtakvarga(
        ascendant: PlanetPosition,
        planets: dict[str, PlanetPosition],
    ) -> AshtakvargaData:
        """Compute all 8 Bhinnashtakvarga tables and Sarvashtakvarga (337 bindus)."""
        ref_signs: dict[str, int] = {p: planets[p].sign_index for p in SEVEN_PLANETS}
        ref_signs["Ascendant"] = ascendant.sign_index
        contributors = list(SEVEN_PLANETS) + ["Ascendant"]

        bav_tables: dict[str, BhinnashtakvargaTable] = {}
        sav_rows: dict[str, list[int]] = {}
        sav_totals = [0] * 12

        for target in contributors:
            offsets_by_contrib = ASHTAKVARGA_BINDUS[target]
            rows: dict[str, list[int]] = {}
            totals_by_sign = [0] * 12

            for contrib in contributors:
                ref_sign = ref_signs[contrib]
                good_offsets = set(offsets_by_contrib[contrib])
                sign_bits: list[int] = []
                for sign_idx in range(1, 13):
                    rel_house = ((sign_idx - ref_sign) % 12) + 1
                    bit = 1 if rel_house in good_offsets else 0
                    sign_bits.append(bit)
                    totals_by_sign[sign_idx - 1] += bit
                rows[contrib] = sign_bits

            bav_tables[target] = BhinnashtakvargaTable(
                planet=target,
                significance=ASHTAKVARGA_SIGNIFICANCES[target],
                contributors=contributors,
                rows=rows,
                totals_by_sign=totals_by_sign,
                total_bindus=sum(totals_by_sign),
            )

            if target != "Ascendant":
                sav_rows[target] = totals_by_sign
                for i in range(12):
                    sav_totals[i] += totals_by_sign[i]

        return AshtakvargaData(
            signs=list(RASHI_NAMES),
            bhinnashtakvarga=bav_tables,
            sarvashtakvarga_rows=sav_rows,
            sarvashtakvarga_totals=sav_totals,
            grand_total=sum(sav_totals),
        )

    @staticmethod
    def _compute_current_dasha_sookshma(
        vimshottari: DashaTimeline,
        tz_offset: float,
    ) -> CurrentUndergoingDasha:
        """Determine exact current Mahadasha/Antardasha/Pratyantardasha and split Sookshma Dasha."""
        now_dt = (datetime.now(timezone.utc) + timedelta(hours=tz_offset)).replace(tzinfo=None)

        def _parse(val: date | datetime | str) -> datetime:
            if isinstance(val, datetime):
                return val
            if isinstance(val, date):
                return datetime.combine(val, time(0, 0))
            return datetime.fromisoformat(str(val))

        active_md = next((m for m in vimshottari.mahadashas if _parse(m.start_date) <= now_dt <= _parse(m.end_date)), vimshottari.mahadashas[0])
        active_ad = next((a for a in active_md.antardashas if _parse(a.start_date) <= now_dt <= _parse(a.end_date)), active_md.antardashas[0])
        active_pd = next((p for p in active_ad.pratyantardashas if _parse(p.start_date) <= now_dt <= _parse(p.end_date)), active_ad.pratyantardashas[0])

        pd_start = _parse(active_pd.start_date)
        pd_end = _parse(active_pd.end_date)
        pd_seconds = max(1.0, (pd_end - pd_start).total_seconds())

        start_idx = VIMSHOTTARI_NAMES.index(active_pd.planet)
        seq = VIMSHOTTARI_CYCLE[start_idx:] + VIMSHOTTARI_CYCLE[:start_idx]

        sookshma_periods: list[DashaSubPeriod] = []
        cursor = pd_start
        active_sookshma_name = active_pd.planet
        active_s_start = pd_start
        active_s_end = pd_end

        for s_lord, years in seq:
            dur_sec = pd_seconds * (years / 120.0)
            s_end = cursor + timedelta(seconds=dur_sec)
            sookshma_periods.append(
                DashaSubPeriod(
                    lord=s_lord,
                    start_date=_format_ddmmyyyy_hhmm(cursor),
                    end_date=_format_ddmmyyyy_hhmm(s_end),
                    duration_days=round(dur_sec / 86400.0, 2),
                )
            )
            if cursor <= now_dt <= s_end:
                active_sookshma_name = s_lord
                active_s_start = cursor
                active_s_end = s_end
            cursor = s_end

        return CurrentUndergoingDasha(
            mahadasha=active_md.planet,
            mahadasha_start=_format_ddmmyyyy_hhmm(_parse(active_md.start_date)),
            mahadasha_end=_format_ddmmyyyy_hhmm(_parse(active_md.end_date)),
            antardasha=active_ad.planet,
            antardasha_start=_format_ddmmyyyy_hhmm(_parse(active_ad.start_date)),
            antardasha_end=_format_ddmmyyyy_hhmm(_parse(active_ad.end_date)),
            pratyantardasha=active_pd.planet,
            pratyantardasha_start=_format_ddmmyyyy_hhmm(pd_start),
            pratyantardasha_end=_format_ddmmyyyy_hhmm(pd_end),
            sookshma_dasha=active_sookshma_name,
            sookshma_start=_format_ddmmyyyy_hhmm(active_s_start),
            sookshma_end=_format_ddmmyyyy_hhmm(active_s_end),
            sookshma_periods=sookshma_periods,
        )

    @staticmethod
    def _compute_yogini_dasha(
        moon: PlanetPosition,
        birth_local: datetime,
    ) -> list[YoginiDashaPeriod]:
        """Compute Yogini Dasha cycles from birth up to 108 years (3 x 36y cycles)."""
        nak_names = [n for n, _ in NAKSHATRAS]
        nak_idx_1 = (nak_names.index(moon.nakshatra.name) + 1) if moon.nakshatra.name in nak_names else 1
        # Parashari Yogini formula: (Nakshatra_number + 3) % 8 -> 1=Mangala..7=Siddha, 0=Sankata(index 7)
        rem = (nak_idx_1 + 3) % 8
        start_yogini_idx = 7 if rem == 0 else (rem - 1)

        nak_span = 360.0 / 27.0
        deg_in_nak = moon.longitude % nak_span
        rem_fraction = max(0.0, 1.0 - (deg_in_nak / nak_span))

        now_dt = datetime.now()
        periods: list[YoginiDashaPeriod] = []
        cursor = birth_local
        total_years = 0.0
        step = 0

        while total_years < 95.0:
            y_idx = (start_yogini_idx + step) % 8
            y_name, p_lord, full_yrs = YOGINI_ORDER[y_idx]
            eff_yrs = full_yrs * rem_fraction if step == 0 else float(full_yrs)
            full_days = full_yrs * 365.2425
            actual_days = eff_yrs * 365.2425
            end_dt = cursor + timedelta(days=actual_days)

            # Build full 8 antardashas proportional to full_yrs, trimmed by cursor at step==0
            ad_cursor = end_dt - timedelta(days=full_days)
            antardashas: list[DashaSubPeriod] = []
            for sub_i in range(8):
                ay_idx = (y_idx + sub_i) % 8
                ay_name, _, ay_yrs = YOGINI_ORDER[ay_idx]
                sub_days = full_days * (ay_yrs / 36.0)
                ad_end = ad_cursor + timedelta(days=sub_days)
                if ad_end > cursor:
                    eff_start = max(cursor, ad_cursor)
                    antardashas.append(
                        DashaSubPeriod(
                            lord=ay_name,
                            start_date=_format_ddmmyyyy_hhmm(eff_start),
                            end_date=_format_ddmmyyyy_hhmm(ad_end),
                            duration_days=round((ad_end - eff_start).total_seconds() / 86400.0, 1),
                        )
                    )
                ad_cursor = ad_end

            periods.append(
                YoginiDashaPeriod(
                    yogini=y_name,
                    planet_lord=p_lord,
                    years=full_yrs,
                    start_date=_format_ddmmyyyy_hhmm(cursor),
                    end_date=_format_ddmmyyyy_hhmm(end_dt),
                    is_current=(cursor <= now_dt <= end_dt),
                    antardashas=antardashas,
                )
            )
            cursor = end_dt
            total_years += eff_yrs
            step += 1

        return periods

    @staticmethod
    def _compute_chara_dasha(
        ascendant: PlanetPosition,
        planets: dict[str, PlanetPosition],
        birth_local: datetime,
    ) -> list[CharaDashaPeriod]:
        """Compute Jaimini Chara Dasha across all 12 signs with 12 Antardashas each."""
        lagna_sign = ascendant.sign_index
        ninth_from_lagna = ((lagna_sign - 1 + 8) % 12) + 1
        # Savya (forward) vs Apasavya (reverse) per KN Rao Chara Dasha rule:
        # 9th sign in odd-footed Savya group {1,2,3,7,8,9} -> forward, else reverse
        forward = ninth_from_lagna in (1, 2, 3, 7, 8, 9)

        def _stronger_lord(s_num: int) -> str:
            if s_num == 8:  # Scorpio: Mars vs Ketu
                m_cnt = sum(1 for p in planets.values() if p.sign_index == planets["Mars"].sign_index)
                k_cnt = sum(1 for p in planets.values() if p.sign_index == planets["Ketu"].sign_index)
                return "Mars" if m_cnt >= k_cnt else "Ketu"
            if s_num == 11:  # Aquarius: Saturn vs Rahu
                s_cnt = sum(1 for p in planets.values() if p.sign_index == planets["Saturn"].sign_index)
                r_cnt = sum(1 for p in planets.values() if p.sign_index == planets["Rahu"].sign_index)
                return "Saturn" if s_cnt >= r_cnt else "Rahu"
            return RASHI_LORDS[s_num]

        # Sequence starting from Lagna
        sign_order = [
            ((lagna_sign - 1 + (i if forward else -i)) % 12) + 1
            for i in range(12)
        ]

        now_dt = datetime.now()
        periods: list[CharaDashaPeriod] = []
        cursor = birth_local

        for s_num in sign_order:
            lord = _stronger_lord(s_num)
            lord_sign = planets[lord].sign_index
            is_savya_sign = s_num in (1, 2, 3, 7, 8, 9)

            if lord_sign == s_num:
                yrs = 12
            elif is_savya_sign:
                yrs = ((lord_sign - s_num) % 12)
            else:
                yrs = ((s_num - lord_sign) % 12)

            if yrs <= 0:
                yrs = 12

            end_dt = cursor.replace(year=cursor.year + yrs) if not (cursor.month == 2 and cursor.day == 29) else cursor + timedelta(days=int(yrs * 365.2425))

            # 12 Antardashas of equal length (1/12 of total duration)
            ad_sign_seq = [
                ((s_num - 1 + (j + 1 if is_savya_sign else -(j + 1))) % 12) + 1
                for j in range(12)
            ]
            total_days = (end_dt - cursor).total_seconds() / 86400.0
            step_days = total_days / 12.0
            ad_cursor = cursor
            antardashas: list[DashaSubPeriod] = []
            for ad_s in ad_sign_seq:
                ad_end = ad_cursor + timedelta(days=step_days)
                antardashas.append(
                    DashaSubPeriod(
                        lord=RASHI_NAMES[ad_s - 1],
                        start_date=ad_cursor.strftime("%d-%m-%Y"),
                        end_date=ad_end.strftime("%d-%m-%Y"),
                        duration_days=round(step_days, 1),
                    )
                )
                ad_cursor = ad_end

            periods.append(
                CharaDashaPeriod(
                    sign=RASHI_NAMES[s_num - 1],
                    sign_number=s_num,
                    years=yrs,
                    start_date=cursor.strftime("%d-%m-%Y"),
                    end_date=end_dt.strftime("%d-%m-%Y"),
                    is_current=(cursor <= now_dt <= end_dt),
                    antardashas=antardashas,
                )
            )
            cursor = end_dt

        return periods

    @staticmethod
    def _compute_kaalsarp_dosha(
        ascendant: PlanetPosition,
        planets: dict[str, PlanetPosition],
    ) -> KaalsarpDoshaReport:
        r_lon = planets["Rahu"].longitude
        k_lon = planets["Ketu"].longitude
        seven = [planets[p] for p in SEVEN_PLANETS]

        def _clockwise_between(lon: float, start: float, end: float) -> bool:
            span = (end - start) % 360.0
            pos = (lon - start) % 360.0
            return 0.0 <= pos <= span

        # Check all 7 strictly between Rahu -> Ketu (Ascending / Anulom) vs Ketu -> Rahu (Descending / Vilom)
        all_rk = all(_clockwise_between(p.longitude, r_lon, k_lon) for p in seven)
        all_kr = all(_clockwise_between(p.longitude, k_lon, r_lon) for p in seven)

        # Partial check: if at least 6 are inside or Moon/one planet conjuncts axis degree edge
        count_rk = sum(1 for p in seven if _clockwise_between(p.longitude, r_lon, k_lon))
        count_kr = sum(1 for p in seven if _clockwise_between(p.longitude, k_lon, r_lon))

        # Same sign conjunction partial breaking rule
        same_sign_break = any(p.sign_index in (planets["Rahu"].sign_index, planets["Ketu"].sign_index) for p in seven)

        ks_name = KAALSARP_TYPES.get(planets["Rahu"].whole_sign_house, "Anant")

        if all_rk or all_kr:
            direction = "ASCENDING" if all_rk else "DESCENDING"
            intensity = "PARTIAL " + direction if same_sign_break else "FULL " + direction
            return KaalsarpDoshaReport(
                is_present=True,
                kaalsarp_name=ks_name,
                direction=intensity,
                intensity="Partial" if same_sign_break else "Full",
                rahu_house=planets["Rahu"].whole_sign_house,
                ketu_house=planets["Ketu"].whole_sign_house,
                summary=(
                    f"{ks_name} Kaalsarp Dosha is present ({intensity}) with Rahu in the {planets['Rahu'].whole_sign_house}th house "
                    f"and Ketu in the {planets['Ketu'].whole_sign_house}th house. "
                    + ("Because a planet shares sign with Rahu/Ketu, its intensity is partial and softens significantly after mid-life." if same_sign_break else "All seven classical planets lie inside one Rahu-Ketu arc, amplifying karmic focus and sudden rises after perseverance.")
                ),
                impact_analysis=[
                    f"Rahu in house {planets['Rahu'].whole_sign_house} ({planets['Rahu'].sign_name}) drives strong worldly ambition and unconventional shifts.",
                    "Initial professional hurdles turn into substantial long-term achievements when discipline and righteous conduct are maintained.",
                    "Caution is advised against speculative shortcuts, deceptive associates, or impulsive financial commitments.",
                ],
                remedies=[
                    "Perform Rudrabhisheka to Lord Shiva on Mahashivratri, Nag Panchami, or Mondays.",
                    "Chant Maha Mrityunjaya Mantra (108 times daily) and 'Om Rahave Namah'.",
                    "Install an energized Kaalsarp Nivaran Yantra in the home puja space.",
                    "Donate sesame, black/white blanket, or fresh radish on Wednesdays/Saturdays.",
                    "Wear an 8+9 Mukhi or 14 Mukhi Rudraksha after proper energization.",
                ],
            )
        elif count_rk >= 6 or count_kr >= 6:
            return KaalsarpDoshaReport(
                is_present=True,
                kaalsarp_name=ks_name,
                direction="PARTIAL (AXIS-BROKEN)",
                intensity="Partial",
                rahu_house=planets["Rahu"].whole_sign_house,
                ketu_house=planets["Ketu"].whole_sign_house,
                summary=(
                    f"Partial {ks_name} Kaalsarp Yoga (one planet outside the Rahu-Ketu axis). "
                    "This creates episodic struggles rather than total blockage, dissolving largely after age 33."
                ),
                impact_analysis=[
                    "Partial configuration reduces malefic rigidity and gives sudden breakthroughs after periods of sustained effort.",
                ],
                remedies=[
                    "Worship Lord Shiva with milk and bilva leaves on Mondays.",
                    "Recite Hanuman Chalisa and maintain steady ethical routines.",
                ],
            )

        return KaalsarpDoshaReport(
            is_present=False,
            kaalsarp_name=None,
            direction="None",
            intensity="Absent",
            rahu_house=planets["Rahu"].whole_sign_house,
            ketu_house=planets["Ketu"].whole_sign_house,
            summary="No Kaalsarp Dosha is present in your horoscope; planets are well distributed on both sides of the Rahu-Ketu nodal axis.",
            impact_analysis=["Free from full nodal enclosure hurdles."],
            remedies=["No Kaalsarp nivaran puja is required."],
        )

    @staticmethod
    def _compute_manglik_dosha(
        ascendant: PlanetPosition,
        planets: dict[str, PlanetPosition],
    ) -> ManglikDoshaReport:
        """Compute Manglik Dosha by Houses + Malefic Aspects + Percentage + Cancellations."""
        mars = planets["Mars"]
        moon = planets["Moon"]
        venus = planets["Venus"]
        jup = planets["Jupiter"]

        mars_from_lagna = mars.whole_sign_house
        mars_from_moon = ((mars.sign_index - moon.sign_index) % 12) + 1
        mars_from_venus = ((mars.sign_index - venus.sign_index) % 12) + 1

        house_hits: list[str] = []
        aspect_hits: list[str] = []
        pct = 0.0

        malefic_houses = (1, 2, 4, 7, 8, 12)
        if mars_from_lagna in (1, 4, 7, 8, 12):
            pct += 25.0
            house_hits.append(f"Mars is placed in the {mars_from_lagna}th house from Ascendant.")
        elif mars_from_lagna == 2:
            pct += 14.0
            house_hits.append("Mars is placed in the 2nd house from Ascendant.")

        if mars_from_moon in (1, 4, 7, 8, 12):
            pct += 18.0
            house_hits.append(f"Mars is in the {mars_from_moon}th house from Moon (Chandra Lagna).")

        if mars_from_venus in (1, 4, 7, 8, 12):
            pct += 12.0
            house_hits.append(f"Mars is in the {mars_from_venus}th house from Venus.")

        # Secondary malefic pressure in houses 1, 2, 4, 7, 8, 12 (matching Sanatan Jyoti analysis)
        for mal_name in ("Sun", "Saturn", "Rahu", "Ketu"):
            h = planets[mal_name].whole_sign_house
            if h in malefic_houses:
                pct += 6.75 if h in (1, 4, 7, 8, 12) else 4.5
                house_hits.append(f"Planet {mal_name} is situated in the {h}th house in your birth chart.")

        # Aspect checks on marriage/lagna sensitive houses (1, 4, 7, 8)
        def _aspects_of(pname: str, h_from: int) -> list[int]:
            asps = [((h_from - 1 + 6) % 12) + 1]
            if pname == "Mars":
                asps.extend([((h_from - 1 + 3) % 12) + 1, ((h_from - 1 + 7) % 12) + 1])
            elif pname == "Saturn":
                asps.extend([((h_from - 1 + 2) % 12) + 1, ((h_from - 1 + 9) % 12) + 1])
            elif pname == "Jupiter":
                asps.extend([((h_from - 1 + 4) % 12) + 1, ((h_from - 1 + 8) % 12) + 1])
            elif pname in ("Rahu", "Ketu"):
                asps.extend([((h_from - 1 + 4) % 12) + 1, ((h_from - 1 + 8) % 12) + 1])
            return asps

        for pname in ("Mars", "Sun", "Saturn", "Rahu", "Ketu"):
            target_asps = _aspects_of(pname, planets[pname].whole_sign_house)
            for th in (1, 7, 8):
                if th in target_asps:
                    pct += 4.25
                    aspect_hits.append(f"{pname} is aspecting the {th}th house of your birth chart.")

        # Cancellations per BPHS / classical texts
        cancellations: list[str] = []
        if mars.sign_index in (1, 8, 10):  # Own or exalted
            cancellations.append("Mars is in its own sign or exaltation (Aries/Scorpio/Capricorn), neutralizing severity.")
            pct *= 0.45
        if jup.whole_sign_house == mars.whole_sign_house or 7 in _aspects_of("Jupiter", jup.whole_sign_house) or mars.whole_sign_house in _aspects_of("Jupiter", jup.whole_sign_house):
            cancellations.append("Benefic Jupiter conjuncts or aspects Mars / 7th house, softening Manglik impact.")
            pct *= 0.65
        if mars_from_lagna not in malefic_houses and mars_from_moon not in (1, 4, 7, 8, 12):
            cancellations.append("Classical Mars placement from both Lagna and Moon is non-Manglik; score reflects partial malefic influences only.")
            pct = min(pct, 29.5)

        pct = round(min(98.0, pct), 2)
        is_manglik = (mars_from_lagna in (1, 4, 7, 8, 12)) or (mars_from_moon in (1, 4, 7, 8, 12)) or (pct >= 25.0)
        if not is_manglik or pct < 15.0:
            severity: str = "None"
        elif pct < 35.0:
            severity = "Effective" if is_manglik else "Low"
        else:
            severity = "High"

        summary = (
            f"Manglik assessment shows {pct:.2f}% malefic/Manglik strength ({severity}). "
            + ("Mars itself is outside 1/4/7/8/12 from Lagna, so partial influences come from other planetary placements/aspects." if mars_from_lagna not in malefic_houses and is_manglik else "")
            + ("Traditional horoscope matching (Ashtakoot & Manglik cancellation check) is advised before marriage." if is_manglik else "You are free from Mars Manglik Dosha.")
        )

        return ManglikDoshaReport(
            is_manglik=is_manglik,
            severity=severity,  # type: ignore[arg-type]
            total_percentage=pct,
            based_on_house=house_hits,
            based_on_aspects=aspect_hits,
            cancellations=cancellations,
            summary=summary,
            remedies=[
                "Recite Hanuman Chalisa regularly and visit a Hanuman temple on Tuesdays.",
                "Chant Mangal Mantra: 'Om Kram Krim Kraum Sah Bhaumaya Namah' (108 times on Tuesdays).",
                "Install an energized triangular Mangal Yantra in your place of worship.",
                "Offer red masoor dal, jaggery, or sindoor charity on Tuesdays.",
            ],
        )

    @staticmethod
    def _compute_pitra_dosha(
        ascendant: PlanetPosition,
        planets: dict[str, PlanetPosition],
    ) -> PitraDoshaReport:
        """Deterministic evaluation of classical Pitra Dosha combinations."""
        sun = planets["Sun"]
        moon = planets["Moon"]
        rahu = planets["Rahu"]
        ketu = planets["Ketu"]
        saturn = planets["Saturn"]
        jup = planets["Jupiter"]

        ninth_sign = ((ascendant.sign_index - 1 + 8) % 12) + 1
        ninth_lord = RASHI_LORDS[ninth_sign]
        ninth_lord_house = planets[ninth_lord].whole_sign_house

        indicators: list[str] = []
        if sun.sign_index in (rahu.sign_index, ketu.sign_index):
            indicators.append("Sun is conjunct Rahu or Ketu (Grahan/Pitra yoga).")
        if moon.sign_index in (rahu.sign_index, ketu.sign_index):
            indicators.append("Moon is conjunct Rahu or Ketu.")
        if sun.sign_index == saturn.sign_index or ((saturn.whole_sign_house - sun.whole_sign_house) % 12) + 1 == 7:
            indicators.append("Sun and Saturn are in mutual aspect or conjunction.")
        if rahu.whole_sign_house == 9 and ninth_lord_house in (6, 8, 12):
            indicators.append("Rahu occupies 9th house while 9th lord is placed in a Dusthana (6/8/12).")
        elif rahu.whole_sign_house == 9 and (jup.whole_sign_house in (6, 8, 12) or jup.sign_index in (rahu.sign_index, ketu.sign_index)):
            indicators.append("9th house and Guru-karaka both carry Rahu/Dusthana affliction.")

        is_present = len(indicators) >= 1 and (
            sun.sign_index in (rahu.sign_index, ketu.sign_index)
            or sun.sign_index == saturn.sign_index
            or (rahu.whole_sign_house == 9 and ninth_lord_house in (6, 8, 12))
        )

        if is_present:
            summary = "Classical Pitra Dosha indicators are active in your chart. Ancestral blessings and Pitra Tarpan remedies bring marked relief."
        else:
            summary = "Congratulations! Your horoscope is free from major Pitra Dosha afflictions."

        return PitraDoshaReport(
            is_present=is_present,
            indicators=indicators or ["No Sun-Rahu/Ketu Grahan or afflicted 9th-lord Pitra Dosha formed."],
            summary=summary,
            remedies=[
                "Perform Pitra Tarpan with water, black sesame seeds, and Kusha grass on Amavasya.",
                "Offer food and charity to elders, Brahmins, or cows during Pitru Paksha.",
                "Worship Lord Vishnu / Peepal tree on Saturdays and recite Bhagavad Gita Chapter 7.",
            ],
        )

    @staticmethod
    def _compute_sade_sati(
        dob: date,
        jd_birth: float,
        moon: PlanetPosition,
        tz_offset: float,
        ephe_flag: int,
    ) -> SadeSatiReport:
        """Scan 100 years of Saturn sidereal transits via Swiss Ephemeris for exact Sade Sati phases."""
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        moon_sign = moon.sign_index
        rise_sign = ((moon_sign - 2) % 12) + 1
        peak_sign = moon_sign
        set_sign = (moon_sign % 12) + 1

        def _saturn_state(jd: float) -> tuple[int, bool]:
            xx, _ = swe.calc_ut(jd, swe.SATURN, swe.FLG_SIDEREAL | swe.FLG_SPEED | ephe_flag)
            s_num = int((float(xx[0]) % 360.0) // 30.0) + 1
            retro = float(xx[3]) < 0.0
            return s_num, retro

        def _refine_ingress(jd_a: float, jd_b: float, target_a_sign: int) -> float:
            lo, hi = jd_a, jd_b
            for _ in range(18):
                mid = (lo + hi) / 2.0
                s_mid, _ = _saturn_state(mid)
                if s_mid == target_a_sign:
                    lo = mid
                else:
                    hi = mid
            return hi

        events: list[SadeSatiPhaseEvent] = []
        step_days = 5.0
        jd_end = jd_birth + (100.0 * 365.2425)
        jd_cur = jd_birth
        prev_sign, prev_retro = _saturn_state(jd_cur)

        def _phase_of(s: int) -> str | None:
            if s == rise_sign:
                return "RISING"
            if s == peak_sign:
                return "PEAK"
            if s == set_sign:
                return "SETTING"
            return None

        while jd_cur < jd_end:
            jd_next = min(jd_end, jd_cur + step_days)
            next_sign, next_retro = _saturn_state(jd_next)
            if next_sign != prev_sign:
                exact_jd = _refine_ingress(jd_cur, jd_next, prev_sign)
                dt_ev = _revjul_local(exact_jd, tz_offset)
                date_str = f"{dt_ev.day}-{dt_ev.month}-{dt_ev.year}"
                p_prev = _phase_of(prev_sign)
                p_next = _phase_of(next_sign)

                if p_next == "RISING":
                    events.append(
                        SadeSatiPhaseEvent(
                            moon_sign=moon.sign_name,
                            saturn_sign=RASHI_NAMES[next_sign - 1],
                            saturn_retrograde=next_retro,
                            phase="RISING",
                            phase_type="RISINGSTART",
                            date=date_str,
                            summary="Sadesati Rise Phase starting.",
                        )
                    )
                elif p_next == "PEAK":
                    events.append(
                        SadeSatiPhaseEvent(
                            moon_sign=moon.sign_name,
                            saturn_sign=RASHI_NAMES[next_sign - 1],
                            saturn_retrograde=next_retro,
                            phase="PEAK",
                            phase_type="PEAKSTART",
                            date=date_str,
                            summary="Sadesati Peak Phase starting with Rise Phase ending.",
                        )
                    )
                elif p_next == "SETTING":
                    events.append(
                        SadeSatiPhaseEvent(
                            moon_sign=moon.sign_name,
                            saturn_sign=RASHI_NAMES[next_sign - 1],
                            saturn_retrograde=next_retro,
                            phase="SETTING",
                            phase_type="SETTINGSTART",
                            date=date_str,
                            summary="Sadesati Setting Phase starting with Peak Phase ending.",
                        )
                    )
                elif p_prev in ("RISING", "SETTING"):
                    pt = "RISINGEND" if p_prev == "RISING" else "SETTINGEND"
                    lbl = "Rise" if p_prev == "RISING" else "Setting"
                    events.append(
                        SadeSatiPhaseEvent(
                            moon_sign=moon.sign_name,
                            saturn_sign=RASHI_NAMES[next_sign - 1],
                            saturn_retrograde=next_retro,
                            phase=p_prev,
                            phase_type=pt,  # type: ignore[arg-type]
                            date=date_str,
                            summary=f"Sadesati {lbl} Phase ending and with this Sadesati is also ending.",
                        )
                    )
            prev_sign, prev_retro = next_sign, next_retro
            jd_cur = jd_next

        # Current transit Saturn check
        now_utc = datetime.now(timezone.utc)
        jd_now = swe.julday(
            now_utc.year, now_utc.month, now_utc.day,
            now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0,
        )
        cur_sat_sign, cur_sat_retro = _saturn_state(jd_now)
        cur_phase = _phase_of(cur_sat_sign)
        rel_moon = ((cur_sat_sign - moon_sign) % 12) + 1
        if rel_moon in (4, 8):
            dhaiya = f"Active ({'Kantak' if rel_moon == 4 else 'Ashtama'} Shani Dhaiya in {rel_moon}th from Moon)"
        else:
            dhaiya = "Not Currently Under Shani Dhaiya"

        return SadeSatiReport(
            is_present_now=(cur_phase is not None),
            current_phase=cur_phase,
            consideration_date=f"{now_utc.day}-{now_utc.month}-{now_utc.year}",
            natal_moon_sign=moon.sign_name,
            current_saturn_sign=RASHI_NAMES[cur_sat_sign - 1],
            current_saturn_retrograde=cur_sat_retro,
            dhaiya_status=dhaiya,
            events=events,
            remedies=[
                "Respect subordinates, elders, parents, and hardworking service workers.",
                "Recite Shri Hanuman Chalisa regularly, especially on Saturdays and Tuesdays.",
                "Light a mustard oil lamp under a Peepal tree on Saturday evenings.",
                "Donate black urad dal, mustard oil, black sesame seeds, or black cloth to the needy.",
                "Wear an energized Seven-Faced (7 Mukhi) Rudraksha during active Shani transits.",
            ],
        )

    @staticmethod
    def _compute_gemstones(ascendant: PlanetPosition) -> list[GemstoneCard]:
        """Determine Life Stone (1st Lord), Benefic Stone (5th Lord), and Lucky Stone (9th Lord)."""
        lagna_sign = ascendant.sign_index
        h5_sign = ((lagna_sign - 1 + 4) % 12) + 1
        h9_sign = ((lagna_sign - 1 + 8) % 12) + 1

        specs = [
            (
                "LIFE STONE",
                "1st House (Lagna)",
                RASHI_LORDS[lagna_sign],
                "The Ascendant (Lagna) signifies your physical vitality, personality, health, and life path. Wearing the gemstone of the Lagnesh strengthens overall resilience.",
            ),
            (
                "BENEFIC STONE",
                "5th House (Purva Punya)",
                RASHI_LORDS[h5_sign],
                "The Fifth house rules intellect, creativity, higher wisdom, children, and past-life merit. Its lord's gemstone supports clarity and fortunate opportunities.",
            ),
            (
                "LUCKY STONE",
                "9th House (Bhagya Sthana)",
                RASHI_LORDS[h9_sign],
                "The Ninth house is the House of Fortune and Dharma. Wearing the 9th lord's gemstone unlocks luck, mentorship, and auspicious recognition.",
            ),
        ]

        cards: list[GemstoneCard] = []
        for cat, h_ruled, lord, rationale in specs:
            lib = GEMSTONE_LIBRARY.get(lord, GEMSTONE_LIBRARY["Jupiter"])
            cards.append(
                GemstoneCard(
                    category=cat,  # type: ignore[arg-type]
                    stone_name=lib["stone"],
                    planet=lord,
                    house_ruled=h_ruled,
                    rationale=rationale,
                    substitutes=lib["substitutes"],
                    finger=lib["finger"],
                    weight_carats=lib["weight"],
                    day=lib["day"],
                    deity=lib["deity"],
                    metal=lib["metal"],
                    description=lib["description"],
                    time_to_wear=lib["time"],
                    mantra=lib["mantra"],
                    energizing_rituals=lib["rituals"],
                    caution=lib["caution"],
                )
            )
        return cards

    @staticmethod
    def _compute_rudraksha(
        ascendant: PlanetPosition,
        moon: PlanetPosition,
    ) -> RudrakshaRecommendation:
        """Select Rudraksha recommendation based on Moon sign & Nakshatra."""
        rashi_map: dict[int, tuple[int, str, str, str, str]] = {
            1: (3, "Three Faced Rudraksha (Teen Mukhi)", "Agni Dev", "Mars", "|| Om Kleem Namah ||"),
            2: (6, "Six Faced Rudraksha (Chhah Mukhi)", "Lord Kartikeya", "Venus", "|| Om Hreem Hum Namah ||"),
            3: (4, "Four Faced Rudraksha (Char Mukhi)", "Lord Brahma", "Mercury", "|| Om Hreem Namah ||"),
            4: (2, "Two Faced Rudraksha (Do Mukhi)", "Ardhanareeshwara", "Moon", "|| Om Namah ||"),
            5: (12, "Twelve Faced Rudraksha (Barah Mukhi)", "Lord Surya", "Sun", "|| Om Kraum Kshaum Raum Namah ||"),
            6: (4, "Four Faced Rudraksha (Char Mukhi)", "Lord Brahma", "Mercury", "|| Om Hreem Namah ||"),
            7: (6, "Six Faced Rudraksha (Chhah Mukhi)", "Lord Kartikeya", "Venus", "|| Om Hreem Hum Namah ||"),
            8: (3, "Three Faced Rudraksha (Teen Mukhi)", "Agni Dev", "Mars", "|| Om Kleem Namah ||"),
            9: (11, "Eleven Faced Rudraksha (Gyarah Mukhi)", "Ekadash Rudra / Hanuman", "Mars & Jupiter", "|| Om Hreem Hum Namah ||"),
            10: (7, "Seven Faced Rudraksha (Saat Mukhi)", "Goddess Mahalaxmi", "Saturn", "|| Om Hum Namah ||"),
            11: (7, "Seven Faced Rudraksha (Saat Mukhi)", "Goddess Mahalaxmi", "Saturn", "|| Om Hum Namah ||"),
            12: (5, "Five Faced Rudraksha (Panch Mukhi)", "Kalagni Rudra", "Jupiter", "|| Om Hreem Namah ||"),
        }
        mukhi, title, deity, planet, mantra = rashi_map.get(
            moon.sign_index, rashi_map[9]
        )
        return RudrakshaRecommendation(
            mukhi=mukhi,
            title=title,
            ruling_deity=deity,
            ruling_planet=planet,
            mantra=mantra,
            benefits=(
                f"Selected for your Moon sign ({moon.sign_name}) and Ascendant ({ascendant.sign_name}), "
                f"wearing {title} strengthens mental focus, protects against subtle negativity, and aligns your planetary energies with {deity}."
            ),
        )

    @staticmethod
    def _compute_numerology_summary(
        full_name: str,
        dob: date,
        gender: GenderType,
    ) -> KundliNumerologySummary:
        raw = NumerologyEngine().calculate(full_name=full_name or "Seeker", dob=dob, gender=gender)
        rad = raw.mulank
        dest = raw.bhagyank
        # Name number via Chaldean reduction
        name_num = raw.chaldean_name_number if raw.chaldean_name_number else raw.expression_number
        while name_num > 9 and name_num not in (11, 22, 33):
            name_num = sum(int(d) for d in str(name_num))
        if name_num > 9:
            name_num = sum(int(d) for d in str(name_num))

        info = RADICAL_INFO.get(rad, RADICAL_INFO[1])
        ruler = str(info["ruler"])
        return KundliNumerologySummary(
            radical_number=rad,
            destiny_number=dest,
            name_number=name_num,
            radical_ruler=ruler,
            friendly_numbers=list(info["friendly"]),  # type: ignore[arg-type]
            neutral_numbers=list(info["neutral"]),    # type: ignore[arg-type]
            evil_numbers=list(info["evil"]),          # type: ignore[arg-type]
            favourable_days=list(info["days"]),       # type: ignore[arg-type]
            favourable_stone=str(info["stone"]),
            favourable_substone=str(info["substone"]),
            favourable_god=str(info["god"]),
            favourable_metal=str(info["metal"]),
            favourable_color=str(info["color"]),
            favourable_mantra=str(info["mantra"]),
            vastu_direction=str(info["vastu"]),
            personality_summary=(
                f"Your Radical Number (Mulank) is {rad}, governed by {ruler}. Combined with Destiny Number {dest} and Name Number {name_num}, "
                f"you achieve lasting progress through consistency, overcoming initial delays to build durable achievements."
            ),
            fasting_advice=(
                f"Observe regular mindfulness or light fasting on {info['days'][0]} to harmonize {ruler}'s influence, wearing {info['color']} tones."  # type: ignore[index]
            ),
            gayatri_and_dhyan=(
                f"Meditate in the morning facing {info['vastu']} while reciting {info['mantra']} 108 times and worshipping {info['god']}."
            ),
            favourable_timing=(
                f"Important ventures tend to align best on {', '.join(info['days'])} and during solar transits favorable to {ruler}."  # type: ignore[arg-type]
            ),
            vastu_advice=(
                f"For your living space and workspace, facing or prioritizing the {info['vastu']} direction supports focus and prosperity."
            ),
        )

    @staticmethod
    def _compute_varshaphal_5_years(
        dob: date,
        jd_birth: float,
        lat: float,
        lon: float,
        tz_offset: float,
        natal_asc: PlanetPosition,
        natal_sun: PlanetPosition,
        ephe_flag: int,
    ) -> list[VarshaphalYear]:
        """Compute 5-year Tajika Varshaphal (Solar Returns) starting from current completed age."""
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        today = date.today()
        cur_age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        cur_age = max(0, cur_age)

        target_sun_lon = natal_sun.longitude
        results: list[VarshaphalYear] = []

        def _sun_lon(jd: float) -> float:
            xx, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL | ephe_flag)
            return float(xx[0]) % 360.0

        for offset in range(5):
            age = cur_age + offset
            # Approximate tropical solar year length
            jd_guess = jd_birth + age * 365.25636
            # Newton-Raphson / secant refinement to exact natal Sun longitude
            jd = jd_guess
            for _ in range(12):
                cur_lon = _sun_lon(jd)
                diff = ((target_sun_lon - cur_lon + 180.0) % 360.0) - 180.0
                if abs(diff) < 1e-5:
                    break
                jd += diff / 0.985647

            dt_sr = _revjul_local(jd, tz_offset)
            _, ascmc = swe.houses_ex(jd, lat, lon, b"P", swe.FLG_SIDEREAL | ephe_flag)
            v_asc_lon = float(ascmc[0]) % 360.0
            v_asc_sign = int(v_asc_lon // 30.0) + 1
            v_asc_name = RASHI_NAMES[v_asc_sign - 1]

            # Muntha moves 1 sign per completed year from Natal Lagna
            muntha_sign_num = ((natal_asc.sign_index - 1 + age) % 12) + 1
            muntha_sign = RASHI_NAMES[muntha_sign_num - 1]
            muntha_house = ((muntha_sign_num - v_asc_sign) % 12) + 1
            muntha_lord = RASHI_LORDS[muntha_sign_num]

            if muntha_house in (9, 10, 11):
                theme = "Peak Advancement, Career Recognition & Financial Expansion"
                pred = (
                    f"With Muntha strongly placed in the {muntha_house}th house ({muntha_sign}) of your Varsha Kundali "
                    f"({v_asc_name} Varsha Lagna), Year {age+1} favors career breakthroughs, promotions, authority gains, "
                    "and fruitful initiatives."
                )
            elif muntha_house in (1, 2, 3, 5):
                theme = "Growth, Creativity, Personal Confidence & Wealth Accumulation"
                pred = (
                    f"Muntha in the {muntha_house}th house strengthens initiative, family harmony, intellectual pursuits, "
                    "and steady income growth throughout this solar year."
                )
            elif muntha_house in (4, 6, 7):
                theme = "Partnership Calibration, Domestic Focus & Disciplined Effort"
                pred = (
                    f"Muntha in the {muntha_house}th house emphasizes steady work ethic, domestic planning, health vigilance, "
                    "and thoughtful diplomacy in partnerships."
                )
            else:  # 8, 12
                theme = "Consolidation, Inner Transformation, Foreign Links & Careful Budgeting"
                pred = (
                    f"With Muntha transiting the {muntha_house}th house, focus on protecting health, avoiding speculative debt, "
                    "maintaining spiritual discipline, and preparing strategically for the next cycle."
                )

            results.append(
                VarshaphalYear(
                    year_number=age + 1,
                    age=age,
                    solar_return_date=dt_sr.strftime("%d-%m-%Y %H:%M"),
                    varsha_lagna=v_asc_name,
                    muntha_sign=muntha_sign,
                    muntha_house=muntha_house,
                    year_lord=muntha_lord,
                    key_theme=theme,
                    prediction=pred,
                )
            )

        return results
