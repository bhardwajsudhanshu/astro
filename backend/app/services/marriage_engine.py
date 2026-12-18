"""Deterministic Vedic Marriage Timing, Partner Profile & Relationship Engine (BPHS + Swiss Ephemeris)."""

from __future__ import annotations

import threading
from datetime import date, datetime, timedelta, timezone
from typing import Final

import swisseph as swe

from app.models import LanguageCode
from app.schemas import (
    MarriageAgeTrigger,
    MarriageReport,
    MarriageTimingWindow,
    RawKundliData,
    RelationshipTrajectory,
    SpouseProfile,
)
from app.services.hindi_localization import hi_dignity, hi_planet, hi_planet_list, hi_sign

_SWE_MARRIAGE_LOCK = threading.Lock()

SIGN_NAMES: Final[tuple[str, ...]] = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)

SIGN_LORDS: Final[dict[int, str]] = {
    1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon", 5: "Sun", 6: "Mercury",
    7: "Venus", 8: "Mars", 9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
}

MONTHS_EN: Final[tuple[str, ...]] = (
    "", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
MONTHS_HI: Final[tuple[str, ...]] = (
    "", "जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून",
    "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर",
)

# ---------------------------------------------------------------------------
# Sign-by-Sign Spouse Traits (7th House + D9 7th + 7th Lord Sign)
# ---------------------------------------------------------------------------

_SPOUSE_APPEARANCE_EN: Final[dict[str, str]] = {
    "Aries": "Athletic or medium-lean frame, sharp facial contours, bright expressive eyes, energetic walk, and youthful vigor.",
    "Taurus": "Well-proportioned, graceful features, clear complexion, soothing voice, and composed, dignified bearing.",
    "Gemini": "Slender or tallish build, expressive hands, bright curious eyes, quick smile, and youthful, communicative charm.",
    "Cancer": "Soft oval facial features, luminous expressive eyes, gentle warm smile, medium stature, and nurturing presence.",
    "Leo": "Broad shoulders or regal posture, striking eyes, confident aura, lustrous hair, and proud dignified presence.",
    "Virgo": "Neat, refined, well-groomed appearance, sharp observant eyes, modest grace, and crisp presentation.",
    "Libra": "Balanced symmetry, charming smile, refined aesthetic sense, attractive eyes, and poised social elegance.",
    "Scorpio": "Medium-strong build, magnetic penetrating gaze, defined brows, quiet intensity, and composed strength.",
    "Sagittarius": "Tall or upright build, open bright forehead, optimistic smile, noble posture, and energetic stride.",
    "Capricorn": "Structured, lean-to-medium frame, serious mature eyes, defined cheekbones, and classic understated grace.",
    "Aquarius": "Tallish, distinctive features, thoughtful calm eyes, unconventional yet composed style, and friendly poise.",
    "Pisces": "Soft, dreamy expressive eyes, medium-soft build, gentle radiant warmth, and compassionate aura.",
}

_SPOUSE_APPEARANCE_HI: Final[dict[str, str]] = {
    "Aries": "सुगठित एवं फुर्तीला शरीर, तीखे व स्पष्ट नयन-नक्श, चमकदार आँखें, आत्मविश्वासी चाल और युवा ऊर्जा।",
    "Taurus": "संतुलित और आकर्षक कद-काठी, सौम्य व शांत मुखमण्डल, मधुर वाणी और शालीन व्यक्तित्व।",
    "Gemini": "छरहरा या मध्यम-लंबा कद, भावपूर्ण आँखें, चपल मुस्कान, संवाद-कुशल व युवा आकर्षक छवि।",
    "Cancer": "सौम्य व गोल-अंडाकार मुख, करुणामय बड़ी आँखें, स्नेहपूर्ण मुस्कान और स्निग्ध आभा।",
    "Leo": "प्रभावशाली व्यक्तित्व, चौड़े कंधे या राजसी मुद्रा, तेजस्वी नेत्र, घने केश और गरिमामय उपस्थिति।",
    "Virgo": "सुव्यवस्थित, सलीकेदार व सौम्य रूप-रंग, पैनी-बुद्धिमान आँखें और सादगी में आकर्षण।",
    "Libra": "संतुलित नयन-नक्श, मनमोहक मुस्कान, सुरुचिपूर्ण पहनावा और सामाजिक शिष्टता।",
    "Scorpio": "मध्यम-मजबूत गठन, गहरी व चुंबकीय दृष्टि, स्पष्ट भौंहें और शांत किंतु दृढ़ आभा।",
    "Sagittarius": "ऊँचा या सुडौल कद, चौड़ा व उज्ज्वल ललाट, सकारात्मक मुस्कान और सात्विक गौरव।",
    "Capricorn": "गंभीर व परिपक्व मुख-आकृति, सधा हुआ शरीर, संतुलित चाल और सादगीपूर्ण गरिमा।",
    "Aquarius": "लंबा या विशिष्ट व्यक्तित्व, चिंतनशील शांत नेत्र, आधुनिक किंतु सरल शैली और मैत्रीपूर्ण भाव।",
    "Pisces": "भावुक व सुंदर बड़ी आँखें, कोमल मुख-आभा, सौम्य कद-काठी और करुणापूर्ण मुस्कान।",
}

_SIGN_TEMPERAMENT_EN: Final[dict[str, str]] = {
    "Aries": "proactive, straightforward, courageous, and protective of family.",
    "Taurus": "loyal, practical, comfort-loving, patient, and steadfast in commitments.",
    "Gemini": "witty, adaptable, well-read, conversational, and mentally engaging.",
    "Cancer": "caring, family-oriented, emotionally intuitive, and deeply protective.",
    "Leo": "generous, proud, principled, warm-hearted, and naturally leadership-oriented.",
    "Virgo": "thoughtful, analytical, dutiful, organized, and attentive to details.",
    "Libra": "diplomatic, fairness-minded, socially graceful, artistic, and partnership-driven.",
    "Scorpio": "deeply loyal, private, intuitive, resilient, and fiercely devoted once bonded.",
    "Sagittarius": "ethical, optimistic, philosophical, freedom-respecting, and growth-oriented.",
    "Capricorn": "responsible, ambitious, grounded, disciplined, and reliable in crises.",
    "Aquarius": "independent-minded, egalitarian, progressive, intellectual, and humane.",
    "Pisces": "compassionate, imaginative, spiritually inclined, gentle, and forgiving.",
}

_SIGN_TEMPERAMENT_HI: Final[dict[str, str]] = {
    "Aries": "स्पष्टवादी, साहसी, पहल करने वाला और परिवार की रक्षा में तत्पर।",
    "Taurus": "निष्ठावान, व्यावहारिक, धैर्यशील, कला-प्रेमी और वचन का पक्का।",
    "Gemini": "बौद्धिक, विनोदी, बहुमुखी, सुशिक्षित और सहज संवाद करने वाला।",
    "Cancer": "संवेदनशील, परिवार-केन्द्रित, करुणाशील और भावनात्मक रूप से समर्पित।",
    "Leo": "उदार, स्वाभिमानी, सिद्धांतनिष्ठ, स्नेही और स्वाभाविक नेतृत्व गुणों वाला।",
    "Virgo": "विवेकशील, विश्लेषणात्मक, कर्तव्यनिष्ठ, सुव्यवस्थित और सहयोगी।",
    "Libra": "संतुलित, न्यायप्रिय, मधुर-व्यवहार कुशल, कलात्मक और सामंजस्य-प्रिय।",
    "Scorpio": "अत्यंत निष्ठावान, गहन विचारक, निजता-प्रिय और संकट में अडिग साथ देने वाला।",
    "Sagittarius": "धार्मिक-नैतिक, आशावादी, ज्ञान-प्रिय, उदार और प्रगतिशील।",
    "Capricorn": "जिम्मेदार, मेहनती, महत्वाकांक्षी, यथार्थवादी और हर परिस्थिति में विश्वसनीय।",
    "Aquarius": "स्वतंत्र विचारक, समदर्शी, मानवीय, बौद्धिक और आधुनिक दृष्टिकोण वाला।",
    "Pisces": "दयालु, आध्यात्मिक, कल्पनाशील, क्षमाशील और शांत स्वभाव का।",
}

_DIRECTION_BY_SIGN: Final[dict[int, tuple[str, str]]] = {
    1: ("East", "पूर्व दिशा"),
    5: ("East", "पूर्व दिशा"),
    9: ("East", "पूर्व दिशा"),
    2: ("South", "दक्षिण दिशा"),
    6: ("South", "दक्षिण दिशा"),
    10: ("South", "दक्षिण दिशा"),
    3: ("West", "पश्चिम दिशा"),
    7: ("West", "पश्चिम दिशा"),
    11: ("West", "पश्चिम दिशा"),
    4: ("North", "उत्तर दिशा"),
    8: ("North", "उत्तर दिशा"),
    12: ("North", "उत्तर दिशा"),
}

_CAREER_BY_PLANET_EN: Final[dict[str, str]] = {
    "Sun": "government service, administration, medicine, management, or reputable leadership",
    "Moon": "healthcare, hospitality, HR/counseling, education, arts, or public service",
    "Mars": "engineering, technology, defense/police, architecture, surgery, or entrepreneurship",
    "Mercury": "finance, accounting, IT/software, commerce, teaching, writing, or consulting",
    "Jupiter": "academia, law, banking/wealth advisory, civil service, or counseling",
    "Venus": "design, media, fashion, luxury commerce, architecture, music, or diplomacy",
    "Saturn": "operations, manufacturing, judiciary/law, infrastructure, corporate management, or government",
    "Rahu": "multinational tech, analytics, aviation/foreign trade, media, or specialized engineering",
    "Ketu": "research, medicine, coding, spiritual/academic fields, or specialized technical crafts",
}

_CAREER_BY_PLANET_HI: Final[dict[str, str]] = {
    "Sun": "सरकारी सेवा, प्रशासन, चिकित्सा, उच्च प्रबंधन या प्रतिष्ठित नेतृत्व क्षेत्र",
    "Moon": "स्वास्थ्य सेवा, आतिथ्य, शिक्षा, परामर्श, कला या जन-कल्याण कार्य",
    "Mars": "इंजीनियरिंग, तकनीक, रक्षा/पुलिस, वास्तुकला, शल्य-चिकित्सा या स्वतंत्र उद्यम",
    "Mercury": "वित्त, लेखा, आईटी/सॉफ्टवेयर, व्यापार, शिक्षण, लेखन या सलाहकार क्षेत्र",
    "Jupiter": "शिक्षा-अध्यापन, कानून, बैंकिंग, प्रशासनिक सेवा या ज्ञान-परामर्श",
    "Venus": "डिज़ाइन, मीडिया, कला, वास्तुकला, फैशन, आभूषण या कूटनीति",
    "Saturn": "उद्योग, न्याय/कानून, निर्माण, कॉर्पोरेट प्रबंधन या दीर्घकालिक सरकारी कार्य",
    "Rahu": "बहुराष्ट्रीय तकनीक, डिजिटल प्लेटफॉर्म, विदेश व्यापार, शोध या मीडिया",
    "Ketu": "शोध, चिकित्सा, सॉफ्टवेयर/कोडिंग, शिक्षण या सूक्ष्म तकनीकी विशेषज्ञता",
}


def _house_dist(from_sign: int, to_sign: int) -> int:
    return ((to_sign - from_sign) % 12) + 1


def _has_aspect(from_sign: int, to_sign: int, planet_name: str) -> bool:
    dist = _house_dist(from_sign, to_sign)
    if planet_name == "Jupiter":
        return dist in (1, 5, 7, 9)
    if planet_name == "Saturn":
        return dist in (1, 3, 7, 10)
    if planet_name == "Mars":
        return dist in (1, 4, 7, 8)
    return dist in (1, 7)


def _find_dasha_at(raw: RawKundliData, target_dt: date) -> tuple[str, str, str]:
    for md in raw.vimshottari_dasha.mahadashas:
        if md.start_date <= target_dt <= md.end_date:
            for ad in md.antardashas:
                if ad.start_date <= target_dt <= ad.end_date:
                    for pd in ad.pratyantardashas:
                        if pd.start_date <= target_dt <= pd.end_date:
                            return md.planet, ad.planet, pd.planet
                    return md.planet, ad.planet, ad.planet
            return md.planet, md.planet, md.planet
    cur = raw.vimshottari_dasha.current_active
    return cur.mahadasha, cur.antardasha, cur.pratyantardasha


class MarriageAnalysisEngine:
    """Computes complete deterministic Marriage Timing, Partner & Relationship Report."""

    @classmethod
    def evaluate(
        cls,
        raw: RawKundliData,
        *,
        gender: str = "other",
        language: LanguageCode = LanguageCode.EN,
        reference_date: date | None = None,
    ) -> MarriageReport:
        is_hi = language == LanguageCode.HI
        today = reference_date or datetime.now(timezone.utc).date()
        dob = datetime.fromisoformat(raw.birth_datetime_local[:10]).date()

        h7 = raw.d1_chart.houses[6]
        h2 = raw.d1_chart.houses[1]
        h5 = raw.d1_chart.houses[4]
        h11 = raw.d1_chart.houses[10]
        h7_sign_idx = h7.sign_index
        h7_sign_name = h7.sign_name
        lord7 = h7.sign_lord
        lord7_pos = raw.planets[lord7]

        d9_h7 = raw.d9_chart.houses[6]
        d9_h7_sign_idx = d9_h7.sign_index
        d9_h7_lord = d9_h7.sign_lord

        venus_pos = raw.planets["Venus"]
        jup_pos = raw.planets["Jupiter"]
        lagna_lord = raw.ascendant.sign_lord
        lagna_lord_pos = raw.planets[lagna_lord]

        ext = raw.bphs_extended
        ce = raw.comprehensive_extras

        # Upapada (UL) & Darakaraka (DK)
        ul_item = next((p for p in ext.bhava_padas if p.code == "UL"), None) if ext else None
        ul_sign_idx = ul_item.sign_index if ul_item else h11.sign_index
        ul_lord = SIGN_LORDS[ul_sign_idx]
        ul_2nd_idx = (ul_sign_idx % 12) + 1
        ul_2nd_planets = [p for p, pl in raw.planets.items() if pl.sign_index == ul_2nd_idx]

        dk_item = ext.chara_karakas[-1] if (ext and ext.chara_karakas) else None
        dk_planet = dk_item.planet if dk_item else ("Jupiter" if gender == "female" else "Venus")
        primary_karaka = "Jupiter" if gender == "female" else "Venus"

        # ------------------------------------------------------------------
        # 1. Love vs Arranged / Marriage Type & Marital Happiness Score
        # ------------------------------------------------------------------
        score = 68.0
        love_points = 0
        arranged_points = 0

        lord5 = h5.sign_lord
        lord5_pos = raw.planets[lord5]
        if lord5_pos.whole_sign_house == 7 or lord7_pos.whole_sign_house == 5:
            love_points += 3
        if lord5_pos.whole_sign_house == lord7_pos.whole_sign_house:
            love_points += 2
        if venus_pos.whole_sign_house in (1, 5, 7, 11) or "Rahu" in h7.planets_in_house or "Rahu" in h5.planets_in_house:
            love_points += 2
        if raw.planets["Moon"].whole_sign_house in (5, 7):
            love_points += 1
        if "Jupiter" in h7.planets_in_house or _has_aspect(jup_pos.sign_index, h7_sign_idx, "Jupiter"):
            arranged_points += 2
            score += 9.0
        if lord7_pos.dignity in ("exalted", "own_sign", "moolatrikona", "friend"):
            score += 8.0
            arranged_points += 1
        elif lord7_pos.dignity in ("debilitated", "enemy"):
            score -= 7.0

        karaka_pos = raw.planets[primary_karaka]
        if karaka_pos.dignity in ("exalted", "own_sign", "moolatrikona", "friend"):
            score += 7.0
        elif karaka_pos.dignity in ("debilitated", "enemy"):
            score -= 6.0

        sav_h7 = (
            ce.ashtakvarga.sarvashtakvarga_totals[h7_sign_idx - 1]
            if (ce and ce.ashtakvarga and len(ce.ashtakvarga.sarvashtakvarga_totals) >= h7_sign_idx)
            else 25
        )
        if sav_h7 >= 28:
            score += 6.0
        elif sav_h7 <= 22:
            score -= 5.0

        manglik_present = ce.manglik_dosha.is_manglik if (ce and ce.manglik_dosha) else False
        manglik_pct = ce.manglik_dosha.total_percentage if (ce and ce.manglik_dosha) else 0.0
        if manglik_present and manglik_pct > 25:
            score -= 4.0

        malefics_in_7 = [p for p in h7.planets_in_house if p in ("Mars", "Saturn", "Rahu", "Ketu", "Sun")]
        benefics_in_7 = [p for p in h7.planets_in_house if p in ("Jupiter", "Venus", "Mercury", "Moon")]
        score += len(benefics_in_7) * 4.5 - len(malefics_in_7) * 3.5

        if any(p in ("Jupiter", "Venus", "Mercury", "Moon") for p in ul_2nd_planets):
            score += 5.0
        if any(p in ("Saturn", "Mars", "Rahu", "Ketu") for p in ul_2nd_planets):
            score -= 3.5

        happiness_score = int(max(38, min(95, round(score))))

        if love_points >= 4:
            marriage_type = (
                "प्रेम / स्व-चयित विवाह (Love or Self-Chosen Alliance)"
                if is_hi
                else "Love / Self-Chosen Marriage (5th–7th / Venus Resonance)"
            )
        elif love_points >= 2 and arranged_points >= 2:
            marriage_type = (
                "प्रेम-सह-पारिवारिक सहमति (परिचित/कार्यक्षेत्र से मिलन व परिवार की स्वीकृति)"
                if is_hi
                else "Blend of Self-Choice & Family Blessing (Known Circle → Arranged Approval)"
            )
        else:
            marriage_type = (
                "पारिवारिक / सुव्यवस्थित विवाह (गुरुजनों एवं कुटुम्ब के माध्यम से)"
                if is_hi
                else "Family-Guided / Traditional Arranged Union (Respectable Lineage Focus)"
            )

        # ------------------------------------------------------------------
        # 2. BPHS Chapter 18 Age Rules (Shlokas 28–34) & Delay Check
        # ------------------------------------------------------------------
        bphs_age_rules: list[MarriageAgeTrigger] = []
        lord2 = h2.sign_lord
        lord2_pos = raw.planets[lord2]
        lord8 = raw.d1_chart.houses[7].sign_lord
        lord8_pos = raw.planets[lord8]
        lord11 = h11.sign_lord
        lord11_pos = raw.planets[lord11]
        rahu_pos = raw.planets["Rahu"]

        c28 = lord2_pos.whole_sign_house == 11 and lagna_lord_pos.whole_sign_house == 10
        c29 = lord2_pos.whole_sign_house == 11 and lord11_pos.whole_sign_house == 2
        c30 = venus_pos.whole_sign_house == 2 and (raw.planets[venus_pos.sign_lord].whole_sign_house == raw.planets["Mars"].whole_sign_house)
        c31 = lord7_pos.whole_sign_house == 12 and lagna_lord_pos.navamsa_sign_index == d9_h7_sign_idx
        c32 = lord8_pos.whole_sign_house == 7 and venus_pos.navamsa_sign_index == raw.d9_chart.ascendant_sign_index
        c33 = venus_pos.whole_sign_house == 5 and rahu_pos.whole_sign_house in (5, 9)
        c34 = venus_pos.whole_sign_house == 1 and lord7_pos.whole_sign_house == 7

        sat_delay = (
            raw.planets["Saturn"].whole_sign_house in (1, 7)
            or _has_aspect(raw.planets["Saturn"].sign_index, h7_sign_idx, "Saturn")
            or _has_aspect(raw.planets["Saturn"].sign_index, lord7_pos.sign_index, "Saturn")
            or lord7_pos.whole_sign_house in (6, 8, 12)
        )

        rules_spec = [
            ("BPHS Ch.18 S.28–29", ("15–21 वर्ष (शीघ्र योग)", "15–21 yrs (Early)"), c28 or c29,
             ("द्वितीयेश और एकादशेश के शुभ संबंध से शीघ्र विवाह योग बनता है (आधुनिक समय में 21–24 वर्ष के समतुल्य)।" if is_hi else "2nd/11th lord mutual prosperity triggers early readiness (modern equivalent ~21–24 yrs).")),
            ("BPHS Ch.18 S.30", ("22वां या 27वां वर्ष", "22nd or 27th year"), c30 or venus_pos.whole_sign_house in (2, 7),
             ("द्वितीय/सप्तम भाव में शुक्र व मंगल-ऊर्जा का प्रभाव युवावस्था या 27वें वर्ष के आसपास प्रबल विवाह अवसर देता है।" if is_hi else "Venus energizing 2nd/7th houses creates active marriage openings around age 22 or 27.")),
            ("BPHS Ch.18 S.31", ("23वां या 26वां वर्ष", "23rd or 26th year"), c31 or lord7_pos.whole_sign_house in (9, 12),
             ("सप्तमेश तथा नवांश लग्नेश-सप्तम संबंध से 23 से 26 वर्ष या दूरस्थ/विदेश-संबंधी योग बनते हैं।" if is_hi else "7th lord in 12th/9th or D9 Navamsa link activates around ages 23–26 or brings distant/cross-region union.")),
            ("BPHS Ch.18 S.32", ("25वां या 33वां वर्ष", "25th or 33rd year"), c32 or sat_delay,
             ("शनि की दृष्टि/प्रभाव अथवा अष्टम-नवांश संबंध विवाह में परिपक्वता लाता है और 25–33 वर्ष के मध्य स्थायी संबंध कराता है।" if is_hi else "Saturnine/8th-house influence favors mature stability, pointing toward ages 25 or 28–33.")),
            ("BPHS Ch.18 S.33–34", ("27वां से 31वां वर्ष", "27th–31st year"), c33 or c34 or lord7_pos.is_retrograde,
             ("शुक्र-लग्न/पंचम या वक्री सप्तमेश होने पर करियर स्थिरता के बाद 27–31 वर्ष में परिपक्व एवं सुदृढ़ विवाह होता है।" if is_hi else "Venus in Lagna/5th, Rahu trinal link, or Vakri 7th lord places marriage after career establishment (~27–31 yrs).")),
        ]
        for ref, age_pair, hit, desc in rules_spec:
            bphs_age_rules.append(
                MarriageAgeTrigger(
                    bphs_ref=ref,
                    indicated_age=age_pair[0] if is_hi else age_pair[1],
                    applies_strongly=hit,
                    rule_explanation=desc,
                )
            )

        age_now_years = (today - dob).days / 365.2425
        if age_now_years >= 31.0:
            timing_horizon = (
                f"वर्तमान सक्रिय चक्र (आयु {int(age_now_years)} वर्ष): आगामी दशा-गोचर संयोग से 1–3 वर्षों में प्रबल योग"
                if is_hi
                else f"Active Adult Cycle (Age {int(age_now_years)}): Strongest upcoming alignment opens over the next 1–3 years"
            )
        elif sat_delay or lord7_pos.is_retrograde:
            timing_horizon = (
                "परिपक्व व स्थिर विवाह समय (सामान्यतः 27–33 वर्ष के मध्य सर्वाधिक अनुकूल)"
                if is_hi
                else "Mature & Stable Timing (Strongest window between ages 27–33 after career grounding)"
            )
        elif c28 or c29 or (benefics_in_7 and not malefics_in_7):
            timing_horizon = (
                "शीघ्र से मध्यम विवाह समय (23–28 वर्ष के मध्य सहज योग)"
                if is_hi
                else "Timely to Early Window (Smooth openings between ages 23–28)"
            )
        else:
            timing_horizon = (
                "संतुलित विवाह समय (25–30 वर्ष के मध्य प्रबल योग)"
                if is_hi
                else "Balanced Timing Horizon (Prime alignment around ages 25–30)"
            )

        # ------------------------------------------------------------------
        # 3. Real Swiss Ephemeris 7-Year Month-by-Month Scanner (Dasha + Double Transit)
        # ------------------------------------------------------------------
        marriage_significators: set[str] = {
            lord7, lord2, lord11, primary_karaka, "Venus", "Jupiter",
            d9_h7_lord, dk_planet, ul_lord, *h7.planets_in_house,
        }
        core_targets: set[int] = {h7_sign_idx, lord7_pos.sign_index, d9_h7_sign_idx}
        target_signs: set[int] = {*core_targets, raw.ascendant.sign_index}

        if age_now_years < 18.0:
            scan_start_date = date(dob.year + 21, 1, 15)
        else:
            scan_start_date = date(today.year, today.month, 15)

        ephe_bit = swe.FLG_SWIEPH if raw.ephemeris_mode == "SWIEPH" else swe.FLG_MOSEPH
        monthly_hits: list[dict] = []

        with _SWE_MARRIAGE_LOCK:
            swe.set_sid_mode(swe.SIDM_LAHIRI)
            for m_offset in range(84):  # 7-year scan
                total_m = (scan_start_date.month - 1) + m_offset
                yr = scan_start_date.year + (total_m // 12)
                mo = (total_m % 12) + 1
                m_mid = date(yr, mo, 15)
                jd = swe.julday(yr, mo, 15, 6.5)

                jup_lon = swe.calc_ut(jd, swe.JUPITER, ephe_bit | swe.FLG_SIDEREAL)[0][0] % 360.0
                sat_lon = swe.calc_ut(jd, swe.SATURN, ephe_bit | swe.FLG_SIDEREAL)[0][0] % 360.0
                sun_lon = swe.calc_ut(jd, swe.SUN, ephe_bit | swe.FLG_SIDEREAL)[0][0] % 360.0

                jup_sign = int(jup_lon // 30) + 1
                sat_sign = int(sat_lon // 30) + 1
                sun_sign = int(sun_lon // 30) + 1

                md, ad, pd = _find_dasha_at(raw, m_mid)
                dasha_pts = 0
                if ad in marriage_significators:
                    dasha_pts += 24 if ad in (lord7, primary_karaka, dk_planet, d9_h7_lord) else 16
                if md in marriage_significators:
                    dasha_pts += 14 if md in (lord7, primary_karaka, "Venus", "Jupiter") else 9
                if pd in marriage_significators:
                    dasha_pts += 12 if pd in (lord7, primary_karaka, dk_planet) else 8

                jup_hits = [ts for ts in target_signs if _has_aspect(jup_sign, ts, "Jupiter")]
                sat_hits = [ts for ts in target_signs if _has_aspect(sat_sign, ts, "Saturn")]
                jup_core = any(ts in core_targets for ts in jup_hits)
                sat_core = any(ts in core_targets for ts in sat_hits)

                transit_pts = 0
                if jup_hits:
                    transit_pts += 16 if jup_core else 10
                if sat_hits:
                    transit_pts += 11 if sat_core else 6
                is_double_transit = bool(jup_core and sat_hits) or bool(sat_core and jup_hits)
                if is_double_transit:
                    transit_pts += 11  # True Double Transit on H7 / 7th-Lord / D9-H7

                # BAV / SAV support for Jupiter's transit sign
                jup_bav = (
                    ce.ashtakvarga.bhinnashtakvarga["Jupiter"].totals_by_sign[jup_sign - 1]
                    if (ce and ce.ashtakvarga and "Jupiter" in ce.ashtakvarga.bhinnashtakvarga)
                    else 4
                )
                if jup_bav >= 5:
                    transit_pts += 4

                # Solar wedding-month harmony (Sun trine/kendra to 7th, outside Sagittarius/Pisces Kharmas)
                sun_dist_7 = _house_dist(h7_sign_idx, sun_sign)
                sun_bonus = 5 if (sun_dist_7 in (1, 2, 5, 7, 9, 10, 11) and sun_sign not in (9, 12)) else 1

                m_score = min(96, dasha_pts + transit_pts + sun_bonus)
                monthly_hits.append({
                    "year": yr,
                    "month": mo,
                    "date": m_mid,
                    "score": m_score,
                    "md": md,
                    "ad": ad,
                    "pd": pd,
                    "jup_sign": jup_sign,
                    "sat_sign": sat_sign,
                    "double_transit": is_double_transit,
                    "jup_core": jup_core,
                })

        # Select top months dynamically and merge natural consecutive runs without orphan splits
        scores_sorted = sorted((m["score"] for m in monthly_hits), reverse=True)
        quantile_val = scores_sorted[min(18, len(scores_sorted) - 1)]
        cutoff = max(56, quantile_val) if scores_sorted[0] >= 56 else scores_sorted[min(8, len(scores_sorted) - 1)]

        runs: list[list[dict]] = []
        current_run: list[dict] = []
        for item in monthly_hits:
            if item["score"] >= cutoff:
                current_run.append(item)
            else:
                if current_run:
                    runs.append(current_run)
                    current_run = []
        if current_run:
            runs.append(current_run)

        # If a continuous run exceeds 5 months, extract its highest-scoring 4-month contiguous peak
        raw_windows: list[list[dict]] = []
        for run in runs:
            if len(run) <= 5:
                raw_windows.append(run)
            else:
                best_sub = max(
                    (run[i : i + 4] for i in range(len(run) - 3)),
                    key=lambda sub: sum(x["score"] for x in sub),
                )
                raw_windows.append(best_sub)

        # Rank windows by peak + double transit synergy, pick top 6 chronologically
        ranked_windows = sorted(
            raw_windows,
            key=lambda g: max(x["score"] for x in g) + (4 if any(x["double_transit"] for x in g) else 0),
            reverse=True,
        )[:6]
        ranked_windows.sort(key=lambda g: (g[0]["year"], g[0]["month"]))

        best_month_windows: list[MarriageTimingWindow] = []
        year_scores: dict[int, float] = {}
        for grp in ranked_windows:
            first, last = grp[0], grp[-1]
            peak = max(grp, key=lambda x: x["score"])
            yr_lbl = str(first["year"]) if first["year"] == last["year"] else f"{first['year']}–{last['year']}"
            m_arr = MONTHS_HI if is_hi else MONTHS_EN
            if len(grp) == 1:
                m_win = f"{m_arr[first['month']]} {first['year']}"
            else:
                m_win = f"{m_arr[first['month']]} {first['year']} – {m_arr[last['month']]} {last['year']}"

            last_day = (date(last["year"] + (1 if last["month"] == 12 else 0), (last["month"] % 12) + 1, 1) - timedelta(days=1))
            s_date = date(first["year"], first["month"], 1).isoformat()
            e_date = last_day.isoformat()

            avg_score = int(round(sum(x["score"] for x in grp) / len(grp)))
            top_score = int(peak["score"])
            for x in grp:
                year_scores[x["year"]] = year_scores.get(x["year"], 0.0) + x["score"] + (x["score"] * 0.25 if x == peak else 0.0)

            if is_hi:
                dasha_str = f"{hi_planet(peak['md'])} महादशा / {hi_planet(peak['ad'])} अंतर्दशा / {hi_planet(peak['pd'])} प्रत्यंतर"
                j_s = hi_sign(SIGN_NAMES[peak["jup_sign"] - 1])
                s_s = hi_sign(SIGN_NAMES[peak["sat_sign"] - 1])
                dt_txt = "दोहरा गोचर (गुरु + शनि दोनों विवाह भाव/सप्तमेश को सक्रिय कर रहे हैं)" if peak["double_transit"] else "गुरु एवं सूर्य गोचर सहयोग"
                transit_str = f"गुरु {j_s} में, शनि {s_s} में — {dt_txt}"
                tier = "सर्वोच्च विवाह योग (Peak)" if top_score >= 78 else ("प्रबल योग (Strong)" if top_score >= 66 else "सहयोगी अवधि (Secondary)")
                reason = (
                    f"{m_win} के मध्य {dasha_str} सक्रिय रहती है और {j_s} से गुरु गोचर लग्न/सप्तम/नवांश को आशीर्वाद देता है; "
                    "रिश्ता तय होने, सगाई और विवाह समारोह हेतु अत्यंत अनुकूल मास।"
                )
            else:
                dasha_str = f"{peak['md']} MD / {peak['ad']} AD / {peak['pd']} PD"
                j_s = SIGN_NAMES[peak["jup_sign"] - 1]
                s_s = SIGN_NAMES[peak["sat_sign"] - 1]
                dt_txt = "Double Transit active (Jupiter & Saturn both touch H7/7th-Lord/D9)" if peak["double_transit"] else "Jupiter & Solar alignment active"
                transit_str = f"Jupiter in {j_s}, Saturn in {s_s} — {dt_txt}"
                tier = "Peak Window" if top_score >= 78 else ("Strong Window" if top_score >= 66 else "Secondary Window")
                reason = (
                    f"During {m_win}, {dasha_str} connects key marriage significators while sidereal Jupiter transiting {j_s} "
                    "opens proposals, formal commitment, and wedding ceremonies."
                )

            best_month_windows.append(
                MarriageTimingWindow(
                    year_label=yr_lbl,
                    month_window=m_win,
                    start_date=s_date,
                    end_date=e_date,
                    dasha_combination=dasha_str,
                    transit_alignment=transit_str,
                    probability_score=max(avg_score, top_score - 2),
                    confidence_tier=tier,
                    reasoning=reason,
                )
            )

        top_years = [str(y) for y, _ in sorted(year_scores.items(), key=lambda kv: (-kv[1], kv[0]))[:3]]

        # ------------------------------------------------------------------
        # 4. Detailed Spouse Profile (Appearance, Nature, Career, Direction)
        # ------------------------------------------------------------------
        dir_en, dir_hi = _DIRECTION_BY_SIGN.get(h7_sign_idx, ("East", "पूर्व दिशा"))
        d9_h7_sign_name = d9_h7.sign_name
        occ_7_en = f" With {', '.join(h7.planets_in_house)} in the 7th house, partner traits also carry their imprint." if h7.planets_in_house else ""
        occ_7_hi = f" सप्तम भाव में {hi_planet_list(h7.planets_in_house)} की उपस्थिति से साथी के व्यक्तित्व में इन ग्रहों के गुण भी जुड़ते हैं।" if h7.planets_in_house else ""

        if is_hi:
            spouse_profile = SpouseProfile(
                physical_appearance=(
                    f"सप्तम भाव में {hi_sign(h7_sign_name)} राशि और नवांश सप्तम में {hi_sign(d9_h7_sign_name)} के अनुसार: "
                    f"{_SPOUSE_APPEARANCE_HI[h7_sign_name]} साथ ही भावेश {hi_planet(lord7)} के {hi_sign(lord7_pos.sign_name)} में होने से "
                    f"{_SPOUSE_APPEARANCE_HI[lord7_pos.sign_name]}{occ_7_hi}"
                ),
                temperament_and_values=(
                    f"स्वभाव एवं संस्कार: सप्तम भाव ({hi_sign(h7_sign_name)}) दर्शाता है कि जीवनसाथी {_SIGN_TEMPERAMENT_HI[h7_sign_name]} "
                    f"नवांश सप्तम ({hi_sign(d9_h7_sign_name)}) एवं दाराकारक {hi_planet(dk_planet)} दीर्घकालिक संबंध में {_SIGN_TEMPERAMENT_HI[d9_h7_sign_name]}"
                ),
                career_and_background=(
                    f"करियर व पारिवारिक पृष्ठभूमि: सप्तमेश {hi_planet(lord7)} और कारक {hi_planet(primary_karaka)} के अनुसार जीवनसाथी "
                    f"{_CAREER_BY_PLANET_HI.get(lord7, '')} अथवा {_CAREER_BY_PLANET_HI.get(primary_karaka, '')} से जुड़े हो सकते हैं। "
                    "सुसंस्कृत और प्रतिष्ठित परिवार से संबंध जुड़ने के प्रबल संकेत हैं।"
                ),
                partner_direction_hint=f"सप्तम राशि {hi_sign(h7_sign_name)} के अनुसार जन्मस्थान से मुख्यतः {dir_hi} या कार्य-प्रवास से जुड़े क्षेत्र से जीवनसाथी आने के योग प्रबल हैं।",
                meeting_and_union_mode=(
                    "शिक्षा, कार्यस्थल या मित्र/सामाजिक परिचय के बाद परिवार की सहमति से विवाह होने के स्पष्ट संकेत हैं।"
                    if love_points >= 2
                    else "विवाह मुख्यतः परिवार, वरिष्ठजनों या पारंपरिक परिचय के माध्यम से सुव्यवस्थित रूप से तय होने के संकेत हैं।"
                ),
            )
        else:
            spouse_profile = SpouseProfile(
                physical_appearance=(
                    f"Driven by 7th house {h7_sign_name} and Navamsa 7th {d9_h7_sign_name}: "
                    f"{_SPOUSE_APPEARANCE_EN[h7_sign_name]} Refined further by 7th lord {lord7} in {lord7_pos.sign_name}: "
                    f"{_SPOUSE_APPEARANCE_EN[lord7_pos.sign_name]}{occ_7_en}"
                ),
                temperament_and_values=(
                    f"Personality & Ethos: 7th sign {h7_sign_name} indicates a spouse who is {_SIGN_TEMPERAMENT_EN[h7_sign_name]} "
                    f"Reinforced by Navamsa 7th ({d9_h7_sign_name}) and Darakaraka {dk_planet}: {_SIGN_TEMPERAMENT_EN[d9_h7_sign_name]}"
                ),
                career_and_background=(
                    f"Vocation & Family Standing: Per 7th lord {lord7} and karaka {primary_karaka}, spouse commonly thrives in "
                    f"{_CAREER_BY_PLANET_EN.get(lord7, '')} or {_CAREER_BY_PLANET_EN.get(primary_karaka, '')}, "
                    "coming from a principled, stable household."
                ),
                partner_direction_hint=f"7th house sign {h7_sign_name} highlights the {dir_en} direction from birthplace (or professional relocation corridors).",
                meeting_and_union_mode=(
                    "Strong 5th–7th / Venus resonance indicates natural affinity through social circles, study, or career followed by family acceptance."
                    if love_points >= 2
                    else "Strong traditional alignment points toward an introduction arranged or endorsed cleanly through family elders and trusted networks."
                ),
            )

        # ------------------------------------------------------------------
        # 5. Relationship Trajectory, Watch Areas, Manglik/UL & Remedies
        # ------------------------------------------------------------------
        strengths_en: list[str] = []
        strengths_hi: list[str] = []
        watch_en: list[str] = []
        watch_hi: list[str] = []

        if lord7_pos.dignity in ("exalted", "moolatrikona", "own_sign", "friend"):
            strengths_en.append(f"7th lord {lord7} holds strong dignity ({lord7_pos.dignity}), supporting spousal loyalty and mutual growth.")
            strengths_hi.append(f"सप्तमेश {hi_planet(lord7)} की सुदृढ़ स्थिति ({hi_dignity(lord7_pos.dignity)}) जीवनसाथी की निष्ठा व पारिवारिक उन्नति को संभालती है।")
        if sav_h7 >= 26:
            strengths_en.append(f"7th house holds {sav_h7} Sarvashtakvarga bindus, giving tangible partnership support and shared prosperity.")
            strengths_hi.append(f"सप्तम भाव में {sav_h7} सर्वाष्टकवर्ग बिंदु होने से साझेदारी में स्थायित्व और आर्थिक सहयोग मिलता है।")
        if benefics_in_7 or _has_aspect(jup_pos.sign_index, h7_sign_idx, "Jupiter"):
            strengths_en.append("Benefic Jupiter/Venus/Mercury grace on the 7th house cushions misunderstandings and preserves warmth.")
            strengths_hi.append("सप्तम भाव पर शुभ ग्रह/बृहस्पति प्रभाव होने से मतभेद शीघ्र सुलझते हैं और दांपत्य स्नेह बना रहता है।")
        if not strengths_en:
            strengths_en.append(f"D9 Navamsa 7th ({d9_h7_sign_name}) matures after age 30, deepening commitment with shared responsibility.")
            strengths_hi.append(f"नवांश सप्तम ({hi_sign(d9_h7_sign_name)}) जीवन के उत्तरार्ध व परिपक्वता के साथ दांपत्य विश्वास को निरंतर गहरा करता है।")

        if manglik_present:
            watch_en.append(f"Manglik influence ({manglik_pct:.1f}%): avoid impatient arguments or ego clashes; do proper Ashtakoot & Manglik chart matching before finalizing.")
            watch_hi.append(f"मांगलिक प्रभाव ({manglik_pct:.1f}%): क्रोध व जल्दबाजी की प्रतिक्रिया से बचें और विवाह पूर्व कुण्डली व मंगल मिलान अवश्य करें।")
        if malefics_in_7 or lord7_pos.whole_sign_house in (6, 8, 12) or lord7_pos.is_retrograde:
            watch_en.append("Occasional communication gaps or adjustment effort early in marriage—practice patient listening rather than silent withdrawal.")
            watch_hi.append("प्रारंभिक वर्षों में संवाद या अपेक्षाओं को लेकर कभी-कभी संयम की परीक्षा हो सकती है; धैर्य और स्पष्ट बातचीत से समाधान पाएं।")
        if venus_pos.is_combust or karaka_pos.dignity in ("debilitated", "enemy"):
            watch_en.append(f"Primary karaka {primary_karaka} is under pressure—protect quality time and emotional appreciation so routine doesn't dull romance.")
            watch_hi.append(f"विवाह कारक {hi_planet(primary_karaka)} पर दबाव होने से व्यस्त दिनचर्या में जीवनसाथी के लिए समय व स्नेह बनाए रखना विशेष आवश्यक रहेगा।")
        if not watch_en:
            watch_en.append("Balance work ambitions (10th house demands) with consistent family presence so domestic peace remains effortless.")
            watch_hi.append("कार्यभार और पारिवारिक समय के बीच संतुलन बनाए रखने से दांपत्य जीवन अत्यंत सुखमय रहेगा।")

        ul2_benefics = [p for p in ul_2nd_planets if p in ("Jupiter", "Venus", "Mercury", "Moon")]
        ul2_malefics = [p for p in ul_2nd_planets if p in ("Saturn", "Mars", "Rahu", "Ketu", "Sun")]
        if is_hi:
            forecast = (
                f"समग्र दांपत्य तालमेल सूचकांक {happiness_score}/100 है। सप्तमेश {hi_planet(lord7)} की भाव {lord7_pos.whole_sign_house} स्थिति व नवांश {hi_sign(d9_h7_sign_name)} "
                "दर्शाते हैं कि प्रारंभिक समायोजन के बाद विश्वास, आर्थिक सहयोग और पारिवारिक सम्मान निरंतर मजबूत होता है; "
                "जीवन के दूसरे चरण (विवाह के 3–4 वर्ष बाद व नवांश फल काल में) संबंध अधिक प्रगाढ़ और संतुष्टिदायक बनता है।"
            )
            if ul2_benefics:
                ul2_hi = f"उपपद द्वितीय भाव में शुभ ग्रह ({hi_planet_list(ul2_benefics)}) होने से विवाह उपरांत पारिवारिक सुख व समृद्धि बढ़ती है।"
            elif ul2_malefics:
                ul2_hi = f"उपपद द्वितीय भाव में तीव्र ग्रह ({hi_planet_list(ul2_malefics)}) होने से विवाह उपरांत संवाद में कोमलता व पारिवारिक धैर्य रखने से दीर्घायु सुख बना रहता है।"
            else:
                ul2_hi = f"उपपद द्वितीय भाव (स्वामी {hi_planet(SIGN_LORDS[ul_2nd_idx])}) के बल के अनुसार विवाह उपरांत निरंतर स्थायित्व विकसित होता है।"
            ul_summary = (
                f"उपपद लग्न (UL): {hi_sign(SIGN_NAMES[ul_sign_idx - 1])} | दाराकारक: {hi_planet(dk_planet)} | "
                f"मांगलिक स्थिति: {'प्रभावी (' + f'{manglik_pct:.1f}%' + ')' if manglik_present else 'मंगल दोष मुक्त'}। {ul2_hi}"
            )
            remedies = [
                f"विवाह से पूर्व जीवनसाथी के साथ गुण-मिलान एवं मांगलिक/नवांश संतुलन की जांच अवश्य कराएं।",
                f"सप्तमेश {hi_planet(lord7)} एवं कारक {hi_planet(primary_karaka)} को बल देने हेतु गुरुवार/शुक्रवार को सात्विक दान व इष्ट-मंत्र जप करें।",
                "निर्णय के समय शुद्ध शुभ मुहूर्त (गुरु-शुक्र अस्त से मुक्त, शुद्ध लग्न व तारा-बल युक्त तिथि) पंडितजी से चुनवाएं — ज्योतिष शास्त्र सटीक वर्ष व शुभ मास बताता है, और अंतिम तिथि शुद्ध मुहूर्त से तय होती है।",
            ]
            headline = (
                f"प्रमुख संभावित विवाह वर्ष: {', '.join(top_years) or 'आगामी अनुकूल दशा'} | "
                f"दांपत्य सुख स्कोर: {happiness_score}/100 | {marriage_type}"
            )
        else:
            forecast = (
                f"Overall Marital Harmony Index is {happiness_score}/100. With 7th lord {lord7} in House {lord7_pos.whole_sign_house} and Navamsa 7th in {d9_h7_sign_name}, "
                "respect, shared values, and financial stability strengthen visibly as the relationship matures—growing markedly deeper in the second phase of marriage."
            )
            if ul2_benefics:
                ul2_en = f"Benefic {', '.join(ul2_benefics)} in 2nd from Upapada supports lasting harmony and household prosperity."
            elif ul2_malefics:
                ul2_en = f"Intense {', '.join(ul2_malefics)} in 2nd from Upapada advises gentle marital speech and patient compromise for enduring peace."
            else:
                ul2_en = f"2nd from Upapada (ruled by {SIGN_LORDS[ul_2nd_idx]}) & D9 7th sustain stability through mutual communication."
            ul_summary = (
                f"Upapada Lagna (UL): {SIGN_NAMES[ul_sign_idx - 1]} | Darakaraka: {dk_planet} | "
                f"Manglik Status: {f'Present ({manglik_pct:.1f}%)' if manglik_present else 'Free of Manglik Dosha'}. {ul2_en}"
            )
            remedies = [
                "Always complete Ashtakoot + Navamsa/Manglik compatibility verification before finalizing an alliance.",
                f"Strengthen 7th lord {lord7} and karaka {primary_karaka} through respectful partner speech, Friday/Thursday charity, and calm Vedic mantra practice.",
                "Select the exact single wedding date via traditional Panchang Muhurta (avoiding Venus/Jupiter combustion & Tara Dosha) inside your top predicted month windows.",
            ]
            headline = (
                f"Primary Marriage Years: {', '.join(top_years) or 'Upcoming Favorable Dasha'} | "
                f"Harmony Score: {happiness_score}/100 | {marriage_type}"
            )

        return MarriageReport(
            headline_summary=headline,
            marriage_type=marriage_type,
            timing_horizon=timing_horizon,
            primary_marriage_years=top_years,
            best_month_windows=best_month_windows,
            bphs_age_rules=bphs_age_rules,
            spouse_profile=spouse_profile,
            relationship_trajectory=RelationshipTrajectory(
                marital_happiness_score=happiness_score,
                overall_bond_forecast=forecast,
                strengths=strengths_hi if is_hi else strengths_en,
                watch_areas=watch_hi if is_hi else watch_en,
                manglik_and_upapada_summary=ul_summary,
            ),
            remedies_and_muhurta_guidance=remedies,
        )
