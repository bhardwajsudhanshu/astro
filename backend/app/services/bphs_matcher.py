"""Deterministic BPHS Knowledge Base Matcher (zero runtime LLM/model tokens)."""

from __future__ import annotations

from typing import Iterable

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BPHSRule, LanguageCode
from app.schemas import BPHSMatchedDossier, BPHSRuleMatch, RawKundliData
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


def _to_match(
    rule: BPHSRule,
    reason: str,
    language: LanguageCode = LanguageCode.EN,
) -> BPHSRuleMatch:
    is_hi = language == LanguageCode.HI
    return BPHSRuleMatch(
        rule_code=rule.rule_code,
        chapter_number=rule.chapter_number,
        shloka_range=rule.shloka_range,
        page_number=rule.page_number,
        rule_category=BPHS_CAT_HI.get(rule.rule_category, rule.rule_category) if is_hi else rule.rule_category,
        title=localize_text_terms_hi(rule.title) if is_hi else rule.title,
        match_reason=reason,
        shloka_text=rule.shloka_text,
        commentary_notes=rule.commentary_notes,
    )


class BPHSMatcherService:
    """Queries PostgreSQL bphs_rules deterministically for a given RawKundliData."""

    async def match_chart(
        self,
        db: AsyncSession,
        raw_kundli: RawKundliData,
        language: LanguageCode = LanguageCode.EN,
    ) -> BPHSMatchedDossier:
        """Assemble a complete BPHS Vol. 1 dossier for the native's birth chart."""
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

        # 1. Lagna Sign & Ch. 34 Yogakaraka Functional Nature
        lagna_sign = raw_kundli.ascendant.sign_name
        lagna_res = await db.execute(
            select(BPHSRule)
            .where(
                BPHSRule.chapter_number.in_([4, 34]),
                BPHSRule.condition_json["signs"].astext.contains(lagna_sign),
            )
            .order_by(BPHSRule.chapter_number, BPHSRule.page_number)
            .limit(8)
        )
        lagna_matches = _dedup(
            _to_match(
                r,
                (
                    f"लग्न {hi_sign(lagna_sign)} (योगकारक: {hi_planet_list(ext.lagna_functional_profile.yogakarakas)})"
                    if is_hi
                    else f"Ascendant {lagna_sign} (Yogakarakas: {', '.join(ext.lagna_functional_profile.yogakarakas) or 'None'})"
                ),
                language,
            )
            for r in lagna_res.scalars().all()
        )

        # 2. All 12 Bhava Lord Placements (Ch. 24 exact matrix lookup)
        bhava_lord_matches: list[BPHSRuleMatch] = []
        ch24_res = await db.execute(
            select(BPHSRule).where(BPHSRule.chapter_number == 24)
        )
        ch24_by_pair: dict[tuple[int, int], BPHSRule] = {}
        for r in ch24_res.scalars().all():
            lh = r.condition_json.get("lord_house")
            ph = r.condition_json.get("placed_house")
            if isinstance(lh, int) and isinstance(ph, int):
                ch24_by_pair.setdefault((lh, ph), r)

        for placement in ext.bhava_lord_placements:
            rule = ch24_by_pair.get((placement.lord_house, placement.placed_house))
            if rule is not None:
                reason = (
                    f"{placement.lord_house}वें भाव के स्वामी ({hi_planet(placement.lord_planet)}) "
                    f"भाव {placement.placed_house} ({hi_sign(placement.placed_sign_name)}, {hi_dignity(placement.dignity)}) में स्थित"
                    if is_hi
                    else (
                        f"House {placement.lord_house} Lord ({placement.lord_planet}) "
                        f"in House {placement.placed_house} ({placement.placed_sign_name}, "
                        f"{placement.dignity})"
                    )
                )
                bhava_lord_matches.extend(_dedup([_to_match(rule, reason, language)]))

        # 3. House-by-House Effects (Ch. 12-23) matching planets occupying each house
        house_res = await db.execute(
            select(BPHSRule)
            .where(BPHSRule.rule_category == "house_effect")
            .order_by(BPHSRule.chapter_number, BPHSRule.page_number)
        )
        house_rules_by_num: dict[int, list[BPHSRule]] = {h: [] for h in range(1, 13)}
        for r in house_res.scalars().all():
            h_num = r.condition_json.get("house")
            if isinstance(h_num, int) and 1 <= h_num <= 12:
                house_rules_by_num[h_num].append(r)

        house_matches_raw: list[BPHSRuleMatch] = []
        for house_slot in raw_kundli.d1_chart.houses:
            occupants = set(house_slot.planets_in_house)
            candidates = house_rules_by_num.get(house_slot.house_number, [])
            picked = 0
            for rule in candidates:
                rule_planets = set(rule.condition_json.get("planets", []))
                if occupants and (occupants & rule_planets):
                    matched_list = sorted(occupants & rule_planets)
                    house_matches_raw.append(
                        _to_match(
                            rule,
                            (
                                f"भाव {house_slot.house_number} में {hi_planet_list(matched_list)} स्थित"
                                if is_hi
                                else f"House {house_slot.house_number} occupied by {', '.join(matched_list)}"
                            ),
                            language,
                        )
                    )
                    picked += 1
                elif not occupants and picked == 0 and rule.shloka_range not in {"intro", "overview"}:
                    house_matches_raw.append(
                        _to_match(
                            rule,
                            (
                                f"भाव {house_slot.house_number} ({hi_sign(house_slot.sign_name)}) का मूल कारकत्व"
                                if is_hi
                                else f"House {house_slot.house_number} ({house_slot.sign_name}) core signification"
                            ),
                            language,
                        )
                    )
                    picked += 1
                if picked >= 3:
                    break
        house_by_house_matches = _dedup(house_matches_raw)

        # 4. Active Yogas & Doshas (Ch. 35-42 via PostgreSQL TSVECTOR search)
        yoga_matches_raw: list[BPHSRuleMatch] = []
        active_yogas = [y for y in raw_kundli.yogas if y.is_present]
        for yoga in active_yogas:
            search_term = yoga.name.replace("Parashari ", "").replace(" Yoga", "").strip()
            y_res = await db.execute(
                select(BPHSRule)
                .where(
                    BPHSRule.chapter_number.between(35, 42),
                    BPHSRule.search_vector.op("@@")(
                        func.plainto_tsquery("english", search_term)
                    ),
                )
                .order_by(BPHSRule.chapter_number, BPHSRule.page_number)
                .limit(2)
            )
            for r in y_res.scalars().all():
                yoga_matches_raw.append(
                    _to_match(
                        r,
                        (
                            f"सक्रिय {yoga.sanskrit_name}: {localize_text_terms_hi(yoga.details)}"
                            if is_hi
                            else f"Active {yoga.name}: {yoga.details}"
                        ),
                        language,
                    )
                )
        active_yoga_matches = _dedup(yoga_matches_raw)

        # 5. Planetary Avasthas (Ch. 45)
        avastha_res = await db.execute(
            select(BPHSRule)
            .where(BPHSRule.chapter_number == 45)
            .order_by(BPHSRule.page_number)
        )
        ch45_rules = avastha_res.scalars().all()
        avastha_matches_raw: list[BPHSRuleMatch] = []
        for p_name, state in ext.avasthas.items():
            planet_rule = next(
                (r for r in ch45_rules if r.condition_json.get("primary_planet") == p_name),
                None,
            )
            if planet_rule is None:
                planet_rule = next(
                    (
                        r
                        for r in ch45_rules
                        if state.sayanadi in set(r.condition_json.get("avasthas", []))
                        and p_name in set(r.condition_json.get("planets", []))
                        and r.shloka_range not in {"24-29", "intro"}
                    ),
                    None,
                )
            if planet_rule is not None:
                avastha_matches_raw.append(
                    _to_match(
                        planet_rule,
                        (
                            f"{hi_planet(p_name)} — {state.sayanadi} शयनादि एवं {hi_avastha_word(state.baladi)} बालादि अवस्था"
                            if is_hi
                            else f"{p_name} in {state.sayanadi} Sayanadi & {state.baladi} Baladi Avastha"
                        ),
                        language,
                    )
                )

            for laj in state.lajjitadi:
                if laj == "Balanced":
                    continue
                for r in ch45_rules:
                    if laj in set(r.condition_json.get("avasthas", [])):
                        avastha_matches_raw.append(
                            _to_match(
                                r,
                                (
                                    f"{hi_planet(p_name)} — {laj} अवस्था ({hi_avastha_word(state.deeptadi)})"
                                    if is_hi
                                    else f"{p_name} in {laj} Avastha ({state.deeptadi})"
                                ),
                                language,
                            )
                        )
                        break
        avastha_matches = _dedup(avastha_matches_raw)

        # 6. Karakamsa & Arudha / Upapada (Ch. 29-33)
        karaka_res = await db.execute(
            select(BPHSRule)
            .where(
                BPHSRule.chapter_number.in_([29, 30, 32, 33]),
                BPHSRule.condition_json["signs"].astext.contains(
                    ext.karakamsa_sign_name
                ),
            )
            .order_by(BPHSRule.chapter_number, BPHSRule.page_number)
            .limit(6)
        )
        karaka_matches = _dedup(
            _to_match(
                r,
                (
                    f"आत्मकारक {hi_planet(ext.chara_karakas[0].planet)} → कारकांश {hi_sign(ext.karakamsa_sign_name)} में"
                    if is_hi
                    else f"Atmakaraka {ext.chara_karakas[0].planet} -> Karakamsa in {ext.karakamsa_sign_name}"
                ),
                language,
            )
            for r in karaka_res.scalars().all()
        )

        # 7. Upagraha Effects (Ch. 25)
        upa_res = await db.execute(
            select(BPHSRule)
            .where(BPHSRule.chapter_number == 25)
            .order_by(BPHSRule.page_number)
        )
        ch25_rules = upa_res.scalars().all()
        upa_matches_raw: list[BPHSRuleMatch] = []
        for u_name, u_pos in ext.upagrahas.items():
            for r in ch25_rules:
                r_upas = set(r.condition_json.get("upagrahas", []))
                r_house = r.condition_json.get("house")
                if u_name in r_upas and (r_house == u_pos.whole_sign_house or r_house is None):
                    upa_matches_raw.append(
                        _to_match(
                            r,
                            (
                                f"{u_name} उपग्रह भाव {u_pos.whole_sign_house} ({hi_sign(u_pos.sign_name)}) में"
                                if is_hi
                                else f"{u_name} placed in House {u_pos.whole_sign_house} ({u_pos.sign_name})"
                            ),
                            language,
                        )
                    )
                    break
        upagraha_matches = _dedup(upa_matches_raw)

        # 8. Varga Strength, Shadbala & Maraka Principles (Ch. 7, 27, 28, 43, 44)
        maraka_planets = ext.lagna_functional_profile.maraka_planets
        strong_planets = [p for p, sb in ext.shadbala.items() if sb.is_strong]
        strength_res = await db.execute(
            select(BPHSRule)
            .where(BPHSRule.chapter_number.in_([7, 27, 28, 44]))
            .order_by(BPHSRule.chapter_number, BPHSRule.page_number)
            .limit(8)
        )
        strength_matches = _dedup(
            _to_match(
                r,
                (
                    f"बली षड्बल: {hi_planet_list(strong_planets)} • मारक: {hi_planet_list(maraka_planets)}"
                    if is_hi
                    else f"Strong Shadbala: {', '.join(strong_planets) or 'Balanced'} • Marakas: {', '.join(maraka_planets)}"
                ),
                language,
            )
            for r in strength_res.scalars().all()
        )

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
