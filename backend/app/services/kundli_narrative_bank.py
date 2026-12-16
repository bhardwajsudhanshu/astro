"""Classical Vedic Jyotish Narrative & Remedy Bank (Zero Runtime LLM Cost)."""

from __future__ import annotations

from typing import Final

from app.schemas import BPHSMatchedDossier, RawKundliData

# ---------------------------------------------------------------------------
# 1. Complete 12-Sign Ascendant (Lagna) Reports
# ---------------------------------------------------------------------------

ASCENDANT_REPORTS: Final[dict[int, dict[str, object]]] = {
    1: {
        "sign": "Aries", "lord": "Mars", "symbol": "The Ram",
        "characteristics": "Fiery, Movable (Chara), East", "lucky_gems": "Red Coral, Yellow Sapphire",
        "day_of_fast": "Tuesday",
        "sloka": "Lagne Meshe mahavirah krodhi tejasvi sattvikah | Bhogavan buddhimanshchaiva dhanadhanya-samanvitah ||",
        "paragraphs": [
            "Aries rising bestows pioneering initiative, natural courage, and an instinct to take charge when action is required. Ruled by Mars, your vitality is high and your temperament leans toward directness, honesty, and rapid decision-making.",
            "You thrive when pioneering new projects, leading teams, or tackling visible challenges. Patience is your primary spiritual discipline: learning to temper impulsiveness turns your fierce drive into enduring leadership.",
        ],
        "spiritual_lesson": "Channel impatient fire into steady, compassionate leadership.",
        "positive_traits": ["Courageous", "Pioneering", "Energetic", "Candid"],
        "negative_traits": ["Impulsive", "Impatient", "Headstrong", "Quick-tempered"],
    },
    2: {
        "sign": "Taurus", "lord": "Venus", "symbol": "The Bull",
        "characteristics": "Earthy, Fixed (Sthira), South", "lucky_gems": "Diamond, Emerald",
        "day_of_fast": "Friday",
        "sloka": "Vrishalagne sthiramatih kshami bhogi priyamvadah | Vidyavan arthavan shantah kala-kushala-buddhiman ||",
        "paragraphs": [
            "Taurus rising grants grounded steadiness, aesthetic refinement, loyalty, and strong material common sense. Governed by Venus, you value lasting security, comfort, harmonious surroundings, and trustworthy relationships.",
            "Once your mind is set on a goal, few obstacles can deflect you. Guard against excessive stubbornness or attachment to routine; embracing measured adaptability accelerates prosperity and emotional peace.",
        ],
        "spiritual_lesson": "Practice graceful non-attachment while building lasting value.",
        "positive_traits": ["Steadfast", "Artistic", "Practical", "Reliable"],
        "negative_traits": ["Stubborn", "Possessive", "Slow to adapt", "Indulgent"],
    },
    3: {
        "sign": "Gemini", "lord": "Mercury", "symbol": "The Twins",
        "characteristics": "Airy, Dual (Dwiswabhava), West", "lucky_gems": "Emerald, Diamond",
        "day_of_fast": "Wednesday",
        "sloka": "Mithune budhisamyuktah chaturah priyabhashakah | Shastrajno gitavadyeshu nipunah sukhabhaginah ||",
        "paragraphs": [
            "Gemini Ascendant awakens swift intellect, verbal fluency, curiosity, and multi-disciplinary adaptability. Under Mercury's rulership, you learn quickly, connect ideas across domains, and engage people with wit and charm.",
            "Because dual signs pull attention toward multiple interests at once, sustained depth is your key to mastery. Anchoring scattered curiosity into structured execution brings distinction in communication, commerce, technology, and advisory work.",
        ],
        "spiritual_lesson": "Cultivate deep focus amidst abundant mental versatility.",
        "positive_traits": ["Eloquent", "Curious", "Witty", "Adaptable"],
        "negative_traits": ["Restless", "Inconsistent", "Over-analytical", "Dual-minded"],
    },
    4: {
        "sign": "Cancer", "lord": "Moon", "symbol": "The Crab",
        "characteristics": "Watery, Movable (Chara), North", "lucky_gems": "Pearl, Yellow Sapphire",
        "day_of_fast": "Monday",
        "sloka": "Karkate lagna-samjate komalah satyavadikah | Bandhu-priyah dhanadhyashcha jalakarya-ratah sada ||",
        "paragraphs": [
            "Cancer rising imparts emotional intelligence, protective warmth, intuitive depth, and strong devotion to home and heritage. Ruled by the waxing and waning Moon, your receptivity makes you keenly attuned to atmosphere and unspoken feelings.",
            "You possess strong tenacity underneath a gentle exterior and remember both kindnesses and slights deeply. Protecting your emotional boundaries while nurturing constructive creative or public goals brings steady fulfillment.",
        ],
        "spiritual_lesson": "Balance tender empathy with emotional detachment and inner steadiness.",
        "positive_traits": ["Intuitive", "Nurturing", "Protective", "Tenacious"],
        "negative_traits": ["Moody", "Over-sensitive", "Clinging", "Worry-prone"],
    },
    5: {
        "sign": "Leo", "lord": "Sun", "symbol": "The Lion",
        "characteristics": "Fiery, Fixed (Sthira), East", "lucky_gems": "Ruby, Red Coral",
        "day_of_fast": "Sunday",
        "sloka": "Simhe rajasvabhavashcha gambhirah tejaso nidhih | Pratapi shatruhanta cha dharmatma lokapujitah ||",
        "paragraphs": [
            "Leo Ascendant confers royal dignity, generosity of spirit, self-respect, and natural executive presence. Ruled by the Sun, you carry an innate sense of honor and prefer leading from the front rather than operating in shadows.",
            "Your warm heart inspires loyalty in those around you when pride is balanced by humility. Expressing creativity, mentorship, and dignified authority brings recognition throughout life.",
        ],
        "spiritual_lesson": "Replace ego pride with luminous, generous service.",
        "positive_traits": ["Dignified", "Generous", "Commanding", "Warm-hearted"],
        "negative_traits": ["Proud", "Fixed-minded", "Validation-seeking", "Dominating"],
    },
    6: {
        "sign": "Virgo", "lord": "Mercury", "symbol": "The Maiden",
        "characteristics": "Earthy, Dual (Dwiswabhava), South", "lucky_gems": "Emerald, Blue Sapphire",
        "day_of_fast": "Wednesday",
        "sloka": "Kanyalagne vichakshana shilpavidya-visharadah | Satya-shauchadiguna-yukta dharmakarya-parayanah ||",
        "paragraphs": [
            "Virgo rising produces analytical precision, discernment, conscientious craftsmanship, and service-oriented intelligence. Ruled by Mercury in an Earth sign, you notice details others overlook and excel at organizing complex systems.",
            "Your high standards bring steady excellence in finance, medicine, law, engineering, and research. Guard against chronic self-criticism or over-worrying about imperfections outside your control.",
        ],
        "spiritual_lesson": "Blend discerning precision with self-acceptance and trust.",
        "positive_traits": ["Analytical", "Methodical", "Diligent", "Articulate"],
        "negative_traits": ["Perfectionistic", "Critical", "Anxious", "Skeptical"],
    },
    7: {
        "sign": "Libra", "lord": "Venus", "symbol": "The Scales",
        "characteristics": "Airy, Movable (Chara), West", "lucky_gems": "Diamond, Blue Sapphire",
        "day_of_fast": "Friday",
        "sloka": "Tulalagne cha dharmishthah nyayavadi priyamvadah | Vanijya-kushalo nityam sundaro bhogabhaginah ||",
        "paragraphs": [
            "Libra Ascendant confers diplomacy, grace, fairness, and an instinctive search for harmony in partnerships and society. Governed by Venus, you appreciate symmetry, culture, refined dialogue, and cooperative achievement.",
            "Because you carefully weigh every side of a question, decisiveness can occasionally be delayed. Trusting your core principles while remaining courteous establishes enduring alliances and commercial success.",
        ],
        "spiritual_lesson": "Choose clear personal conviction over endless people-pleasing.",
        "positive_traits": ["Diplomatic", "Fair-minded", "Charming", "Strategic"],
        "negative_traits": ["Indecisive", "Avoidant", "Image-conscious", "Hesitant"],
    },
    8: {
        "sign": "Scorpio", "lord": "Mars", "symbol": "The Scorpion",
        "characteristics": "Watery, Fixed (Sthira), North", "lucky_gems": "Red Coral, Pearl",
        "day_of_fast": "Tuesday",
        "sloka": "Vrischike gudha-chittashcha gambhirah satyavikramah | Rahasya-jnanasampannah dhridhachittah pratapavan ||",
        "paragraphs": [
            "Scorpio rising gives penetrating insight, emotional intensity, resilience under pressure, and quiet strategic strength. Ruled by Mars, your inner willpower helps you regenerate after major life transitions and uncover hidden truths.",
            "You dislike superficiality and guard your privacy carefully. Channeling deep emotional intensity into research, transformation, healing, or disciplined enterprise rather than resentment unlocks remarkable power.",
        ],
        "spiritual_lesson": "Transmute secrecy and intensity into fearless regeneration.",
        "positive_traits": ["Perceptive", "Resilient", "Passionate", "Investigative"],
        "negative_traits": ["Secretive", "Unforgiving", "Intense", "Suspicious"],
    },
    9: {
        "sign": "Sagittarius", "lord": "Jupiter", "symbol": "The Archer",
        "characteristics": "Fiery, Mutable (Dwiswabhava), East", "lucky_gems": "Yellow Sapphire, Ruby",
        "day_of_fast": "Thursday",
        "sloka": "Deham rupam cha jnanam cha varnam chaiva balabalam | Sukham duhkham svabhavam cha lagnabhavan nirikshayet ||",
        "paragraphs": [
            "People with Sagittarius rising tend to be idealistic, aspiring, enthusiastic, philosophical, and deeply drawn toward higher knowledge, travel, and expansive horizons. Ruled by Jupiter (Brihaspati), you carry an innate moral compass and contagious optimism.",
            "Sagittarius symbolizes the archer aiming for truth above everyday minutiae. You prefer working with the big picture, speaking frankly and directly, and continually learning. Learning patience with fine details and follow-through elevates great vision into lasting achievement.",
        ],
        "spiritual_lesson": "Practice restraint, disciplined follow-through, and steady presence.",
        "positive_traits": ["Dynamic", "Jovial", "Humane", "Philosophical"],
        "negative_traits": ["Restless", "Blunt", "Over-optimistic", "Detail-averse"],
    },
    10: {
        "sign": "Capricorn", "lord": "Saturn", "symbol": "The Crocodile / Goat",
        "characteristics": "Earthy, Movable (Chara), South", "lucky_gems": "Blue Sapphire, Emerald",
        "day_of_fast": "Saturday",
        "sloka": "Makaralagne karmashilah dhirashcha vyavaharavit | Shramena labhate lakshmim uttarardhe sukhanvitah ||",
        "paragraphs": [
            "Capricorn rising bestows quiet endurance, organizational mastery, pragmatism, and a strong sense of duty. Ruled by Saturn, you respect earned authority and steadily build foundations that grow stronger with age.",
            "Early responsibilities mature you quickly, sometimes making you appear reserved. Balancing tireless ambition with warmth, rest, and emotional openness brings profound respect and late-life abundance.",
        ],
        "spiritual_lesson": "Pair disciplined ambition with warmth and joy in the present moment.",
        "positive_traits": ["Disciplined", "Enduring", "Pragmatic", "Trustworthy"],
        "negative_traits": ["Over-serious", "Pessimistic", "Guarded", "Workaholic"],
    },
    11: {
        "sign": "Aquarius", "lord": "Saturn", "symbol": "The Water-Bearer",
        "characteristics": "Airy, Fixed (Sthira), West", "lucky_gems": "Blue Sapphire, Diamond",
        "day_of_fast": "Saturday",
        "sloka": "Kumbhalagne paropakari chintashilah gunanvitah | Lokasangraha-kartacha jnanavan shantimanavah ||",
        "paragraphs": [
            "Aquarius rising awakens humanitarian idealism, original thinking, independent judgment, and systemic vision. Under Saturn's airy rulership, you look beyond narrow convention to serve broader social or intellectual principles.",
            "You value friendship and equality while preserving inward detachment. Grounding visionary ideas in practical discipline enables lasting innovation and respected community influence.",
        ],
        "spiritual_lesson": "Bridge detached idealism with intimate human connection.",
        "positive_traits": ["Visionary", "Humanitarian", "Independent", "Objective"],
        "negative_traits": ["Aloof", "Obstinate", "Unpredictable", "Detached"],
    },
    12: {
        "sign": "Pisces", "lord": "Jupiter", "symbol": "The Two Fishes",
        "characteristics": "Watery, Dual (Dwiswabhava), North", "lucky_gems": "Yellow Sapphire, Red Coral",
        "day_of_fast": "Thursday",
        "sloka": "Minalagne dayayuktah dharmikah satyavadinah | Kalajnani shantachittah mokshamarga-parayanah ||",
        "paragraphs": [
            "Pisces rising brings deep compassion, artistic imagination, spiritual receptivity, and gentle wisdom. Ruled by Jupiter in a Water sign, you sense universal unity and often act as an intuitive advisor or healer for others.",
            "Because you absorb subtle environments effortlessly, clear boundaries and practical daily routines protect your energy. Combining empathy with structured action leads to serene material and spiritual fulfillment.",
        ],
        "spiritual_lesson": "Anchor boundless compassion within healthy worldly boundaries.",
        "positive_traits": ["Compassionate", "Imaginative", "Wise", "Accommodating"],
        "negative_traits": ["Over-idealistic", "Escapist", "Indecisive", "Impressionable"],
    },
}


# ---------------------------------------------------------------------------
# 2. Planetary Karakas, Mantras & Sign/House Interpretations (Deterministic)
# ---------------------------------------------------------------------------

PLANET_META: Final[dict[str, dict[str, str]]] = {
    "Sun": {
        "sanskrit": "Surya",
        "karaka": "Sun is said to be the significator (Karaka) of soul (Atma), vitality, father, authority, honor, prestige, leadership, courage, and personal power.",
        "mantra": "|| Om Hram Hreem Hraum Sah Suryaya Namah ||",
    },
    "Moon": {
        "sanskrit": "Chandra",
        "karaka": "Moon governs mind (Manas), emotions, mother, peace of mind, receptivity, public connection, fluids, and intuitive memory.",
        "mantra": "|| Om Aing Kling Somay Namah ||",
    },
    "Mars": {
        "sanskrit": "Mangal",
        "karaka": "Mars represents physical courage, initiative, younger siblings, landed property, technical skill, decisiveness, and protective action.",
        "mantra": "|| Om Hung Shring Bhaumay Namah ||",
    },
    "Mercury": {
        "sanskrit": "Budha",
        "karaka": "Mercury signifies intellect, analytical speech, commerce, writing, learning, adaptability, maternal relatives, and discrimination.",
        "mantra": "|| Om Aing Shring Shring Budhay Namah ||",
    },
    "Jupiter": {
        "sanskrit": "Guru / Brihaspati",
        "karaka": "Jupiter is the supreme Karaka of wisdom, dharma, wealth, children, teachers, higher learning, moral judgment, and enduring good fortune.",
        "mantra": "|| Om Hram Hreem Hraum Sah Brihaspataye Namah ||",
    },
    "Venus": {
        "sanskrit": "Shukra",
        "karaka": "Venus signifies love, marriage, artistic refinement, vehicles, comforts, prosperity, diplomacy, and sensory harmony.",
        "mantra": "|| Om Hring Shring Shukray Namah ||",
    },
    "Saturn": {
        "sanskrit": "Shani",
        "karaka": "Saturn governs discipline, endurance, karma, service, longevity, justice, real estate, perseverance, and late-blooming stability.",
        "mantra": "|| Om Aing Hring Shring Shanaishcharay Namah ||",
    },
    "Rahu": {
        "sanskrit": "Rahu",
        "karaka": "Rahu represents worldly ambition, unconventional breakthroughs, foreign connections, research, technological innovation, and karmic amplification.",
        "mantra": "|| Om Aing Hring Rahave Namah ||",
    },
    "Ketu": {
        "sanskrit": "Ketu",
        "karaka": "Ketu signifies moksha, spiritual insight, detachment, subtle intuition, ancestral wisdom, sharp specialization, and inward liberation.",
        "mantra": "|| Om Hring Aing Ketave Namah ||",
    },
}

HOUSE_DOMAINS: Final[dict[int, tuple[str, str, str]]] = {
    1: ("self-expression, physical vitality, personal identity, and independent initiative", "strong visible presence and self-directed growth", "guarding against over-identifying with passing moods or ego tension"),
    2: ("wealth accumulation, family values, voice, and material security", "resource building, persuasive speech, and financial ambition", "practicing measured speech and steady budgeting"),
    3: ("courage, communication, siblings, short journeys, and self-effort", "mental agility, determination, and skill-building", "channeling nervous energy away from sibling or neighbor friction"),
    4: ("home life, mother, inner peace, real estate, and foundational contentment", "domestic responsibility, property interests, and deep emotional roots", "releasing inner restlessness or rigid nostalgia"),
    5: ("intellect, higher creativity, progeny, speculation, and Purva Punya merit", "sharp strategic brilliance, artistic talent, and devoted mentorship", "avoiding impulsive risks or emotional over-dramatization"),
    6: ("service, daily work habits, competitive resilience, and health recovery", "capacity to outwork rivals and overcome practical obstacles", "managing stress, inflammatory habits, or unnecessary litigation"),
    7: ("marriage, business partnerships, public diplomacy, and life alliances", "relationship magnetism, cooperative negotiation, and trade acumen", "avoiding power struggles or unrealistic expectations in partners"),
    8: ("research, longevity, transformation, shared finances, and hidden knowledge", "psychological depth, investigative breakthroughs, and sudden inheritances", "handling secrecy, anxiety, or abrupt transitions calmly"),
    9: ("dharma, luck, higher philosophy, long travel, and fatherly guidance", "fortune through ethical wisdom, mentorship, and broad perspective", "balancing idealism with practical respect for tradition"),
    10: ("career, public authority, reputation, karma, and social distinction", "ambitious leadership, executive focus, and visible professional achievement", "preventing burnout or rigid status fixation"),
    11: ("income gains, influential networks, elder siblings, and fulfilled aspirations", "multi-channel prosperity, supportive alliances, and goal realization", "choosing trustworthy allies over opportunistic acquaintances"),
    12: ("spiritual liberation, foreign lands, solitude, charity, and subconscious depth", "behind-the-scenes mastery, global outreach, and spiritual serenity", "curbing unnecessary expenditure and restless sleep"),
}

SIGN_ELEMENT_TONES: Final[dict[int, tuple[str, str]]] = {
    1: ("Aries, a cardinal fire sign ruled by Mars", "bold, pioneering, direct, and impatient with hesitation"),
    2: ("Taurus, a fixed earth sign ruled by Venus", "patient, sensory, resourceful, and committed to durable results"),
    3: ("Gemini, a dual air sign ruled by Mercury", "versatile, articulate, curious, and intellectually nimble"),
    4: ("Cancer, a movable water sign ruled by the Moon", "empathetic, protective, intuitive, and emotionally responsive"),
    5: ("Leo, a fixed fire sign ruled by the Sun", "proud, creative, warm-hearted, and naturally authoritative"),
    6: ("Virgo, a dual earth sign ruled by Mercury", "analytical, precise, duty-conscious, and focused on improvement"),
    7: ("Libra, a movable air sign ruled by Venus", "balanced, persuasive, relationship-oriented, and aesthetically discerning"),
    8: ("Scorpio, a fixed water sign ruled by Mars", "intense, strategic, perceptive, and capable of deep transformation"),
    9: ("Sagittarius, a dual fire sign ruled by Jupiter", "idealistic, outspoken, freedom-loving, and oriented toward big-picture wisdom"),
    10: ("Capricorn, a movable earth sign ruled by Saturn", "methodical, ambitious, self-disciplined, and steadily patient toward hierarchy"),
    11: ("Aquarius, a fixed air sign ruled by Saturn", "progressive, independent, humanitarian, and inventive in group systems"),
    12: ("Pisces, a dual water sign ruled by Jupiter", "imaginative, compassionate, mystical, and sensitive to subtle currents"),
}

PLANET_HOUSE_QUOTES: Final[dict[str, str]] = {
    "Sun": "Vitality and principled effort steadily elevate your personal dignity and leadership.",
    "Moon": "Emotional clarity comes when intuition is anchored in calm daily rhythm.",
    "Mars": "Disciplined courage transforms restless drive into decisive accomplishment.",
    "Mercury": "Clear speech and focused study turn versatility into durable wisdom.",
    "Jupiter": "Expanding your mind through dharma multiplies fortune across every season.",
    "Venus": "True grace grows where appreciation is paired with loyal devotion.",
    "Saturn": "Patient endurance matures karmic duty into unshakeable long-term reward.",
    "Rahu": "Unconventional vision flourishes best when grounded by ethical clarity.",
    "Ketu": "Inward discernment reveals deeper meaning beyond temporary appearances.",
}


def build_planet_house_profile(planet: str, house: int, house_lords: str, avastha: str, combust: bool) -> tuple[str, list[str]]:
    """Build deterministic multi-paragraph Planet-in-House reading + pull quote."""
    domain, strength_note, caution_note = HOUSE_DOMAINS.get(house, HOUSE_DOMAINS[1])
    karaka = PLANET_META[planet]["karaka"]
    quote = PLANET_HOUSE_QUOTES.get(planet, "Mindful alignment brings steady planetary harmony.")
    comb_txt = (
        f"Because {planet} is currently combust near the Sun, conscious humility and gentle external expression help release its full benefic promise. "
        if combust
        else ""
    )

    p1 = (
        f"With {planet} positioned in House {house}, this planet channels its core energy directly into {domain}. "
        f"Because it rules your {house_lords} house(s), matters of those houses intertwine closely with your {house}th-house experiences, "
        f"creating {strength_note}."
    )
    p2 = (
        f"Operating in the {avastha} Avastha (planetary maturity state), {planet} colors both outward decisions and inner motivation. "
        f"{karaka} "
        f"{comb_txt}"
        f"Consciously {caution_note} ensures that this placement consistently works in your favor."
    )
    return quote, [p1, p2]


def build_planet_sign_profile(planet: str, sign_idx: int, sign_name: str, favorability: str) -> tuple[str, list[str]]:
    """Build deterministic multi-paragraph Planet-in-Sign reading + pull quote."""
    sign_desc, tone = SIGN_ELEMENT_TONES.get(sign_idx, SIGN_ELEMENT_TONES[1])
    p1 = (
        f"{planet} in {sign_desc} expresses itself in a manner that is {tone}. "
        f"In classical Jyotish, this zodiacal placement is assessed as {favorability} within your overall natal chart architecture."
    )
    p2 = (
        f"Professionally and interpersonally, {planet} in {sign_name} encourages you to pair natural instinct with steady refinement. "
        f"When channeled positively, it sharpens creative competence and attracts allies who respect authentic character; "
        f"during challenging transits, cultivating patience and inner equilibrium keeps this energy constructive."
    )
    quote = f"{planet} in {sign_name} highlights a {tone.split(',')[0]} and thoughtful approach to life."
    return quote, [p1, p2]


# ---------------------------------------------------------------------------
# 3. Complete Yogini Dasha Predictions & Remedies (All 8 Mahadashas)
# ---------------------------------------------------------------------------

YOGINI_INTERPRETATIONS: Final[dict[str, dict[str, object]]] = {
    "Mangala": {
        "years": 1, "planet": "Moon",
        "summary": "Mangala Yogini Dasha lasts 1 year and is governed by the Moon. It initiates auspicious beginnings, emotional renewal, peaceful domestic developments, and intuitive clarity.",
        "remedies": ["Offer raw milk or water to a Shiva Linga on Mondays.", "Respect mother and elders; chant 'Om Som Somaya Namah'."],
        "mantra": "Om Mangale Mangala-Dayini Namah",
    },
    "Pingala": {
        "years": 2, "planet": "Sun",
        "summary": "Pingala Yogini Dasha lasts 2 years under the Sun's rulership. It activates ambition, visibility with authorities, and decisive action while asking you to guard against impatience or heat-related fatigue.",
        "remedies": ["Offer water to rising Sun (Surya Arghya) daily.", "Recite Aditya Hridayam Stotra on Sundays."],
        "mantra": "Om Pingale Pitta-Harini Namah",
    },
    "Dhanya": {
        "years": 3, "planet": "Jupiter",
        "summary": "Dhanya Yogini Dasha spans 3 years under Jupiter. True to its name ('abundance'), this phase encourages wealth growth, scholarly recognition, charitable deeds, and family celebrations.",
        "remedies": ["Wear yellow on Thursdays and honor teachers or mentors.", "Donate yellow gram dal or turmeric peacefully."],
        "mantra": "Om Dhanye Dhanya-Karini Namah",
    },
    "Bhramari": {
        "years": 4, "planet": "Mars",
        "summary": "Bhramari Yogini Dasha spans 4 years under Mars. It often brings dynamic travel, career relocations, bold ventures, and tests of composure that build strength through movement.",
        "remedies": ["Recite Hanuman Chalisa on Tuesdays.", "Channel physical energy into regular exercise and avoid hasty disputes."],
        "mantra": "Om Bhramari Bhava-Tarini Namah",
    },
    "Bhadrika": {
        "years": 5, "planet": "Mercury",
        "summary": "Bhadrika is the auspicious 5-year Yogini Dasha ruled by Mercury. During this period you gain a respected standing in social circles, connect with influential allies, encounter celebratory family events, and excel in higher learning, promotions, or skill mastery.",
        "remedies": ["Worship Lord Ganesha on Wednesdays and wear a 4 Mukhi Rudraksha if desired.", "Donate green moong or educational books to students."],
        "mantra": "Om Bhadrike Bhadram Dehi Dehi, Abhadram Duri Kuru Te Namah",
    },
    "Ulka": {
        "years": 6, "planet": "Saturn",
        "summary": "Ulka Yogini Dasha lasts 6 years and is ruled by Saturn. It rewards disciplined perseverance, long-term structural rebuilding, and mature accountability while counseling caution against overwork or speculative risk.",
        "remedies": ["Light a sesame oil diya on Saturday evenings.", "Serve the elderly or underprivileged with humility."],
        "mantra": "Om Ulke Shanti-Pradayini Namah",
    },
    "Siddha": {
        "years": 7, "planet": "Venus",
        "summary": "Siddha Yogini Dasha lasts 7 years under Venus and is celebrated as a fulfilling phase of artistic accomplishment, marital harmony, prosperity, and recognition of past hard work.",
        "remedies": ["Practice gratitude on Fridays and offer white sweets or flowers.", "Maintain ethical balance in luxury and relationships."],
        "mantra": "Om Siddhe Sarva-Siddhi-Prade Namah",
    },
    "Sankata": {
        "years": 8, "planet": "Rahu",
        "summary": "Sankata Yogini Dasha spans 8 years under Rahu. Though it can bring sudden turning points or testing responsibilities, disciplined mindfulness transforms unexpected shifts into breakthroughs and self-mastery.",
        "remedies": ["Chant Durga Saptashati or Hanuman Chalisa regularly.", "Feed birds or donate sesame/blankets on Saturdays."],
        "mantra": "Om Sankate Sankat-Nashini Namah",
    },
}


def build_yogini_subperiod_note(md_yogini: str, ad_yogini: str) -> str:
    """Deterministic sub-period reading for any Yogini MD-AD combination."""
    md_info = YOGINI_INTERPRETATIONS.get(md_yogini, YOGINI_INTERPRETATIONS["Bhadrika"])
    ad_info = YOGINI_INTERPRETATIONS.get(ad_yogini, YOGINI_INTERPRETATIONS["Siddha"])
    return (
        f"During the {md_yogini}-{ad_yogini} sub-period, the foundational theme of {md_yogini} "
        f"(ruled by {md_info['planet']}) blends with the immediate focus of {ad_yogini} "
        f"(ruled by {ad_info['planet']}). "
        + (
            "As both energies harmonize strongly, this window favors steady progress, supportive alliances, skill expansion, and auspicious domestic progress."
            if ad_yogini in ("Mangala", "Dhanya", "Bhadrika", "Siddha")
            else "Maintain patience, clear documentation, and restorative routines so tests refine long-term stability without unnecessary stress."
        )
    )


# ---------------------------------------------------------------------------
# 4. Holistic Life-Area & BPHS Predictive Syntheses (Zero LLM Cost)
# ---------------------------------------------------------------------------


def build_life_area_sections(
    raw: RawKundliData,
    dossier: BPHSMatchedDossier,
) -> dict[str, dict[str, object]]:
    """Build structured multi-paragraph sections for Career, Govt Job, Wealth, Marriage & Health."""
    ext = raw.comprehensive_extras
    asc = raw.ascendant
    sun = raw.planets["Sun"]
    moon = raw.planets["Moon"]
    mars = raw.planets["Mars"]
    merc = raw.planets["Mercury"]
    jup = raw.planets["Jupiter"]
    ven = raw.planets["Venus"]
    sat = raw.planets["Saturn"]

    # Determine 10th sign / lord
    from app.services.vedic_advanced_engine import RASHI_LORDS, RASHI_NAMES

    h10_sign = ((asc.sign_index - 1 + 9) % 12) + 1
    h10_lord = RASHI_LORDS[h10_sign]
    h10_lord_pos = raw.planets[h10_lord]

    h7_sign = ((asc.sign_index - 1 + 6) % 12) + 1
    h7_lord = RASHI_LORDS[h7_sign]
    h7_lord_pos = raw.planets[h7_lord]

    h2_sign = ((asc.sign_index - 1 + 1) % 12) + 1
    h2_lord = RASHI_LORDS[h2_sign]
    h2_lord_pos = raw.planets[h2_lord]

    h11_sign = ((asc.sign_index - 1 + 10) % 12) + 1
    h11_lord = RASHI_LORDS[h11_sign]
    h11_lord_pos = raw.planets[h11_lord]

    sav_10 = ext.ashtakvarga.sarvashtakvarga_totals[h10_sign - 1] if ext else 28
    sav_2 = ext.ashtakvarga.sarvashtakvarga_totals[h2_sign - 1] if ext else 28
    sav_11 = ext.ashtakvarga.sarvashtakvarga_totals[h11_sign - 1] if ext else 28
    sav_7 = ext.ashtakvarga.sarvashtakvarga_totals[h7_sign - 1] if ext else 28

    yoga_names = [y.name for y in raw.yogas if y.is_present] or ["Classical Ascendant Strength"]

    # Government Job / Authority Yoga score
    govt_score = 0
    govt_factors: list[str] = []
    if sun.whole_sign_house in (1, 4, 5, 9, 10, 11) or sun.dignity in ("exalted", "own_sign", "friend"):
        govt_score += 2
        govt_factors.append(f"Surya (Karaka of state/authority) occupies House {sun.whole_sign_house} in {sun.sign_name}.")
    if mars.whole_sign_house in (1, 3, 6, 10, 11):
        govt_score += 1
        govt_factors.append(f"Mars in House {mars.whole_sign_house} adds administrative drive and competitive resilience.")
    if sat.whole_sign_house in (3, 6, 10, 11) or sav_10 >= 28:
        govt_score += 1
        govt_factors.append(f"10th house carries {sav_10} Sarvashtakvarga bindus supporting institutional longevity.")
    if h10_lord_pos.whole_sign_house in (1, 4, 5, 7, 9, 10, 11):
        govt_score += 1
        govt_factors.append(f"10th Lord {h10_lord} is well placed in House {h10_lord_pos.whole_sign_house}.")

    govt_outlook = (
        "Strong Potential for Government Service, Public Sector Leadership, Civil Administration, or Executive Institutions"
        if govt_score >= 4
        else (
            "Balanced Potential across Structured Corporate Leadership, Advisory Practice, and Competitive Public Examinations"
            if govt_score >= 2
            else "Best Suited for Independent Enterprise, Private Sector Strategy, Consulting, or Specialized Craftsmanship"
        )
    )

    cur_md = raw.vimshottari_dasha.current_active.mahadasha
    cur_ad = raw.vimshottari_dasha.current_active.antardasha

    manglik_note = (
        f"Manglik assessment notes {ext.manglik_dosha.total_percentage}% influence ({ext.manglik_dosha.severity}); horoscope matching and Tuesday Hanuman/Mangal remedies ensure smooth marital harmony."
        if ext and ext.manglik_dosha.is_manglik
        else "Mars placement shows supportive non-Manglik balance in partnership houses."
    )

    bphs_summary_lines = [
        f"BPHS Ch.{r.chapter_number} ({r.shloka_range}) — {r.title}: {r.shloka_text[:240]}"
        for r in dossier.bhava_lord_effects[:4]
    ] + [
        f"BPHS Ch.{r.chapter_number} ({r.shloka_range}) — {r.title}: {r.shloka_text[:240]}"
        for r in dossier.active_yogas_and_doshas[:3]
    ]

    return {
        "career_and_govt": {
            "title": "Education, Career & Government Service Prospects",
            "headline": govt_outlook,
            "paragraphs": [
                (
                    f"Your 10th house of karma and public profession falls in {RASHI_NAMES[h10_sign - 1]} ({sav_10} SAV bindus), "
                    f"governed by {h10_lord} placed in the {h10_lord_pos.whole_sign_house}th house ({h10_lord_pos.sign_name}). "
                    f"Active yogas in your natal blueprint include {', '.join(yoga_names[:4])}."
                ),
                (
                    f"Government & Institutional Service Assessment: {' '.join(govt_factors) or 'Consistent effort builds respected authority.'} "
                    f"With Mercury in House {merc.whole_sign_house} ({merc.sign_name}) and Jupiter in House {jup.whole_sign_house} ({jup.sign_name}), "
                    "recommended career tracks include advisory consulting, finance, law, education, administration, technology, and public service."
                ),
                (
                    f"Under your current {cur_md}-{cur_ad} Vimshottari period, consolidating domain credentials and avoiding scattered commitments unlocks steady upward mobility."
                ),
            ],
            "bphs_citations": bphs_summary_lines,
        },
        "finance_and_wealth": {
            "title": "Financial Status, Dhanayoga & Fixed Assets",
            "headline": f"2nd House SAV: {sav_2} Bindus | 11th House Gains SAV: {sav_11} Bindus",
            "paragraphs": [
                (
                    f"Wealth accumulation (2nd house in {RASHI_NAMES[h2_sign - 1]}, Lord {h2_lord} in House {h2_lord_pos.whole_sign_house}) "
                    f"and income expansion (11th house in {RASHI_NAMES[h11_sign - 1]}, Lord {h11_lord} in House {h11_lord_pos.whole_sign_house}) "
                    f"indicate how resources flow and stay in your life. Houses scoring 28+ bindus in Sarvashtakvarga consistently yield strong financial returns during favorable Dashas."
                ),
                (
                    f"Your D2 Hora and D4 Chaturthamsa placements show that disciplined systematic saving, real-estate or tangible asset building, "
                    f"and avoiding impulsive speculative ventures create durable long-term security."
                ),
            ],
        },
        "marriage_and_family": {
            "title": "Marriage, Spouse Compatibility & Domestic Harmony",
            "headline": f"7th House ({RASHI_NAMES[h7_sign - 1]}) | Lord {h7_lord} in House {h7_lord_pos.whole_sign_house} | D9 Ascendant: {raw.d9_chart.ascendant_sign_name}",
            "paragraphs": [
                (
                    f"Your 7th house of marriage is ruled by {h7_lord}, situated in the {h7_lord_pos.whole_sign_house}th house ({h7_lord_pos.sign_name}), "
                    f"while Venus (natural Kalatra-karaka) occupies the {ven.whole_sign_house}th house in {ven.sign_name}. "
                    f"Your Navamsa (D9) rising sign is {raw.d9_chart.ascendant_sign_name}, revealing enduring depth and mutual respect once clear communication is established."
                ),
                (
                    f"{manglik_note} With {sav_7} Sarvashtakvarga bindus in the 7th sign, conscious patience, shared spiritual or intellectual values, "
                    "and courteous dialogue strengthen partnership longevity."
                ),
            ],
        },
        "health_and_vitality": {
            "title": "Health Tendencies, Constitution & Longevity",
            "headline": f"Lagna ({asc.sign_name}) | Moon ({moon.sign_name}, {moon.nakshatra.name}) | Sun in {sun.sign_name}",
            "paragraphs": [
                (
                    f"Your physical constitution reflects your {asc.sign_name} Ascendant paired with Moon in {moon.sign_name} ({moon.nakshatra.name} Nakshatra) "
                    f"and Saturn in the {sat.whole_sign_house}th house. Maintaining balanced sleep, digestive regularity, and calm nervous-system habits protects vitality."
                ),
                (
                    "Regular pranayama, morning sunlight exposure, hydration, and moderating stress during rapid planetary transits keep immunity strong across shifting Dasha cycles."
                ),
            ],
        },
    }
