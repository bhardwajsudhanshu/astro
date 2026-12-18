"""Deterministic BPHS Knowledge Base Matcher (zero runtime LLM/model tokens)."""

from __future__ import annotations

import re
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BPHSRule, LanguageCode
from app.schemas import BPHSMatchedDossier, BPHSRuleMatch, RawKundliData
from app.services.bphs_clean_translator import (
    BALADI_CLEAN_HI,
    BHAVA_CORE_HI,
    CH4_SIGN_EN,
    CH4_SIGN_HI,
    CH24_BHAVA_LORD_HI,
    CH25_UPAGRAHA_HI,
    CH33_KARAKAMSA_HI,
    CH34_ASCENDANT_EN,
    CH34_ASCENDANT_HI,
    HOUSE_CORE_EN,
    LAJJITADI_CLEAN_HI,
    SAYANADI_EFFECT_EN,
    SAYANADI_EFFECT_HI,
    SAYANADI_HI_NAMES,
    UPAGRAHA_HOUSE_OUTCOME_HI,
    YOGA_DESC_EN,
    YOGA_DESC_HI,
    extract_ch4_sign_stanza,
    extract_ch33_karakamsa_clause,
    extract_ch34_lagna_stanza,
    extract_ch45_avastha_clause,
    ordinal,
    sanitize_bphs_text,
)
from app.services.bphs_deep_commentary import (
    build_avastha_commentary,
    build_bhava_lord_commentary,
    build_house_commentary,
    build_karakamsa_commentary,
    build_lagna_commentary,
    build_strength_commentary,
    build_upagraha_commentary,
    build_yoga_commentary,
)
from app.services.direct_results_engine import DirectResultsEngine
from app.services.hindi_localization import (
    BPHS_CAT_HI,
    hi_avastha_word,
    hi_dignity,
    hi_planet,
    hi_planet_list,
    hi_sign,
    localize_text_terms_hi,
)

# Avoid surfacing unrelated multi-factor calamity/tragedy stanzas for basic house placements
_UNRELATED_HOUSE_KEYWORDS = (
    "father's death",
    "fathers death",
    "leprosy",
    "food by begging",
    "harlot",
    "cornell",
    "unfortunate years",
    "small-pox",
    "plurality of wives",
    "sexual union",
    "lose his father",
    "passed away prior",
)

_UPAGRAHA_SYNONYMS: dict[str, tuple[str, ...]] = {
    "Dhuma": ("dhuma", "dhooma"),
    "Vyatipata": ("vyatipata", "vyati-pata"),
    "Parivesha": ("parivesha", "paridhi", "pariyesha"),
    "Indrachapa": ("indrachapa", "indradhanu", "kodanda", "chapa"),
    "Upaketu": ("upaketu",),
    "Gulika": ("gulika", "mandi"),
    "Pranapada": ("pranapada",),
}


def _build_match(
    *,
    rule_code: str,
    chapter_number: int,
    shloka_range: str,
    page_number: int,
    rule_category: str,
    title: str,
    match_reason: str,
    shloka_text: str,
    commentary_notes: str = "",
    language: LanguageCode = LanguageCode.EN,
) -> BPHSRuleMatch:
    is_hi = language == LanguageCode.HI
    return BPHSRuleMatch(
        rule_code=rule_code,
        chapter_number=chapter_number,
        shloka_range=shloka_range,
        page_number=page_number,
        rule_category=BPHS_CAT_HI.get(rule_category, rule_category) if is_hi else rule_category,
        title=title,
        match_reason=match_reason,
        shloka_text=shloka_text,
        commentary_notes=commentary_notes,
    )


def _to_clean_match(
    rule: BPHSRule,
    reason: str,
    *,
    language: LanguageCode = LanguageCode.EN,
    override_title: str | None = None,
    override_text: str | None = None,
    override_notes: str = "",
) -> BPHSRuleMatch:
    clean_title = override_title or sanitize_bphs_text(rule.title, drop_long_notes=True, max_chars=120)
    clean_text = override_text or sanitize_bphs_text(rule.shloka_text, drop_long_notes=True, max_chars=480)
    return _build_match(
        rule_code=rule.rule_code,
        chapter_number=rule.chapter_number,
        shloka_range=rule.shloka_range,
        page_number=rule.page_number,
        rule_category=rule.rule_category,
        title=clean_title,
        match_reason=reason,
        shloka_text=clean_text,
        commentary_notes=override_notes,
        language=language,
    )


class BPHSMatcherService:
    """Queries PostgreSQL bphs_rules deterministically for a given RawKundliData."""

    async def match_chart(
        self,
        db: AsyncSession,
        raw_kundli: RawKundliData,
        language: LanguageCode = LanguageCode.EN,
    ) -> BPHSMatchedDossier:
        """Assemble a complete, clean BPHS Vol. 1 dossier for the native's birth chart."""
        is_hi = language == LanguageCode.HI
        ext = raw_kundli.bphs_extended
        if ext is None:
            return BPHSMatchedDossier()

        seen_codes: set[str] = set()

        def _dedup(items: Iterable[BPHSRuleMatch]) -> list[BPHSRuleMatch]:
            out: list[BPHSRuleMatch] = []
            for item in items:
                if item.rule_code not in seen_codes:
                    seen_codes.add(item.rule_code)
                    out.append(item)
            return out

        # ------------------------------------------------------------------
        # 1. Lagna Sign (Ch. 4 exact stanza) & Yogakaraka Profile (Ch. 34 exact sign)
        # ------------------------------------------------------------------
        lagna_sign = raw_kundli.ascendant.sign_name
        yk_str = (
            hi_planet_list(ext.lagna_functional_profile.yogakarakas)
            if is_hi
            else (", ".join(ext.lagna_functional_profile.yogakarakas) or "None")
        )
        lagna_raw_matches: list[BPHSRuleMatch] = []

        ch4_rules = (
            await db.execute(
                select(BPHSRule).where(BPHSRule.chapter_number == 4).order_by(BPHSRule.page_number)
            )
        ).scalars().all()
        ch4_picked: BPHSRuleMatch | None = None
        for r in ch4_rules:
            stanza = extract_ch4_sign_stanza(r.shloka_text, lagna_sign)
            if stanza and len(stanza) >= 60:
                ch4_picked = _to_clean_match(
                    r,
                    (
                        f"लग्न राशि {hi_sign(lagna_sign)} (योगकारक: {yk_str})"
                        if is_hi
                        else f"Ascendant {lagna_sign} (Yogakarakas: {yk_str})"
                    ),
                    language=language,
                    override_title=(f"{hi_sign(lagna_sign)} लग्न राशि स्वरूप (अध्याय 4)" if is_hi else f"{lagna_sign} Rashi Description (BPHS Ch. 4)"),
                    override_text=CH4_SIGN_HI.get(lagna_sign, stanza) if is_hi else CH4_SIGN_EN.get(lagna_sign, stanza),
                    override_notes=build_lagna_commentary(raw_kundli, 4, language),
                )
                break
        if ch4_picked is None and lagna_sign in CH4_SIGN_EN:
            ch4_picked = _build_match(
                rule_code=f"BPHS_CH4_{lagna_sign.upper()}",
                chapter_number=4,
                shloka_range="6-24",
                page_number=49,
                rule_category="lagna_nature",
                title=(f"{hi_sign(lagna_sign)} लग्न राशि स्वरूप (अध्याय 4)" if is_hi else f"{lagna_sign} Rashi Description (BPHS Ch. 4)"),
                match_reason=(f"लग्न राशि {hi_sign(lagna_sign)} (योगकारक: {yk_str})" if is_hi else f"Ascendant {lagna_sign} (Yogakarakas: {yk_str})"),
                shloka_text=CH4_SIGN_HI[lagna_sign] if is_hi else CH4_SIGN_EN[lagna_sign],
                commentary_notes=build_lagna_commentary(raw_kundli, 4, language),
                language=language,
            )
        if ch4_picked is not None:
            lagna_raw_matches.append(ch4_picked)

        ch34_rules = (
            await db.execute(
                select(BPHSRule).where(BPHSRule.chapter_number == 34).order_by(BPHSRule.page_number)
            )
        ).scalars().all()
        ch34_picked: BPHSRuleMatch | None = None
        for r in ch34_rules:
            stanza = extract_ch34_lagna_stanza(r.shloka_text, lagna_sign)
            if stanza and len(stanza) >= 60:
                use_clean_en = stanza if (stanza.endswith(".") and len(stanza) >= 120) else CH34_ASCENDANT_EN.get(lagna_sign, stanza)
                ch34_picked = _to_clean_match(
                    r,
                    (
                        f"{hi_sign(lagna_sign)} लग्न हेतु ग्रह शुभ-अशुभ विचार (योगकारक: {yk_str})"
                        if is_hi
                        else f"{lagna_sign} Lagna Functional Benefics & Malefics (Yogakarakas: {yk_str})"
                    ),
                    language=language,
                    override_title=(f"{hi_sign(lagna_sign)} लग्न कारकत्व (अध्याय 34)" if is_hi else f"Planets for {lagna_sign} Ascendant (Ch. 34)"),
                    override_text=CH34_ASCENDANT_HI.get(lagna_sign, stanza) if is_hi else use_clean_en,
                    override_notes=build_lagna_commentary(raw_kundli, 34, language),
                )
                break
        if ch34_picked is None and lagna_sign in CH34_ASCENDANT_HI:
            ch34_picked = _build_match(
                rule_code=f"BPHS_CH34_{lagna_sign.upper()}",
                chapter_number=34,
                shloka_range="19-44",
                page_number=348,
                rule_category="lagna_nature",
                title=(f"{hi_sign(lagna_sign)} लग्न कारकत्व (अध्याय 34)" if is_hi else f"Planets for {lagna_sign} Ascendant (Ch. 34)"),
                match_reason=(f"{hi_sign(lagna_sign)} लग्न हेतु ग्रह शुभ-अशुभ विचार (योगकारक: {yk_str})" if is_hi else f"{lagna_sign} Lagna Functional Benefics & Malefics (Yogakarakas: {yk_str})"),
                shloka_text=CH34_ASCENDANT_HI[lagna_sign] if is_hi else CH34_ASCENDANT_EN.get(lagna_sign, f"Functional classification for {lagna_sign} Ascendant per BPHS Ch. 34."),
                commentary_notes=build_lagna_commentary(raw_kundli, 34, language),
                language=language,
            )
        if ch34_picked is not None:
            lagna_raw_matches.append(ch34_picked)
        lagna_matches = _dedup(lagna_raw_matches)

        # ------------------------------------------------------------------
        # 2. All 12 Bhava Lord Placements (Ch. 24 exact matrix + missing fallback)
        # ------------------------------------------------------------------
        ch24_rules = (
            await db.execute(select(BPHSRule).where(BPHSRule.chapter_number == 24).order_by(BPHSRule.page_number))
        ).scalars().all()
        ch24_by_pair: dict[tuple[int, int], BPHSRule] = {}
        ch24_by_shloka: dict[int, BPHSRule] = {}
        for r in ch24_rules:
            lh = r.condition_json.get("lord_house")
            ph = r.condition_json.get("placed_house")
            if isinstance(lh, int) and isinstance(ph, int):
                ch24_by_pair.setdefault((lh, ph), r)
            m_s = re.match(r"^(\d+)", str(r.shloka_range).strip())
            if m_s:
                ch24_by_shloka.setdefault(int(m_s.group(1)), r)

        bhava_lord_raw: list[BPHSRuleMatch] = []
        for placement in ext.bhava_lord_placements:
            lh, ph = placement.lord_house, placement.placed_house
            reason = (
                f"{lh}वें भाव के स्वामी ({hi_planet(placement.lord_planet)}) "
                f"भाव {ph} ({hi_sign(placement.placed_sign_name)}, {hi_dignity(placement.dignity)}) में स्थित"
                if is_hi
                else (
                    f"House {lh} Lord ({placement.lord_planet}) "
                    f"in House {ph} ({placement.placed_sign_name}, {placement.dignity})"
                )
            )
            rule = ch24_by_pair.get((lh, ph)) or ch24_by_shloka.get((lh - 1) * 12 + ph)
            if rule is not None:
                clean_txt = sanitize_bphs_text(rule.shloka_text, drop_long_notes=True, max_chars=560)
                if ph < 12:
                    nxt_pat = re.compile(rf"\s+\d*\.?\s*If\s+the\s+{re.escape(ordinal(lh))}\s+lord\s+is\s+in\s+the\s+{re.escape(ordinal(ph + 1))}\b", flags=re.IGNORECASE)
                    clean_txt = nxt_pat.split(clean_txt, maxsplit=1)[0].strip()
                if not is_hi and (len(clean_txt) < 40 or clean_txt[0].islower()):
                    clean_txt = f"{((lh - 1) * 12 + ph)}. If the {ordinal(lh)} lord is in the {ordinal(ph)}, {clean_txt}".rstrip(".") + "."
                if is_hi:
                    clean_txt = CH24_BHAVA_LORD_HI.get((lh, ph), localize_text_terms_hi(clean_txt))
                title_disp = (
                    f"{lh}वें भाव के स्वामी भाव {ph} में (अध्याय 24)"
                    if is_hi
                    else f"{ordinal(lh).title()} Lord in {ordinal(ph).title()} House"
                )
                bhava_lord_raw.append(
                    _to_clean_match(
                        rule,
                        reason,
                        language=language,
                        override_title=title_disp,
                        override_text=clean_txt,
                        override_notes=build_bhava_lord_commentary(raw_kundli, placement, language),
                    )
                )
            elif is_hi or (lh, ph) in CH24_BHAVA_LORD_HI:
                shl_num = (lh - 1) * 12 + ph
                hi_txt = CH24_BHAVA_LORD_HI.get((lh, ph), "")
                en_txt = f"Classical Parashari Ch. 24 Shloka {shl_num}: Effects of the {ordinal(lh)} lord placed in the {ordinal(ph)} house."
                bhava_lord_raw.append(
                    _build_match(
                        rule_code=f"BPHS_CH24_S{shl_num}",
                        chapter_number=24,
                        shloka_range=str(shl_num),
                        page_number=188 + (shl_num // 3),
                        rule_category="bhava_lord",
                        title=(f"{lh}वें भाव के स्वामी भाव {ph} में (अध्याय 24)" if is_hi else f"{ordinal(lh).title()} Lord in {ordinal(ph).title()} House"),
                        match_reason=reason,
                        shloka_text=hi_txt if is_hi else en_txt,
                        commentary_notes=build_bhava_lord_commentary(raw_kundli, placement, language),
                        language=language,
                    )
                )
        bhava_lord_matches = _dedup(bhava_lord_raw)

        # ------------------------------------------------------------------
        # 3. House-by-House Effects (Ch. 12-23 strictly mapped 1->12)
        # ------------------------------------------------------------------
        house_res = await db.execute(
            select(BPHSRule)
            .where(BPHSRule.chapter_number.between(12, 23))
            .order_by(BPHSRule.chapter_number, BPHSRule.page_number)
        )
        house_rules_by_num: dict[int, list[BPHSRule]] = {h: [] for h in range(1, 13)}
        for r in house_res.scalars().all():
            h_num = r.chapter_number - 11
            if 1 <= h_num <= 12 and r.shloka_range not in {"intro", "overview"}:
                house_rules_by_num[h_num].append(r)

        house_matches_raw: list[BPHSRuleMatch] = []
        for house_slot in raw_kundli.d1_chart.houses:
            h_num = house_slot.house_number
            occupants = list(house_slot.planets_in_house)
            candidates = house_rules_by_num.get(h_num, [])

            # Filter out alarmist calamity passages or stanzas belonging to the prior house
            prev_ord = f"{ordinal(h_num - 1)} house" if h_num > 1 else ""
            safe_candidates = [
                r
                for r in candidates
                if not any(bad in f"{r.title} {r.shloka_text[:400]}".lower() for bad in _UNRELATED_HOUSE_KEYWORDS)
                and (not prev_ord or prev_ord not in r.shloka_text[:240].lower())
            ]
            pool = safe_candidates or candidates

            picked_rule: BPHSRule | None = None
            matched_planets: list[str] = []
            if occupants:
                for r in pool:
                    r_pls = set(r.condition_json.get("planets", []))
                    hits = [p for p in occupants if p in r_pls]
                    if hits and len(r_pls) <= 3:
                        picked_rule = r
                        matched_planets = hits
                        break
            if picked_rule is None and pool:
                picked_rule = pool[0]

            reason = (
                (
                    f"भाव {h_num} ({hi_sign(house_slot.sign_name)}) में {hi_planet_list(matched_planets or occupants)} स्थित"
                    if occupants
                    else f"भाव {h_num} ({hi_sign(house_slot.sign_name)}) का मूल कारकत्व"
                )
                if is_hi
                else (
                    f"House {h_num} ({house_slot.sign_name}) occupied by {', '.join(matched_planets or occupants)}"
                    if occupants
                    else f"House {h_num} ({house_slot.sign_name}) core signification"
                )
            )
            if picked_rule is not None:
                clean_en = sanitize_bphs_text(picked_rule.shloka_text, drop_long_notes=True, max_chars=520)
                r_cls_planets = set(picked_rule.condition_json.get("planets", []))
                # Do not show a specific planet-in-house rule when empty or mismatched
                mismatched_occupant_rule = bool(r_cls_planets) and not bool(r_cls_planets & set(occupants))
                opener_only = (
                    mismatched_occupant_rule
                    or len(clean_en) < 95
                    or "now listen to the results" in clean_en.lower()
                    or "listen to the same attentively" in clean_en.lower()
                    or "after estimating the strength" in clean_en.lower()
                    or any(tok in clean_en for tok in ('""', "*", "iia ", "Vr\""))
                    or clean_en.rstrip(".").endswith((" a", " an", " the", " of", " by", " o.ut"))
                )
                if opener_only or (prev_ord and prev_ord in clean_en.lower()):
                    clean_en = HOUSE_CORE_EN.get(h_num, clean_en)
                if is_hi:
                    occ_note = (
                        f" ({hi_planet_list(occupants)} की उपस्थिति से सक्रिय)"
                        if occupants
                        else ""
                    )
                    hi_txt = f"{BHAVA_CORE_HI.get(h_num, '')}{occ_note}"
                else:
                    hi_txt = clean_en
                house_matches_raw.append(
                    _to_clean_match(
                        picked_rule,
                        reason,
                        language=language,
                        override_title=(
                            f"भाव {h_num} फल — {hi_sign(house_slot.sign_name)} (अध्याय {11 + h_num})"
                            if is_hi
                            else f"House {h_num} Classical Signification (Ch. {11 + h_num})"
                        ),
                        override_text=hi_txt if is_hi else clean_en,
                        override_notes=build_house_commentary(raw_kundli, h_num, language),
                    )
                )
        house_by_house_matches = _dedup(house_matches_raw)

        # ------------------------------------------------------------------
        # 4. Active Yogas & Doshas (Exact Mapping to Genuine BPHS Chapters)
        # ------------------------------------------------------------------
        ch35_42_rules = (
            await db.execute(
                select(BPHSRule)
                .where(BPHSRule.chapter_number.between(35, 42))
                .order_by(BPHSRule.chapter_number, BPHSRule.page_number)
            )
        ).scalars().all()

        yoga_rule_targets: dict[str, tuple[int, str]] = {
            "GAJAKESARI_YOGA": (36, "gajakesari"),
            "KEDARA_YOGA": (35, "kedara yoga"),
            "RAJA_YOGA": (41, "angular and trinal lords"),
            "DHANA_YOGA": (41, "other qualified"),
        }

        def _localize_yoga_details_hi(text: str) -> str:
            t = localize_text_terms_hi(text)
            for src, dst in (
                ("conjoin in", "एक साथ युति में स्थित हैं —"),
                ("conjunct in", "युति में"),
                ("angular separation", "कोणीय अंतर"),
                ("Planets in 2nd from", "भाव 2 में स्थित ग्रह (सूर्य से):"),
                ("All 7 classical planets occupy", "सात प्रमुख ग्रह स्थित हैं कुल"),
                ("distinct Rashis (Nabhasa Sankhya Yoga).", "राशियों में (नाभस संख्य योग)।"),
                ("combust=True", "अस्त अवस्था सहित"),
                ("combust=False", "अस्त-मुक्त पूर्ण बल सहित"),
                ("with dignity", "पद-बल:"),
                ("Yogakaraka", "योगकारक"),
                ("and", "एवं"),
                (" is ", " स्थित हैं "),
            ):
                t = t.replace(src, dst)
            return t

        yoga_matches_raw: list[BPHSRuleMatch] = []
        for yoga in raw_kundli.yogas:
            if not yoga.is_present:
                continue
            target_pair = yoga_rule_targets.get(yoga.code)
            matched_r: BPHSRule | None = None
            if target_pair is not None:
                t_ch, t_kw = target_pair
                matched_r = next(
                    (
                        r
                        for r in ch35_42_rules
                        if r.chapter_number == t_ch
                        and (t_kw in r.title.lower() or t_kw in str(r.shloka_range).lower() or t_kw in r.shloka_text[:300].lower())
                    ),
                    None,
                )

            clean_details_en = (
                yoga.details
                .replace("combust=True", "combust")
                .replace("combust=False", "non-combust")
                .replace("['", "")
                .replace("']", "")
                .replace("', '", ", ")
            )
            reason = (
                f"सक्रिय {yoga.sanskrit_name}: {_localize_yoga_details_hi(clean_details_en)}"
                if is_hi
                else f"Active {yoga.name}: {clean_details_en}"
            )
            hi_yoga_text = YOGA_DESC_HI.get(
                yoga.code,
                f"{yoga.sanskrit_name}: {_localize_yoga_details_hi(yoga.details)}",
            )
            en_yoga_text = YOGA_DESC_EN.get(yoga.code, yoga.details)
            if matched_r is not None:
                clean_en = sanitize_bphs_text(matched_r.shloka_text, drop_long_notes=True, max_chars=480)
                if len(clean_en) < 45 or "28." in clean_en[:8]:
                    clean_en = en_yoga_text
                yoga_matches_raw.append(
                    _to_clean_match(
                        matched_r,
                        reason,
                        language=language,
                        override_title=(yoga.sanskrit_name if is_hi else f"{yoga.name} (BPHS Ch.{matched_r.chapter_number})"),
                        override_text=hi_yoga_text if is_hi else (clean_en if yoga.code in {"GAJAKESARI_YOGA", "KEDARA_YOGA"} else en_yoga_text),
                        override_notes=build_yoga_commentary(raw_kundli, yoga, language),
                    )
                )
            elif yoga.code in YOGA_DESC_HI or yoga.code in YOGA_DESC_EN:
                ch_fallback = 75 if yoga.code.endswith(("HAMSA_YOGA", "RUCHAKA_YOGA", "BHADRA_YOGA", "MALAVYA_YOGA", "SASA_YOGA")) else (38 if yoga.code in {"VESI_YOGA", "VOSI_YOGA", "BUDHADITYA_YOGA"} else 39)
                yoga_matches_raw.append(
                    _build_match(
                        rule_code=f"BPHS_YOGA_{yoga.code}",
                        chapter_number=ch_fallback,
                        shloka_range="yoga",
                        page_number=380,
                        rule_category="yoga",
                        title=yoga.sanskrit_name if is_hi else yoga.name,
                        match_reason=reason,
                        shloka_text=hi_yoga_text if is_hi else en_yoga_text,
                        commentary_notes=build_yoga_commentary(raw_kundli, yoga, language),
                        language=language,
                    )
                )
        active_yoga_matches = _dedup(yoga_matches_raw)

        # ------------------------------------------------------------------
        # 5. Planetary Avasthas (Ch. 45 — all 9 planets, active Sayanadi state only)
        # ------------------------------------------------------------------
        ch45_rules = (
            await db.execute(select(BPHSRule).where(BPHSRule.chapter_number == 45).order_by(BPHSRule.page_number))
        ).scalars().all()
        ch45_shloka_prefix = {
            "Sun": "S40-51",
            "Moon": "S52-63",
            "Mars": "S64-75",
            "Mercury": "S76-86",
            "Jupiter": "S87-98",
            "Venus": "S99-110",
            "Saturn": "S111-122",
            "Rahu": "S123-134",
            "Ketu": "S135-146",
        }
        avastha_matches_raw: list[BPHSRuleMatch] = []
        for p_name, state in ext.avasthas.items():
            pref = ch45_shloka_prefix.get(p_name, "")
            planet_rule = next(
                (
                    r
                    for r in ch45_rules
                    if r.condition_json.get("primary_planet") == p_name or (pref and pref in r.rule_code)
                ),
                None,
            )
            if planet_rule is not None:
                clause_en = extract_ch45_avastha_clause(planet_rule.shloka_text, state.sayanadi, p_name)
                if not clause_en:
                    clause_en = f"If {p_name} is in {state.sayanadi} Avastha: {SAYANADI_EFFECT_EN.get(state.sayanadi, state.baladi)}"
                say_hi = SAYANADI_HI_NAMES.get(state.sayanadi, state.sayanadi)
                bal_key = state.baladi.split("(", 1)[0].strip()
                bal_hi = BALADI_CLEAN_HI.get(bal_key, hi_avastha_word(bal_key))
                laj_hi = ", ".join(LAJJITADI_CLEAN_HI.get(x, hi_avastha_word(x)) for x in state.lajjitadi)
                hi_body = (
                    f"{hi_planet(p_name)} की सक्रिय {say_hi} अवस्था — "
                    f"{SAYANADI_EFFECT_HI.get(state.sayanadi, '')} "
                    f"(बालादि: {bal_hi} | लज्जितादि: {laj_hi})"
                )
                avastha_matches_raw.append(
                    _to_clean_match(
                        planet_rule,
                        (
                            f"{hi_planet(p_name)} — {say_hi} शयनादि, {bal_hi} बालादि, {laj_hi} अवस्था"
                            if is_hi
                            else f"{p_name} in {state.sayanadi} Sayanadi, {state.baladi} Baladi & {', '.join(state.lajjitadi)}"
                        ),
                        language=language,
                        override_title=(
                            f"{hi_planet(p_name)} की {say_hi} अवस्था फल (अध्याय 45)"
                            if is_hi
                            else f"{p_name} in {state.sayanadi} Avastha (Ch. 45)"
                        ),
                        override_text=hi_body if is_hi else clause_en,
                        override_notes=build_avastha_commentary(raw_kundli, state, language),
                    )
                )
        avastha_matches = _dedup(avastha_matches_raw)

        # ------------------------------------------------------------------
        # 6. Karakamsa (Ch. 33 strictly — extract ONLY Atmakaraka Navamsa Sign clause)
        # ------------------------------------------------------------------
        ch33_rules = (
            await db.execute(select(BPHSRule).where(BPHSRule.chapter_number == 33).order_by(BPHSRule.page_number))
        ).scalars().all()
        karaka_matches_raw: list[BPHSRuleMatch] = []
        km_sign = ext.karakamsa_sign_name
        ak_planet = ext.chara_karakas[0].planet
        km_rule = next(
            (r for r in ch33_rules if km_sign.lower() in r.shloka_text.lower()),
            ch33_rules[0] if ch33_rules else None,
        )
        if km_rule is not None:
            clause = extract_ch33_karakamsa_clause(km_rule.shloka_text, km_sign) or sanitize_bphs_text(
                km_rule.shloka_text, drop_long_notes=True, max_chars=360
            )
            karaka_matches_raw.append(
                _to_clean_match(
                    km_rule,
                    (
                        f"आत्मकारक {hi_planet(ak_planet)} → कारकांश {hi_sign(km_sign)} नवांश में"
                        if is_hi
                        else f"Atmakaraka {ak_planet} -> Karakamsa in {km_sign} Navamsa"
                    ),
                    language=language,
                    override_title=(
                        f"कारकांश {hi_sign(km_sign)} फल (अध्याय 33)"
                        if is_hi
                        else f"Atmakaraka Karakamsa in {km_sign} (Ch. 33)"
                    ),
                    override_text=CH33_KARAKAMSA_HI.get(km_sign, clause) if is_hi else clause,
                    override_notes=build_karakamsa_commentary(raw_kundli, language),
                )
            )
        karaka_matches = _dedup(karaka_matches_raw)

        # ------------------------------------------------------------------
        # 7. Upagrahas (Ch. 25 — strict Upagraha + exact house ordinal match)
        # ------------------------------------------------------------------
        ch25_rules = (
            await db.execute(select(BPHSRule).where(BPHSRule.chapter_number == 25).order_by(BPHSRule.page_number))
        ).scalars().all()
        upa_matches_raw: list[BPHSRuleMatch] = []
        for u_name, u_pos in ext.upagrahas.items():
            syns = _UPAGRAHA_SYNONYMS.get(u_name, (u_name.lower(),))
            h_ord = ordinal(u_pos.whole_sign_house).lower()
            matched_u: BPHSRule | None = None
            for r in ch25_rules:
                c_text = sanitize_bphs_text(f"{r.title} {r.shloka_text}", drop_long_notes=True, max_chars=500).lower()
                has_name = any(s in c_text for s in syns) or (u_name in set(r.condition_json.get("upagrahas", [])))
                has_house = (r.condition_json.get("house") == u_pos.whole_sign_house) or (f"in the {h_ord}" in c_text)
                if has_name and has_house:
                    matched_u = r
                    break
            if matched_u is not None:
                clean_en = sanitize_bphs_text(matched_u.shloka_text, drop_long_notes=True, max_chars=440)
                # Keep only the clause belonging to the target house (stop before next house shloka)
                nxt_h = ordinal(u_pos.whole_sign_house + 1) if u_pos.whole_sign_house < 12 else ""
                if nxt_h:
                    clean_en = re.split(
                        rf"\s*(?:,?\s*\d+\.?\s*)?(?:If|Should)\s+[A-Za-z]+\s+is\s+in\s+the\s+{re.escape(nxt_h)}\b",
                        clean_en,
                        maxsplit=1,
                        flags=re.IGNORECASE,
                    )[0].strip()
                u_hi = CH25_UPAGRAHA_HI.get(u_name, u_name)
                hi_note = (
                    f"{u_hi} उपग्रह भाव {u_pos.whole_sign_house} ({hi_sign(u_pos.sign_name)}) में स्थित — "
                    f"{UPAGRAHA_HOUSE_OUTCOME_HI.get(u_pos.whole_sign_house, 'संयमित व धर्मोन्मुख कर्म से स्थिर लाभ प्रदान करता है।')}"
                )
                upa_matches_raw.append(
                    _to_clean_match(
                        matched_u,
                        (
                            f"{u_hi} उपग्रह भाव {u_pos.whole_sign_house} ({hi_sign(u_pos.sign_name)}) में"
                            if is_hi
                            else f"{u_name} placed in House {u_pos.whole_sign_house} ({u_pos.sign_name})"
                        ),
                        language=language,
                        override_title=(
                            f"{u_hi} भाव {u_pos.whole_sign_house} में (अध्याय 25)"
                            if is_hi
                            else f"{u_name} in {ordinal(u_pos.whole_sign_house).title()} House (Ch. 25)"
                        ),
                        override_text=hi_note if is_hi else clean_en,
                        override_notes=build_upagraha_commentary(raw_kundli, u_name, u_pos, language),
                    )
                )
        upagraha_matches = _dedup(upa_matches_raw)

        # ------------------------------------------------------------------
        # 8. Varga Strength & Shadbala Principles (Distinct Ch. 7 & Ch. 27)
        # ------------------------------------------------------------------
        maraka_planets = ext.lagna_functional_profile.maraka_planets
        strong_planets = [p for p, sb in ext.shadbala.items() if sb.is_strong]
        ch7_rule = (
            await db.execute(select(BPHSRule).where(BPHSRule.chapter_number == 7).order_by(BPHSRule.page_number).limit(1))
        ).scalars().first()
        ch27_rule = (
            await db.execute(select(BPHSRule).where(BPHSRule.chapter_number == 27).order_by(BPHSRule.page_number).limit(1))
        ).scalars().first()
        strength_matches_raw: list[BPHSRuleMatch] = []
        if ch7_rule is not None:
            en_7 = (
                f"BPHS Shodashavarga (Ch. 7): Strong Shadbala planets ({', '.join(strong_planets) or 'chart planets'}) "
                "deliver full promised house results across D1 Lagna, D2 Hora (wealth), D9 Navamsa (spouse/fortune), and D10 Dashamsa (career)."
            )
            hi_7 = (
                f"बृहत् पाराशर षोडशवर्ग सिद्धांत (अध्याय 7): आपकी कुण्डली में {hi_planet_list(strong_planets)} को पूर्ण षड्बल प्राप्त है; "
                f"लग्न, होरा (धन), द्रेक्काण (पराक्रम), नवांश (विवाह) एवं दशमांश (करियर) वर्गों में बलवान ग्रह अपने भावफल पूर्णतः प्रदान करते हैं।"
            )
            strength_matches_raw.append(
                _to_clean_match(
                    ch7_rule,
                    (
                        f"षोडशवर्ग एवं बली ग्रह: {hi_planet_list(strong_planets)}"
                        if is_hi
                        else f"Shodashavarga & Strong Shadbala: {', '.join(strong_planets) or 'Balanced'}"
                    ),
                    language=language,
                    override_title=("षोडशवर्ग बल सिद्धांत (अध्याय 7)" if is_hi else "Shodashavarga Strength Principles (Ch. 7)"),
                    override_text=hi_7 if is_hi else en_7,
                    override_notes=build_strength_commentary(raw_kundli, 7, language),
                )
            )
        if ch27_rule is not None:
            en_27 = (
                f"BPHS Shadbala & Maraka Synthesis (Ch. 27 / Ch. 44): Planets achieving >= 1.0 Shadbala ratio sustain major Dashas reliably, "
                f"whereas Maraka lords ({', '.join(maraka_planets) or '2nd/7th lords'}) demand health vigilance during their Antardasha periods."
            )
            hi_27 = (
                f"बृहत् पाराशर षड्बल एवं मारक विचार (अध्याय 27/44): 1.0 या अधिक अनुपात वाले ग्रह अपनी दशा में उन्नति व स्थिरता देते हैं, "
                f"जबकि मारक स्थान स्वामी ({hi_planet_list(maraka_planets)}) की अंतर्दशा में स्वास्थ्य एवं अनुशासन का ध्यान रखना आवश्यक होता है।"
            )
            strength_matches_raw.append(
                _to_clean_match(
                    ch27_rule,
                    (
                        f"मारक एवं दशा बल विचार: {hi_planet_list(maraka_planets)}"
                        if is_hi
                        else f"Maraka & Dasha Endurance: {', '.join(maraka_planets)}"
                    ),
                    language=language,
                    override_title=("षड्बल व मारक आयु सिद्धांत (अध्याय 27)" if is_hi else "Shadbala & Maraka Endurance Rules (Ch. 27)"),
                    override_text=hi_27 if is_hi else en_27,
                    override_notes=build_strength_commentary(raw_kundli, 27, language),
                )
            )
        strength_matches = _dedup(strength_matches_raw)

        total = (
            len(lagna_matches)
            + len(bhava_lord_matches)
            + len(house_by_house_matches)
            + len(active_yoga_matches)
            + len(avastha_matches)
            + len(karaka_matches)
            + len(upagraha_matches)
            + len(strength_matches)
        )

        dossier = BPHSMatchedDossier(
            lagna_and_functional_nature=lagna_matches,
            bhava_lord_effects=bhava_lord_matches,
            house_by_house_effects=house_by_house_matches,
            active_yogas_and_doshas=active_yoga_matches,
            planetary_avasthas=avastha_matches,
            karakamsa_and_padas=karaka_matches,
            upagraha_effects=upagraha_matches,
            strength_and_longevity_principles=strength_matches,
            total_rules_matched=total,
        )
        dossier.direct_results = DirectResultsEngine.evaluate(raw_kundli, dossier, language=language)
        return dossier
