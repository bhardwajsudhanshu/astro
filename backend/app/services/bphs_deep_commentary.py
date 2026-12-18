"""Deterministic Multi-Directional Chart Commentary Engine for BPHS Rules (0 AI tokens)."""

from __future__ import annotations

from typing import Final

from app.models import LanguageCode
from app.schemas import (
    BhavaLordPlacement,
    PlanetAvasthaState,
    PlanetPosition,
    RawKundliData,
    UpagrahaPosition,
    YogaDetectionResult,
)
from app.services.bphs_clean_translator import (
    BALADI_CLEAN_HI,
    CH25_UPAGRAHA_HI,
    SAYANADI_HI_NAMES,
)
from app.services.hindi_localization import (
    hi_avastha_word,
    hi_dignity,
    hi_nakshatra,
    hi_planet,
    hi_planet_list,
    hi_sign,
)

# ---------------------------------------------------------------------------
# House Life-Direction Banks (Houses 1..12)
# ---------------------------------------------------------------------------

_HOUSE_META_EN: Final[dict[int, dict[str, str]]] = {
    1: {
        "name": "Self, Physique & Life Path",
        "career": "independent authority, personal brand, and self-started leadership roles",
        "wealth": "earning directly through personal initiative and vitality",
        "relations": "how you carry dignity and assert boundaries in partnerships",
        "health": "head, immunity, overall constitution, and physical resilience",
    },
    2: {
        "name": "Wealth, Family & Speech",
        "career": "banking, advisory, teaching, commerce, and voice-driven professions",
        "wealth": "liquid savings, family assets, treasury, and sustained financial accumulation",
        "relations": "extended family lineage, domestic values, and gentle speech",
        "health": "eyes, face, throat, dental strength, and dietary regularity",
    },
    3: {
        "name": "Courage, Skills & Siblings",
        "career": "media, writing, sales, engineering crafts, travel, and entrepreneurship",
        "wealth": "gains multiplied through self-effort, marketing, and bold negotiations",
        "relations": "younger siblings, neighbors, and everyday peer collaboration",
        "health": "shoulders, arms, lungs, nervous stamina, and neck posture",
    },
    4: {
        "name": "Home, Property & Emotional Peace",
        "career": "real estate, architecture, education, agriculture, administration, and homeland roles",
        "wealth": "fixed assets, housing equity, vehicles, and inherited security",
        "relations": "mother, domestic harmony, ancestral roots, and inner contentment",
        "health": "chest, heart space, respiratory ease, and sleep calm",
    },
    5: {
        "name": "Intellect, Creativity & Children",
        "career": "strategy, analytics, consulting, teaching, arts, and speculative skill",
        "wealth": "merit-based bonuses, investments grounded in research, and intellectual IP",
        "relations": "children, romance, mentoring bonds, and noble legacy",
        "health": "upper abdomen, digestion, mental clarity, and heart joy",
    },
    6: {
        "name": "Service, Competition & Health",
        "career": "law, medicine, civil/military service, auditing, operations, and problem-solving",
        "wealth": "steady income via service, debt clearance, and outperforming competitors",
        "relations": "coworkers, maternal relatives, and navigating workplace friction calmly",
        "health": "gut balance, lower abdomen, immunity, and disciplined daily routine",
    },
    7: {
        "name": "Marriage, Partnership & Public Trade",
        "career": "business partnerships, client diplomacy, trade, consulting, and foreign contracts",
        "wealth": "joint ventures, commercial expansion, and spousal/partner support",
        "relations": "spouse character, marriage longevity, and mutual respect in contracts",
        "health": "lower back, kidneys, pelvic vitality, and interpersonal stress balance",
    },
    8: {
        "name": "Longevity, Research & Transformation",
        "career": "deep research, insurance, taxation, surgery, analytics, and occult sciences",
        "wealth": "shared family resources, insurance, inheritance, and cyclical windfalls",
        "relations": "in-laws, deep emotional trust, and resilience through sudden life shifts",
        "health": "longevity, chronic recovery, elimination, and stress regulation",
    },
    9: {
        "name": "Fortune, Dharma & Higher Wisdom",
        "career": "higher academia, law, publishing, global diplomacy, ethics, and advisory",
        "wealth": "providential fortune, long-range prosperity, and ethical patronage",
        "relations": "father, gurus/mentors, spiritual community, and long-distance travel",
        "health": "hips, thighs, optimistic energy, and vitality through righteous living",
    },
    10: {
        "name": "Karma, Profession & Public Rank",
        "career": "executive leadership, government service, management, and public recognition",
        "wealth": "career prestige, promotions, institutional status, and sustained earnings",
        "relations": "superiors, civic standing, and balancing ambition with family time",
        "health": "knees, joints, skeletal endurance, and workload fatigue management",
    },
    11: {
        "name": "Gains, Networks & Aspirations",
        "career": "large-scale networks, tech/commerce platforms, organizations, and growth leads",
        "wealth": "recurring profits, multiple income streams, bonuses, and realized goals",
        "relations": "elder siblings, influential friends, and supportive professional circles",
        "health": "calves, ankles, circulation, and recovery from overexertion",
    },
    12: {
        "name": "Foreign Lands, Charity & Liberation",
        "career": "multinationals, export-import, hospitals, research retreats, and remote work",
        "wealth": "overseas earnings balanced against planned expenditure and philanthropy",
        "relations": "bedroom harmony, solitude needs, and spiritual or distant connections",
        "health": "feet, left eye, deep sleep quality, and subconscious peace",
    },
}

_HOUSE_META_HI: Final[dict[int, dict[str, str]]] = {
    1: {
        "name": "स्वयं, देह एवं जीवन दिशा",
        "career": "स्वतंत्र नेतृत्व, स्व-प्रयास, प्रशासन और व्यक्तिगत प्रतिष्ठा से जुड़े कार्य",
        "wealth": "स्वयं के कौशल, निर्णय क्षमता और आत्मविश्वास से सीधा धनोपार्जन",
        "relations": "साझेदारी में आत्म-सम्मान, स्पष्ट संवाद और संतुलित व्यवहार",
        "health": "सिर, रोग-प्रतिरोधक क्षमता, समग्र प्राण-शक्ति और शारीरिक स्फूर्ति",
    },
    2: {
        "name": "धन, कुटुम्ब एवं वाणी",
        "career": "बैंकिंग, वित्त, परामर्श, शिक्षा, वाणी-प्रधान कार्य और व्यापार",
        "wealth": "स्थायी बचत, पैतृक संचय, कोष-वृद्धि और पारिवारिक संपत्ति",
        "relations": "कुटुम्ब से स्नेह, पारिवारिक संस्कार और मधुर-सत्य वाणी",
        "health": "नेत्र, मुख, कंठ, दंत स्वास्थ्य और नियमित सात्विक आहार",
    },
    3: {
        "name": "पराक्रम, कौशल एवं सहोदर",
        "career": "संचार, मीडिया, लेखन, विपणन, तकनीकी शिल्प और साहसिक उद्यम",
        "wealth": "स्व-पराक्रम, अनुबंध, अल्प-यात्राओं और व्यापारिक पहल से धन लाभ",
        "relations": "छोटे भाई-बहन, पड़ोसी और सहकर्मियों के साथ सहयोग",
        "health": "कंधे, भुजाएं, श्वसन तंत्र, तंत्रिका-ऊर्जा और ग्रीवा का ध्यान",
    },
    4: {
        "name": "सुख, माता, गृह एवं वाहन",
        "career": "रियल एस्टेट, शिक्षा संस्थान, कृषि, प्रशासन और घरेलू आधार वाले कार्य",
        "wealth": "भूमि-भवन, अचल संपत्ति, वाहन सुख और मानसिक सुरक्षा",
        "relations": "माता का सुख-आशीर्वाद, पारिवारिक शांति और घर का वातावरण",
        "health": "वक्ष, हृदय-क्षेत्र, श्वास सहजता और गहरी निद्रा",
    },
    5: {
        "name": "बुद्धि, विद्या, संतान एवं पुण्य",
        "career": "रणनीति, विश्लेषण, परामर्श, शिक्षण, रचनात्मक कला व प्रबंधन",
        "wealth": "बौद्धिक क्षमता, पूर्व-पुण्य और सोच-समझकर किए निवेश से लाभ",
        "relations": "संतान सुख, प्रेम संबंधों में सौम्यता और शिष्यों से सम्मान",
        "health": "पाचन, उदर क्षेत्र, बौद्धिक ताजगी और भावनात्मक संतुलन",
    },
    6: {
        "name": "सेवा, प्रतिस्पर्धा एवं स्वास्थ्य",
        "career": "विधि, चिकित्सा, लोक-सेवा, लेखा, संचालन और समस्या-समाधान कार्य",
        "wealth": "नियमित सेवा-आय, ऋण-मुक्ति और प्रतिस्पर्धाओं में विजय से लाभ",
        "relations": "सहकर्मी, मामा पक्ष और कार्यस्थल के मतभेदों का धैर्यपूर्ण निपटान",
        "health": "पाचन-आंत संतुलन, रोग प्रतिरोध और अनुशासित दिनचर्या",
    },
    7: {
        "name": "विवाह, जीवनसाथी एवं व्यापार",
        "career": "व्यापारिक साझेदारी, ग्राहक-व्यवहार, आयात-निर्यात व अनुबंध-आधारित कार्य",
        "wealth": "साझेदारी उद्यम, व्यापार विस्तार और जीवनसाथी के सहयोग से समृद्धि",
        "relations": "दांपत्य तालमेल, जीवनसाथी का सहयोग और सामाजिक विश्वसनीयता",
        "health": "कमर, गुर्दे व जननांग-ऊर्जा तथा संबंधजन्य तनाव से बचाव",
    },
    8: {
        "name": "आयु, शोध एवं गहन परिवर्तन",
        "career": "गूढ़ शोध, बीमा, कराधान, शल्य-चिकित्सा, डेटा-विश्लेषण व ज्योतिष",
        "wealth": "संयुक्त परिवार कोष, बीमा, पैतृक प्राप्ति और आकस्मिक वित्तीय मोड़",
        "relations": "ससुराल पक्ष से व्यवहार, गहन विश्वास और कठिन बदलावों में धैर्य",
        "health": "दीर्घायु रक्षा, पुराने रोगों से उबरने की शक्ति व तनाव-प्रबंधन",
    },
    9: {
        "name": "भाग्य, धर्म, गुरु एवं उच्च शिक्षा",
        "career": "उच्च शिक्षा, कानून, प्रकाशन, कूटनीति, धर्म-नीति व सलाहकार पद",
        "wealth": "भाग्य-कृपा, दीर्घकालिक समृद्धि और नैतिक मार्ग से धन वृद्धि",
        "relations": "पिता से संबंध, गुरुजनों का आशीर्वाद और लंबी धर्म-यात्राएं",
        "health": "जांघ, नितंब, सकारात्मक जीवन-दृष्टि और आध्यात्मिक स्फूर्ति",
    },
    10: {
        "name": "कर्म, पद, राज्य-सम्मान एवं यश",
        "career": "प्रशासन, सरकारी सेवा, प्रबंधन, उच्च अधिकार और लोक-प्रतिष्ठा",
        "wealth": "पदोन्नति, उच्च कार्य-स्थिति और स्थायी व्यावसायिक आय",
        "relations": "वरिष्ठ अधिकारियों से तालमेल तथा कार्य व परिवार के बीच संतुलन",
        "health": "घुटने, अस्थि-संधि मजबूती और अत्यधिक कार्यभार की थकान से बचाव",
    },
    11: {
        "name": "आय, लाभ, मित्र एवं सिद्धि",
        "career": "विशाल नेटवर्क, तकनीक, व्यापार संघ और लक्ष्य-सिद्धि वाले प्रकल्प",
        "wealth": "निरंतर आय प्रवाह, एकाधिक लाभ स्रोत और महत्वाकांक्षा पूर्ति",
        "relations": "बड़े भाई-बहन, प्रभावशाली मित्र मण्डली और सामाजिक सहयोग",
        "health": "पिंडलियां, टखने, रक्त संचार और श्रम के बाद विश्राम संतुलन",
    },
    12: {
        "name": "विदेश, दान, व्यय एवं मोक्ष",
        "career": "बहुराष्ट्रीय संस्थान, विदेश व्यापार, अस्पताल, आश्रम व शोध-कार्य",
        "wealth": "विदेशी स्रोतों से आय के साथ सुनियोजित व्यय व धर्म-दान संतुलन",
        "relations": "शयन-सुख, एकांत आवश्यकता और आध्यात्मिक या दूरस्थ संबंध",
        "health": "पैर, वाम नेत्र, गहन निद्रा गुणवत्ता और मानसिक विश्रांति",
    },
}

_KARAKAMSA_DEEP_HI: Final[dict[str, dict[str, str]]] = {
    "Aries": {"career": "नेतृत्व, रक्षा, तकनीकी पहल व स्वतंत्र उद्यम", "spirit": "साहस और धर्म-रक्षा के साथ आत्म-अनुशासन"},
    "Taurus": {"career": "वित्त, कृषि, कला, सौंदर्य, रत्न व वैभव क्षेत्र", "spirit": "स्थायित्व, कुटुम्ब धर्म और संयम"},
    "Gemini": {"career": "लेखन, शिक्षण, व्यापार, गणना व संचार माध्यम", "spirit": "शास्त्र-अध्ययन और सत्य वाणी"},
    "Cancer": {"career": "जन-कल्याण, पोषण, जल-संबंधी कार्य, शिक्षा व सलाह", "spirit": "करुणा, भक्ति और मातृ-सेवा"},
    "Leo": {"career": "प्रशासन, राजनीति, राजसेवा व उच्च प्रबंधन", "spirit": "अहंकार-त्याग और निष्पक्ष नेतृत्व"},
    "Virgo": {"career": "चिकित्सा, लेखा, विश्लेषण, शिल्प व न्याय", "spirit": "सेवा भाव, शुद्धता और विवेक"},
    "Libra": {"career": "वाणिज्य, कूटनीति, कला, विधि व साझेदारी व्यापार", "spirit": "न्याय-संतुलन और संबंधों में सौम्यता"},
    "Scorpio": {"career": "गहन शोध, चिकित्सा, गूढ़ शास्त्र व संकट-प्रबंधन", "spirit": "धैर्य, तप और आंतरिक रूपांतरण"},
    "Sagittarius": {"career": "शिक्षण, धर्म-नीति, कानून, परामर्श व उच्च ज्ञान", "spirit": "गुरु-निष्ठा और सत्य मार्ग"},
    "Capricorn": {"career": "संगठन निर्माण, प्रशासन, भूमि-खनिज व दीर्घ परियोजनाएं", "spirit": "निष्काम कर्म और धीरता"},
    "Aquarius": {"career": "जन-संगठन, विज्ञान, सामाजिक कल्याण व नवाचार", "spirit": "लोक-हित और वैराग्यपूर्ण सेवा"},
    "Pisces": {"career": "आध्यात्म, शिक्षण, परामर्श, विदेश कार्य व चिकित्सा", "spirit": "मोक्ष-चिंतन, ईश्वर भक्ति और करुणा"},
}

_KARAKAMSA_DEEP_EN: Final[dict[str, dict[str, str]]] = {
    "Aries": {"career": "leadership, engineering, defense, and pioneering ventures", "spirit": "courage tempered with disciplined fairness"},
    "Taurus": {"career": "finance, real assets, aesthetics, music, and luxury trade", "spirit": "steadiness, gratitude, and family stewardship"},
    "Gemini": {"career": "publishing, teaching, analytics, commerce, and media", "spirit": "scriptural learning and truthful speech"},
    "Cancer": {"career": "public welfare, caregiving, real estate, and advisory", "spirit": "emotional wisdom and protective compassion"},
    "Leo": {"career": "administration, governance, leadership, and authority", "spirit": "selfless stewardship free of ego"},
    "Virgo": {"career": "medicine, accounting, data analysis, law, and crafts", "spirit": "humble service and ethical precision"},
    "Libra": {"career": "commerce, diplomacy, legal mediation, and refined arts", "spirit": "fair balance and harmonious partnerships"},
    "Scorpio": {"career": "deep research, surgery, forensics, and transformation work", "spirit": "inner poise and mastery of crisis"},
    "Sagittarius": {"career": "academia, law, counseling, spiritual philosophy, and travel", "spirit": "faith, mentorship, and principled action"},
    "Capricorn": {"career": "institutional leadership, infrastructure, and long-term strategy", "spirit": "duty-first persistence and humility"},
    "Aquarius": {"career": "large networks, research, civic service, and technology", "spirit": "humanitarian vision and detachment"},
    "Pisces": {"career": "spirituality, counseling, healing, global service, and arts", "spirit": "devotion, charity, and liberation-oriented wisdom"},
}

_PLANET_CAREER_HI: Final[dict[str, str]] = {
    "Sun": "प्रशासन, सरकारी क्षेत्र, नेतृत्व एवं उच्च अधिकार",
    "Moon": "जन-संपर्क, मनःशास्त्र, कला, आतिथ्य व जलीय क्षेत्र",
    "Mars": "तकनीक, भूमि, रक्षा, चिकित्सा-शल्य व पराक्रम क्षेत्र",
    "Mercury": "व्यापार, लेखन, गणित, आईटी, लेखा व संचार क्षेत्र",
    "Jupiter": "शिक्षा, कानून, वित्त-सलाह, धर्म व उच्च प्रबंधन",
    "Venus": "कला, मीडिया, डिज़ाइन, विलासिता, वाहन व साझेदारी",
    "Saturn": "संगठन, न्याय, निर्माण, सेवा व दीर्घकालिक उद्योग",
    "Rahu": "विदेशी तकनीक, डिजिटल प्लेटफॉर्म, नवाचार व शोध",
    "Ketu": "आध्यात्म, सूक्ष्म विश्लेषण, कोडिंग, चिकित्सा व शोध",
}

_PLANET_CAREER_EN: Final[dict[str, str]] = {
    "Sun": "governance, executive authority, and public leadership",
    "Moon": "public outreach, counseling, hospitality, and nurturing fields",
    "Mars": "engineering, property, defense, athletics, and decisive execution",
    "Mercury": "commerce, computing, analytics, writing, finance, and communication",
    "Jupiter": "education, law, institutional finance, advisory, and mentorship",
    "Venus": "arts, design, media, diplomacy, vehicles, and luxury commerce",
    "Saturn": "operations, justice, manufacturing, real estate, and durable institutions",
    "Rahu": "global tech, cross-border ventures, unconventional media, and research",
    "Ketu": "deep specialization, analytics, healing, spiritual study, and precision work",
}


_ASPECT_OFFSETS: Final[dict[str, tuple[int, ...]]] = {
    "Mars": (4, 7, 8),
    "Jupiter": (5, 7, 9),
    "Saturn": (3, 7, 10),
    "Rahu": (5, 7, 9),
    "Ketu": (5, 7, 9),
}


def _d9_status(raw: RawKundliData, p_name: str, is_hi: bool) -> str:
    d1_pos = raw.planets[p_name]
    if d1_pos.navamsa_sign_name == d1_pos.sign_name:
        return f"वर्गोत्तम ({hi_sign(d1_pos.navamsa_sign_name)})" if is_hi else f"Vargottama ({d1_pos.navamsa_sign_name})"
    if is_hi:
        return f"नवांश {hi_sign(d1_pos.navamsa_sign_name)}"
    return f"D9 {d1_pos.navamsa_sign_name}"


def _sav_for_sign_index(raw: RawKundliData, sign_index: int) -> int:
    ce = raw.comprehensive_extras
    if ce is not None and ce.ashtakvarga and len(ce.ashtakvarga.sarvashtakvarga_totals) >= sign_index:
        return ce.ashtakvarga.sarvashtakvarga_totals[sign_index - 1]
    return 25


def _bav_for_planet_sign(raw: RawKundliData, p_name: str, sign_index: int) -> int | None:
    ce = raw.comprehensive_extras
    if ce is not None and ce.ashtakvarga and p_name in ce.ashtakvarga.bhinnashtakvarga:
        tbl = ce.ashtakvarga.bhinnashtakvarga[p_name]
        if len(tbl.totals_by_sign) >= sign_index:
            return tbl.totals_by_sign[sign_index - 1]
    return None


def _planet_timing(raw: RawKundliData, p_name: str, is_hi: bool) -> str:
    cur = raw.vimshottari_dasha.current_active
    md_match = next((m for m in raw.vimshottari_dasha.mahadashas if m.planet == p_name), None)
    active_tags: list[str] = []
    if is_hi:
        if cur.mahadasha == p_name:
            active_tags.append(f"वर्तमान महादशा स्वामी ({cur.mahadasha_end} तक)")
        if cur.antardasha == p_name:
            active_tags.append(f"वर्तमान अंतर्दशा स्वामी ({cur.antardasha_end} तक)")
        if cur.pratyantardasha == p_name:
            active_tags.append(f"सक्रिय प्रत्यंतर ({cur.pratyantardasha_end} तक)")
        if active_tags:
            return "अभी पूर्ण सक्रिय — " + ", ".join(active_tags)
        if md_match:
            return f"महादशा अवधि {md_match.start_date} से {md_match.end_date} तथा प्रत्येक अंतर्दशा में मुख्य फल सक्रिय होंगे।"
        return f"{hi_planet(p_name)} अपनी अंतर्दशा व गोचर में प्रत्यक्ष परिणाम देगा।"
    if cur.mahadasha == p_name:
        active_tags.append(f"Current Mahadasha until {cur.mahadasha_end}")
    if cur.antardasha == p_name:
        active_tags.append(f"Current Antardasha until {cur.antardasha_end}")
    if cur.pratyantardasha == p_name:
        active_tags.append(f"Active Pratyantardasha until {cur.pratyantardasha_end}")
    if active_tags:
        return "Currently active right now — " + ", ".join(active_tags)
    if md_match:
        return f"Primary Mahadasha runs {md_match.start_date} to {md_match.end_date}; triggers prominently during every Antardasha & favorable transit."
    return f"{p_name} activates cleanly during its Antardashas and key transits."


def _aspecting_planets(raw: RawKundliData, house_num: int) -> list[str]:
    out: list[str] = []
    for p_name, pos in raw.planets.items():
        if pos.whole_sign_house == house_num:
            continue
        offsets = _ASPECT_OFFSETS.get(p_name, (7,))
        for off in offsets:
            target = ((pos.whole_sign_house - 1 + off - 1) % 12) + 1
            if target == house_num:
                out.append(p_name)
                break
    return out


def _planet_telemetry_line(raw: RawKundliData, p_name: str, is_hi: bool) -> str:
    ext = raw.bphs_extended
    pos: PlanetPosition = raw.planets[p_name]
    d9_txt = _d9_status(raw, p_name, is_hi)
    sav_val = _sav_for_sign_index(raw, pos.sign_index)
    bav_val = _bav_for_planet_sign(raw, p_name, pos.sign_index)
    sb = ext.shadbala.get(p_name) if ext else None
    conj = [p for p in raw.d1_chart.houses[pos.whole_sign_house - 1].planets_in_house if p != p_name]
    asp = _aspecting_planets(raw, pos.whole_sign_house)
    chalit_diff = pos.whole_sign_house != pos.bhava_chalit_house

    if is_hi:
        parts = [
            f"{hi_planet(p_name)} {hi_sign(pos.sign_name)} ({pos.formatted_degree}, {hi_dignity(pos.dignity)})",
            f"भाव {pos.whole_sign_house}" + (f" (चलित में भाव {pos.bhava_chalit_house})" if chalit_diff else ""),
        ]
        if pos.is_retrograde:
            parts.append("वक्री")
        if pos.is_combust:
            parts.append("सूर्य से अस्त")
        if d9_txt:
            parts.append(d9_txt)
        if sb:
            ratio = sb.total_rupas / max(sb.required_rupas, 0.1)
            parts.append(f"षड्बल {ratio:.2f}x ({'बली' if sb.is_strong else 'सामान्य'})")
        parts.append(f"SAV {sav_val}" + (f" / BAV {bav_val}" if bav_val is not None else ""))
        if conj:
            parts.append(f"युति: {hi_planet_list(conj)}")
        if asp:
            parts.append(f"दृष्टि: {hi_planet_list(asp)}")
        return " | ".join(parts)

    parts = [
        f"{p_name} in {pos.sign_name} ({pos.formatted_degree}, {pos.dignity})",
        f"House {pos.whole_sign_house}" + (f" (shifts to Chalit H{pos.bhava_chalit_house})" if chalit_diff else ""),
    ]
    if pos.is_retrograde:
        parts.append("Vakri (Retrograde)")
    if pos.is_combust:
        parts.append("Combust")
    if d9_txt:
        parts.append(d9_txt)
    if sb:
        ratio = sb.total_rupas / max(sb.required_rupas, 0.1)
        parts.append(f"Shadbala {ratio:.2f}x ({'Strong' if sb.is_strong else 'Developing'})")
    parts.append(f"SAV {sav_val}" + (f" / BAV {bav_val}" if bav_val is not None else ""))
    if conj:
        parts.append(f"Conjunct: {', '.join(conj)}")
    if asp:
        parts.append(f"Aspected by: {', '.join(asp)}")
    return " | ".join(parts)


# ---------------------------------------------------------------------------
# Public Multi-Directional Commentary Builders (All 8 BPHS Sections)
# ---------------------------------------------------------------------------


def build_lagna_commentary(raw: RawKundliData, chapter_num: int, lang: LanguageCode) -> str:
    is_hi = lang == LanguageCode.HI
    ext = raw.bphs_extended
    lagna_sign = raw.ascendant.sign_name
    lord = raw.ascendant.sign_lord
    lord_pos = raw.planets[lord]
    prof = ext.lagna_functional_profile if ext else None
    yk = prof.yogakarakas if prof else []
    fb = prof.functional_benefics if prof else []
    fm = prof.functional_malefics if prof else []
    mk = prof.maraka_planets if prof else []
    cur = raw.vimshottari_dasha.current_active

    if chapter_num == 4:
        if is_hi:
            return "\n".join([
                f"• कुण्डली स्थिति: लग्न {hi_sign(lagna_sign)} ({raw.ascendant.formatted_degree}, नक्षत्र {hi_nakshatra(raw.ascendant.nakshatra.name)} पद {raw.ascendant.nakshatra.pada}) एवं लग्नेश {_planet_telemetry_line(raw, lord, True)}।",
                f"• करियर व आर्थिक दिशा: {hi_sign(lagna_sign)} लग्न जातक को {_PLANET_CAREER_HI.get(lord, '')} में स्वाभाविक दक्षता देता है; लग्नेश के भाव {lord_pos.whole_sign_house} में होने से इसी क्षेत्र से आजीविका व उन्नति जुड़ती है।",
                f"• परिवार, विवाह व स्वास्थ्य: सप्तम भाव में {hi_sign(raw.d1_chart.houses[6].sign_name)} और चतुर्थ में {hi_sign(raw.d1_chart.houses[3].sign_name)} होने से घर-परिवार तथा जीवनसाथी के बीच संवाद व मूल्य सामंजस्य महत्वपूर्ण रहता है; लग्नेश बल शरीर व रोग-प्रतिरोध संभालता है।",
                f"• दशा व मार्गदर्शन: वर्तमान सक्रिय महादशा {hi_planet(cur.mahadasha)} / अंतर्दशा {hi_planet(cur.antardasha)} चल रही है — {hi_planet_list(fb or [lord])} से जुड़े कार्यों को प्राथमिकता दें।",
            ])
        return "\n".join([
            f"• Chart Mechanics: Ascendant {lagna_sign} ({raw.ascendant.formatted_degree}, {raw.ascendant.nakshatra.name} Pada {raw.ascendant.nakshatra.pada}); Lagna Lord {_planet_telemetry_line(raw, lord, False)}.",
            f"• Career & Wealth Direction: {lagna_sign} Lagna naturally suits {_PLANET_CAREER_EN.get(lord, '')}; with Lagna lord placed in House {lord_pos.whole_sign_house} ({lord_pos.sign_name}), lasting status grows directly through House {lord_pos.whole_sign_house} affairs.",
            f"• Family, Marriage & Health: Domestic foundations sit on {raw.d1_chart.houses[3].sign_name} (4th) and partnership on {raw.d1_chart.houses[6].sign_name} (7th), calling for balanced communication; protecting Lagna lord {lord} preserves physical vitality.",
            f"• Timing & Guidance: Active {cur.mahadasha}-{cur.antardasha} Dasha — lean into functional supporters ({', '.join(fb or [lord])}) and keep daily routine aligned with Lagna lord dignity.",
        ])

    # Chapter 34 Functional Nature commentary
    if is_hi:
        return "\n".join([
            f"• शुभ व योगकारक बल: शुभ ग्रह {hi_planet_list(fb)} (योगकारक: {hi_planet_list(yk)}) आपकी कुण्डली में करियर, भाग्य और आर्थिक समृद्धि के मुख्य इंजन हैं।",
            f"• अशुभ व मारक सावधानी: {hi_planet_list(fm)} भाव-स्वामित्व से अकारक फल देते हैं तथा {hi_planet_list(mk)} मारक भूमिका रखते हैं — इनकी दशा में बड़े वित्तीय या स्वास्थ्य जोखिम से बचें।",
            f"• सभी दिशाओं पर प्रभाव: शुभ ग्रहों के रत्न/मंत्र एवं व्यवसाय-निर्णय लाभकारी रहते हैं, जबकि अकारक ग्रहों के लिए केवल शांति व दान-उपाय श्रेष्ठ रहते हैं (अकारक रत्न धारण न करें)।",
            f"• दशा प्राथमिकता: {_planet_timing(raw, fb[0] if fb else lord, True)}",
        ])
    return "\n".join([
        f"• Benefic & Yogakaraka Drivers: Functional benefics {', '.join(fb) or lord} (Yogakaraka: {', '.join(yk) or 'None'}) carry the cleanest authority for career rise, luck, and wealth accumulation.",
        f"• Malefic & Maraka Guardrails: Functional malefics ({', '.join(fm) or 'None'}) and Marakas ({', '.join(mk) or 'None'}) require caution against impulsive debt, disputes, or health neglect during their Antardashas.",
        f"• Cross-Life Rule: Strengthen functional benefics actively (wear/honor their virtues), while keeping functional malefics pacified through charity and discipline rather than gemstones.",
        f"• Timing Priority: {_planet_timing(raw, fb[0] if fb else lord, False)}",
    ])


def build_bhava_lord_commentary(raw: RawKundliData, placement: BhavaLordPlacement, lang: LanguageCode) -> str:
    is_hi = lang == LanguageCode.HI
    lh, ph = placement.lord_house, placement.placed_house
    pname = placement.lord_planet
    sav_ph = _sav_for_sign_index(raw, raw.planets[pname].sign_index)

    if ph in (1, 4, 7, 10):
        pos_class_hi, pos_class_en = "केन्द्र स्थान (मजबूत कार्यान्वयन)", "Kendra/Angle (strong visible manifestation)"
    elif ph in (5, 9):
        pos_class_hi, pos_class_en = "त्रिकोण स्थान (भाग्य व पुण्य सहयोग)", "Trikona/Trine (grace, merit & ease)"
    elif ph in (2, 11):
        pos_class_hi, pos_class_en = "धन/लाभ भाव (आर्थिक वृद्धि व संचय)", "Artha/Wealth House (income & accumulation)"
    elif ph in (3, 6):
        pos_class_hi, pos_class_en = "उपचय/परिश्रम भाव (प्रयास से क्रमशः विजय)", "Upachaya (grows stronger with persistence)"
    else:
        pos_class_hi, pos_class_en = "दुःस्थान 8/12 (शोध, परिवर्तन व विदेश/व्यय)", "Dusthana 8/12 (hidden transformation, foreign or expense)"

    if is_hi:
        src = _HOUSE_META_HI[lh]
        dst = _HOUSE_META_HI[ph]
        return "\n".join([
            f"• कुण्डली स्थिति व बल: {_planet_telemetry_line(raw, pname, True)} — {lh}वें भाव का स्वामी {pos_class_hi} (भाव {ph}, SAV {sav_ph} बिंदु) में गया है।",
            f"• करियर व धन दिशा: '{src['name']}' के विषय सीधे '{dst['name']}' से जुड़ते हैं; अतः {src['career']} का लाभ {dst['wealth']} के माध्यम से प्राप्त होता है।",
            f"• परिवार, विवाह व संबंध: {src['relations']} तथा {dst['relations']} एक-दूसरे को प्रभावित करते हैं — इस भाव-संबंध में पारदर्शिता रखने से पारिवारिक सुख बढ़ता है।",
            f"• स्वास्थ्य व दशा समय: {src['health']} व {dst['health']} का ध्यान रखें। {_planet_timing(raw, pname, True)}",
        ])

    src_en = _HOUSE_META_EN[lh]
    dst_en = _HOUSE_META_EN[ph]
    return "\n".join([
        f"• Chart Mechanics & Cross-Check: {_planet_telemetry_line(raw, pname, False)} — House {lh} lord moves into a {pos_class_en} (SAV {sav_ph} bindus).",
        f"• Career & Wealth Direction: Themes of {src_en['name']} channel directly into {dst_en['name']}; success comes by linking {src_en['career']} with {dst_en['wealth']}.",
        f"• Relationships & Domestic Impact: Connects {src_en['relations']} with {dst_en['relations']}—handling both patiently prevents friction and strengthens support.",
        f"• Health & Dasha Timing: Monitor {src_en['health']} alongside {dst_en['health']}. {_planet_timing(raw, pname, False)}",
    ])


def build_house_commentary(raw: RawKundliData, h_num: int, lang: LanguageCode) -> str:
    is_hi = lang == LanguageCode.HI
    slot = raw.d1_chart.houses[h_num - 1]
    lord = slot.sign_lord
    lord_pos = raw.planets[lord]
    occupants = list(slot.planets_in_house)
    asp = _aspecting_planets(raw, h_num)
    sav_val = _sav_for_sign_index(raw, slot.sign_index)
    sav_tag_hi = "अत्यंत बलवान (28+ बिंदु)" if sav_val >= 28 else ("संतुलित (24-27 बिंदु)" if sav_val >= 24 else "प्रयास-सापेक्ष (<=23 बिंदु)")
    sav_tag_en = "High Support (28+ bindus)" if sav_val >= 28 else ("Balanced (24-27 bindus)" if sav_val >= 24 else "Effort-Sensitive (<=23 bindus)")

    if is_hi:
        hm = _HOUSE_META_HI[h_num]
        occ_str = hi_planet_list(occupants) if occupants else "कोई ग्रह नहीं (भावेश द्वारा संचालित)"
        asp_str = hi_planet_list(asp) if asp else "कोई प्रत्यक्ष ग्रह दृष्टि नहीं"
        return "\n".join([
            f"• भाव बल एवं ग्रह प्रभाव: राशि {hi_sign(slot.sign_name)} | भावेश {hi_planet(lord)} भाव {lord_pos.whole_sign_house} ({hi_dignity(lord_pos.dignity)}) में | स्थित ग्रह: {occ_str} | दृष्टि: {asp_str} | SAV: {sav_val} ({sav_tag_hi})।",
            f"• करियर व आर्थिक फल: यह भाव मुख्यतः {hm['career']} तथा {hm['wealth']} को दिशा देता है। भावेश {hi_planet(lord)} की स्थिति इस क्षेत्र की वास्तविक गति तय करती है।",
            f"• पारिवारिक व सामाजिक दिशा: {hm['relations']} — शुभ दृष्टि या 28+ SAV बिंदु इस क्षेत्र में सहयोग व सम्मान दिलाते हैं।",
            f"• स्वास्थ्य एवं भावेश दशा: {hm['health']} पर ध्यान दें। भावेश की सक्रियता — {_planet_timing(raw, lord, True)}",
        ])

    hm_en = _HOUSE_META_EN[h_num]
    occ_en = ", ".join(occupants) if occupants else "Unoccupied (governed primarily by house lord)"
    asp_en = ", ".join(asp) if asp else "None directly"
    return "\n".join([
        f"• House Strength & Influences: Sign {slot.sign_name} | Lord {lord} sits in H{lord_pos.whole_sign_house} ({lord_pos.dignity}) | Occupants: {occ_en} | Aspects: {asp_en} | SAV: {sav_val} ({sav_tag_en}).",
        f"• Career & Wealth Direction: Directs {hm_en['career']} and {hm_en['wealth']}. Actual yield tracks {lord}'s dignity and House {lord_pos.whole_sign_house} placement.",
        f"• Relationships & Social Direction: Governs {hm_en['relations']}; benefic aspects and SAV points amplify stability here.",
        f"• Health & Timing: Mind {hm_en['health']}. House Lord activation — {_planet_timing(raw, lord, False)}",
    ])


def build_yoga_commentary(raw: RawKundliData, yoga: YogaDetectionResult, lang: LanguageCode) -> str:
    is_hi = lang == LanguageCode.HI
    pls = [p for p in yoga.involved_planets if p in raw.planets]
    tele = "; ".join(_planet_telemetry_line(raw, p, is_hi) for p in pls[:3]) if pls else ""
    timings = " | ".join(f"{hi_planet(p) if is_hi else p}: {_planet_timing(raw, p, is_hi)}" for p in pls[:2]) if pls else ""

    if is_hi:
        return "\n".join([
            f"• योग निर्माण आधार: {tele or 'ग्रह स्थिति के अनुसार योग निर्मित'}।",
            "• करियर व आर्थिक प्रभाव: यह योग अपनी दशा-अंतर्दशा में पदोन्नति, बौद्धिक व आर्थिक उन्नति, सामाजिक प्रतिष्ठा और संसाधनों के विस्तार को बल देता है।",
            "• परिवार व व्यवहार पर असर: यदि योग में शुभ ग्रह (गुरु/शुक्र/बुध/चन्द्र) बलवान व अस्त-मुक्त हों तो पारिवारिक सम्मान व मानसिक स्थिरता भी बढ़ती है; अस्त या पाप-दृष्टि होने पर परिणाम धीरे व परिश्रम से मिलते हैं।",
            f"• सक्रियण समय (दशा): {timings or 'संबंधित ग्रह की महादशा व अंतर्दशा में पूर्ण फल।'}",
        ])

    return "\n".join([
        f"• Participating Planetary Strength: {tele or yoga.details}.",
        "• Career, Status & Wealth: Elevates professional recognition, strategic judgment, and long-term material gains once triggered by Dasha or transit.",
        "• Moderation Check (Combustion / Dusthana / Aspects): Full unobstructed fruit manifests when involved planets are non-combust and backed by Shadbala; otherwise gains arrive after sustained effort.",
        f"• Activation Windows: {timings or 'Peak manifestation occurs during involved planets Mahadasha/Antardasha.'}",
    ])


def build_avastha_commentary(raw: RawKundliData, state: PlanetAvasthaState, lang: LanguageCode) -> str:
    is_hi = lang == LanguageCode.HI
    p = state.planet
    pos = raw.planets[p]
    bal_pct_map = {"Bala": "25%", "Kumara": "50%", "Yuva": "100%", "Vriddha": "10–15% (अनुभव-प्रधान)", "Mrita": "न्यून (प्रयास-सापेक्ष)"}
    bal_pct_en = {"Bala": "25%", "Kumara": "50%", "Yuva": "100%", "Vriddha": "10–15% (advisory wisdom)", "Mrita": "Minimal (requires effort/remedy)"}
    b_key = state.baladi.split("(", 1)[0].strip()

    if is_hi:
        hm = _HOUSE_META_HI[pos.whole_sign_house]
        b_hi = BALADI_CLEAN_HI.get(b_key, hi_avastha_word(b_key))
        s_hi = SAYANADI_HI_NAMES.get(state.sayanadi, state.sayanadi)
        d_hi = hi_avastha_word(state.deeptadi)
        return "\n".join([
            f"• अवस्था व स्थिति सारांश: बालादि '{b_hi}' (~फल क्षमता {bal_pct_map.get(b_key, '50%')}) | दीप्तादि '{d_hi}' | शयनादि '{s_hi}' | {_planet_telemetry_line(raw, p, True)}।",
            f"• करियर व कर्म प्रभाव: भाव {pos.whole_sign_house} ({hm['name']}) में स्थित {hi_planet(p)} अपनी {s_hi} प्रवृत्ति के अनुसार {_PLANET_CAREER_HI.get(p, '')} में परिणाम की शैली तय करता है।",
            f"• संबंध, मन व स्वास्थ्य: जहाँ भाव-फल में विलंब या अस्थिरता दिखे वहाँ {d_hi} मनःस्थिति के अनुरूप धैर्य रखने से पारिवारिक व शारीरिक संतुलन बना रहता है ({hm['health']})।",
            f"• दशा व सुधार उपाय: {hi_planet(p)} की महादशा/अंतर्दशा में नियमित मंत्र-जप, वार के अनुसार दान व सात्विक आचरण से बालादि क्षमता में वृद्धि होती है। {_planet_timing(raw, p, True)}",
        ])

    hm_en = _HOUSE_META_EN[pos.whole_sign_house]
    return "\n".join([
        f"• Tri-Avastha Strength: Baladi '{b_key}' (~{bal_pct_en.get(b_key, '50%')} raw delivery), Deeptadi '{state.deeptadi}', Sayanadi '{state.sayanadi}' | {_planet_telemetry_line(raw, p, False)}.",
        f"• Career & Material Manifestation: Positioned in House {pos.whole_sign_house} ({hm_en['name']}), {p}'s {state.sayanadi} mode shapes how results arrive in {_PLANET_CAREER_EN.get(p, '')}.",
        f"• Relationships & Health Impact: Align decisions with {state.deeptadi} temperament to protect {hm_en['relations']} and watch {hm_en['health']}.",
        f"• Activation & Upliftment: Consistent weekday discipline and mantra practice boost subdued Baladi output. {_planet_timing(raw, p, False)}",
    ])


def build_karakamsa_commentary(raw: RawKundliData, lang: LanguageCode) -> str:
    is_hi = lang == LanguageCode.HI
    ext = raw.bphs_extended
    if ext is None or not ext.chara_karakas:
        return ""
    ak = ext.chara_karakas[0]
    km_sign = ext.karakamsa_sign_name
    d1_ak = raw.planets[ak.planet]

    if is_hi:
        deep = _KARAKAMSA_DEEP_HI.get(km_sign, _KARAKAMSA_DEEP_HI["Pisces"])
        return "\n".join([
            f"• आत्मकारक व कारकांश स्थिति: सर्वाधिक अंश वाला आत्मकारक ग्रह {hi_planet(ak.planet)} ({d1_ak.formatted_degree}, D1 {hi_sign(d1_ak.sign_name)} भाव {d1_ak.whole_sign_house}) नवांश में {hi_sign(km_sign)} राशि (कारकांश) में स्थित है।",
            f"• करियर व आजीविका दिशा (जैमिनी सूत्र): कारकांश {hi_sign(km_sign)} जातक को विशेष रूप से {deep['career']} में स्वाभाविक सिद्धि और दीर्घकालिक मान दिलाता है।",
            f"• परिवार, मूल्य व आध्यात्मिक पथ: जीवन का आंतरिक लक्ष्य {deep['spirit']} से जुड़ा है; ईमानदार आचरण से ही पारिवारिक शांति व यश टिकता है।",
            f"• दशा सक्रियता: {_planet_timing(raw, ak.planet, True)}",
        ])

    deep_en = _KARAKAMSA_DEEP_EN.get(km_sign, _KARAKAMSA_DEEP_EN["Pisces"])
    return "\n".join([
        f"• Atmakaraka Setup: Highest-longitude planet {ak.planet} ({d1_ak.formatted_degree}, D1 House {d1_ak.whole_sign_house} {d1_ak.sign_name}) enters {km_sign} in D9 Navamsa, forming the Jaimini Karakamsa.",
        f"• Vocation & Skill Archetype: {km_sign} Karakamsa excels in {deep_en['career']}, channeling core life ambition into mastery.",
        f"• Soul Lesson, Ethics & Relationships: Spiritual evolution hinges on {deep_en['spirit']}, which directly stabilizes family and long-term reputation.",
        f"• Timing Activation: {_planet_timing(raw, ak.planet, False)}",
    ])


def build_upagraha_commentary(raw: RawKundliData, u_name: str, u_pos: UpagrahaPosition, lang: LanguageCode) -> str:
    is_hi = lang == LanguageCode.HI
    h = u_pos.whole_sign_house
    sav = _sav_for_sign_index(raw, u_pos.sign_index)
    slot_lord = raw.d1_chart.houses[h - 1].sign_lord

    if is_hi:
        hm = _HOUSE_META_HI[h]
        u_hi = CH25_UPAGRAHA_HI.get(u_name, u_name)
        return "\n".join([
            f"• उपग्रह स्थिति: {u_hi} भाव {h} ({hi_sign(u_pos.sign_name)} {u_pos.formatted_degree}, भावेश {hi_planet(slot_lord)}, SAV {sav} बिंदु) में स्थित है।",
            f"• कार्य व भौतिक प्रभाव: भाव {h} से जुड़े '{hm['name']}' विशेषकर {hm['career']} व {hm['wealth']} में सूक्ष्म उत्प्रेरक या परीक्षा का कार्य करता है।",
            f"• संबंध व स्वास्थ्य सावधानी: {hm['relations']} तथा {hm['health']} के प्रति अतिरिक्त सजगता रखने से उपग्रह का नकारात्मक वेग शांत रहता है।",
            f"• संतुलन उपाय: भावेश {hi_planet(slot_lord)} को मर्यादित आचरण, दान एवं इष्ट-स्मरण द्वारा बल देने पर यह उपग्रह शुभ परिणाम ही देता है।",
        ])

    hm_en = _HOUSE_META_EN[h]
    return "\n".join([
        f"• Sensitive Point Telemetry: {u_name} sits in House {h} ({u_pos.sign_name} {u_pos.formatted_degree}, Dispositor {slot_lord}, SAV {sav} bindus).",
        f"• Material & Career Effect: Acts as an invisible karmic catalyst across {hm_en['career']} and {hm_en['wealth']}.",
        f"• Relationship & Health Vigilance: Extra mindfulness in {hm_en['relations']} and {hm_en['health']} keeps subtle friction low.",
        f"• Practical Remedy: Honoring the dispositor ({slot_lord}) through disciplined conduct and quiet charity converts this sensitive point into steady progress.",
    ])


def build_strength_commentary(raw: RawKundliData, chapter_num: int, lang: LanguageCode) -> str:
    is_hi = lang == LanguageCode.HI
    ext = raw.bphs_extended
    if ext is None:
        return ""
    strong = [p for p, s in ext.shadbala.items() if s.is_strong]
    weak = [p for p, s in ext.shadbala.items() if not s.is_strong]
    ce = raw.comprehensive_extras
    sav_totals = ce.ashtakvarga.sarvashtakvarga_totals if ce and ce.ashtakvarga else []
    sav_signs = ce.ashtakvarga.signs if ce and ce.ashtakvarga else []
    high_sav = [f"{hi_sign(s) if is_hi else s}({v})" for s, v in zip(sav_signs, sav_totals) if v >= 30]
    low_sav = [f"{hi_sign(s) if is_hi else s}({v})" for s, v in zip(sav_signs, sav_totals) if v <= 23]
    marakas = ext.lagna_functional_profile.maraka_planets

    def _sb_ratio(p_name: str) -> float:
        sb_item = ext.shadbala[p_name]
        return sb_item.total_rupas / max(sb_item.required_rupas, 0.1)

    if chapter_num == 7:
        if is_hi:
            return "\n".join([
                f"• बली बनाम विकासशील ग्रह: पूर्ण षड्बल ({', '.join(f'{hi_planet(p)} {_sb_ratio(p):.2f}x' for p in strong) or 'संतुलित'}) तथा अतिरिक्त प्रयास योग्य ग्रह ({hi_planet_list(weak) or 'कोई नहीं'})।",
                "• वर्ग तालमेल (D1–D2–D9–D10): होरा (D2) से धन क्षमता, नवांश (D9) से दांपत्य व उत्तरार्ध भाग्य तथा दशमांश (D10) से करियर प्रतिष्ठा पुष्ट होती है — बली ग्रह इन चारों वर्गों में ठोस फल देते हैं।",
                f"• सर्वाष्टकवर्ग (SAV) दिशा: सर्वाधिक बलवान राशियाँ {', '.join(high_sav) or 'संतुलित'} सहज सफलता देती हैं, जबकि {', '.join(low_sav) or 'कोई नहीं'} राशियों से जुड़े भावों में धैर्यपूर्ण श्रम आवश्यक है।",
            ])
        return "\n".join([
            f"• Strong vs Developing Planets: Strong Shadbala ({', '.join(f'{p} {_sb_ratio(p):.2f}x' for p in strong) or 'Balanced'}); Developing ({', '.join(weak) or 'None'}).",
            "• Divisional Integration (D1–D2–D9–D10): Strong planets synchronize material D1 promise with D2 (wealth liquidity), D9 (marriage & second-half stability), and D10 (career authority).",
            f"• SAV Hotspots: Peak bindu signs {', '.join(high_sav) or 'Balanced'} attract organic flow, whereas {', '.join(low_sav) or 'None'} reward steady discipline over shortcuts.",
        ])

    # Chapter 27
    if is_hi:
        return "\n".join([
            f"• षड्बल एवं आयु बल: कम से कम 1.0x अनुपात वाले ग्रह ({hi_planet_list(strong) or 'सभी संतुलित'}) स्वास्थ्य, धन और कार्य में स्थिर सुरक्षा कवच बनाते हैं।",
            f"• मारक स्थान प्रबंधन (द्वितीय व सप्तमेश): मारक ग्रह ({hi_planet_list(marakas)}) सदैव अशुभ नहीं होते; वे धन व संबंध भी देते हैं, केवल उनकी अंतर्दशा में दिनचर्या, खान-पान और जोखिम नियंत्रण पर विशेष ध्यान दें।",
            f"• व्यावहारिक निष्कर्ष: महादशा स्वामी ({hi_planet(raw.vimshottari_dasha.current_active.mahadasha)}) और अंतर्दशा स्वामी ({hi_planet(raw.vimshottari_dasha.current_active.antardasha)}) के षड्बल व भाव के अनुसार वार्षिक लक्ष्य तय करना सर्वोत्तम रहता है।",
        ])
    return "\n".join([
        f"• Endurance Benchmark: Planets at >=1.0x Shadbala ({', '.join(strong) or 'Balanced'}) sustain careers, finances, and vitality smoothly under heavy Dasha demands.",
        f"• Balanced Maraka Handling: 2nd/7th lords ({', '.join(marakas) or 'None'}) primarily grant wealth and partnerships; simply prioritize preventive health checks and stress hygiene during their Antardashas.",
        f"• Strategic Planning: Anchor major decisions to current {raw.vimshottari_dasha.current_active.mahadasha}-{raw.vimshottari_dasha.current_active.antardasha} Dasha strength and high-SAV houses.",
    ])
