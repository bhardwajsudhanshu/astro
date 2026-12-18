"""Deterministic Cross-Checked Phaladesh (Direct Final Results) Engine."""

from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import Final

import swisseph as swe

from app.models import LanguageCode
from app.schemas import (
    BPHSMatchedDossier,
    DirectPlanetVerdict,
    DirectResultsReport,
    LiveTransitPlanet,
    PlanetPosition,
    RawKundliData,
)
from app.services.hindi_localization import (
    DIRECT_HOUSE_RESULTS_HI,
    hi_dignity,
    hi_planet,
    hi_planet_list,
    hi_sign,
    hi_nakshatra,
    hi_avastha_word,
    hi_yogini,
    NET_VERDICT_HI,
    localize_text_terms_hi,
)
from app.services.vedic_advanced_engine import (
    NINE_PLANETS,
    RASHI_LORDS,
    RASHI_NAMES,
    SEVEN_PLANETS,
    format_dms,
)

_GOCHAR_LOCK = threading.Lock()

NATURAL_BENEFICS: Final[frozenset[str]] = frozenset({"Jupiter", "Venus", "Mercury", "Moon"})
NATURAL_MALEFICS: Final[frozenset[str]] = frozenset({"Sun", "Mars", "Saturn", "Rahu", "Ketu"})

EXALTATION_SIGNS: Final[dict[str, int]] = {
    "Sun": 1, "Moon": 2, "Mars": 10, "Mercury": 6,
    "Jupiter": 4, "Venus": 12, "Saturn": 7, "Rahu": 2, "Ketu": 8,
}
EXALTATION_LORDS: Final[dict[str, str]] = {
    p: RASHI_LORDS[s] for p, s in EXALTATION_SIGNS.items()
}

# Classical Gochar (Transit) benefic houses counted from Natal Moon Sign
GOCHAR_FAVORABLE_FROM_MOON: Final[dict[str, set[int]]] = {
    "Sun": {3, 6, 10, 11},
    "Moon": {1, 3, 6, 7, 10, 11},
    "Mars": {3, 6, 11},
    "Mercury": {2, 4, 6, 8, 10, 11},
    "Jupiter": {2, 5, 7, 9, 11},
    "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12},
    "Saturn": {3, 6, 11},
    "Rahu": {3, 6, 10, 11},
    "Ketu": {3, 6, 10, 11},
}

# Specific Direct House Result Core Library (Planet x House 1..12) -> (positive_base, negative_base)
DIRECT_HOUSE_RESULTS: Final[dict[str, dict[int, tuple[str, str]]]] = {
    "Sun": {
        1: ("Strong physical dignity, leadership authority, clear self-respect, and visible independence.", "Prone to ego friction, impatience, or excess body heat when provoked."),
        2: ("Earnest financial ambition, government or institutional income support, and commanding speech.", "Harsh speech or family pride clashes deplete stored savings if unrestrained."),
        3: ("Fearless initiative, victory over competitors, decisive communication, and short-travel gains.", "Strained dialogue or distance with younger siblings."),
        4: ("Responsibility for ancestral legacy and public service drive.", "Domestic restlessness, mental stress over property, or friction around peace of mind unless aspected by benefics."),
        5: ("Sharp strategic intelligence, recognition through merit, advisory talent, and focused creativity.", "Over-assertiveness with children or speculative pride losses."),
        6: ("Crushes open opposition, excels in competitive examinations, administrative authority, and strong recovery capacity.", "High workload stress, gastric heat, or recurring rivalry in service."),
        7: ("Attraction to dignified, ambitious partners and public business dealings.", "Ego dominance or lack of flexibility creates marital tension without Jupiter/Venus harmony."),
        8: ("Deep investigative capacity, public finance or research roles, and resilience through crises.", "Paternal hurdles, sudden bureaucratic disputes, or eye/vitality fatigue."),
        9: ("Strong dharmic principles, higher education, ethics, and favor from elders or law.", "Rigid doctrinal views or differences with father/mentors when unafflicted support is weak."),
        10: ("Supreme Digbala: executive rise, career distinction, government/corporate leadership, and lasting fame.", "Relentless work obsession and intolerance of weak subordinates."),
        11: ("Consistent income streams, influential elite alliances, and fulfillment of long-range ambitions.", "Selectivity in friendships leaves few truly intimate confidants."),
        12: ("Foreign institutional postings, charitable dignity, spiritual self-inquiry, and research behind scenes.", "Elevated expenses, sleep irregularity, and low early career visibility."),
    },
    "Moon": {
        1: ("Magnetic emotional warmth, public likability, strong intuition, and adaptable personality.", "Rapid mood swings, sensitivity to criticism, and vacillating decisions."),
        2: ("Sweet speech, supportive family atmosphere, hospitality talent, and fluctuating yet active cash flow.", "Variable savings habits driven by emotional generosity."),
        3: ("Creative imagination in media/writing, curiosity, and frequent purposeful journeys.", "Mental restlessness and inconsistent follow-through on routine tasks."),
        4: ("Supreme Digbala: emotional fulfillment, comforting home, vehicle gains, maternal grace, and public popularity.", "Over-attachment to comfort or domestic sentimentality."),
        5: ("Fine emotional intelligence, devotion toward children, teaching/artistic gifts, and intuitive foresight.", "Indecisiveness in romance and speculative mood shifts."),
        6: ("Empathetic service skills, healing/nursing aptitude, and emotional adaptability at work.", "Anxiety-linked digestion issues, sleep disturbance, or workplace friction with colleagues."),
        7: ("Charming, caring spouse connection, public-facing diplomacy, and partnership sensitivity.", "Emotional dependency or fluctuating expectations inside close partnerships."),
        8: ("Exceptional psychic perception, psychology/occult mastery, and calm grace in emergencies.", "Internalized worry, maternal stress, or sudden emotional upheavals (Kemadruma/Moon checks apply)."),
        9: ("Devotional warmth, fortunate long-distance travel, charitable heart, and philosophical contentment.", "Over-idealism during emotional phases unless grounded by Saturn/Mercury."),
        10: ("Strong public intuition, career adaptability, success in hospitality, healthcare, advisory, or public affairs.", "Periodic career shifts when emotional satisfaction drops."),
        11: ("Abundant social goodwill, steady gains through women/public networks, and fulfilled desires.", "Frequent changes in social circle until mature alliances form."),
        12: ("Deep spiritual meditation, foreign travel affinity, humanitarian compassion, and artistic solitude.", "Restless thoughts at night and over-spending on family or travel."),
    },
    "Mars": {
        1: ("Fearless physical vitality, decisive execution, athletic stamina, and protective courage.", "Short temper, scar/injury proneness in head/face, and Manglik friction in partnerships."),
        2: ("Direct assertive negotiation, courage in wealth building, and technical command.", "Sharp, blunt speech triggers family arguments and impulsive spending."),
        3: ("Peak Upachaya courage: triumph over rivals, technical mastery, entrepreneurial boldness, and leadership.", "Intense competitiveness or strain with younger siblings."),
        4: ("Strong real-estate, construction, land, and defense/engineering capability.", "Domestic turbulence, property disputes, and Manglik restlessness at home unless coolly balanced."),
        5: ("Tactical brilliance, engineering/surgical precision, sports leadership, and bold problem-solving.", "Impulsive anger with children or high-risk speculation losses."),
        6: ("Supreme Upachaya victory: defeats litigation/competitors, medical/military excellence, high stamina.", "Inflammatory ailments, work aggression, or chronic friction with rivals."),
        7: ("Attraction to strong-willed partners and high-energy commercial drive.", "Direct Manglik dominance causes partner clashes unless cancelled or matched properly."),
        8: ("Crisis mastery, surgical/investigative brilliance, and endurance through intense pressure.", "Accident sensitivity, sudden disputes over joint assets, and Manglik severity."),
        9: ("Principled crusader for justice, technical research mastery, and overseas expeditions.", "Ideological impatience and friction with traditional elders or father."),
        10: ("Digbala in 10th: unstoppable executive momentum, engineering/administrative command, rapid career rise.", "Workaholic aggression or clashes with authority when humility slips."),
        11: ("Major landed property gains, decisive profit realization, and strong executive network.", "Overbearing expectations from elder siblings or business associates."),
        12: ("Victory in foreign lands, secret operational strategy, and disciplined physical energy.", "Manglik marital strain, sleep disturbances, and unexpected expenditure."),
    },
    "Mercury": {
        1: ("Supreme Digbala: razor-sharp intellect, articulate speech, youthful agility, and commercial versatility.", "Overthinking, nervous restlessness, and scattered multitasking."),
        2: ("Eloquent persuasive voice, accounting/finance acumen, analytical earning power.", "Talkativeness or overly transactional framing in family dialogues."),
        3: ("Journalism, writing, coding, marketing, and skilled negotiation brilliance.", "Too many parallel projects dilute deep completion."),
        4: ("Academic achievement, clean analytical planning around real estate and documentation.", "Over-intellectualizing emotional family matters."),
        5: ("Exceptional strategic intellect, mathematical/IT/advisory mastery, and scholarly recognition.", "Calculated over-analysis or nervous anxiety around children/exams."),
        6: ("Precise legal/audit/diagnostic capability, analytical debate victory, systematic routine.", "Nervous digestive tension or workplace nitpicking."),
        7: ("Commercially astute partnerships, articulate spouse, trade/contract expertise.", "Restless variety-seeking or excessive debate in personal relationships."),
        8: ("Deep data/forensic research, inheritance documentation precision, esoteric study.", "Nervous strain, speech hesitations, or hidden contractual misunderstandings."),
        9: ("Higher degrees, publishing, philosophy backed by logic, profitable long-distance trade.", "Skepticism that resists intuitive trust until proven."),
        10: ("Command in media, IT, finance, consulting, commerce, and executive communications.", "Frequent career pivots if intellectual stimulation stalls."),
        11: ("Multi-channel commercial profits, smart networking, and analytical goal realization.", "Transactional friendships unless paired with heartfelt loyalty."),
        12: ("Global communications, coding/research in solitude, foreign commerce gains.", "Insomnia from active thought and overlooked fine print in expenses."),
    },
    "Jupiter": {
        1: ("Supreme Digbala: natural wisdom, ethical aura, generous protection, dignity, and lifelong resilience.", "Tendency toward weight gain or overly forgiving trusting judgment."),
        2: ("Clean Dhanayoga expansion: abundant wealth retention, wise truthful speech, scholarly family values.", "Complacency with dietary richness or overly optimistic budgeting."),
        3: ("Ethical communication, teaching/writing merit, supportive guidance to siblings.", "Delayed outward push when relying excessively on good will instead of grit."),
        4: ("Auspicious home prosperity, ancestral blessings, vehicles, higher learning, and inner peace.", "Excess comfort attachment unless paired with active ambition."),
        5: ("Exceptional Purva Punya: brilliant education, wise/blessed children, moral leadership, investment wisdom.", "Self-righteous certainty in ideological debates."),
        6: ("Graceful victory over debt and litigation, healing/advisory eminence, ethical service.", "Liver/metabolic sluggishness and excessive leniency toward adversaries."),
        7: ("Noble, loyal, wise spouse, respected public alliances, and legal prosperity.", "Moralizing expectations toward partners."),
        8: ("Peaceful longevity protection, occult/scriptural depth, unearned legacy or insurance support.", "Hidden slowdowns in immediate recognition while deepening inner wisdom."),
        9: ("Bhagya Yoga: profound fortune, spiritual mentorship, higher academic honors, long pilgrimage/global rise.", "Dogmatic attachment to personal belief systems."),
        10: ("Honored career leadership, law, judiciary, finance, education, or institutional directorship.", "Slow steady climb that resists unethical shortcuts."),
        11: ("Expansive sustained income gains, generous high-level patrons, and fulfilled aspirations.", "Over-extending financial promises out of optimism."),
        12: ("Deep spiritual wisdom, global/ashram connections, philanthropic merit, and peaceful liberation.", "Elevated charitable spending and occasional career detachment."),
    },
    "Venus": {
        1: ("Personal magnetism, artistic taste, refined charisma, diplomacy, and comfort attraction.", "Self-indulgence, vanity, or avoiding uncomfortable effort."),
        2: ("Strong wealth luxury, melodious speech, fine food/jewelry gains, harmonious family wealth.", "Overspending on lifestyle luxuries."),
        3: ("Creative arts, design, media charm, pleasant journeys, cordial sibling ties.", "Comfort-seeking can soften raw competitive discipline."),
        4: ("Supreme Digbala: luxurious residence, quality vehicles, loving domestic atmosphere, artistic home.", "Excessive attachment to worldly comfort or pleasure."),
        5: ("Romantic creativity, artistic genius, fortunate investments in design/media, loving children.", "Scattered romantic distractions when discipline drops."),
        6: ("Diplomatic workplace mediation and healthcare/wellness design.", "Marital minor friction, sugar/hormonal balance vigilance, or hidden lifestyle expenses."),
        7: ("Deep attraction, stylish/harmonious spouse, prosperous luxury/client-facing partnerships.", "Unrealistic romantic idealism unless anchored by Saturn/Jupiter maturity."),
        8: ("Comfortable joint resources, sensual intensity, legacy/insurance support, esoteric beauty.", "Private relationship complications if boundaries are blurred."),
        9: ("Fortune through culture, foreign luxury, higher aesthetics, harmonious father/mentor bonds.", "Indulgence masking dharmic focus."),
        10: ("Fame in luxury brands, media, architecture, diplomacy, hospitality, or executive design.", "Relying too heavily on charm where structural rigor is required."),
        11: ("Consistent luxury gains, influential female/artistic allies, social refinement.", "Status-driven social spending."),
        12: ("Pleasures of foreign lands, spiritual devotion through beauty, strong bed/private comforts.", "Secret romantic attachments or lavish hidden expenditure."),
    },
    "Saturn": {
        1: ("Immense endurance, serious mature presence, self-made authority, long life stability.", "Early delays, self-doubt, slow physical pace, and chronic joint/fatigue tightness."),
        2: ("Slow steady accumulation of durable wealth and real estate, cautious truthful speech.", "Delayed family harmony or austere early financial childhood."),
        3: ("Peak Upachaya endurance: unbreakable grit, triumph through patience, disciplined writing/operations.", "Heavy distance or duty burden involving younger siblings."),
        4: ("Long-term property/land ownership, behind-the-scenes research/institutional security.", "Emotional heaviness at home, maternal responsibility, or delayed domestic ease."),
        5: ("Methodical disciplined scholarship, mature technical mastery, structured long-term planning.", "Delayed childbirth, serious romance, and rigid mental expectations."),
        6: ("Supreme Upachaya dominance: crushes chronic enemies, legal victory, tireless service stamina.", "Hard manual/operational grind and vulnerability to chronic fatigue if overworked."),
        7: ("Supreme Digbala: loyal, mature, enduring spouse and long-term contractual stability.", "Delayed marriage or serious/dutiful tone in early partnership years."),
        8: ("Exceptional longevity (Ayushya Karaka in 8th), deep institutional research, steady endurance.", "Prolonged chronic tests, slow inheritance release, or heavy karmic accountability."),
        9: ("Structured philosophical rigor, law/administration integrity, durable traditional merit.", "Skeptical testing of faith and delayed paternal/fortune breakthroughs until after age 36."),
        10: ("Self-made career authority, massive organizational power, public/government endurance.", "Slow initial rise, heavy workload, and potential sharp falls if ethics are compromised."),
        11: ("Massive late-blooming cumulative gains, permanent assets, enduring senior networks.", "Slower gratification of ambitions in youth."),
        12: ("Foreign institutional stability, detached service, spiritual discipline in solitude.", "Heavy unavoidable expenses, sleep restraint, and chronic fatigue if isolated."),
    },
    "Rahu": {
        1: ("Extraordinary personal ambition, magnetic unconventional aura, sharp adaptability, and mass appeal.", "Inner restlessness, identity confusion, sudden stress spikes, and deceptive self-narratives."),
        2: ("Unconventional multi-source wealth, global commerce, bold persuasive voice.", "Family discord, harsh/blunt speech friction, and erratic savings cycles."),
        3: ("Peak Upachaya power: fearless media/tech boldness, massive viral/communication reach, defeats rivals.", "Restless risk-taking and periodic strain with siblings/neighbors."),
        4: ("Acquires modern property/vehicles, thrives away from birthplace/abroad, unconventional real-estate & technical mastery.", "Domestic peace disturbances, maternal worry, deceptive property deals if rushed, and restless relocation unless protected by Jupiter/strong 4th lord."),
        5: ("Inventive disruptive genius in tech/analytics/media, high strategic cunning.", "Speculative losses, romantic illusions, and unexpected tension around education or progeny."),
        6: ("Supreme Upachaya triumph: dominates litigation, rivals, foreign trade, and crisis operations.", "Sudden toxic/mystery ailments and relentless workplace politics."),
        7: ("Cross-cultural or unconventional marriage, global business/client magnetism.", "Marital illusions, trust tests, or manipulative business partners without benefic safeguard."),
        8: ("Breakthroughs in occult, cybersecurity, forensic research, and sudden windfalls.", "Sudden scares, hidden scandals, or chronic diagnostic ambiguity."),
        9: ("Unconventional global rise, foreign higher education, ambitious modern vision (brightens post-age 35).", "Friction with orthodox tradition, paternal tension, and speculative temptation."),
        10: ("Meteoritic public/political/corporate rise, fame in modern tech or mass platforms.", "Sudden reputation reversals if ethical shortcuts or arrogance occur."),
        11: ("Massive Upachaya income spikes, global networks, rapid fulfillment of material desires.", "Opportunistic acquaintances and unstable trust inside large groups."),
        12: ("Strong foreign settlement, multinational/secret research mastery, vivid intuition.", "Insomnia, hidden leaks of money, and anxiety unless channeled spiritually."),
    },
    "Ketu": {
        1: ("Sharp intuitive insight, spiritual depth, refined specialization, quiet magnetic detachment.", "Physical sensitivity, indecisive worldly ego, and unexplained sudden mood withdrawal."),
        2: ("Scriptural/technical precision, non-material integrity, ancestral wisdom.", "Acidic/sharp speech, dental/eye sensitivity, and detachment from family wealth."),
        3: ("Peerless courageous detachment, surgical/coding precision, fearless spiritual/investigative skill.", "Abrupt distance with siblings and unexplained sudden travel."),
        4: ("Profound inward peace through spiritual living, occult home sanctuary, ancestral research.", "Restlessness around property/mother and emotional detachment at home unless well aspected."),
        5: ("Deep intuitive research brilliance, mantra siddhi, mastery of mathematics/subtle sciences.", "Sudden breaks in formal education, worry over children, and emotional aloofness in love."),
        6: ("Upachaya victory: immunity against hidden foes, rare healing diagnostics, fearless service.", "Hard-to-diagnose chronic sensitivities and abrupt workplace changes."),
        7: ("Spiritual or deeply independent partner, insightful quiet diplomacy.", "Emotional detachment or sudden separation feelings in marriage unless Venus/Jupiter support 7th."),
        8: ("Supreme moksha-karaka depth: enlightenment, research genius, protection during grave crises.", "Sudden unexpected shocks, subtle fears, or chronic minor ailments."),
        9: ("Deep philosophical wisdom, pilgrimage/sadhana devotion, intuitive dharma.", "Estrangement from paternal orthodoxy and restless quest for authentic truth."),
        10: ("High specialization in engineering, research, medicine, law, or spiritual advisory.", "Detachment from office politics can cause abrupt job shifts."),
        11: ("Focused specialized gains, spiritual/research circles, unexpected windfall fulfillment.", "Minimal interest in superficial networking and sudden drop in certain income ties."),
        12: ("Highest spiritual liberation (Moksha) potential, meditation mastery, global/ashram depth.", "High detachment from worldly possession, disturbed sleep, and heavy unbudgeted outgo."),
    },
}


def _aspects_of_planet(planet: str, house_from: int) -> list[int]:
    """Return exact Parashari Drishti houses aspected by planet."""
    hits = [((house_from - 1 + 6) % 12) + 1]
    if planet == "Mars":
        hits.extend([((house_from - 1 + 3) % 12) + 1, ((house_from - 1 + 7) % 12) + 1])
    elif planet == "Saturn":
        hits.extend([((house_from - 1 + 2) % 12) + 1, ((house_from - 1 + 9) % 12) + 1])
    elif planet in ("Jupiter", "Rahu", "Ketu"):
        hits.extend([((house_from - 1 + 4) % 12) + 1, ((house_from - 1 + 8) % 12) + 1])
    return sorted(set(hits))


class DirectResultsEngine:
    """Synthesizes definitive positive/negative verdicts by cross-checking all Vedic rules."""

    @staticmethod
    def _compute_live_transits(
        raw: RawKundliData,
        language: LanguageCode = LanguageCode.EN,
    ) -> list[LiveTransitPlanet]:
        """Compute exact right-now Gochar (sky transit) via Swiss Ephemeris Lahiri."""
        now_utc = datetime.now(timezone.utc)
        jd_now = swe.julday(
            now_utc.year,
            now_utc.month,
            now_utc.day,
            now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0,
        )
        lagna_sign = raw.ascendant.sign_index
        moon_sign = raw.planets["Moon"].sign_index
        ext = raw.comprehensive_extras

        swe_ids = {
            "Sun": swe.SUN,
            "Moon": swe.MOON,
            "Mars": swe.MARS,
            "Mercury": swe.MERCURY,
            "Jupiter": swe.JUPITER,
            "Venus": swe.VENUS,
            "Saturn": swe.SATURN,
            "Rahu": swe.MEAN_NODE,
        }

        ephe_flag = swe.FLG_SWIEPH if raw.ephemeris_mode == "SWIEPH" else swe.FLG_MOSEPH
        transits: list[LiveTransitPlanet] = []
        rahu_lon = 0.0
        is_hi = language == LanguageCode.HI

        with _GOCHAR_LOCK:
            swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
            for pname in NINE_PLANETS:
                if pname == "Ketu":
                    lon = (rahu_lon + 180.0) % 360.0
                    is_vakri = True
                else:
                    xx, _ = swe.calc_ut(
                        jd_now,
                        swe_ids[pname],
                        swe.FLG_SIDEREAL | swe.FLG_SPEED | ephe_flag,
                    )
                    lon = float(xx[0]) % 360.0
                    if pname == "Rahu":
                        rahu_lon = lon
                        is_vakri = True
                    elif pname in ("Sun", "Moon"):
                        is_vakri = False
                    else:
                        is_vakri = float(xx[3]) < 0.0

                s_idx = int(lon // 30.0) + 1
                deg_in_sign = lon % 30.0
                h_lagna = ((s_idx - lagna_sign) % 12) + 1
                h_moon = ((s_idx - moon_sign) % 12) + 1

                bav_val: int | None = None
                sav_val: int | None = None
                if ext is not None:
                    sav_val = ext.ashtakvarga.sarvashtakvarga_totals[s_idx - 1]
                    if pname in ext.ashtakvarga.bhinnashtakvarga:
                        bav_val = ext.ashtakvarga.bhinnashtakvarga[pname].totals_by_sign[s_idx - 1]

                fav_from_moon = h_moon in GOCHAR_FAVORABLE_FROM_MOON[pname]
                bav_strong = (bav_val is None) or (bav_val >= 4)

                if is_hi:
                    bav_disp = bav_val if bav_val is not None else "-"
                    if fav_from_moon and bav_strong:
                        t_eff = f"शुभ गोचर (चन्द्र से {h_moon}वां भाव, लग्न से {h_lagna}वां भाव)"
                    elif fav_from_moon or (bav_val is not None and bav_val >= 5):
                        t_eff = f"संतुलित / सहायक गोचर (चन्द्र से {h_moon}वां भाव, {bav_disp} बिंदु)"
                    else:
                        t_eff = f"चुनौतीपूर्ण गोचर (चन्द्र से {h_moon}वां भाव, {bav_disp} बिंदु — सावधानी अपेक्षित)"
                else:
                    if fav_from_moon and bav_strong:
                        t_eff = f"FAVORABLE GOCHAR (H{h_moon} from Moon, H{h_lagna} from Lagna)"
                    elif fav_from_moon or (bav_val is not None and bav_val >= 5):
                        t_eff = f"SUPPORTIVE / BALANCED (H{h_moon} from Moon, {bav_val or '-'} BAV)"
                    else:
                        t_eff = f"TESTING TRANSIT (H{h_moon} from Moon, {bav_val or '-'} BAV — caution advised)"

                transits.append(
                    LiveTransitPlanet(
                        planet=pname,
                        transit_sign=RASHI_NAMES[s_idx - 1],
                        transit_sign_index=s_idx,
                        formatted_degree=format_dms(deg_in_sign),
                        is_vakri=is_vakri,
                        house_from_lagna=h_lagna,
                        house_from_moon=h_moon,
                        bav_bindus=bav_val,
                        sav_bindus=sav_val,
                        transit_effect=t_eff,
                    )
                )
        return transits

    @staticmethod
    def evaluate(
        raw: RawKundliData,
        dossier: BPHSMatchedDossier | None = None,
        language: LanguageCode = LanguageCode.EN,
    ) -> DirectResultsReport:
        """Cross-check Lagna, Vakri, Conjunctions, Aspects, Dashas, Gochar & BPHS rules."""
        is_hi = language == LanguageCode.HI
        bphs = raw.bphs_extended
        ext = raw.comprehensive_extras
        live_transits = DirectResultsEngine._compute_live_transits(raw, language=language)
        transit_map = {t.planet: t for t in live_transits}

        lagna_profile = bphs.lagna_functional_profile if bphs else None
        yogakarakas = set(lagna_profile.yogakarakas) if lagna_profile else set()
        func_benefics = set(lagna_profile.functional_benefics) if lagna_profile else set()
        func_malefics = set(lagna_profile.functional_malefics) if lagna_profile else set()
        marakas = set(lagna_profile.maraka_planets) if lagna_profile else set()

        cur_active = raw.vimshottari_dasha.current_active
        cur_yogini = (
            next((y for y in ext.yogini_dasha if y.is_current), None)
            if ext and ext.yogini_dasha
            else None
        )

        # Build fast lookup maps for conjunctions & aspects
        conjunctions_by_sign: dict[int, list[str]] = {s: [] for s in range(1, 13)}
        for pname, pos in raw.planets.items():
            conjunctions_by_sign[pos.sign_index].append(pname)

        house_lord_map: dict[int, str] = {
            h: RASHI_LORDS[((raw.ascendant.sign_index - 1 + h - 1) % 12) + 1]
            for h in range(1, 13)
        }

        verdicts: list[DirectPlanetVerdict] = []
        strong_positives: list[str] = []
        critical_cautions: list[str] = []

        for pname in NINE_PLANETS:
            pos: PlanetPosition = raw.planets[pname]
            tr = transit_map[pname]
            ruled_houses = [h for h, lord in house_lord_map.items() if lord == pname]
            ruled_str = f"Lord of H{', H'.join(map(str, ruled_houses))}" if ruled_houses else "Lunar Node"

            pname_disp = hi_planet(pname) if is_hi else pname
            sign_disp = hi_sign(pos.sign_name) if is_hi else pos.sign_name
            disp_name_text = hi_planet_list([RASHI_LORDS[pos.sign_index]]) if is_hi else RASHI_LORDS[pos.sign_index]

            if is_hi:
                ruled_str = f"भाव {', '.join(map(str, ruled_houses))} के स्वामी" if ruled_houses else "छाया ग्रह"
                if pname in yogakarakas:
                    func_role = f"योगकारक ({ruled_str})"
                elif pname in func_benefics:
                    func_role = f"शुभ भावेश ({ruled_str})"
                elif pname in func_malefics:
                    func_role = f"अकारक / पापी भावेश ({ruled_str})"
                elif pname in marakas:
                    func_role = f"मारक संबंधित ({ruled_str})"
                elif pname in ("Rahu", "Ketu"):
                    disp = RASHI_LORDS[pos.sign_index]
                    disp_pos = raw.planets[disp]
                    func_role = f"राहु/केतु (राशिपति {hi_planet(disp)} भाव {disp_pos.whole_sign_house} में, {hi_dignity(disp_pos.dignity)})"
                else:
                    func_role = f"तटस्थ / मिश्रित ({ruled_str})"
            else:
                ruled_str = f"Lord of H{', H'.join(map(str, ruled_houses))}" if ruled_houses else "Lunar Node"
                # Functional role classification
                if pname in yogakarakas:
                    func_role = f"Yogakaraka ({ruled_str})"
                elif pname in func_benefics:
                    func_role = f"Functional Benefic ({ruled_str})"
                elif pname in func_malefics:
                    func_role = f"Functional Malefic ({ruled_str})"
                elif pname in marakas:
                    func_role = f"Maraka-Affiliated ({ruled_str})"
                elif pname in ("Rahu", "Ketu"):
                    disp = RASHI_LORDS[pos.sign_index]
                    disp_pos = raw.planets[disp]
                    func_role = f"Nodal Agent (Dispositor {disp} in H{disp_pos.whole_sign_house}, {disp_pos.dignity.title()})"
                else:
                    func_role = f"Neutral / Mixed ({ruled_str})"

            # Dispositor & Neechabhanga check
            dispositor = RASHI_LORDS[pos.sign_index]
            disp_pos = raw.planets[dispositor]
            disp_house = disp_pos.whole_sign_house
            lagna_kendra = {1, 4, 7, 10}
            moon_house_rel = ((disp_pos.sign_index - raw.planets["Moon"].sign_index) % 12) + 1
            exalt_lord = EXALTATION_LORDS.get(pname, dispositor)
            exalt_lord_pos = raw.planets[exalt_lord]
            exalt_moon_rel = ((exalt_lord_pos.sign_index - raw.planets["Moon"].sign_index) % 12) + 1

            has_neechabhanga = False
            if pos.dignity == "debilitated":
                if (
                    disp_house in lagna_kendra
                    or moon_house_rel in lagna_kendra
                    or exalt_lord_pos.whole_sign_house in lagna_kendra
                    or exalt_moon_rel in lagna_kendra
                    or pos.is_retrograde
                ):
                    has_neechabhanga = True

            # Navamsa D9 check
            vargottama = pos.sign_index == pos.navamsa_sign_index
            d9_exalted = pos.navamsa_sign_index == EXALTATION_SIGNS.get(pname)

            # Conjunctions & Incoming Aspects
            conj = [p for p in conjunctions_by_sign[pos.sign_index] if p != pname]
            incoming: list[str] = []
            benefic_support_count = 0
            malefic_pressure_count = 0

            for other_name, other_pos in raw.planets.items():
                if other_name == pname:
                    continue
                if other_pos.sign_index == pos.sign_index:
                    if other_name in NATURAL_BENEFICS:
                        benefic_support_count += 1
                    else:
                        malefic_pressure_count += 1
                asps = _aspects_of_planet(other_name, other_pos.whole_sign_house)
                if pos.whole_sign_house in asps:
                    if is_hi:
                        incoming.append(f"भाव {other_pos.whole_sign_house} से {hi_planet(other_name)} की दृष्टि")
                    else:
                        incoming.append(f"{other_name} aspects from H{other_pos.whole_sign_house}")
                    if other_name in NATURAL_BENEFICS:
                        benefic_support_count += 1
                    else:
                        malefic_pressure_count += 1

            outgoing = [f"H{h}" for h in _aspects_of_planet(pname, pos.whole_sign_house)]

            # Strength checks
            sb = bphs.shadbala.get(pname) if bphs else None
            av_state = bphs.avasthas.get(pname) if bphs else None
            if is_hi:
                avastha_str = (
                    f"{hi_avastha_word(av_state.baladi)} | {hi_avastha_word(av_state.deeptadi)} | {hi_avastha_word(av_state.jagradadi)}"
                    if av_state
                    else "संतुलित अवस्था"
                )
                shadbala_str = (
                    f"{'बली (पर्याप्त)' if sb.is_strong else 'अपेक्षित से कम'} ({sb.total_rupas:.2f} / {sb.required_rupas:.2f} रूप)"
                    if sb
                    else "छाया ग्रह (राशिपति निर्भर)"
                )
            else:
                avastha_str = (
                    f"{av_state.baladi} | {av_state.deeptadi} | {av_state.jagradadi}"
                    if av_state
                    else "Balanced State"
                )
                shadbala_str = (
                    f"{'Strong' if sb.is_strong else 'Below Req'} ({sb.total_rupas:.2f} / {sb.required_rupas:.2f} Rupas)"
                    if sb
                    else "Nodal Significator (Dispositor-Dependent)"
                )

            sav_val = ext.ashtakvarga.sarvashtakvarga_totals[pos.sign_index - 1] if ext else 28
            bav_val: int | None = None
            if ext and pname in ext.ashtakvarga.bhinnashtakvarga:
                bav_val = ext.ashtakvarga.bhinnashtakvarga[pname].totals_by_sign[pos.sign_index - 1]
            if is_hi:
                av_str = f"सर्वाष्टकवर्ग {sav_val} बिंदु" + (f" • भिन्नाष्टक {bav_val}/8" if bav_val is not None else "")
            else:
                av_str = f"SAV House {sav_val} bindus" + (f" • Planet BAV {bav_val}/8" if bav_val is not None else "")

            # Scoring Matrix across ALL classical factors
            score = 0.0
            cross_factors: list[str] = []

            if pos.dignity in ("exalted", "moolatrikona", "own_sign"):
                score += 2.5
                cross_factors.append(
                    f"उच्च बल: {sign_disp} राशि में {hi_dignity(pos.dignity)} स्थित।"
                    if is_hi
                    else f"High Dignity: {pos.dignity.replace('_', ' ').title()} in {pos.sign_name}."
                )
            elif pos.dignity == "friend":
                score += 1.0
                cross_factors.append(
                    f"{sign_disp} मित्र राशि में शुभ स्थिति।"
                    if is_hi
                    else f"Friendly Sign placement in {pos.sign_name}."
                )
            elif pos.dignity == "debilitated":
                if has_neechabhanga:
                    score += 0.8
                    cross_factors.append(
                        "नीचभंग राजयोग: जन्म कुण्डली में नीच होकर भी केन्द्र/वक्री प्रभाव से संघर्ष के बाद बड़ी उन्नति देता है।"
                        if is_hi
                        else "Debilitated in D1 WITH Neechabhanga Rajyoga cancellation (rebounds strongly after early struggle)."
                    )
                else:
                    score -= 2.2
                    cross_factors.append(
                        "पूर्ण नीचभंग बिना नीच स्थिति (नियमित प्रयास व उपाय आवश्यक)।"
                        if is_hi
                        else "Debilitated without full Kendra cancellation (requires conscious effort & remedies)."
                    )
            elif pos.dignity == "enemy":
                score -= 1.0
                cross_factors.append(
                    f"शत्रु राशि ({sign_disp}) में स्थिति।"
                    if is_hi
                    else f"Placed in inimical sign ({pos.sign_name})."
                )

            # Vakri (Retrograde) explicit rule
            if pname in SEVEN_PLANETS:
                if pos.is_retrograde:
                    if pos.dignity == "debilitated":
                        score += 1.2
                        cross_factors.append(
                            "नीच + वक्री (चेष्टा बल): अवरोध को तोड़कर अप्रत्याशित सफलता दिलाता है।"
                            if is_hi
                            else "Vakri (Retrograde) while debilitated intensifies chestha strength and reverses restriction into breakthroughs."
                        )
                    elif pname in NATURAL_BENEFICS:
                        score += 0.7
                        cross_factors.append(
                            "वक्री शुभ ग्रह: थोड़े विलंब के बाद दोगुने और गहन शुभ फल प्रदान करता है।"
                            if is_hi
                            else "Vakri (Retrograde) Benefic: delivers delayed but unusually amplified results after second verification."
                        )
                    else:
                        score -= 0.4
                        cross_factors.append(
                            "वक्री पापी ग्रह: इस भाव के विषयों में तीव्रता, पुनरावृत्ति और अधीरता बढ़ाता है।"
                            if is_hi
                            else "Vakri (Retrograde) Malefic: increases intensity, repetition, and impatience around this house's affairs."
                        )
                else:
                    cross_factors.append(
                        "मार्गी गति: बिना वक्री रुकावट के सीधे और नियमित फल देता है।"
                        if is_hi
                        else "Margi (Direct Motion): delivers results steadily without retrograde delays."
                    )
            else:
                if disp_pos.dignity in ("exalted", "own_sign", "friend") or disp_house in (1, 4, 5, 7, 9, 10, 11):
                    score += 1.4
                    cross_factors.append(
                        f"राशिपति {hi_planet(dispositor)} सुदृढ़ स्थिति (भाव {disp_house}, {hi_dignity(disp_pos.dignity)}) में होने से {pname_disp} रचनात्मक लाभ देता है।"
                        if is_hi
                        else f"Nodal Dispositor {dispositor} is well placed (H{disp_house}, {disp_pos.dignity}), turning nodal drive constructive."
                    )
                else:
                    score -= 1.0
                    cross_factors.append(
                        f"राशिपति {hi_planet(dispositor)} भाव {disp_house} ({hi_dignity(disp_pos.dignity)}) में होने से शुभ दृष्टि बिना {pname_disp} के फल में अस्थिरता रहती है।"
                        if is_hi
                        else f"Nodal Dispositor {dispositor} in H{disp_house} ({disp_pos.dignity}) destabilizes {pname}'s delivery without benefic protection."
                    )

            if pos.is_combust:
                score -= 1.0
                cross_factors.append(
                    "सूर्य से अस्त: बाहरी अभिव्यक्ति में संकोच या मध्यावस्था तक फल धीमे रहते हैं।"
                    if is_hi
                    else "Combust (Asta near Sun): external ego/public expression feels muted until mid-life."
                )

            if pos.whole_sign_house != pos.bhava_chalit_house:
                cross_factors.append(
                    f"चलित भाव परिवर्तन: लग्न कुण्डली में भाव {pos.whole_sign_house} किंतु चलित में भाव {pos.bhava_chalit_house} के फल मुख्य रूप से देगा।"
                    if is_hi
                    else f"Bhava Chalit Shift: sits in D1 House {pos.whole_sign_house} but shifts into Chalit House {pos.bhava_chalit_house}, splitting results across both houses."
                )

            if vargottama:
                score += 1.4
                cross_factors.append(
                    f"वर्गोत्तम ({sign_disp} D1 व D9 दोनों में): आजीवन स्थायी बल और मजबूती।"
                    if is_hi
                    else f"Vargottama ({pos.sign_name} in both D1 & D9): permanent structural durability guaranteed."
                )
            elif d9_exalted:
                score += 1.1
                cross_factors.append(
                    "नवांश (D9) में उच्च: जीवन के उत्तरार्ध में विशेष परिपक्वता और शक्ति देता है।"
                    if is_hi
                    else "Exalted in D9 Navamsa: gains sharp maturity and strength in the second half of life."
                )

            if pname in yogakarakas or pname in func_benefics:
                score += 1.5
            elif pname in func_malefics:
                score -= 1.0

            if sb is not None:
                score += 1.0 if sb.is_strong else -0.6
            if sav_val >= 28:
                score += 0.9
                cross_factors.append(
                    f"मजबूत भाव बल: {sav_val} सर्वाष्टकवर्ग बिंदु (28+ मानक से अधिक) ठोस परिणाम सुनिश्चित करता है।"
                    if is_hi
                    else f"Strong House Support: {sav_val} SAV bindus (>28 threshold) ensures tangible outcomes."
                )
            elif sav_val <= 23:
                score -= 0.8
                cross_factors.append(
                    f"न्यून अष्टकवर्ग बिंदु ({sav_val}): भाग्य के बजाय निरंतर परिश्रम आवश्यक।"
                    if is_hi
                    else f"Low SAV Support ({sav_val} bindus): requires persistent effort rather than luck alone."
                )

            if benefic_support_count > malefic_pressure_count:
                score += 1.0
                cross_factors.append(
                    "शुभ ग्रहों (गुरु/शुक्र/बुध/चन्द्र) की युति/दृष्टि से पूर्ण संरक्षण।"
                    if is_hi
                    else "Protected by Benefic Conjunction/Aspect (Jupiter/Venus/Mercury/Moon influence stabilizes results)."
                )
            elif malefic_pressure_count > benefic_support_count and malefic_pressure_count >= 2:
                score -= 1.1
                cross_factors.append(
                    "एकाधिक पापी ग्रहों की युति/दृष्टि: आवर्ती अवरोध हेतु नियमित उपाय लाभकारी।"
                    if is_hi
                    else "Under multiple Malefic Aspects/Conjunctions: causes recurring friction requiring disciplined remedies."
                )

            # Active Dasha trigger check
            dasha_hits: list[str] = []
            if is_hi:
                if cur_active.mahadasha == pname:
                    dasha_hits.append(f"वर्तमान महादशा स्वामी ({cur_active.mahadasha_end} तक)")
                if cur_active.antardasha == pname:
                    dasha_hits.append(f"वर्तमान अंतर्दशा स्वामी ({cur_active.antardasha_end} तक)")
                if cur_active.pratyantardasha == pname:
                    dasha_hits.append(f"वर्तमान प्रत्यंतर स्वामी ({cur_active.pratyantardasha_end} तक)")
                if cur_yogini and cur_yogini.planet_lord == pname:
                    dasha_hits.append(f"सक्रिय योगिनी ({hi_yogini(cur_yogini.yogini)})")

                if dasha_hits:
                    dasha_activation = "अभी प्रत्यक्ष फल दे रहा है — " + " | ".join(dasha_hits)
                else:
                    next_md = next((m for m in raw.vimshottari_dasha.mahadashas if m.planet == pname), None)
                    dasha_activation = (
                        f"जन्मजात फल — {pname_disp} महादशा ({next_md.start_date} से {next_md.end_date}) एवं अंतर्दशा में पूर्ण सक्रिय होगा।"
                        if next_md
                        else "अपनी अंतर्दशा एवं प्रत्यंतर दशा में सक्रिय होता है।"
                    )

                live_transit_str = (
                    f"वर्तमान गोचर: {hi_sign(tr.transit_sign)} {tr.formatted_degree} ({'वक्री' if tr.is_vakri else 'मार्गी'}), "
                    f"लग्न से {tr.house_from_lagna}वां / चन्द्र से {tr.house_from_moon}वां भाव — {tr.transit_effect}।"
                )
            else:
                if cur_active.mahadasha == pname:
                    dasha_hits.append(f"CURRENT MAHADASHA LORD (until {cur_active.mahadasha_end})")
                if cur_active.antardasha == pname:
                    dasha_hits.append(f"CURRENT ANTARDASHA LORD (until {cur_active.antardasha_end})")
                if cur_active.pratyantardasha == pname:
                    dasha_hits.append(f"CURRENT PRATYANTAR LORD (until {cur_active.pratyantardasha_end})")
                if cur_yogini and cur_yogini.planet_lord == pname:
                    dasha_hits.append(f"ACTIVE YOGINI RULER ({cur_yogini.yogini})")

                if dasha_hits:
                    dasha_activation = "DELIVERING RESULTS RIGHT NOW — " + " | ".join(dasha_hits)
                else:
                    next_md = next((m for m in raw.vimshottari_dasha.mahadashas if m.planet == pname), None)
                    dasha_activation = (
                        f"Latent Natal Promise — activates at peak force during {pname} Mahadasha ({next_md.start_date} to {next_md.end_date}) & its Antardashas."
                        if next_md
                        else "Activates during its Antardashas & Pratyantars."
                    )

                live_transit_str = (
                    f"Currently transiting {tr.transit_sign} {tr.formatted_degree} ({'Vakri' if tr.is_vakri else 'Direct'}), "
                    f"H{tr.house_from_lagna} from Lagna / H{tr.house_from_moon} from Moon — {tr.transit_effect}."
                )

            # Classify net verdict cleanly
            if score >= 3.0:
                net_verdict = "Strong Positive"
            elif score >= 0.8:
                net_verdict = "Positive"
            elif score >= -1.2:
                net_verdict = "Mixed (Conditioned)"
            else:
                net_verdict = "Challenging"

            verdict_hi_lbl = NET_VERDICT_HI[net_verdict]

            # Direct Positives & Direct Negatives (no hedging!)
            if is_hi:
                pos_base, neg_base = DIRECT_HOUSE_RESULTS_HI[pname][pos.whole_sign_house]
                positive_results = [pos_base]
                negative_results = [neg_base]

                if net_verdict in ("Strong Positive", "Positive"):
                    positive_results.append(
                        f"चूंकि {pname_disp} को कुण्डली में {verdict_hi_lbl} बल ({av_str}) प्राप्त है, दशा या गोचर आते ही इसके शुभ परिणाम निश्चित रूप से घटित होते हैं।"
                    )
                else:
                    negative_results.append(
                        f"प्रतिकूल/मिश्रित योगों ({verdict_hi_lbl}; {shadbala_str}) के कारण {pname_disp} से जुड़े निर्णयों में जोखिम से बचें और नियमित उपाय करें।"
                    )

                if pos.is_retrograde and pname in SEVEN_PLANETS:
                    positive_results.append(
                        f"वक्री बल के कारण भाव {pos.whole_sign_house} के अधूरे कर्म पूर्ण होकर प्रारंभिक परीक्षा के बाद स्थायी सफलता प्राप्त होती है।"
                    )
                    negative_results.append(
                        f"भाव {pos.whole_sign_house} ({sign_disp}) के परिणामों में अंतिम सफलता से पहले पुनरावृत्ति या विलंब संभव है।"
                    )

                if conj:
                    positive_results.append(
                        f"भाव {pos.whole_sign_house} में {hi_planet_list(conj)} के साथ युति उन भावों के फल को सीधे आपके कर्म से जोड़ती है।"
                    )

                if dasha_hits:
                    positive_results.append(
                        f"वर्तमान दशा ({hi_planet(cur_active.mahadasha)}-{hi_planet(cur_active.antardasha)}) में यह ग्रह दैनिक घटनाओं को प्रत्यक्ष प्रभावित कर रहा है।"
                    )
            else:
                pos_base, neg_base = DIRECT_HOUSE_RESULTS[pname][pos.whole_sign_house]
                positive_results = [pos_base]
                negative_results = [neg_base]

                if net_verdict in ("Strong Positive", "Positive"):
                    positive_results.append(
                        f"Because {pname} holds {net_verdict} strength ({av_str}) without overwhelming affliction, its positive promise manifests reliably once triggered by Dasha or Gochar."
                    )
                else:
                    negative_results.append(
                        f"Because cross-check factors weigh against full ease ({net_verdict}; {shadbala_str}), avoid impulsive risks in {pname}'s domains and apply the remedy consistently."
                    )

                if pos.is_retrograde and pname in SEVEN_PLANETS:
                    positive_results.append(
                        f"Vakri strength ensures you revisit and master unfinished karma related to House {pos.whole_sign_house}, achieving durable strength after an initial test."
                    )
                    negative_results.append(
                        f"Expect delays, rework, or unconventional detours before final fruition in House {pos.whole_sign_house} ({pos.sign_name})."
                    )

                if conj:
                    positive_results.append(f"Conjunction with {', '.join(conj)} in House {pos.whole_sign_house} fuses those house lordships directly into your actions.")

                if dasha_hits:
                    positive_results.append(f"Right now ({cur_active.mahadasha}-{cur_active.antardasha}), this planet actively shapes daily events.")

            # BPHS citations matched for this planet from PostgreSQL dossier
            bphs_cites: list[str] = []
            if dossier is not None:
                all_rules = (
                    dossier.bhava_lord_effects
                    + dossier.house_by_house_effects
                    + dossier.planetary_avasthas
                    + dossier.lagna_and_functional_nature
                    + dossier.active_yogas_and_doshas
                )
                for rule in all_rules:
                    hay = f"{rule.title} {rule.match_reason}".lower()
                    if pname.lower() in hay or pname_disp in hay:
                        snippet = rule.shloka_text if len(rule.shloka_text) <= 220 else (rule.shloka_text[:217].rsplit(" ", 1)[0] + "...")
                        title_str = rule.title if is_hi else rule.title
                        bphs_cites.append(
                            f"बृहत् पाराशर होरा शास्त्र अध्याय {rule.chapter_number} ({rule.shloka_range}): {localize_text_terms_hi(title_str)} — {snippet}"
                            if is_hi
                            else f"BPHS Ch.{rule.chapter_number} ({rule.shloka_range}): {title_str} — {snippet}"
                        )
                    if len(bphs_cites) >= 3:
                        break

            # Actionable Remedy
            if is_hi:
                if net_verdict == "Strong Positive":
                    remedy_action = f"{pname_disp} (चलित भाव {pos.bhava_chalit_house}) आपके लिए अत्यंत सहायक स्तंभ है; इसके नैतिक कर्तव्यों का पालन कर शुभ फल बढ़ाएं।"
                elif pname == "Saturn":
                    remedy_action = "वरिष्ठों व श्रमिकों का सम्मान करें, शनिवार को सरसों/तिल के तेल का दीपक जलाएं और धैर्यपूर्ण निरंतरता रखें।"
                elif pname == "Rahu":
                    remedy_action = "सट्टे व शॉर्टकट से बचें, 'ॐ रां राहवे नमः' का जप करें, शिव/दुर्गा उपासना करें और अनुबंधों की जांच करें।"
                elif pname == "Ketu":
                    remedy_action = "भगवान गणेश की पूजा करें, नियमित ध्यान साधना करें और पितृ कर्तव्यों का सम्मान करें।"
                elif pname == "Mars":
                    remedy_action = "मंगलवार को हनुमान चालीसा का पाठ करें और शारीरिक ऊर्जा को व्यायाम व शांत वाणी में लगाएं।"
                else:
                    remedy_action = f"{pname_disp} के वार को वैदिक मंत्र का जप करें तथा भाव {pos.whole_sign_house} के शुभ गुणों का आदर करें।"

                headline = (
                    f"{pname_disp} भाव {pos.whole_sign_house} ({sign_disp})"
                    + (" [वक्री]" if pos.is_retrograde else " [मार्गी]")
                    + (f" → चलित भाव {pos.bhava_chalit_house}" if pos.bhava_chalit_house != pos.whole_sign_house else "")
                    + f" — {verdict_hi_lbl}"
                )
            else:
                if net_verdict == "Strong Positive":
                    remedy_action = f"Strengthen {pname} constructively by honoring its ethical duties (Chalit H{pos.bhava_chalit_house})—already a pillar of chart support."
                elif pname == "Saturn":
                    remedy_action = "Serve elders & workers fairly, light a Saturday sesame oil diya, and maintain unhurried consistency."
                elif pname == "Rahu":
                    remedy_action = "Avoid speculative shortcuts, chant 'Om Ram Rahave Namah' cleanly, worship Lord Shiva/Durga, and verify all contracts twice."
                elif pname == "Ketu":
                    remedy_action = "Worship Lord Ganesha, practice daily meditation, and honor ancestral commitments."
                elif pname == "Mars":
                    remedy_action = "Recite Hanuman Chalisa on Tuesdays and channel physical energy into structured fitness and cool-headed speech."
                else:
                    remedy_action = f"Recite {pname}'s Vedic mantra cleanly on its weekday and respect benefics aspecting House {pos.whole_sign_house}."

                headline = (
                    f"{pname} in House {pos.whole_sign_house} ({pos.sign_name})"
                    + (" [Vakri]" if pos.is_retrograde else " [Direct]")
                    + (f" → Chalit H{pos.bhava_chalit_house}" if pos.bhava_chalit_house != pos.whole_sign_house else "")
                    + f" — {net_verdict}"
                )

            if net_verdict == "Strong Positive":
                strong_positives.append(
                    f"{pname_disp} (भाव {pos.whole_sign_house}, {sign_disp}): {pos_base}"
                    if is_hi
                    else f"{pname} (H{pos.whole_sign_house}, {pos.sign_name}): {pos_base}"
                )
            elif net_verdict == "Challenging":
                critical_cautions.append(
                    f"{pname_disp} (भाव {pos.whole_sign_house}, {sign_disp}): {neg_base}"
                    if is_hi
                    else f"{pname} (H{pos.whole_sign_house}, {pos.sign_name}): {neg_base}"
                )

            verdicts.append(
                DirectPlanetVerdict(
                    planet=pname,
                    headline=headline,
                    net_verdict=net_verdict,  # type: ignore[arg-type]
                    house_d1=pos.whole_sign_house,
                    house_chalit=pos.bhava_chalit_house,
                    sign_name=pos.sign_name,
                    navamsa_sign=pos.navamsa_sign_name,
                    functional_role=func_role,
                    is_vakri=pos.is_retrograde,
                    is_combust=pos.is_combust,
                    avastha_summary=avastha_str,
                    shadbala_status=shadbala_str,
                    ashtakvarga_summary=av_str,
                    conjunctions=conj,
                    incoming_aspects=incoming or (["कोई बाहरी ग्रह दृष्टि नहीं"] if is_hi else ["No external planetary aspect"]),
                    outgoing_aspects=outgoing,
                    dasha_activation=dasha_activation,
                    live_transit_summary=live_transit_str,
                    cross_check_factors=cross_factors,
                    positive_results=positive_results,
                    negative_results=negative_results,
                    remedy_action=remedy_action,
                    bphs_citations=bphs_cites,
                )
            )

        # Overall Executive Verdict
        pos_count = sum(1 for v in verdicts if v.net_verdict in ("Strong Positive", "Positive"))
        chal_count = sum(1 for v in verdicts if v.net_verdict == "Challenging")
        md_verdict = next((v for v in verdicts if v.planet == cur_active.mahadasha), verdicts[0])
        ad_verdict = next((v for v in verdicts if v.planet == cur_active.antardasha), verdicts[0])

        if is_hi:
            lagna_lord = RASHI_LORDS[raw.ascendant.sign_index]
            lagna_lord_pos = raw.planets[lagna_lord]
            moon_p = raw.planets["Moon"]
            pillars = hi_planet_list(lagna_profile.yogakarakas + lagna_profile.functional_benefics) if lagna_profile else "लग्नेश"
            exec_verdict = (
                f"{hi_sign(raw.ascendant.sign_name)} लग्न ({raw.ascendant.formatted_degree}) एवं {hi_sign(moon_p.sign_name)} राशि "
                f"({hi_nakshatra(moon_p.nakshatra.name)} पद {moon_p.nakshatra.pada}) के लिए 9 में से {pos_count} ग्रह शुद्ध शुभ/प्रबल शुभ परिणाम दे रहे हैं, "
                f"जबकि {chal_count} ग्रहों में अनुशासन व उपाय अपेक्षित हैं। वर्तमान में आपकी विंशोत्तरी {hi_planet(cur_active.mahadasha)}-{hi_planet(cur_active.antardasha)} दशा "
                f"{NET_VERDICT_HI[md_verdict.net_verdict]} ({hi_planet(cur_active.mahadasha)}, भाव {md_verdict.house_d1}) एवं "
                f"{NET_VERDICT_HI[ad_verdict.net_verdict]} ({hi_planet(cur_active.antardasha)}, भाव {ad_verdict.house_d1}) के फलों को सक्रिय कर रही है।"
            )
            backbone = [
                f"लग्न (Ascendant): {hi_sign(raw.ascendant.sign_name)} ({raw.ascendant.formatted_degree}), लग्नेश {hi_planet(lagna_lord)} भाव {lagna_lord_pos.whole_sign_house} ({hi_sign(lagna_lord_pos.sign_name)}) में स्थित।",
                f"चन्द्र राशि: {hi_sign(moon_p.sign_name)} {moon_p.formatted_degree}, नक्षत्र {hi_nakshatra(moon_p.nakshatra.name)} (चरण {moon_p.nakshatra.pada})।",
                f"कारक स्तंभ (योगकारक / शुभ ग्रह): {pillars}।",
                f"अक्षांश / देशांतर: {raw.latitude:.4f}, {raw.longitude:.4f} (UTC {raw.timezone_offset:+.2f}h) • लाहिड़ी अयनांश {raw.ayanamsa_value:.4f}°।",
            ]
            dasha_trigger_verdict = (
                f"वर्तमान सक्रिय दशा: {hi_planet(cur_active.mahadasha)} महादशा ({cur_active.mahadasha_end} तक) "
                f"→ {hi_planet(cur_active.antardasha)} अंतर्दशा ({cur_active.antardasha_end} तक) "
                f"→ {hi_planet(cur_active.pratyantardasha)} प्रत्यंतर ({cur_active.pratyantardasha_end} तक)। "
                f"{hi_planet(cur_active.mahadasha)} का मुख्य फल: {md_verdict.positive_results[0]} सावधानी: {ad_verdict.negative_results[0]}"
            )
            if not strong_positives:
                strong_positives = [f"{hi_planet(v.planet)} (भाव {v.house_d1}): {v.positive_results[0]}" for v in verdicts if v.net_verdict == "Positive"][:4]
            if not critical_cautions:
                critical_cautions = [f"{hi_planet(v.planet)} (भाव {v.house_d1}): {v.negative_results[0]}" for v in verdicts if v.net_verdict == "Mixed (Conditioned)"][:3]
        else:
            exec_verdict = (
                f"For {raw.ascendant.sign_name} Lagna ({raw.ascendant.formatted_degree}) with Moon in {raw.planets['Moon'].sign_name} "
                f"({raw.planets['Moon'].nakshatra.name}-{raw.planets['Moon'].nakshatra.pada}), {pos_count} of 9 planets deliver net Positive/Strong Positive results, "
                f"while {chal_count} require active remedial discipline. Right now, your Vimshottari {cur_active.mahadasha}-{cur_active.antardasha} period "
                f"activates {md_verdict.net_verdict} ({cur_active.mahadasha} in H{md_verdict.house_d1}) alongside {ad_verdict.net_verdict} ({cur_active.antardasha} in H{ad_verdict.house_d1})."
            )

            backbone = [
                f"Ascendant (Lagna): {raw.ascendant.sign_name} ({raw.ascendant.formatted_degree}), Lord {RASHI_LORDS[raw.ascendant.sign_index]} placed in H{raw.planets[RASHI_LORDS[raw.ascendant.sign_index]].whole_sign_house} ({raw.planets[RASHI_LORDS[raw.ascendant.sign_index]].sign_name}).",
                f"Moon Sign (Rashi): {raw.planets['Moon'].sign_name} {raw.planets['Moon'].formatted_degree} in {raw.planets['Moon'].nakshatra.name} Pada {raw.planets['Moon'].nakshatra.pada}.",
                f"Functional Pillars (Yogakaraka/Benefics): {', '.join(lagna_profile.yogakarakas + lagna_profile.functional_benefics) if lagna_profile else 'Lagna Lords'}.",
                f"Lat / Lon Anchor: {raw.latitude:.4f}, {raw.longitude:.4f} (TZ {raw.timezone_offset:+.2f}h) • Lahiri Ayanamsa {raw.ayanamsa_value:.4f}°.",
            ]

            dasha_trigger_verdict = (
                f"ACTIVE NOW: {cur_active.mahadasha} Mahadasha (ending {cur_active.mahadasha_end}) "
                f"→ {cur_active.antardasha} Antardasha (ending {cur_active.antardasha_end}) "
                f"→ {cur_active.pratyantardasha} Pratyantar (ending {cur_active.pratyantardasha_end}). "
                f"{cur_active.mahadasha} brings: {md_verdict.positive_results[0]} Watch against: {ad_verdict.negative_results[0]}"
            )

            if not strong_positives:
                strong_positives = [f"{v.planet} (H{v.house_d1}): {v.positive_results[0]}" for v in verdicts if v.net_verdict == "Positive"][:4]
            if not critical_cautions:
                critical_cautions = [f"{v.planet} (H{v.house_d1}): {v.negative_results[0]}" for v in verdicts if v.net_verdict == "Mixed (Conditioned)"][:3]

        return DirectResultsReport(
            evaluated_at_utc=datetime.now(timezone.utc).isoformat(),
            executive_verdict=exec_verdict,
            lagna_and_chart_backbone=backbone,
            current_dasha_trigger_verdict=dasha_trigger_verdict,
            live_transits=live_transits,
            planet_verdicts=verdicts,
            top_guaranteed_strengths=strong_positives[:5],
            top_critical_cautions=critical_cautions[:5],
        )
