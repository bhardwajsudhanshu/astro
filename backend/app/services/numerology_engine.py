"""Deterministic Pythagorean, Chaldean, and Lo Shu Grid Numerology Engine."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Final

from app.models import GenderType
from app.schemas import LoShuCell, LoShuPlane, RawNumerologyData

PYTHAGOREAN_MAP: Final[dict[str, int]] = {
    "A": 1, "J": 1, "S": 1,
    "B": 2, "K": 2, "T": 2,
    "C": 3, "L": 3, "U": 3,
    "D": 4, "M": 4, "V": 4,
    "E": 5, "N": 5, "W": 5,
    "F": 6, "O": 6, "X": 6,
    "G": 7, "P": 7, "Y": 7,
    "H": 8, "Q": 8, "Z": 8,
    "I": 9, "R": 9,
}

# Chaldean assigns 1-8; 9 is considered sacred and not mapped to alphabet letters.
CHALDEAN_MAP: Final[dict[str, int]] = {
    "A": 1, "I": 1, "J": 1, "Q": 1, "Y": 1,
    "B": 2, "K": 2, "R": 2,
    "C": 3, "G": 3, "L": 3, "S": 3,
    "D": 4, "M": 4, "T": 4,
    "E": 5, "H": 5, "N": 5, "X": 5,
    "U": 6, "V": 6, "W": 6,
    "O": 7, "Z": 7,
    "F": 8, "P": 8,
}

VOWELS: Final[frozenset[str]] = frozenset({"A", "E", "I", "O", "U"})
MASTER_NUMBERS: Final[frozenset[int]] = frozenset({11, 22, 33})

# Classic 3x3 Lo Shu Grid layout
LOSHU_LAYOUT: Final[tuple[tuple[int, int, int], ...]] = (
    (4, 9, 2),
    (3, 5, 7),
    (8, 1, 6),
)

LOSHU_PLANET_RULERS: Final[dict[int, str]] = {
    1: "Sun",
    2: "Moon",
    3: "Jupiter",
    4: "Rahu",
    5: "Mercury",
    6: "Venus",
    7: "Ketu",
    8: "Saturn",
    9: "Mars",
}

LOSHU_PLANES: Final[tuple[tuple[str, str, list[int]], ...]] = (
    ("MENTAL_PLANE", "Mental Plane", [4, 9, 2]),
    ("EMOTIONAL_PLANE", "Emotional Plane", [3, 5, 7]),
    ("PRACTICAL_PLANE", "Practical Plane", [8, 1, 6]),
    ("THOUGHT_PLANE", "Thought Plane", [4, 3, 8]),
    ("WILL_PLANE", "Will Plane", [9, 5, 1]),
    ("ACTION_PLANE", "Action Plane", [2, 7, 6]),
    ("RAJ_YOG_PLANE", "Raj Yog (Golden) Plane", [4, 5, 6]),
    ("BUSINESS_PLANE", "Business (Silver) Plane", [2, 5, 8]),
)


def _digit_sum(value: int) -> int:
    return sum(int(ch) for ch in str(abs(value)))


def _reduce_single(value: int) -> int:
    """Reduce any positive integer to a single digit 1..9."""
    current = abs(value)
    if current == 0:
        return 1
    while current > 9:
        current = _digit_sum(current)
    return current


def _reduce_preserving_master(value: int) -> int:
    """Reduce an integer while preserving Master Numbers 11, 22, and 33."""
    current = abs(value)
    while current > 9 and current not in MASTER_NUMBERS:
        current = _digit_sum(current)
    return current


class NumerologyEngine:
    """Deterministic Vedic Lo Shu, Pythagorean, and Chaldean Numerology calculator."""

    def calculate(
        self,
        full_name: str,
        dob: date,
        gender: GenderType = GenderType.MALE,
        reference_year: int | None = None,
    ) -> RawNumerologyData:
        """Compute all numerology numbers and the 3x3 Lo Shu Grid deterministically."""
        cleaned_letters = [ch for ch in full_name.upper() if "A" <= ch <= "Z"]

        # 1. Mulank (Psychic / Driver) & Bhagyank (Destiny / Conductor)
        mulank = _reduce_single(dob.day)
        dob_digits_str = f"{dob.day:02d}{dob.month:02d}{dob.year:04d}"
        bhagyank = _reduce_single(sum(int(d) for d in dob_digits_str))

        # 2. Kua Number (Lo Shu)
        year_reduced = _reduce_single(sum(int(d) for d in f"{dob.year:04d}"))
        if gender == GenderType.FEMALE:
            kua = _reduce_single(year_reduced + 4)
            if kua == 5:
                kua = 8
        else:
            kua = _reduce_single(11 - year_reduced)
            if kua == 5:
                kua = 2

        # 3. Pythagorean Life Path (reduce day, month, year components, then sum)
        day_comp = _reduce_preserving_master(dob.day)
        month_comp = _reduce_preserving_master(dob.month)
        year_comp = _reduce_preserving_master(_digit_sum(dob.year))
        life_path = _reduce_preserving_master(day_comp + month_comp + year_comp)

        # 4. Pythagorean Name Numbers (Expression, Soul Urge, Personality)
        expr_sum = sum(PYTHAGOREAN_MAP[ch] for ch in cleaned_letters)
        vowel_sum = sum(
            PYTHAGOREAN_MAP[ch] for ch in cleaned_letters if ch in VOWELS
        )
        cons_sum = sum(
            PYTHAGOREAN_MAP[ch] for ch in cleaned_letters if ch not in VOWELS
        )
        pyth_expression = _reduce_preserving_master(expr_sum) if expr_sum else 1
        pyth_soul_urge = _reduce_preserving_master(vowel_sum) if vowel_sum else 1
        pyth_personality = _reduce_preserving_master(cons_sum) if cons_sum else 1

        # 5. Chaldean Name Numbers (Compound & Single)
        chaldean_compound = sum(CHALDEAN_MAP[ch] for ch in cleaned_letters)
        chaldean_single = (
            _reduce_single(chaldean_compound) if chaldean_compound > 0 else 1
        )

        # 6. Personal Year Cycle
        target_year = reference_year or datetime.now(timezone.utc).year
        personal_year = _reduce_single(
            _digit_sum(dob.day) + _digit_sum(dob.month) + _digit_sum(target_year)
        )

        # 7. Lo Shu Grid Matrix & Frequency Distribution
        counts: dict[int, int] = {n: 0 for n in range(1, 10)}
        for ch in dob_digits_str:
            digit = int(ch)
            if 1 <= digit <= 9:
                counts[digit] += 1

        # Add Mulank only for compound birth days (11-19, 21-29, 31) to avoid double-counting 1..9
        if dob.day >= 10 and dob.day not in (10, 20, 30):
            counts[mulank] += 1

        # Always include Bhagyank (Destiny Number) in the Vedic Lo Shu Grid
        counts[bhagyank] += 1

        loshu_matrix = [list(row) for row in LOSHU_LAYOUT]
        loshu_cells: dict[str, LoShuCell] = {}
        present_numbers: list[int] = []
        repeating_numbers: dict[str, int] = {}
        missing_numbers: list[int] = []

        for num in range(1, 10):
            cnt = counts[num]
            is_present = cnt > 0
            loshu_cells[str(num)] = LoShuCell(
                number=num,
                count=cnt,
                is_present=is_present,
                planet_ruler=LOSHU_PLANET_RULERS[num],
            )
            if is_present:
                present_numbers.append(num)
                if cnt > 1:
                    repeating_numbers[str(num)] = cnt
            else:
                missing_numbers.append(num)

        planes: list[LoShuPlane] = []
        for code, name, nums in LOSHU_PLANES:
            present_in_plane = sum(1 for n in nums if counts[n] > 0)
            planes.append(
                LoShuPlane(
                    code=code,
                    name=name,
                    numbers=nums,
                    is_active=present_in_plane == 3,
                    completion_ratio=round(present_in_plane / 3.0, 2),
                )
            )

        return RawNumerologyData(
            full_name=full_name.strip(),
            dob=dob,
            mulank=mulank,
            bhagyank=bhagyank,
            kua_number=kua,
            life_path_number=life_path,
            pythagorean_expression=pyth_expression,
            pythagorean_soul_urge=pyth_soul_urge,
            pythagorean_personality=pyth_personality,
            chaldean_name_number=chaldean_single,
            chaldean_compound_number=chaldean_compound,
            personal_year=personal_year,
            loshu_matrix=loshu_matrix,
            loshu_cells=loshu_cells,
            present_numbers=present_numbers,
            repeating_numbers=repeating_numbers,
            missing_numbers=missing_numbers,
            planes=planes,
        )
