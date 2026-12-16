"""One-time offline ingestion pipeline for Brihat Parashara Hora Shastra (Vol. 1).

Extracts all 482 pages from BPHS - 1 RSanthanam.pdf, cleans OCR artifacts,
splits numbered shlokas and commentary Notes, tags deterministic condition_json
metadata, and persists chapters, structured rules, and searchable passages into
PostgreSQL with zero runtime AI token usage.
"""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pymupdf
from sqlalchemy import delete

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.database import AsyncSessionLocal  # noqa: E402
from app.models import BPHSChapter, BPHSPassage, BPHSRule  # noqa: E402

DEFAULT_PDF_PATH = Path(
    r"c:\Users\pksb9\OneDrive\Desktop\BPHS - 1 RSanthanam.pdf"
)


@dataclass(frozen=True)
class ChapterSpec:
    chapter_number: int
    title: str
    start_page: int  # 1-indexed inclusive
    end_page: int    # 1-indexed inclusive
    default_category: str


# Verified page boundaries across all 482 pages of BPHS Vol. 1 (R. Santhanam)
CHAPTER_SPECS: tuple[ChapterSpec, ...] = (
    ChapterSpec(0, "Preface & Contents", 1, 16, "preface"),
    ChapterSpec(1, "The Creation", 17, 20, "creation_cosmology"),
    ChapterSpec(2, "Great Incarnations (Of The Lord)", 21, 22, "creation_cosmology"),
    ChapterSpec(3, "Planetary Characters and Description", 23, 46, "planetary_nature"),
    ChapterSpec(4, "Zodiacal Signs Described", 47, 63, "zodiac_sign"),
    ChapterSpec(5, "Special Ascendants", 64, 65, "special_ascendant"),
    ChapterSpec(6, "The Sixteen Divisions of a Sign", 66, 89, "varga_division"),
    ChapterSpec(7, "Divisional Consideration", 90, 103, "varga_consideration"),
    ChapterSpec(8, "Aspects of the Signs", 104, 107, "sign_aspect"),
    ChapterSpec(9, "Evils at Birth", 108, 117, "evils_at_birth"),
    ChapterSpec(10, "Antidotes for Evils", 118, 121, "antidotes_for_evils"),
    ChapterSpec(11, "Judgement of Houses", 122, 125, "house_judgement"),
    ChapterSpec(12, "Effects of the First House", 126, 131, "house_effect"),
    ChapterSpec(13, "Effects of the Second House", 132, 135, "house_effect"),
    ChapterSpec(14, "Effects of the Third House", 136, 140, "house_effect"),
    ChapterSpec(15, "Effects of the Fourth House", 141, 143, "house_effect"),
    ChapterSpec(16, "Effects of the Fifth House", 144, 150, "house_effect"),
    ChapterSpec(17, "Effects of the Sixth House", 151, 159, "house_effect"),
    ChapterSpec(18, "Effects of the Seventh House", 160, 169, "house_effect"),
    ChapterSpec(19, "Effects of the Eighth House", 170, 171, "house_effect"),
    ChapterSpec(20, "Effects of the Ninth House", 172, 177, "house_effect"),
    ChapterSpec(21, "Effects of the Tenth House", 178, 181, "house_effect"),
    ChapterSpec(22, "Effects of the Eleventh House", 182, 184, "house_effect"),
    ChapterSpec(23, "Effects of the Twelfth House", 185, 187, "house_effect"),
    ChapterSpec(24, "Effects of the Bhava Lords", 188, 235, "bhava_lord_placement"),
    ChapterSpec(25, "Effects of Non-Luminous Planets", 236, 253, "upagraha_effect"),
    ChapterSpec(26, "Evaluation of Planetary Aspects", 254, 263, "planetary_aspect"),
    ChapterSpec(27, "Evaluation of Strengths (Shadbala)", 264, 289, "shadbala"),
    ChapterSpec(28, "Ishta and Kashta Balas", 290, 291, "ishta_kashta_bala"),
    ChapterSpec(29, "Bhava Padas (Arudha)", 292, 301, "bhava_pada"),
    ChapterSpec(30, "Upapada", 302, 311, "upapada"),
    ChapterSpec(31, "Argala or Planetary Intervention", 312, 315, "argala"),
    ChapterSpec(32, "Planetary Karakatwas", 316, 325, "karakatwa"),
    ChapterSpec(33, "Effects of Karakamsa", 326, 341, "karakamsa_effect"),
    ChapterSpec(34, "Yoga Karakas", 342, 355, "yoga_karaka_by_lagna"),
    ChapterSpec(35, "Nabhasa Yogas", 356, 365, "nabhasa_yoga"),
    ChapterSpec(36, "Many Other Yogas", 366, 383, "classical_yoga"),
    ChapterSpec(37, "Lunar Yogas", 384, 384, "lunar_yoga"),
    ChapterSpec(38, "Solar Yogas", 385, 385, "solar_yoga"),
    ChapterSpec(39, "Rajayogas", 386, 397, "raja_yoga"),
    ChapterSpec(40, "Yogas for Royal Association", 398, 400, "royal_association_yoga"),
    ChapterSpec(41, "Yogas for Wealth (Dhana Yogas)", 401, 411, "dhana_yoga"),
    ChapterSpec(42, "Combinations for Penury", 412, 415, "penury_yoga"),
    ChapterSpec(43, "Longevity", 416, 438, "longevity_maraka"),
    ChapterSpec(44, "Maraka (Killer) Planets", 439, 447, "longevity_maraka"),
    ChapterSpec(45, "Avasthas of Planets", 448, 481, "avastha_effect"),
)

PLANETS = (
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
    "Rahu",
    "Ketu",
)

SIGNS = (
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

UPAGRAHAS = (
    "Dhuma",
    "Vyatipata",
    "Parivesha",
    "Paridhi",
    "Indrachapa",
    "Chapa",
    "Upaketu",
    "Dhwaja",
    "Gulika",
    "Mandi",
    "Pranapada",
)

AVASTHA_NAMES = (
    "Bala",
    "Infant",
    "Kumara",
    "Youth",
    "Yuva",
    "Adolescent",
    "Vriddha",
    "Old",
    "Mrita",
    "Dead",
    "Jagrat",
    "Swapna",
    "Sushupta",
    "Deepta",
    "Swastha",
    "Mudita",
    "Shanta",
    "Dina",
    "Dukhita",
    "Vikala",
    "Khala",
    "Kopa",
    "Lajjita",
    "Garvita",
    "Kshudita",
    "Trushita",
    "Kshobhita",
    "Sayana",
    "Upavesana",
    "Netrapani",
    "Prakasana",
    "Gamana",
    "Agamana",
    "Sabha",
    "Agama",
    "Bhojana",
    "Nrityalipsa",
    "Kautuka",
    "Nidra",
)

ORDINAL_MAP: dict[str, int] = {
    "1st": 1, "first": 1, "ascendant": 1, "lagna": 1, "tanu": 1,
    "2nd": 2, "second": 2, "dhana": 2,
    "3rd": 3, "third": 3, "sahaja": 3,
    "4th": 4, "fourth": 4, "bandhu": 4,
    "5th": 5, "fifth": 5, "putra": 5,
    "6th": 6, "sixth": 6, "ari": 6,
    "7th": 7, "seventh": 7, "yuvati": 7,
    "8th": 8, "eighth": 8, "randhra": 8,
    "9th": 9, "ninth": 9, "dharma": 9,
    "10th": 10, "tenth": 10, "karma": 10,
    "11th": 11, "eleventh": 11, "labha": 11,
    "12th": 12, "twelfth": 12, "vyaya": 12,
}

OCR_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    (r"\btbe\b", "the"),
    (r"\bthc\b", "the"),
    (r"\btbc\b", "the"),
    (r"\btthe\b", "the"),
    (r"\btho\b", "the"),
    (r"\bwhicb\b", "which"),
    (r"\bwbich\b", "which"),
    (r"\bascendanl\b", "ascendant"),
    (r"\bascendaut\b", "ascendant"),
    (r"\bhousc\b", "house"),
    (r"\bhouscs\b", "houses"),
    (r"\bhoase\b", "house"),
    (r"\bpJanct\b", "planet"),
    (r"\bplanct\b", "planet"),
    (r"\bplancts\b", "planets"),
    (r"\bptanet\b", "planet"),
    (r"\btord\b", "lord"),
    (r"\brord\b", "lord"),
    (r"\bior\.?l\b", "lord"),
    (r"\bwifc\b", "wife"),
    (r"\bwcaltb\b", "wealth"),
    (r"\bwcalth\b", "wealth"),
    (r"\bbeneffc\b", "benefic"),
    (r"\bbhc\b", "be"),
    (r"\bmalcfic\b", "malefic"),
    (r"\bmalcfics\b", "malefics"),
    (r"\bnralcfic\b", "malefic"),
    (r"\bnattve\b", "native"),
    (r"\bnativo\b", "native"),
    (r"\bSatum\b", "Saturn"),
    (r"\bSeturn\b", "Saturn"),
    (r"\bJupitcr\b", "Jupiter"),
    (r"\bMcreury\b", "Mercury"),
    (r"\bVcnus\b", "Venus"),
    (r"\bIfthe\b", "If the"),
    (r"\bIflhe\b", "If the"),
    (r"\blf\b", "If"),
    (r"\blt\b", "If"),
    (r"\btrf\b", "If"),
    (r"\blordisin\b", "lord is in"),
    (r"\bisin\b", "is in"),
    (r"\bln\b", "in"),
    (r"\bii\b", "in"),
    (r"\blst\b", "1st"),
    (r"\bZnd\b", "2nd"),
    (r"\bSth\b", "5th"),
    (r"\b5ttr\b", "5th"),
    (r"\b6tb\b", "6th"),
    (r"\b7tb\b", "7th"),
    (r"\bZth\b", "7th"),
    (r"\b\?th\b", "7th"),
    (r"\b8tb\b", "8th"),
    (r"\bgth\b", "9th"),
    (r"\b9tb\b", "9th"),
    (r"\b9tlr\b", "9th"),
    (r"\blOth\b", "10th"),
    (r"\bl0th\b", "10th"),
    (r"\b1Oth\b", "10th"),
    (r"\bl0ttr\b", "10th"),
    (r"\b10t!\b", "10th"),
    (r"\bI\s*lth\b", "11th"),
    (r"\bllth\b", "11th"),
    (r"\blltb\b", "11th"),
    (r"\b'12th\b", "12th"),
    (r"\bl2th\b", "12th"),
    (r"\bl2\b", "12"),
    (r"\bll\b", "11"),
    (r"\bl0\b", "10"),
)

HEADER_NOISE_RE = re.compile(
    r"(?i)^(?:brihat\s+parasara\s+hora\s+sastra|b\.?p\.?h\.?s\.?|"
    r"(?:chapter|chepter|c-hapter|ctrpter|clapter|ehapter)\s+[0-9il]+\.?|\d{1,3})$"
)

# Normalize leading OCR digits like "I.", "ll2.", "ll0 ", ". 54.", "122,", "52.63.", "99.IIO.", "III.I22."
OCR_SHLOKA_NUM_LINE_RE = re.compile(
    r"(?m)^[.\s'\"]*([IlO0-9](?:\s*[IlO0-9]){0,2}(?:\s*[-–.]\s*[IlO0-9]{1,3})?)(?:[.,]|\s+(?=(?:If|Should|The|EFFECTS|O\s+Brahmin|One|In\s+the)\b))\s*(?:[zZ]\s+)?([A-Za-z\"'(\[].+)"
)

SHLOKA_START_RE = re.compile(
    r"(?m)^(\d{1,3}(?:\s*[-–]\s*\d{1,3})?)[.,]\s+([A-Za-z\"'(\[].+)"
)


def _is_garbled_sanskrit_ocr_line(line: str) -> bool:
    """Filter out lines produced by OCR misreading Devanagari script."""
    stripped = line.strip()
    if not stripped:
        return False
    if HEADER_NOISE_RE.match(stripped):
        return True
    # Count standard English letters/digits/basic punctuation vs weird OCR glyph artifacts
    weird_chars = sum(
        1 for ch in stripped if ch in "{}[]€$¥£~^_\\|<>" or ord(ch) > 127
    )
    alpha_words = re.findall(r"[A-Za-z]{3,}", stripped)
    if weird_chars >= 2 and len(alpha_words) <= 2:
        return True
    if len(stripped) < 40 and not alpha_words and not re.search(r"\d", stripped):
        return True
    # Lines full of fragmented 1-2 char tokens typical of Devanagari OCR
    tokens = stripped.split()
    if len(tokens) >= 3:
        short_weird = sum(
            1 for t in tokens if len(t) <= 3 and not re.match(r"^[A-Za-z0-9.,;:!?()'\-]+$", t)
        )
        if short_weird / len(tokens) > 0.35:
            return True
    return False


def clean_page_text(raw_text: str) -> str:
    """Clean raw PDF page text, stripping headers and garbled Devanagari OCR noise."""
    kept_lines: list[str] = []
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            kept_lines.append("")
            continue
        if _is_garbled_sanskrit_ocr_line(line):
            continue
        for pattern, repl in OCR_REPLACEMENTS:
            line = re.sub(pattern, repl, line)
        # Fix leading OCR 'I'/'l'/'O' in shloka numbering e.g. 'I. EFFECTS', '52.63.', 'III.I22.'
        m_num = OCR_SHLOKA_NUM_LINE_RE.match(line)
        if m_num:
            raw_n = (
                m_num.group(1)
                .replace("I", "1")
                .replace("l", "1")
                .replace("O", "0")
                .replace(" ", "")
                .replace(".", "-")
            )
            if re.match(r"^\d{1,3}(?:[-–]\d{1,3})?$", raw_n):
                line = f"{raw_n}. {m_num.group(2)}"
        kept_lines.append(line)

    joined = "\n".join(kept_lines)
    # Rejoin hyphenated line breaks
    joined = re.sub(r"([A-Za-z])-\n([A-Za-z])", r"\1\2", joined)
    # Collapse excessive blank lines
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()


def _detect_condition_json(
    spec: ChapterSpec,
    shloka_num: str,
    title: str,
    shloka_text: str,
    notes: str,
) -> tuple[str, dict[str, Any]]:
    """Deterministically tag a BPHS rule with category & structured matching keys."""
    combined = f"{title}\n{shloka_text}\n{notes}"
    lower = combined.lower()
    category = spec.default_category
    cond: dict[str, Any] = {}

    found_planets = [p for p in PLANETS if re.search(rf"\b{p}\b", combined, re.I)]
    found_signs = [s for s in SIGNS if re.search(rf"\b{s}\b", combined, re.I)]
    if found_planets:
        cond["planets"] = found_planets
    if found_signs:
        cond["signs"] = found_signs

    # Ch. 24: 144 Bhava Lord Placements (shlokas 1..144 map 1-to-1 to 12x12 matrix)
    if spec.chapter_number == 24:
        category = "bhava_lord_placement"
        first_num_m = re.match(r"^(\d{1,3})", shloka_num)
        if first_num_m:
            s_idx = int(first_num_m.group(1))
            if 1 <= s_idx <= 144:
                cond["lord_house"] = ((s_idx - 1) // 12) + 1
                cond["placed_house"] = ((s_idx - 1) % 12) + 1
        if "lord_house" not in cond:
            m_lord = re.search(
                r"(?:if\s+the\s+|should\s+the\s+|the\s+)?(ascendant|lagna|\d{1,2}(?:st|nd|rd|th)|"
                r"first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)"
                r"\s+lord\b.*?\bin\s+(?:the\s+)?(\d{1,2}(?:st|nd|rd|th)|ascendant|lagna|first|"
                r"second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)",
                lower,
                re.DOTALL,
            )
            if m_lord:
                lord_h = ORDINAL_MAP.get(m_lord.group(1))
                placed_h = ORDINAL_MAP.get(m_lord.group(2))
                if lord_h and placed_h:
                    cond["lord_house"] = lord_h
                    cond["placed_house"] = placed_h

    # Ch. 12-23: House Effects (1st..12th)
    elif 12 <= spec.chapter_number <= 23:
        cond["house"] = spec.chapter_number - 11
        category = "house_effect"

    # Ch. 25: Upagrahas
    elif spec.chapter_number == 25:
        matched_upas = [u for u in UPAGRAHAS if re.search(rf"\b{u}\b", combined, re.I)]
        if matched_upas:
            cond["upagrahas"] = matched_upas
        m_house = re.search(
            r"in\s+the\s+(\d{1,2}(?:st|nd|rd|th)|ascendant)", lower
        )
        if m_house and m_house.group(1) in ORDINAL_MAP:
            cond["house"] = ORDINAL_MAP[m_house.group(1)]

    # Ch. 33: Karakamsa
    elif spec.chapter_number == 33:
        m_kh = re.search(
            r"(\d{1,2}(?:st|nd|rd|th))\s+from\s+karakamsa", lower
        )
        if m_kh and m_kh.group(1) in ORDINAL_MAP:
            cond["house_from_karakamsa"] = ORDINAL_MAP[m_kh.group(1)]

    # Ch. 34: Yoga Karakas by Ascendant
    elif spec.chapter_number == 34:
        m_lagna = re.search(
            r"\b(" + "|".join(SIGNS) + r")\s+ascendant\b", combined, re.I
        )
        if m_lagna:
            cond["lagna_sign"] = m_lagna.group(1).title()
        elif found_signs:
            cond["lagna_sign"] = found_signs[0]

    # Ch. 45: Avasthas
    elif spec.chapter_number == 45:
        matched_avasthas = [
            a for a in AVASTHA_NAMES if re.search(rf"\b{a}(?:avastha)?\b", combined, re.I)
        ]
        if matched_avasthas:
            cond["avasthas"] = matched_avasthas
        m_prim = re.search(
            r"EFFECTS\s+OF\s+(?:THE\s+|AVASTHAS\s+OF\s+)?("
            + "|".join(PLANETS)
            + r"|SU/V|MERCURI)",
            title,
            re.I,
        )
        if m_prim:
            raw_p = m_prim.group(1).upper()
            p_norm = "Sun" if "SU" in raw_p else "Mercury" if "MERCUR" in raw_p else raw_p.title()
            cond["primary_planet"] = p_norm
            cond["avastha_system"] = "Sayanadi"

    return category, cond


def extract_rules_from_chapter(
    spec: ChapterSpec,
    page_texts: list[tuple[int, str]],
) -> list[dict[str, Any]]:
    """Split a cleaned chapter into numbered shloka+Notes rules (or section fallbacks)."""
    # Track approximate page number per character offset
    full_parts: list[str] = []
    page_offsets: list[tuple[int, int]] = []
    cursor = 0
    for p_num, p_text in page_texts:
        if not p_text:
            continue
        page_offsets.append((cursor, p_num))
        full_parts.append(p_text)
        cursor += len(p_text) + 2

    full_chapter = "\n\n".join(full_parts)
    if not full_chapter.strip():
        return []

    def _page_at(offset: int) -> int:
        resolved = spec.start_page
        for off, p_num in page_offsets:
            if off <= offset:
                resolved = p_num
            else:
                break
        return resolved

    raw_matches = list(SHLOKA_START_RE.finditer(full_chapter))
    # Filter out numbered bullet points inside Notes (must be monotonically increasing)
    matches: list[re.Match[str]] = []
    last_num = 0
    for m in raw_matches:
        parts = re.split(r"[-–]", m.group(1).strip())
        head_num = int(parts[0])
        tail_num = int(parts[-1])
        if last_num == 0 and head_num <= 20:
            matches.append(m)
            last_num = tail_num
        elif last_num < head_num <= last_num + 20:
            matches.append(m)
            last_num = tail_num

    rules: list[dict[str, Any]] = []

    if not matches:
        cat, cond = _detect_condition_json(
            spec, "overview", spec.title, full_chapter[:400], ""
        )
        rules.append(
            {
                "rule_code": f"BPHS_CH{spec.chapter_number:02d}_OVERVIEW",
                "chapter_number": spec.chapter_number,
                "shloka_range": "overview",
                "page_number": spec.start_page,
                "rule_category": cat,
                "title": spec.title[:300],
                "condition_json": cond,
                "shloka_text": full_chapter.strip(),
                "commentary_notes": "",
            }
        )
        return rules

    # Capture introductory prose before first numbered shloka if substantive
    intro = full_chapter[: matches[0].start()].strip()
    if len(intro) > 80:
        cat, cond = _detect_condition_json(
            spec, "intro", f"{spec.title} - Intro", intro, ""
        )
        rules.append(
            {
                "rule_code": f"BPHS_CH{spec.chapter_number:02d}_INTRO",
                "chapter_number": spec.chapter_number,
                "shloka_range": "intro",
                "page_number": spec.start_page,
                "rule_category": cat,
                "title": f"{spec.title} — Introduction"[:300],
                "condition_json": cond,
                "shloka_text": intro,
                "commentary_notes": "",
            }
        )

    for i, match in enumerate(matches):
        start_pos = match.start()
        end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(full_chapter)
        block = full_chapter[start_pos:end_pos].strip()
        shloka_num = re.sub(r"\s+", "", match.group(1))
        page_num = _page_at(start_pos)

        # Split Shloka verse text vs translator "Notes :"
        notes_split = re.split(r"(?im)^\s*Notes\s*:\s*", block, maxsplit=1)
        shloka_body = notes_split[0].strip()
        notes_body = notes_split[1].strip() if len(notes_split) > 1 else ""

        first_line = shloka_body.splitlines()[0].strip()
        title = first_line[:290]

        cat, cond = _detect_condition_json(
            spec, shloka_num, title, shloka_body, notes_body
        )
        rule_code = f"BPHS_CH{spec.chapter_number:02d}_S{shloka_num}_{i+1}"

        rules.append(
            {
                "rule_code": rule_code[:128],
                "chapter_number": spec.chapter_number,
                "shloka_range": shloka_num[:64],
                "page_number": page_num,
                "rule_category": cat,
                "title": title,
                "condition_json": cond,
                "shloka_text": shloka_body,
                "commentary_notes": notes_body,
            }
        )

    return rules


async def ingest_pdf(pdf_path: Path) -> None:
    """Parse BPHS PDF and load all chapters, rules, and passages into PostgreSQL."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"BPHS PDF not found at: {pdf_path}")

    doc = pymupdf.open(str(pdf_path))
    total_pages = len(doc)

    chapters_payload: list[BPHSChapter] = []
    rules_payload: list[BPHSRule] = []
    passages_payload: list[BPHSPassage] = []

    for spec in CHAPTER_SPECS:
        page_texts: list[tuple[int, str]] = []
        end_p = min(spec.end_page, total_pages)
        for p_num in range(spec.start_page, end_p + 1):
            cleaned = clean_page_text(doc[p_num - 1].get_text())
            if cleaned:
                page_texts.append((p_num, cleaned))
                passages_payload.append(
                    BPHSPassage(
                        chapter_number=spec.chapter_number,
                        page_number=p_num,
                        chunk_index=1,
                        heading=f"Ch. {spec.chapter_number}: {spec.title} (p. {p_num})"[:300],
                        content=cleaned,
                    )
                )

        chapter_full_text = "\n\n".join(txt for _, txt in page_texts)
        chapters_payload.append(
            BPHSChapter(
                chapter_number=spec.chapter_number,
                title=spec.title,
                start_page=spec.start_page,
                end_page=end_p,
                full_text=chapter_full_text,
            )
        )

        extracted = extract_rules_from_chapter(spec, page_texts)
        for r in extracted:
            rules_payload.append(BPHSRule(**r))

    async with AsyncSessionLocal() as db:
        # Idempotent full refresh of BPHS knowledge base tables
        await db.execute(delete(BPHSPassage))
        await db.execute(delete(BPHSRule))
        await db.execute(delete(BPHSChapter))
        await db.flush()

        db.add_all(chapters_payload)
        await db.flush()
        db.add_all(rules_payload)
        db.add_all(passages_payload)
        await db.commit()

    bhava_lord_tagged = sum(
        1
        for r in rules_payload
        if r.rule_category == "bhava_lord_placement"
        and "lord_house" in r.condition_json
        and "placed_house" in r.condition_json
    )
    print(f"PDF Pages Processed : {total_pages}")
    print(f"BPHS Chapters Stored: {len(chapters_payload)}")
    print(f"BPHS Rules Stored   : {len(rules_payload)}")
    print(f"Ch.24 Tagged Pairs  : {bhava_lord_tagged}")
    print(f"BPHS Passages Stored: {len(passages_payload)}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest BPHS Vol. 1 PDF into PostgreSQL."
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=DEFAULT_PDF_PATH,
        help="Path to BPHS - 1 RSanthanam.pdf",
    )
    args = parser.parse_args()
    asyncio.run(ingest_pdf(args.pdf))


if __name__ == "__main__":
    main()
