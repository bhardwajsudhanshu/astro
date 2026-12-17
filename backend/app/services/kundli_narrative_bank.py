"""Classical Vedic Jyotish Narrative & Remedy Bank (Zero Runtime LLM Cost)."""

from __future__ import annotations

from typing import Final

from app.schemas import BPHSMatchedDossier, RawKundliData
from app.services.hindi_localization import (
    hi_dignity,
    hi_favorability,
    hi_nakshatra,
    hi_planet,
    hi_sign,
    hi_yogini,
    localize_text_terms_hi,
)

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

ASCENDANT_REPORTS_HI: Final[dict[int, dict[str, object]]] = {
    1: {
        "sign": "मेष", "lord": "मंगल", "symbol": "मेष (भेड़)",
        "characteristics": "अग्नि तत्व, चर राशि, पूर्व दिशा", "lucky_gems": "मूंगा, पुखराज",
        "day_of_fast": "मंगलवार",
        "sloka": "लग्ने मेषे महावीरो क्रोधी तेजस्वी सात्विकः | भोगवान् बुद्धिमांश्चैव धनधान्य-समन्वितः ||",
        "paragraphs": [
            "मेष लग्न आपको साहसी पहल, प्राकृतिक नेतृत्व क्षमता और तत्काल निर्णय लेने की ऊर्जा प्रदान करता है। मंगल के स्वामित्व के कारण आपका व्यक्तित्व स्पष्टवादी, ऊर्जावान और चुनौती स्वीकार करने वाला होता है।",
            "आप नए कार्यों की शुरुआत करने और टीम का नेतृत्व करने में चमकते हैं। धैर्य और शांत चिंतन अपनाकर आप अपने प्रबल उत्साह को स्थायी यश में बदल सकते हैं।",
        ],
        "spiritual_lesson": "शीघ्र क्रोध और उतावलेपन को स्थिर, करुणामय नेतृत्व में रूपांतरित करें।",
        "positive_traits": ["साहसी", "अग्रणी", "ऊर्जावान", "स्पष्टवादी"],
        "negative_traits": ["आवेगी", "अधीर", "हठी", "शीघ्र क्रोधी"],
    },
    2: {
        "sign": "वृषभ", "lord": "शुक्र", "symbol": "वृषभ (बैल)",
        "characteristics": "पृथ्वी तत्व, स्थिर राशि, दक्षिण दिशा", "lucky_gems": "हीरा, पन्ना",
        "day_of_fast": "शुक्रवार",
        "sloka": "वृषलग्ने स्थिरमतिः क्षमी भोगी प्रियंवदः | विद्यावान् अर्थवान् शान्तः कला-कुशल-बुद्धिमान् ||",
        "paragraphs": [
            "वृषभ लग्न सुदृढ़ स्थिरता, कलात्मक सुरुचि, विश्वसनीयता और व्यावहारिक सूझबूझ देता है। शुक्र के प्रभाव से आप स्थायी सुरक्षा, आराम और मधुर पारिवारिक संबंधों को महत्व देते हैं।",
            "एक बार लक्ष्य तय कर लेने पर बाधाएं आपको डिगा नहीं पातीं। अतिरिक्त हठ से बचकर समय के साथ संतुलित लचीलापन अपनाने से समृद्धि और मानसिक शांति तीव्र होती है।",
        ],
        "spiritual_lesson": "स्थायी निर्माण करते हुए सहज अनासक्ति और लचीलापन रखें।",
        "positive_traits": ["दृढ़निश्चयी", "कलात्मक", "व्यावहारिक", "विश्वसनीय"],
        "negative_traits": ["हठी", "अधिक आसक्त", "धीमे बदलाव", "भोग-प्रिय"],
    },
    3: {
        "sign": "मिथुन", "lord": "बुध", "symbol": "मिथुन (युगल)",
        "characteristics": "वायु तत्व, द्विस्वभाव राशि, पश्चिम दिशा", "lucky_gems": "पन्ना, हीरा",
        "day_of_fast": "बुधवार",
        "sloka": "मिथुने बुद्धिसंयुक्तश्चतुरः प्रियभाषकः | शास्त्रज्ञो गीतवाद्येषु निपुणः सुखभागिनः ||",
        "paragraphs": [
            "मिथुन लग्न तीव्र बुद्धि, वाक्-पटुता, जिज्ञासा और बहु-आयामी दक्षता जागृत करता है। बुध के स्वामित्व के कारण आप विषयों को शीघ्र ग्रहण करते हैं और संवाद से सबको आकर्षित करते हैं।",
            "द्विस्वभाव राशि होने से ध्यान एक साथ कई दिशाओं में बंट सकता है। गहन एकाग्रता और व्यवस्थित निष्पादन अपनाकर आप संचार, वाणिज्य, तकनीक और परामर्श में उत्कृष्ट प्रतिष्ठा प्राप्त करते हैं।",
        ],
        "spiritual_lesson": "बौद्धिक विविधता के बीच गहन एकाग्रता और निरंतरता विकसित करें।",
        "positive_traits": ["वाक्पटु", "जिज्ञासु", "बुद्धिमान", "अनुकूलनशील"],
        "negative_traits": ["चंचल", "अस्थिर", "अति-विश्लेषी", "द्विविधाग्रस्त"],
    },
    4: {
        "sign": "कर्क", "lord": "चन्द्र", "symbol": "कर्क (केकड़ा)",
        "characteristics": "जल तत्व, चर राशि, उत्तर दिशा", "lucky_gems": "मोती, पुखराज",
        "day_of_fast": "सोमवार",
        "sloka": "कर्कटे लग्न-संजाते कोमलः सत्यवादिकः | बन्धु-प्रियः धनाढ्यश्च जलकार्य-रतः सदा ||",
        "paragraphs": [
            "कर्क लग्न भावनात्मक प्रज्ञा, पारिवारिक प्रेम, गहरा अंतर्ज्ञान और करुणा प्रदान करता है। चन्द्र के प्रभाव से आप वातावरण और लोगों की अनकही भावनाओं को शीघ्र समझ लेते हैं।",
            "सौम्य स्वभाव के भीतर अद्भुत मानसिक दृढ़ता छिपी होती है। भावनात्मक सीमाओं की रक्षा करते हुए रचनात्मक और लोक-कल्याण के लक्ष्यों पर ध्यान केंद्रित करने से पूर्ण संतोष मिलता है।",
        ],
        "spiritual_lesson": "संवेदनशील करुणा के साथ आंतरिक भावनात्मक स्थिरता का संतुलन साधें।",
        "positive_traits": ["अंतर्ज्ञानी", "पोषक", "संवेदनशील", "दृढ़"],
        "negative_traits": ["भावुक", "मूड स्विंग्स", "अधिक चिंताशील", "अतीत-आसक्त"],
    },
    5: {
        "sign": "सिंह", "lord": "सूर्य", "symbol": "सिंह (शेर)",
        "characteristics": "अग्नि तत्व, स्थिर राशि, पूर्व दिशा", "lucky_gems": "माणिक्य, मूंगा",
        "day_of_fast": "रविवार",
        "sloka": "सिंहे राजस्वभावश्च गम्भीरः तेजोनिधिः | प्रतापी शत्रुहन्ता च धर्मात्मा लोकपूजितः ||",
        "paragraphs": [
            "सिंह लग्न राजसी गरिमा, उदार हृदय, आत्म-सम्मान और प्राकृतिक नेतृत्व प्रदान करता है। सूर्य के स्वामित्व से आप सदैव मर्यादा, स्वाभिमान और अग्रणी भूमिका में विश्वास रखते हैं।",
            "जब आत्मविश्वास विनम्रता से जुड़ता है तो लोग स्वतः आपके अनुगामी बनते हैं। सृजन, मार्गदर्शन और न्यायपूर्ण नेतृत्व से जीवनभर यश प्राप्त होता है।",
        ],
        "spiritual_lesson": "अहंकार के स्थान पर उदार और तेजस्वी सेवा भाव को अपनाएं।",
        "positive_traits": ["तेजस्वी", "उदार", "नेतृत्वशील", "सच्चरित्र"],
        "negative_traits": ["अभिमानी", "जिद्दी", "प्रशंसा-अपेक्षी", "अधिकारवादी"],
    },
    6: {
        "sign": "कन्या", "lord": "बुध", "symbol": "कन्या (कुमारी)",
        "characteristics": "पृथ्वी तत्व, द्विस्वभाव राशि, दक्षिण दिशा", "lucky_gems": "पन्ना, नीलम",
        "day_of_fast": "बुधवार",
        "sloka": "कन्यालग्ने विचक्षणा शिल्पविद्या-विशारदः | सत्य-शौचादिगुण-युक्ता धर्मकार्य-परायणः ||",
        "paragraphs": [
            "कन्या लग्न सूक्ष्म विश्लेषण शक्ति, विवेक, कुशल कारीगरी और कर्तव्यनिष्ठ बुद्धि प्रदान करता है। पृथ्वी तत्व में बुध की उपस्थिति आपको जटिल व्यवस्थाओं को संवारने में निपुण बनाती है।",
            "उच्च मानकों के कारण आप वित्त, चिकित्सा, कानून, इंजीनियरिंग और शोध में श्रेष्ठ सफलता पाते हैं। अनावश्यक आत्म-आलोचना और अति-चिंता से बचना आवश्यक है।",
        ],
        "spiritual_lesson": "सूक्ष्म सटीकता के साथ आत्म-स्वीकृति और सहज विश्वास अपनाएं।",
        "positive_traits": ["विश्लेषक", "व्यवस्थित", "परिश्रमी", "स्पष्टवक्ता"],
        "negative_traits": ["अति-आलोचक", "चिंताशील", "संदेही", "अति-पूर्णतावादी"],
    },
    7: {
        "sign": "तुला", "lord": "शुक्र", "symbol": "तुला (तराजू)",
        "characteristics": "वायु तत्व, चर राशि, पश्चिम दिशा", "lucky_gems": "हीरा, नीलम",
        "day_of_fast": "शुक्रवार",
        "sloka": "तुलालग्ने च धर्मिष्ठः न्यायवादी प्रियंवदः | वाणिज्य-कुशलो नित्यं सुन्दरो भोगभागिनः ||",
        "paragraphs": [
            "तुला लग्न कूटनीति, शालीनता, न्यायप्रियता और संबंधों में सामंजस्य की खोज प्रदान करता है। शुक्र के स्वामित्व से आप कला, संस्कृति, संतुलित संवाद और साझेदारी में उत्कृष्ट होते हैं।",
            "हर पक्ष को तौलने की प्रवृत्ति कभी-कभी निर्णय में विलंब ला सकती है। मूल सिद्धांतों पर स्पष्ट निर्णय लेने से स्थायी साझेदारी और व्यावसायिक लाभ प्राप्त होता है।",
        ],
        "spiritual_lesson": "सबको प्रसन्न रखने के बजाय अपने सत्य पर स्पष्ट निर्णय लें।",
        "positive_traits": ["कूटनीतिक", "न्यायप्रिय", "आकर्षक", "रणनीतिक"],
        "negative_traits": ["अनिर्णय", "टालमटोल", "छवि-सचेत", "संकोची"],
    },
    8: {
        "sign": "वृश्चिक", "lord": "मंगल", "symbol": "वृश्चिक (बिच्छू)",
        "characteristics": "जल तत्व, स्थिर राशि, उत्तर दिशा", "lucky_gems": "मूंगा, मोती",
        "day_of_fast": "मंगलवार",
        "sloka": "वृश्चिके गूढ-चित्तश्च गम्भीरः सत्यविक्रमः | रहस्य-ज्ञानसम्पन्नः दृढचित्तः प्रतापवान् ||",
        "paragraphs": [
            "वृश्चिक लग्न गहन अंतर्दृष्टि, भावनात्मक तीव्रता, संकट में अद्भुत सहनशक्ति और गुप्त रणनीतिक बल देता है। मंगल के प्रभाव से आप बड़े परिवर्तनों के बाद पुनः शक्तिशाली होकर उभरते हैं।",
            "आप सतही दिखावे से दूर रहते हैं और निजता की रक्षा करते हैं। तीव्र भावनाओं को शोध, चिकित्सा, नवनिर्माण या अनुशासित उद्यम में लगाने से अद्वितीय शक्ति मिलती है।",
        ],
        "spiritual_lesson": "गोपनीयता और तीव्रता को निर्भीक रूपांतरण व करुणा में बदलें।",
        "positive_traits": ["गहन अन्वेषी", "साहसी", "दृढ़संकल्पी", "तीक्ष्ण"],
        "negative_traits": ["गोपनीय", "कठोर", "संशयी", "अति-तीव्र"],
    },
    9: {
        "sign": "धनु", "lord": "गुरु", "symbol": "धनु (धनुर्धर)",
        "characteristics": "अग्नि तत्व, द्विस्वभाव राशि, पूर्व दिशा", "lucky_gems": "पुखराज, माणिक्य",
        "day_of_fast": "गुरुवार",
        "sloka": "देहं रूपं च ज्ञानं च वर्णं चैव बलाबलम् | सुखं दुःखं स्वभावञ्च लग्नभावान्निरीक्षयेत् ||",
        "paragraphs": [
            "धनु लग्न के जातक आदर्शवादी, उत्साही, धर्मनिष्ठ, स्पष्टवादी और उच्च ज्ञान व यात्रा के प्रेमी होते हैं। देवगुरु बृहस्पति के स्वामित्व के कारण आपके भीतर सहज नैतिक दिशाबोध और आशावाद रहता है।",
            "आप छोटे विवरणों से अधिक बड़े लक्ष्य और सत्य पर ध्यान देते हैं। धैर्य, संयम और बारीक विवरणों की पूर्णता जोड़ने से आपकी महान दृष्टि स्थायी सिद्धि में बदलती है।",
        ],
        "spiritual_lesson": "वाणी और वादों में संयम तथा कार्यों में नियमित पूर्णता का अभ्यास करें।",
        "positive_traits": ["उत्साही", "हंसमुख", "मानवीय", "धर्मनिष्ठ"],
        "negative_traits": ["बेचैन", "अति-स्पष्टवादी", "अनिर्णय", "विवरण से ऊब"],
    },
    10: {
        "sign": "मकर", "lord": "शनि", "symbol": "मकर (मगरमच्छ)",
        "characteristics": "पृथ्वी तत्व, चर राशि, दक्षिण दिशा", "lucky_gems": "नीलम, पन्ना",
        "day_of_fast": "शनिवार",
        "sloka": "मकरलग्ने कर्मशीलः धीरश्च व्यवहारवित् | श्रमेण लभते लक्ष्मीम् उत्तरार्धे सुखान्वितः ||",
        "paragraphs": [
            "मकर लग्न शांत सहनशक्ति, संगठन कौशल, व्यावहारिकता और गहन कर्तव्यनिष्ठा प्रदान करता है। शनि के प्रभाव से आप अर्जित अधिकार का सम्मान करते हैं और आयु के साथ निरंतर मजबूत होते हैं।",
            "प्रारंभिक जिम्मेदारियां आपको शीघ्र परिपक्व बनाती हैं। अथक महत्वाकांक्षा के साथ स्नेह, विश्राम और भावनात्मक सहजता जोड़ने से उत्तरार्ध में विपुल समृद्धि मिलती है।",
        ],
        "spiritual_lesson": "अनुशासित महत्वाकांक्षा के साथ वर्तमान क्षण में आनंद और उदारता जोड़ें।",
        "positive_traits": ["अनुशासित", "सहनशील", "व्यावहारिक", "विश्वस्त"],
        "negative_traits": ["अति-गंभीर", "निराशावादी", "संकोची", "कार्य-व्यस्त"],
    },
    11: {
        "sign": "कुम्भ", "lord": "शनि", "symbol": "कुम्भ (घड़ा)",
        "characteristics": "वायु तत्व, स्थिर राशि, पश्चिम दिशा", "lucky_gems": "नीलम, हीरा",
        "day_of_fast": "शनिवार",
        "sloka": "कुम्भलग्ने परोपकारी चिन्ताशीलः गुणान्वितः | लोकसंग्रह-कर्ता च ज्ञानवान् शान्तिमानवः ||",
        "paragraphs": [
            "कुम्भ लग्न मानवीय आदर्शवाद, मौलिक चिंतन, स्वतंत्र निर्णय और व्यापक सामाजिक दृष्टि जागृत करता है। शनि की वायु राशि होने से आप संकीर्ण रूढ़ियों से ऊपर उठकर बड़े सिद्धांतों की सेवा करते हैं।",
            "आप मित्रता और समानता का सम्मान करते हुए भीतर से वैराग्य भी बनाए रखते हैं। दूरदर्शी विचारों को व्यावहारिक अनुशासन से जोड़ने पर समाज में विशिष्ट सम्मान मिलता है।",
        ],
        "spiritual_lesson": "तटस्थ आदर्शवाद को आत्मीय मानवीय जुड़ाव के साथ संतुलित करें।",
        "positive_traits": ["दूरदर्शी", "परोपकारी", "स्वतंत्र", "निष्पक्ष"],
        "negative_traits": ["अलग-थलग", "हठी", "अप्रत्याशित", "अति-तटस्थ"],
    },
    12: {
        "sign": "मीन", "lord": "गुरु", "symbol": "मीन (दो मछलियाँ)",
        "characteristics": "जल तत्व, द्विस्वभाव राशि, उत्तर दिशा", "lucky_gems": "पुखराज, मूंगा",
        "day_of_fast": "गुरुवार",
        "sloka": "मीनलग्ने दयायुक्तः धार्मिकः सत्यवादिनः | कलाज्ञानी शान्तचित्तः मोक्षमार्ग-परायणः ||",
        "paragraphs": [
            "मीन लग्न गहन करुणा, कलात्मक कल्पना, आध्यात्मिक संवेदनशीलता और सौम्य प्रज्ञा प्रदान करता है। जल तत्व में गुरु के प्रभाव से आप प्रायः दूसरों के लिए सहज मार्गदर्शक और संबल बनते हैं।",
            "चूंकि आप सूक्ष्म वातावरण को शीघ्र ग्रहण कर लेते हैं, स्पष्ट सीमाएं और नियमित दिनचर्या आपकी ऊर्जा की रक्षा करती है। सहानुभूति के साथ ठोस कर्म से लौकिक व आध्यात्मिक दोनों सिद्धि मिलती है।",
        ],
        "spiritual_lesson": "असीम करुणा को स्वस्थ व्यावहारिक सीमाओं और कर्म में पिरोएं।",
        "positive_traits": ["दयालु", "कल्पनाशील", "ज्ञानी", "समन्वयकारी"],
        "negative_traits": ["अति-आदर्शवादी", "पलायनवादी", "अनिर्णय", "अति-संवेदनशील"],
    },
}

PLANET_META_HI: Final[dict[str, dict[str, str]]] = {
    "Sun": {
        "sanskrit": "सूर्य (आत्मा कारक)",
        "karaka": "सूर्य आत्मा, प्राणशक्ति, पिता, राजसी अधिकार, यश, गौरव, नेतृत्व और आत्मबल के प्रमुख कारक हैं।",
        "mantra": "|| ॐ ह्रां ह्रीं ह्रौं सः सूर्याय नमः ||",
    },
    "Moon": {
        "sanskrit": "चन्द्र (मन कारक)",
        "karaka": "चन्द्र मन, भावनाओं, माता, मानसिक शांति, जन-संबंध, तरल तत्व और स्मरण शक्ति के कारक हैं।",
        "mantra": "|| ॐ ऐं क्लीं सोमाय नमः ||",
    },
    "Mars": {
        "sanskrit": "मंगल (पराक्रम कारक)",
        "karaka": "मंगल शारीरिक साहस, पहल, छोटे भाई-बहन, भूमि-संपत्ति, तकनीकी कौशल और निर्णायक ऊर्जा के कारक हैं।",
        "mantra": "|| ॐ हुं श्रीं भौमाय नमः ||",
    },
    "Mercury": {
        "sanskrit": "बुध (बुद्धि कारक)",
        "karaka": "बुध बुद्धि, तर्कयुक्त वाणी, वाणिज्य, लेखन, विद्या, गणित, मामा पक्ष और विवेक के कारक हैं।",
        "mantra": "|| ॐ ऐं श्रीं श्रीं बुधाय नमः ||",
    },
    "Jupiter": {
        "sanskrit": "गुरु / बृहस्पति (ज्ञान कारक)",
        "karaka": "बृहस्पति ज्ञान, धर्म, धन, संतान, गुरु, उच्च शिक्षा, नैतिक विवेक और स्थायी सौभाग्य के सर्वोच्च कारक हैं।",
        "mantra": "|| ॐ ह्रां ह्रीं ह्रौं सः बृहस्पतये नमः ||",
    },
    "Venus": {
        "sanskrit": "शुक्र (कलत्र एवं वैभव कारक)",
        "karaka": "शुक्र प्रेम, विवाह, कला, वाहन, आभूषण, भौतिक सुख, कूटनीति और सौंदर्य के कारक हैं।",
        "mantra": "|| ॐ ह्रीं श्रीं शुक्राय नमः ||",
    },
    "Saturn": {
        "sanskrit": "शनि (कर्म एवं आयु कारक)",
        "karaka": "शनि अनुशासन, सहनशक्ति, कर्मफल, सेवा, दीर्घायु, न्याय, अचल संपत्ति और उत्तरार्ध स्थिरता के कारक हैं।",
        "mantra": "|| ॐ ऐं ह्रीं श्रीं शनैश्चराय नमः ||",
    },
    "Rahu": {
        "sanskrit": "राहु (महत्वाकांक्षा एवं अनुसंधान)",
        "karaka": "राहु सांसारिक महत्वाकांक्षा, अपरंपरागत सफलता, विदेश संबंध, शोध, तकनीक और कर्मिक विस्तार के कारक हैं।",
        "mantra": "|| ॐ ऐं ह्रीं राहवे नमः ||",
    },
    "Ketu": {
        "sanskrit": "केतु (मोक्ष एवं अंतर्ज्ञान)",
        "karaka": "केतु मोक्ष, आध्यात्मिक अंतर्दृष्टि, वैराग्य, सूक्ष्म अंतर्ज्ञान, पैतृक विद्या और गूढ़ विशेषज्ञता के कारक हैं।",
        "mantra": "|| ॐ ह्रीं ऐं केतवे नमः ||",
    },
}

HOUSE_DOMAINS_HI: Final[dict[int, tuple[str, str, str]]] = {
    1: ("व्यक्तित्व, शारीरिक ओज, आत्म-पहचान और स्वतंत्र पहल", "स्पष्ट प्रभावशाली उपस्थिति और स्व-निर्मित प्रगति", "क्षणिक आवेग या अहं के टकराव से बचना"),
    2: ("धन संचय, पारिवारिक संस्कार, वाणी और आर्थिक सुरक्षा", "संसाधन निर्माण, प्रभावी वाणी और वित्तीय महत्वाकांक्षा", "संयमित वाणी और नियमित बचत रखना"),
    3: ("साहस, संवाद कौशल, भाई-बहन, छोटी यात्राएं और स्व-प्रयास", "मानसिक स्फूर्ति, दृढ़ संकल्प और कौशल विकास", "भाई-बहनों या पड़ोसियों से व्यर्थ तनाव टालना"),
    4: ("गृह सुख, माता, मानसिक शांति, भूमि-भवन और वाहन", "पारिवारिक दायित्व, संपत्ति निर्माण और भावनात्मक जड़ें", "मन की अस्थिरता या पुरानी चिंताओं को छोड़ना"),
    5: ("बुद्धि, सृजनात्मकता, संतान, मंत्र साधना और पूर्व पुण्य", "तीक्ष्ण रणनीतिक प्रतिभा, कला कौशल और संतान सुख", "आवेगी जोखिम या भावनात्मक अतिरेक से बचना"),
    6: ("सेवा, दैनिक कार्यशैली, रोग-शत्रु विजय और प्रतिस्पर्धा", "विरोधियों को पछाड़ने और व्यावहारिक बाधाएं जीतने की शक्ति", "तनाव, पाचन ऊष्मा या अनावश्यक विवाद से बचना"),
    7: ("विवाह, जीवनसाथी, व्यावसायिक साझेदारी और लोक-व्यवहार", "संबंध आकर्षण, कूटनीतिक समझौता और व्यापारिक सूझबूझ", "साझेदारी में वर्चस्व की होड़ से बचना"),
    8: ("अनुसंधान, आयु, रूपांतरण, संयुक्त धन और गूढ़ विद्या", "मनोवैज्ञानिक गहराई, शोध उपलब्धि और संकट सुरक्षा", "गोपनीय चिंता या आकस्मिक बदलाव में धैर्य रखना"),
    9: ("धर्म, भाग्य, उच्च दर्शन, लंबी यात्राएं और गुरु-पितृ कृपा", "नैतिक प्रज्ञा से सौभाग्य, उच्च शिक्षा और विस्तृत दृष्टि", "आदर्शवाद और व्यावहारिक सम्मान में संतुलन रखना"),
    10: ("करियर, राज-सम्मान, प्रतिष्ठा, कर्म क्षेत्र और पदोन्नति", "मजबूत नेतृत्व, कार्यकारी एकाग्रता और स्थायी यश", "अत्यधिक कार्यभार या कठोरता से बचना"),
    11: ("आय वृद्धि, प्रभावशाली नेटवर्क, बड़े भाई-बहन और लाभ सिद्धि", "बहु-स्रोत लाभ, उच्च सहयोगी और लक्ष्य पूर्ति", "विश्वसनीय मित्रों का विवेकपूर्ण चयन करना"),
    12: ("मोक्ष, विदेश यात्रा, एकांत, दान और अवचेतन गहराई", "नेपथ्य दक्षता, वैश्विक संपर्क और आध्यात्मिक शांति", "अनावश्यक खर्च और अनिद्रा पर नियंत्रण रखना"),
}

SIGN_ELEMENT_TONES_HI: Final[dict[int, tuple[str, str]]] = {
    1: ("मंगल शासित चर अग्नि राशि मेष", "साहसी, अग्रणी, स्पष्ट और सक्रिय"),
    2: ("शुक्र शासित स्थिर पृथ्वी राशि वृषभ", "धैर्यवान, कलाप्रिय, संसाधनसंपन्न और स्थायी"),
    3: ("बुध शासित द्विस्वभाव वायु राशि मिथुन", "चतुर, वाक्पटु, जिज्ञासु और बौद्धिक"),
    4: ("चन्द्र शासित चर जल राशि कर्क", "सहानुभूतिपूर्ण, रक्षक, अंतर्ज्ञानी और संवेदनशील"),
    5: ("सूर्य शासित स्थिर अग्नि राशि सिंह", "स्वाभिमानी, रचनात्मक, उदार और नेतृत्वशील"),
    6: ("बुध शासित द्विस्वभाव पृथ्वी राशि कन्या", "विश्लेषक, सटीक, कर्तव्यनिष्ठ और सुधारवादी"),
    7: ("शुक्र शासित चर वायु राशि तुला", "संतुलित, न्यायप्रिय, सौंदर्यबोधी और कूटनीतिक"),
    8: ("मंगल शासित स्थिर जल राशि वृश्चिक", "गहन, रणनीतिक, पारदर्शी और रूपांतरणकारी"),
    9: ("गुरु शासित द्विस्वभाव अग्नि राशि धनु", "आदर्शवादी, स्पष्टवक्ता, स्वतंत्र और ज्ञानोन्मुख"),
    10: ("शनि शासित चर पृथ्वी राशि मकर", "व्यवस्थित, महत्वाकांक्षी, अनुशासित और धैर्यशील"),
    11: ("शनि शासित स्थिर वायु राशि कुम्भ", "प्रगतिशील, स्वतंत्र, मानवीय और नवोन्मेषी"),
    12: ("गुरु शासित द्विस्वभाव जल राशि मीन", "कल्पनाशील, दयालु, आध्यात्मिक और सूक्ष्मदर्शी"),
}

PLANET_HOUSE_QUOTES_HI: Final[dict[str, str]] = {
    "Sun": "प्राणशक्ति और सिद्धांतनिष्ठ प्रयास आपके सम्मान और नेतृत्व को निरंतर ऊँचाई देते हैं।",
    "Moon": "शांत दैनिक लय में अंतर्ज्ञान को स्थिर करने पर मानसिक स्पष्टता प्राप्त होती है।",
    "Mars": "अनुशासित साहस बेचैन ऊर्जा को निर्णायक सफलता में बदल देता है।",
    "Mercury": "स्पष्ट वाणी और एकाग्र अध्ययन बहुमुखी प्रतिभा को स्थायी ज्ञान बना देते हैं।",
    "Jupiter": "धर्म और विवेक के विस्तार से हर कालखंड में सौभाग्य कई गुना बढ़ता है।",
    "Venus": "सौंदर्य बोध जब निष्ठा और मर्यादा से जुड़ता है, तब सच्चा वैभव प्रकट होता है।",
    "Saturn": "धैर्यपूर्ण परिश्रम पूर्व कर्मों को अटूट दीर्घकालिक सिद्धि में परिपक्व करता है।",
    "Rahu": "नैतिक स्पष्टता से जुड़ी मौलिक दृष्टि असाधारण सफलता प्रदान करती है।",
    "Ketu": "अंतर्मुखी विवेक अस्थायी आवरणों के पार वास्तविक सत्य को उजागर करता है।",
}


def build_planet_house_profile(
    planet: str,
    house: int,
    house_lords: str,
    avastha: str,
    combust: bool,
    lang: str = "en",
) -> tuple[str, list[str]]:
    """Build deterministic multi-paragraph Planet-in-House reading + pull quote."""
    if lang == "hi":
        p_hi = hi_planet(planet)
        domain, strength_note, caution_note = HOUSE_DOMAINS_HI.get(house, HOUSE_DOMAINS_HI[1])
        karaka = PLANET_META_HI[planet]["karaka"]
        quote = PLANET_HOUSE_QUOTES_HI.get(planet, "सजग संतुलन से ग्रहों का निरंतर शुभ सहयोग मिलता है।")
        comb_txt = (
            f"चूंकि {p_hi} वर्तमान में सूर्य से अस्त (Asta) हैं, विनम्रता और शांत बाहरी अभिव्यक्ति से इसके शुभ फल पूर्णतः जागृत होते हैं। "
            if combust
            else ""
        )
        hl_hi = house_lords.replace("Bhava ", "भाव ")
        p1 = (
            f"कुण्डली के भाव {house} में {p_hi} की स्थिति सीधे {domain} के क्षेत्रों को सक्रिय करती है। "
            f"यह {hl_hi} भाव का स्वामी होकर उन भावों के फल को आपके {house}वें भाव के अनुभवों से जोड़ता है, "
            f"जिससे {strength_note} का योग बनता है।"
        )
        p2 = (
            f"{localize_text_terms_hi(avastha)} अवस्था में {p_hi} आपके बाहरी निर्णयों और आंतरिक प्रेरणा दोनों को दिशा देता है। "
            f"{karaka} {comb_txt}"
            f"सचेत रूप से {caution_note} पर ध्यान रखने से यह स्थिति सदैव आपके पक्ष में कार्य करेगी।"
        )
        return quote, [p1, p2]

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


def build_planet_sign_profile(
    planet: str,
    sign_idx: int,
    sign_name: str,
    favorability: str,
    lang: str = "en",
) -> tuple[str, list[str]]:
    """Build deterministic multi-paragraph Planet-in-Sign reading + pull quote."""
    if lang == "hi":
        p_hi = hi_planet(planet)
        s_hi = hi_sign(sign_name)
        fav_hi = hi_favorability(favorability)
        sign_desc, tone = SIGN_ELEMENT_TONES_HI.get(sign_idx, SIGN_ELEMENT_TONES_HI[1])
        p1 = (
            f"{sign_desc} में {p_hi} की उपस्थिति जातक को {tone} स्वभाव प्रदान करती है। "
            f"शास्त्रीय ज्योतिष के अनुसार समग्र कुण्डली संरचना में यह राशि स्थिति '{fav_hi}' श्रेणी में आती है।"
        )
        p2 = (
            f"कार्यक्षेत्र और सामाजिक संबंधों में {s_hi} राशि का {p_hi} सहज प्रवृत्ति को परिष्कृत करने की प्रेरणा देता है। "
            f"सकारात्मक उपयोग से रचनात्मक दक्षता और विश्वसनीय सहयोगी मिलते हैं; प्रतिकूल गोचर में धैर्य और संयम बनाए रखना अत्यंत लाभकारी रहता है।"
        )
        quote = f"{s_hi} में {p_hi} जीवन के प्रति एक {tone.split(',')[0]} और विचारशील दृष्टिकोण उजागर करता है।"
        return quote, [p1, p2]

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

YOGINI_INTERPRETATIONS_HI: Final[dict[str, dict[str, object]]] = {
    "Mangala": {
        "years": 1, "planet": "चन्द्र",
        "summary": "मंगला योगिनी दशा 1 वर्ष की होती है और इसके स्वामी चन्द्र हैं। यह दशा शुभ आरंभ, भावनात्मक नवीनीकरण, पारिवारिक शांति और अंतर्ज्ञान की स्पष्टता लाती है।",
        "remedies": ["सोमवार को शिवलिंग पर कच्चा दूध या जल अर्पित करें।", "माता व वरिष्ठों का सम्मान करें तथा 'ॐ सों सोमाय नमः' का जप करें।"],
        "mantra": "ॐ मंगले मंगल-दायिनी नमः",
    },
    "Pingala": {
        "years": 2, "planet": "सूर्य",
        "summary": "पिंगला योगिनी दशा 2 वर्ष की होती है और इसके स्वामी सूर्य हैं। यह उच्चाधिकारियों से सम्मान, महत्वाकांक्षा और निर्णायक प्रगति देती है; क्रोध व पित्त-ऊष्मा से सावधानी रखें।",
        "remedies": ["प्रतिदिन उगते सूर्य को जल (सूर्य अर्घ्य) दें।", "रविवार को आदित्य हृदय स्तोत्र का पाठ करें।"],
        "mantra": "ॐ पिंगले पित्त-हारिणी नमः",
    },
    "Dhanya": {
        "years": 3, "planet": "गुरु",
        "summary": "धान्या योगिनी दशा 3 वर्ष तक चलती है और इसके स्वामी गुरु हैं। अपने नाम के अनुरूप यह काल धन वृद्धि, विद्या सम्मान, धर्म-कर्म और मांगलिक आयोजनों के लिए शुभ है।",
        "remedies": ["गुरुवार को पीले वस्त्र पहनें और गुरुजनों का सम्मान करें।", "चने की दाल या हल्दी का दान करें।"],
        "mantra": "ॐ धान्ये धान्य-कारिणी नमः",
    },
    "Bhramari": {
        "years": 4, "planet": "मंगल",
        "summary": "भ्रामरी योगिनी दशा 4 वर्ष तक चलती है और इसके स्वामी मंगल हैं। यह यात्राएं, कार्यक्षेत्र में बदलाव, साहसी उद्यम और गतिशीलता से शक्ति निर्माण लाती है।",
        "remedies": ["मंगलवार को हनुमान चालीसा का पाठ करें।", "शारीरिक ऊर्जा को नियमित व्यायाम में लगाएं व व्यर्थ विवाद टालें।"],
        "mantra": "ॐ भ्रामरी भव-तारिणी नमः",
    },
    "Bhadrika": {
        "years": 5, "planet": "बुध",
        "summary": "भद्रिका अत्यंत शुभ 5 वर्षीय योगिनी दशा है जिसके स्वामी बुध हैं। इस काल में समाज में सम्मानजनक स्थान, प्रभावशाली संपर्क, परिवार में मांगलिक उत्सव तथा शिक्षा, पदोन्नति या कौशल में श्रेष्ठ प्रगति मिलती है।",
        "remedies": ["बुधवार को भगवान गणेश की पूजा करें और चाहें तो 4 मुखी रुद्राक्ष धारण करें।", "विद्यार्थियों को हरी मूंग या पुस्तकें दान करें।"],
        "mantra": "ॐ भद्रिके भद्रं देहि देहि, अभद्रं दूरी कुरु ते नमः",
    },
    "Ulka": {
        "years": 6, "planet": "शनि",
        "summary": "उल्का योगिनी दशा 6 वर्ष की होती है और इसके स्वामी शनि हैं। यह अनुशासित परिश्रम, दीर्घकालिक पुनर्निर्माण और परिपक्व उत्तरदायित्व का पुरस्कार देती है; सट्टे व अति-श्रम से बचें।",
        "remedies": ["शनिवार संध्या को तिल के तेल का दीपक जलाएं।", "वृद्धों एवं जरूरतमंदों की विनम्र सेवा करें।"],
        "mantra": "ॐ उल्के शांति-प्रदायिनी नमः",
    },
    "Siddha": {
        "years": 7, "planet": "शुक्र",
        "summary": "सिद्धा योगिनी दशा 7 वर्ष की होती है और इसके स्वामी शुक्र हैं। यह कलात्मक सिद्धि, वैवाहिक सौहार्द, सुख-समृद्धि और पूर्व परिश्रम के पूर्ण फल की दशा मानी जाती है।",
        "remedies": ["शुक्रवार को कृतज्ञता भाव रखें तथा सफेद मिठाई या पुष्प अर्पित करें।", "सुख-सुविधाओं और संबंधों में मर्यादित संतुलन बनाए रखें।"],
        "mantra": "ॐ सिद्धे सर्व-सिद्धि-प्रदे नमः",
    },
    "Sankata": {
        "years": 8, "planet": "राहु",
        "summary": "संकटा योगिनी दशा 8 वर्ष तक चलती है और इसके स्वामी राहु हैं। यद्यपि यह अचानक बदलाव या परीक्षा की परिस्थितियाँ लाती है, सचेत अनुशासन इन्हीं मोड़ों को बड़ी सफलता और आत्म-बल में बदल देता है।",
        "remedies": ["नियमित दुर्गा सप्तशती या हनुमान चालीसा का पाठ करें।", "शनिवार को पक्षियों को दाना या काले तिल/कंबल का दान करें।"],
        "mantra": "ॐ संकटे संकट-नाशिनी नमः",
    },
}


def build_yogini_subperiod_note(md_yogini: str, ad_yogini: str, lang: str = "en") -> str:
    """Deterministic sub-period reading for any Yogini MD-AD combination."""
    if lang == "hi":
        md_info = YOGINI_INTERPRETATIONS_HI.get(md_yogini, YOGINI_INTERPRETATIONS_HI["Bhadrika"])
        ad_info = YOGINI_INTERPRETATIONS_HI.get(ad_yogini, YOGINI_INTERPRETATIONS_HI["Siddha"])
        md_hi = hi_yogini(md_yogini)
        ad_hi = hi_yogini(ad_yogini)
        tail = (
            "दोनों ऊर्जाओं में शुभ सामंजस्य होने से यह अंतराल स्थिर प्रगति, सहयोगी मित्रों, कौशल वृद्धि और पारिवारिक शुभ कार्यों के लिए अत्यंत अनुकूल है।"
            if ad_yogini in ("Mangala", "Dhanya", "Bhadrika", "Siddha")
            else "धैर्य, स्वच्छ दस्तावेजीकरण और नियमित विश्राम बनाए रखें ताकि परीक्षाएं अनावश्यक तनाव के बिना स्थायी स्थिरता प्रदान करें।"
        )
        return (
            f"{md_hi}-{ad_hi} अंतर्दशा में {md_hi} (स्वामी {md_info['planet']}) का मूल प्रभाव "
            f"{ad_hi} (स्वामी {ad_info['planet']}) की तात्कालिक ऊर्जा के साथ मिलकर फल देता है। {tail}"
        )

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
    lang: str = "en",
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
    cur_md = raw.vimshottari_dasha.current_active.mahadasha
    cur_ad = raw.vimshottari_dasha.current_active.antardasha

    if lang == "hi":
        govt_score = 0
        govt_factors_hi: list[str] = []
        if sun.whole_sign_house in (1, 4, 5, 9, 10, 11) or sun.dignity in ("exalted", "own_sign", "friend"):
            govt_score += 2
            govt_factors_hi.append(f"सूर्य (राज-सत्ता के कारक) भाव {sun.whole_sign_house} में {hi_sign(sun.sign_name)} राशि में स्थित हैं।")
        if mars.whole_sign_house in (1, 3, 6, 10, 11):
            govt_score += 1
            govt_factors_hi.append(f"भाव {mars.whole_sign_house} में मंगल प्रशासनिक साहस और प्रतियोगी सफलता देते हैं।")
        if sat.whole_sign_house in (3, 6, 10, 11) or sav_10 >= 28:
            govt_score += 1
            govt_factors_hi.append(f"दशम भाव में {sav_10} सर्वाष्टकवर्ग बिंदु स्थायी संस्थागत करियर को समर्थन देते हैं।")
        if h10_lord_pos.whole_sign_house in (1, 4, 5, 7, 9, 10, 11):
            govt_score += 1
            govt_factors_hi.append(f"दशमेश {hi_planet(h10_lord)} शुभ भाव {h10_lord_pos.whole_sign_house} में विराजमान हैं।")

        govt_outlook_hi = (
            "सरकारी सेवा, सिविल प्रशासन, सार्वजनिक क्षेत्र नेतृत्व या उच्च प्रबंधन हेतु प्रबल योग"
            if govt_score >= 4
            else (
                "कॉर्पोरेट नेतृत्व, परामर्श कार्य एवं प्रतियोगी परीक्षाओं हेतु संतुलित और सशक्त योग"
                if govt_score >= 2
                else "स्वतंत्र उद्यम, निजी क्षेत्र की रणनीति, परामर्श या विशिष्ट विशेषज्ञता के लिए सर्वोत्तम"
            )
        )
        manglik_note_hi = (
            f"मांगलिक मूल्यांकन में {ext.manglik_dosha.total_percentage}% प्रभाव पाया गया है; गुण मिलान व मंगलवार हनुमान उपासना से दांपत्य सुखद रहेगा।"
            if ext and ext.manglik_dosha.is_manglik
            else "मंगल की स्थिति साझेदारी भावों में सहयोगी गैर-मांगलिक संतुलन दर्शाती है।"
        )
        yoga_hi_list = [y.sanskrit_name or y.name for y in raw.yogas if y.is_present] or ["शास्त्रीय लग्न बल"]
        bphs_hi_lines = [
            f"बृहत् पाराशर अध्याय {r.chapter_number} ({r.shloka_range}) — {localize_text_terms_hi(r.title)}: {r.match_reason}"
            for r in (dossier.bhava_lord_effects[:4] + dossier.active_yogas_and_doshas[:3])
        ]
        return {
            "career_and_govt": {
                "title": "शिक्षा, करियर एवं सरकारी नौकरी के योग",
                "headline": govt_outlook_hi,
                "paragraphs": [
                    (
                        f"आपका कर्म व आजीविका का दशम भाव {hi_sign(RASHI_NAMES[h10_sign - 1])} राशि में है ({sav_10} सर्वाष्टकवर्ग बिंदु), "
                        f"जिसके स्वामी {hi_planet(h10_lord)} भाव {h10_lord_pos.whole_sign_house} ({hi_sign(h10_lord_pos.sign_name)}) में स्थित हैं। "
                        f"आपकी कुण्डली में सक्रिय प्रमुख योग: {', '.join(yoga_hi_list[:4])}।"
                    ),
                    (
                        f"सरकारी एवं संस्थागत सेवा विश्लेषण: {' '.join(govt_factors_hi) or 'निरंतर परिश्रम से सम्मानित पद प्राप्त होता है।'} "
                        f"भाव {merc.whole_sign_house} में बुध ({hi_sign(merc.sign_name)}) तथा भाव {jup.whole_sign_house} में गुरु ({hi_sign(jup.sign_name)}) होने से "
                        "वित्त, कानून, शिक्षा, प्रशासन, परामर्श, इंजीनियरिंग और लोक-सेवा विशेष लाभकारी क्षेत्र हैं।"
                    ),
                    (
                        f"वर्तमान {hi_planet(cur_md)}-{hi_planet(cur_ad)} विंशोत्तरी दशा में अपनी मुख्य दक्षता पर एकाग्र रहने से निरंतर पदोन्नति और स्थिर उन्नति मिलेगी।"
                    ),
                ],
                "bphs_citations": bphs_hi_lines,
            },
            "finance_and_wealth": {
                "title": "आर्थिक स्थिति, धनयोग एवं अचल संपत्ति",
                "headline": f"द्वितीय धन भाव: {sav_2} बिंदु | एकादश लाभ भाव: {sav_11} बिंदु",
                "paragraphs": [
                    (
                        f"धन संचय भाव ({hi_sign(RASHI_NAMES[h2_sign - 1])}, स्वामी {hi_planet(h2_lord)} भाव {h2_lord_pos.whole_sign_house} में) "
                        f"और आय विस्तार भाव ({hi_sign(RASHI_NAMES[h11_sign - 1])}, स्वामी {hi_planet(h11_lord)} भाव {h11_lord_pos.whole_sign_house} में) "
                        "धन के आगमन और संचय को नियंत्रित करते हैं। जिन भावों में 28+ सर्वाष्टकवर्ग बिंदु होते हैं, वे शुभ दशाओं में उत्तम आर्थिक लाभ देते हैं।"
                    ),
                    "नियमित अनुशासित बचत, भूमि-भवन जैसी स्थायी संपत्ति में निवेश और आवेगी जोखिम से बचाव दीर्घकालिक समृद्धि सुनिश्चित करता है।",
                ],
            },
            "marriage_and_family": {
                "title": "विवाह, जीवनसाथी एवं पारिवारिक सामंजस्य",
                "headline": f"सप्तम भाव ({hi_sign(RASHI_NAMES[h7_sign - 1])}) | सप्तमेश {hi_planet(h7_lord)} भाव {h7_lord_pos.whole_sign_house} में | नवांश लग्न: {hi_sign(raw.d9_chart.ascendant_sign_name)}",
                "paragraphs": [
                    (
                        f"विवाह का सप्तम भाव {hi_planet(h7_lord)} द्वारा शासित होकर भाव {h7_lord_pos.whole_sign_house} ({hi_sign(h7_lord_pos.sign_name)}) में स्थित है, "
                        f"जबकि कलत्र-कारक शुक्र भाव {ven.whole_sign_house} ({hi_sign(ven.sign_name)}) में हैं। "
                        f"आपका नवांश (D9) लग्न {hi_sign(raw.d9_chart.ascendant_sign_name)} है, जो स्पष्ट संवाद के बाद गहन आपसी सम्मान दर्शाता है।"
                    ),
                    (
                        f"{manglik_note_hi} सप्तम राशि में {sav_7} सर्वाष्टकवर्ग बिंदु होने से धैर्य, साझा नैतिक मूल्य और मधुर संवाद दांपत्य जीवन को सुदृढ़ बनाते हैं।"
                    ),
                ],
            },
            "health_and_vitality": {
                "title": "स्वास्थ्य प्रवृत्तियां, प्रकृति एवं दीर्घायु",
                "headline": f"लग्न ({hi_sign(asc.sign_name)}) | चन्द्र ({hi_sign(moon.sign_name)}, {hi_nakshatra(moon.nakshatra.name)}) | सूर्य {hi_sign(sun.sign_name)} में",
                "paragraphs": [
                    (
                        f"आपकी शारीरिक प्रकृति {hi_sign(asc.sign_name)} लग्न तथा {hi_sign(moon.sign_name)} राशि ({hi_nakshatra(moon.nakshatra.name)} नक्षत्र) और भाव {sat.whole_sign_house} के शनि से निर्धारित होती है। "
                        "नियमित नींद, संतुलित पाचन और शांत दिनचर्या आपकी प्राणशक्ति की रक्षा करते हैं।"
                    ),
                    "नियमित प्राणायाम, प्रातःकालीन सूर्य प्रकाश, पर्याप्त जल सेवन और गोचर परिवर्तन के समय तनाव नियंत्रण रोग-प्रतिरोधक क्षमता को मजबूत रखता है।",
                ],
            },
        }

    # English sections (default)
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
