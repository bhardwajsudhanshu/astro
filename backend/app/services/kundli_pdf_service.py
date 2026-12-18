"""Server-side branded BPHS & Comprehensive Sanatan-style Kundli PDF Generator (zero runtime AI tokens)."""

from __future__ import annotations

import io
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Literal

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models import LanguageCode
from app.schemas import (
    BPHSMatchedDossier,
    BPHSRuleMatch,
    BirthProfileRead,
    ChartData,
    HousePlacement,
    KundliAIInterpretation,
    PlanetPosition,
    RawKundliData,
)
from app.services.hindi_pdf_builder import generate_hindi_kundli_pdf
from app.services.kundli_narrative_bank import (
    ASCENDANT_REPORTS,
    PLANET_META,
    YOGINI_INTERPRETATIONS,
    build_life_area_sections,
    build_planet_house_profile,
    build_planet_sign_profile,
    build_yogini_subperiod_note,
)

SAFFRON = colors.HexColor("#E8710A")
SAFFRON_DARK = colors.HexColor("#B45309")
INDIGO_DEEP = colors.HexColor("#1C2245")
GOLD = colors.HexColor("#D4AF37")
GOLD_LIGHT = colors.HexColor("#FFF9DF")
CHART_BG = colors.HexColor("#FFF7BC")
ROSE_TINT = colors.HexColor("#FFF0F3")
CREAM_BOX = colors.HexColor("#FFFDF5")
SLATE_TEXT = colors.HexColor("#1F2437")
MUTED_TEXT = colors.HexColor("#5B627B")
BORDER_SOFT = colors.HexColor("#E5B567")
RED_TINT = colors.HexColor("#FEE2E2")
GREEN_TINT = colors.HexColor("#DCFCE7")

PLANET_ABBR: dict[str, str] = {
    "Sun": "Su",
    "Moon": "Mo",
    "Mars": "Ma",
    "Mercury": "Me",
    "Jupiter": "Ju",
    "Venus": "Ve",
    "Saturn": "Sa",
    "Rahu": "Ra",
    "Ketu": "Ke",
}


def _short_planet_label(tag: str) -> str:
    """Abbreviate canonical planet names cleanly for compact PDF diagrams."""
    return PLANET_ABBR.get(tag, tag)

RASHI_SHORT: tuple[str, ...] = (
    "Ari", "Tau", "Gem", "Can", "Leo", "Vir",
    "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis",
)


def _safe_text(value: object) -> str:
    """Escape XML special characters and strip control bytes for ReportLab Paragraph."""
    s = "" if value is None else str(value)
    cleaned = "".join(
        ch if (ch == "\n" or ch == "\t" or ord(ch) >= 32) else " "
        for ch in s
    )
    return escape(cleaned).replace("\n", "<br/>")


def _resolve_fonts() -> tuple[str, str]:
    """Register Unicode TTF font for English + Devanagari script support."""
    candidates = [
        Path(r"C:\Windows\Fonts\Nirmala.ttc"),
        Path(r"C:\Windows\Fonts\Nirmala.ttf"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for path in candidates:
        if path.is_file():
            font_name = f"AstroUnicode_{path.stem}"
            if font_name not in pdfmetrics.getRegisteredFontNames():
                try:
                    if path.suffix.lower() == ".ttc":
                        pdfmetrics.registerFont(TTFont(font_name, str(path), subfontIndex=0))
                    else:
                        pdfmetrics.registerFont(TTFont(font_name, str(path)))
                except Exception:
                    continue
            return font_name, font_name
    return "Helvetica", "Helvetica-Bold"


class KundliPdfService:
    """Generates a comprehensive ~70-86 page branded Vedic + KP + BPHS Kundli PDF."""

    def __init__(self) -> None:
        self.font_regular, self.font_bold = _resolve_fonts()
        base = getSampleStyleSheet()
        self.styles = {
            "cover_title": ParagraphStyle(
                "CoverTitle", parent=base["Heading1"], fontName=self.font_bold,
                fontSize=24, leading=30, textColor=GOLD, alignment=TA_CENTER,
            ),
            "cover_sub": ParagraphStyle(
                "CoverSub", parent=base["Normal"], fontName=self.font_regular,
                fontSize=11.5, leading=16, textColor=colors.white, alignment=TA_CENTER,
            ),
            "section_pill": ParagraphStyle(
                "SectionPill", parent=base["Heading2"], fontName=self.font_bold,
                fontSize=13.5, leading=17, textColor=SAFFRON, alignment=TA_CENTER,
            ),
            "h2": ParagraphStyle(
                "H2", parent=base["Heading2"], fontName=self.font_bold,
                fontSize=12.0, leading=15.5, textColor=INDIGO_DEEP,
                spaceBefore=8, spaceAfter=5, alignment=TA_LEFT,
            ),
            "h3": ParagraphStyle(
                "H3", parent=base["Heading3"], fontName=self.font_bold,
                fontSize=10.2, leading=13.5, textColor=SAFFRON_DARK,
                spaceBefore=5, spaceAfter=3,
            ),
            "body": ParagraphStyle(
                "Body", parent=base["Normal"], fontName=self.font_regular,
                fontSize=9.2, leading=13.5, textColor=SLATE_TEXT, spaceAfter=5,
            ),
            "quote": ParagraphStyle(
                "Quote", parent=base["Normal"], fontName=self.font_bold,
                fontSize=9.5, leading=13, textColor=INDIGO_DEEP, alignment=TA_CENTER,
            ),
            "small": ParagraphStyle(
                "Small", parent=base["Normal"], fontName=self.font_regular,
                fontSize=7.8, leading=10.2, textColor=SLATE_TEXT,
            ),
            "small_bold": ParagraphStyle(
                "SmallBold", parent=base["Normal"], fontName=self.font_bold,
                fontSize=7.8, leading=10.2, textColor=INDIGO_DEEP,
            ),
            "th": ParagraphStyle(
                "TH", parent=base["Normal"], fontName=self.font_bold,
                fontSize=7.8, leading=10.2, textColor=colors.white,
            ),
        }

    def _p(self, text: object, style: str = "body") -> Paragraph:
        return Paragraph(_safe_text(text), self.styles[style])

    def _section_banner(self, title: str) -> Table:
        tbl = Table(
            [[Paragraph(_safe_text(title), self.styles["section_pill"])]],
            colWidths=[480],
        )
        tbl.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1.4, SAFFRON),
            ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ]))
        return tbl

    def _styled_table(
        self,
        headers: list[str] | None,
        rows: list[list[object]],
        col_widths: list[float],
        pad_v: int = 4,
    ) -> Table:
        data: list[list[Paragraph]] = []
        if headers:
            data.append([self._p(h, "th") for h in headers])
        for row in rows:
            data.append([self._p(cell, "small") for cell in row])

        tbl = Table(data, colWidths=col_widths, repeatRows=1 if headers else 0)
        cmds: list[tuple] = [
            ("GRID", (0, 0), (-1, -1), 0.35, BORDER_SOFT),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), pad_v),
            ("BOTTOMPADDING", (0, 0), (-1, -1), pad_v),
        ]
        if headers:
            cmds.append(("BACKGROUND", (0, 0), (-1, 0), SAFFRON))
            start_row = 1
        else:
            start_row = 0
        for idx in range(start_row, len(data)):
            bg = ROSE_TINT if (idx - start_row) % 2 == 1 else colors.white
            cmds.append(("BACKGROUND", (0, idx), (-1, idx), bg))
        tbl.setStyle(TableStyle(cmds))
        return tbl

    def _quote_box(self, text: str, label: str = "") -> Table:
        content = f'"{_safe_text(text)}"' + (f"<br/><font size='7.5' color='#5B627B'>{_safe_text(label)}</font>" if label else "")
        tbl = Table([[Paragraph(content, self.styles["quote"])]], colWidths=[480])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT),
            ("BOX", (0, 0), (-1, -1), 0.9, GOLD),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ]))
        return tbl

    def _draw_chart(
        self,
        chart: ChartData,
        title: str,
        chart_style: Literal["north", "south"] = "north",
        size: float = 205.0,
    ) -> Drawing:
        """Render vector Vedic chart (D2 Hora Split, North Diamond, or South Square)."""
        if chart.chart_type == "D2":
            return self._draw_d2_hora_chart(chart, title, size=size)
        if chart_style == "south":
            return self._draw_south_chart(chart, title, size=size)
        return self._draw_north_chart(chart, title, size=size)

    def _draw_north_chart(self, chart: ChartData, title: str, size: float = 205.0) -> Drawing:
        pad_top = 18.0
        pad = 6.0
        w = size
        h = size + pad_top
        d = Drawing(w, h)
        s = w - 2 * pad
        x0, y0 = pad, pad
        x1, y1 = x0 + s, y0 + s
        xm, ym = x0 + s / 2.0, y0 + s / 2.0

        d.add(String(w / 2.0, h - 13, title, fontName=self.font_bold, fontSize=8.5, fillColor=INDIGO_DEEP, textAnchor="middle"))
        d.add(Rect(x0, y0, s, s, fillColor=CHART_BG, strokeColor=SAFFRON, strokeWidth=1.4))
        for lx1, ly1, lx2, ly2 in (
            (x0, y0, x1, y1),
            (x0, y1, x1, y0),
            (xm, y1, x0, ym),
            (x0, ym, xm, y0),
            (xm, y0, x1, ym),
            (x1, ym, xm, y1),
        ):
            d.add(Line(lx1, ly1, lx2, ly2, strokeColor=GOLD, strokeWidth=1.0))

        sign_pos: dict[int, tuple[float, float]] = {
            1: (xm, y0 + 0.56 * s),
            2: (x0 + 0.25 * s, y0 + 0.78 * s),
            3: (x0 + 0.16 * s, y0 + 0.71 * s),
            4: (x0 + 0.43 * s, ym - 3),
            5: (x0 + 0.16 * s, y0 + 0.25 * s),
            6: (x0 + 0.25 * s, y0 + 0.17 * s),
            7: (xm, y0 + 0.39 * s),
            8: (x0 + 0.75 * s, y0 + 0.17 * s),
            9: (x0 + 0.84 * s, y0 + 0.25 * s),
            10: (x0 + 0.57 * s, ym - 3),
            11: (x0 + 0.84 * s, y0 + 0.71 * s),
            12: (x0 + 0.75 * s, y0 + 0.78 * s),
        }
        planet_pos: dict[int, tuple[float, float]] = {
            1: (xm, y0 + 0.76 * s),
            2: (x0 + 0.25 * s, y0 + 0.90 * s),
            3: (x0 + 0.08 * s, y0 + 0.75 * s),
            4: (x0 + 0.25 * s, ym),
            5: (x0 + 0.08 * s, y0 + 0.25 * s),
            6: (x0 + 0.25 * s, y0 + 0.08 * s),
            7: (xm, y0 + 0.22 * s),
            8: (x0 + 0.75 * s, y0 + 0.08 * s),
            9: (x0 + 0.92 * s, y0 + 0.25 * s),
            10: (x0 + 0.75 * s, ym),
            11: (x0 + 0.92 * s, y0 + 0.75 * s),
            12: (x0 + 0.75 * s, y0 + 0.90 * s),
        }

        scale_f = size / 210.0
        for house in chart.houses:
            hno = house.house_number
            sx, sy = sign_pos[hno]
            d.add(String(sx, sy, str(house.sign_index), fontName=self.font_bold, fontSize=7.2 * scale_f, fillColor=INDIGO_DEEP, textAnchor="middle"))
            px, py = planet_pos[hno]
            pl_list = [_short_planet_label(p) for p in house.planets_in_house]
            if pl_list:
                lines = [" ".join(pl_list[i:i + 2]) for i in range(0, len(pl_list), 2)]
                start_y = py + (len(lines) - 1) * 4.5 * scale_f
                for li, line in enumerate(lines[:3]):
                    d.add(String(px, start_y - li * 9.0 * scale_f, line, fontName=self.font_bold, fontSize=7.0 * scale_f, fillColor=SLATE_TEXT, textAnchor="middle"))
        return d

    def _draw_south_chart(self, chart: ChartData, title: str, size: float = 205.0) -> Drawing:
        pad_top = 18.0
        pad = 6.0
        w = size
        h = size + pad_top
        d = Drawing(w, h)
        s = w - 2 * pad
        cell = s / 4.0
        d.add(String(w / 2.0, h - 13, title, fontName=self.font_bold, fontSize=8.5, fillColor=INDIGO_DEEP, textAnchor="middle"))

        grid_coords: dict[int, tuple[int, int]] = {
            12: (0, 3), 1: (1, 3), 2: (2, 3), 3: (3, 3),
            11: (0, 2),                       4: (3, 2),
            10: (0, 1),                       5: (3, 1),
            9:  (0, 0), 8: (1, 0), 7: (2, 0), 6: (3, 0),
        }
        by_sign_planets: dict[int, list[str]] = {s_i: [] for s_i in range(1, 13)}
        asc_signs: set[int] = set()
        for ho in chart.houses:
            by_sign_planets[ho.sign_index].extend(_short_planet_label(p) for p in ho.planets_in_house)
            if ho.house_number == 1:
                asc_signs.add(ho.sign_index)

        d.add(Rect(pad + cell, pad + cell, 2 * cell, 2 * cell, fillColor=CREAM_BOX, strokeColor=GOLD, strokeWidth=1.0))
        d.add(String(w / 2.0, pad + 2.05 * cell, title, fontName=self.font_bold, fontSize=8.0, fillColor=INDIGO_DEEP, textAnchor="middle"))
        d.add(String(w / 2.0, pad + 1.7 * cell, f"Lagna: {chart.ascendant_sign_name}", fontName=self.font_regular, fontSize=7.2, fillColor=SAFFRON_DARK, textAnchor="middle"))

        for sign_idx, (col, row) in grid_coords.items():
            cx = pad + col * cell
            cy = pad + row * cell
            occ = by_sign_planets.get(sign_idx, [])
            is_asc_box = sign_idx in asc_signs or sign_idx == chart.ascendant_sign_index
            d.add(Rect(cx, cy, cell, cell, fillColor=CHART_BG, strokeColor=SAFFRON, strokeWidth=1.0))
            d.add(String(cx + 4, cy + cell - 10, f"{sign_idx} {RASHI_SHORT[sign_idx - 1]}", fontName=self.font_bold, fontSize=6.5, fillColor=INDIGO_DEEP))
            if is_asc_box:
                d.add(String(cx + cell - 15, cy + cell - 10, "Asc", fontName=self.font_bold, fontSize=6.5, fillColor=SAFFRON_DARK))
            if occ:
                lines = [" ".join(occ[i:i + 2]) for i in range(0, len(occ), 2)]
                for li, line in enumerate(lines[:3]):
                    d.add(String(cx + cell / 2.0, cy + cell - 21 - li * 8.5, line, fontName=self.font_bold, fontSize=6.8, fillColor=SLATE_TEXT, textAnchor="middle"))
        return d

    def _draw_d2_hora_chart(self, chart: ChartData, title: str, size: float = 205.0) -> Drawing:
        """Render diagonal Cancer(4)/Leo(5) Hora chart."""
        pad_top = 18.0
        pad = 6.0
        w = size
        h = size + pad_top
        d = Drawing(w, h)
        s = w - 2 * pad
        x0, y0 = pad, pad
        x1, y1 = x0 + s, y0 + s
        d.add(String(w / 2.0, h - 13, title, fontName=self.font_bold, fontSize=8.5, fillColor=INDIGO_DEEP, textAnchor="middle"))
        d.add(Polygon([x0, y1, x1, y1, x0, y0], fillColor=CHART_BG, strokeColor=SAFFRON, strokeWidth=1.2))
        d.add(Polygon([x1, y1, x1, y0, x0, y0], fillColor=CREAM_BOX, strokeColor=SAFFRON, strokeWidth=1.2))

        sign_planets = {ho.sign_index: [_short_planet_label(p) for p in ho.planets_in_house] for ho in chart.houses}
        top_sign = chart.ascendant_sign_index if chart.ascendant_sign_index in (4, 5) else 4
        bot_sign = 5 if top_sign == 4 else 4

        top_occ = sign_planets.get(top_sign, [])
        bot_occ = sign_planets.get(bot_sign, [])
        d.add(String(x0 + 0.30 * s, y0 + 0.78 * s, f"{top_sign} ({RASHI_SHORT[top_sign - 1]})", fontName=self.font_bold, fontSize=8.0, fillColor=INDIGO_DEEP, textAnchor="middle"))
        for i, pl in enumerate([" ".join(top_occ[j:j + 3]) for j in range(0, len(top_occ), 3)]):
            d.add(String(x0 + 0.30 * s, y0 + 0.65 * s - i * 11, pl, fontName=self.font_bold, fontSize=7.6, fillColor=SLATE_TEXT, textAnchor="middle"))

        d.add(String(x0 + 0.70 * s, y0 + 0.25 * s, f"{bot_sign} ({RASHI_SHORT[bot_sign - 1]})", fontName=self.font_bold, fontSize=8.0, fillColor=INDIGO_DEEP, textAnchor="middle"))
        for i, pl in enumerate([" ".join(bot_occ[j:j + 3]) for j in range(0, len(bot_occ), 3)]):
            d.add(String(x0 + 0.70 * s, y0 + 0.14 * s + i * 11, pl, fontName=self.font_bold, fontSize=7.6, fillColor=SLATE_TEXT, textAnchor="middle"))
        return d

    def _draw_ashtakvarga_chart(
        self,
        title: str,
        asc_sign_idx: int,
        totals_by_sign: list[int],
        size: float = 195.0,
    ) -> Drawing:
        """Render North Indian Diamond chart filled with Ashtakvarga bindus."""
        houses = [
            HousePlacement(
                house_number=h,
                sign_index=((asc_sign_idx - 1 + h - 1) % 12) + 1,
                sign_name="",
                sign_lord="",
                cusp_longitude=0.0,
                planets_in_house=[str(totals_by_sign[((asc_sign_idx - 1 + h - 1) % 12)])],
            )
            for h in range(1, 13)
        ]
        fake = ChartData(
            chart_type="D1",
            ascendant_sign_index=asc_sign_idx,
            ascendant_sign_name="",
            houses=houses,
        )
        return self._draw_north_chart(fake, title, size=size)

    def _page_decor(self, canvas, doc) -> None:  # type: ignore[no-untyped-def]
        w, h = A4
        canvas.saveState()
        canvas.setStrokeColor(SAFFRON)
        canvas.setLineWidth(1.5)
        canvas.rect(20, 20, w - 40, h - 40)
        canvas.setStrokeColor(GOLD)
        canvas.setLineWidth(0.6)
        canvas.rect(24, 24, w - 48, h - 48)
        canvas.setFont(self.font_regular, 8)
        canvas.setFillColor(MUTED_TEXT)
        canvas.drawString(34, 30, "AstroAI Comprehensive Vedic, KP & BPHS Vol. 1 Report")
        canvas.drawRightString(w - 34, 30, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    def generate_pdf(
        self,
        profile_name: str,
        birth_profile: BirthProfileRead | None,
        raw_kundli: RawKundliData,
        dossier: BPHSMatchedDossier,
        ai_interpretation: KundliAIInterpretation | None = None,
        chart_style: Literal["north", "south"] = "north",
        language: LanguageCode = LanguageCode.EN,
    ) -> bytes:
        """Generate complete multi-section ~65-86 page branded Vedic + KP + BPHS Kundli PDF."""
        if language == LanguageCode.HI:
            return generate_hindi_kundli_pdf(
                profile_name=profile_name,
                birth_profile=birth_profile,
                raw_kundli=raw_kundli,
                dossier=dossier,
                ai_interpretation=ai_interpretation,
                chart_style=chart_style,
            )
        local_dt = datetime.fromisoformat(raw_kundli.birth_datetime_local)
        dob_val = birth_profile.dob if birth_profile is not None else local_dt.date()
        tob_val = birth_profile.tob if birth_profile is not None else local_dt.time()
        place_val = birth_profile.place_name if birth_profile is not None else "Coordinates Only"
        lat_val = birth_profile.latitude if birth_profile is not None else raw_kundli.latitude
        lon_val = birth_profile.longitude if birth_profile is not None else raw_kundli.longitude
        tz_val = birth_profile.timezone_offset if birth_profile is not None else raw_kundli.timezone_offset

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=48,
            rightMargin=48,
            topMargin=42,
            bottomMargin=44,
            title=f"AstroAI Complete Kundli - {profile_name}",
            author="AstroAI Vedic Engine",
        )
        ext = raw_kundli.comprehensive_extras
        bphs = raw_kundli.bphs_extended
        story: list[object] = []

        # PAGE 1: COVER PAGE
        cover_hdr = Table(
            [[self._p("SRI GANESHAYA NAMAH  |  BRIHAT PARASHARA HORA SHASTRA & KP", "cover_sub")]],
            colWidths=[480],
        )
        cover_hdr.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), INDIGO_DEEP),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ]))
        story.append(Spacer(1, 35))
        story.append(cover_hdr)
        story.append(Spacer(1, 22))

        title_card = Table(
            [
                [self._p("COMPLETE VEDIC KUNDLI & LIFE PREDICTION REPORT", "cover_title")],
                [self._p("Vedic Jyotish  •  Shodashvarga  •  KP System  •  Ashtakvarga  •  Dashas  •  Doshas & Remedies", "cover_sub")],
            ],
            colWidths=[480],
        )
        title_card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), INDIGO_DEEP),
            ("BOX", (0, 0), (-1, -1), 2.0, GOLD),
            ("TOPPADDING", (0, 0), (-1, -1), 24),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 24),
            ("LEFTPADDING", (0, 0), (-1, -1), 18),
            ("RIGHTPADDING", (0, 0), (-1, -1), 18),
        ]))
        story.append(title_card)
        story.append(Spacer(1, 22))

        lagna_drawing = self._draw_chart(raw_kundli.d1_chart, "Janma Kundali (Lagna Chart)", chart_style=chart_style, size=195)
        story.append(Table([[lagna_drawing]], colWidths=[480], style=TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")])))
        story.append(Spacer(1, 18))

        cover_meta = [
            ["Native Name", profile_name, "Lagna (Ascendant)", f"{raw_kundli.ascendant.sign_name} ({raw_kundli.ascendant.formatted_degree})"],
            ["Date of Birth", dob_val.strftime("%d/%m/%Y"), "Rashi (Moon Sign)", f"{raw_kundli.planets['Moon'].sign_name} ({raw_kundli.planets['Moon'].nakshatra.name}-{raw_kundli.planets['Moon'].nakshatra.pada})"],
            ["Time of Birth", tob_val.strftime("%H:%M:%S"), "Active Vimshottari", f"{raw_kundli.vimshottari_dasha.current_active.mahadasha} MD / {raw_kundli.vimshottari_dasha.current_active.antardasha} AD"],
            ["Place of Birth", place_val, "Matched BPHS Rules", f"{dossier.total_rules_matched} Rules (BPHS Vol. 1)"],
        ]
        story.append(self._styled_table(None, cover_meta, [95, 145, 95, 145], pad_v=6))
        story.append(PageBreak())

        # PAGE 2: BASIC DETAILS, PANCHANG, AVAKAHADA & GHAT CHAKRA
        story.append(self._section_banner("Basic Birth, Panchang & Astrological Details"))
        story.append(Spacer(1, 10))
        if ext is not None:
            lat_dms = f"{int(abs(lat_val))} {'N' if lat_val >= 0 else 'S'} {int((abs(lat_val)%1)*60)}"
            lon_dms = f"{int(abs(lon_val))} {'E' if lon_val >= 0 else 'W'} {int((abs(lon_val)%1)*60)}"
            tz_sign = "+" if tz_val >= 0 else "-"
            tz_abs = abs(tz_val)
            tz_str = f"{tz_sign}{int(tz_abs):02d}:{int(round((tz_abs%1)*60)):02d}"

            basic_rows = [
                ["Date of Birth", dob_val.strftime("%d/%m/%Y")],
                ["Time of Birth", tob_val.strftime("%H:%M")],
                ["Place of Birth", place_val],
                ["Latitude", lat_dms],
                ["Longitude", lon_dms],
                ["Timezone", tz_str],
                ["Ayanamsha", ext.panchang.ayanamsa_dms],
                ["Sunrise", ext.panchang.sunrise],
                ["Sunset", ext.panchang.sunset],
            ]
            panch_rows = [
                ["Tithi", ext.panchang.tithi],
                ["Yog", ext.panchang.yog],
                ["Nakshatra", ext.panchang.nakshatra],
                ["Karan", ext.panchang.karan],
                ["Paksha / Vaara", f"{ext.panchang.paksha} / {ext.panchang.vaara}"],
            ]
            ghat_rows = [
                ["Month", ext.ghat_chakra.month],
                ["Tithi", ext.ghat_chakra.tithi],
                ["Day", ext.ghat_chakra.day],
                ["Nakshatra", ext.ghat_chakra.nakshatra],
                ["Yog", ext.ghat_chakra.yog],
                ["Karan", ext.ghat_chakra.karan],
                ["Prahar", ext.ghat_chakra.prahar],
            ]
            ava_rows = [
                ["Varna", ext.avakahada.varna],
                ["Vashya", ext.avakahada.vashya],
                ["Yoni", ext.avakahada.yoni],
                ["Gan", ext.avakahada.gan],
                ["Nadi", ext.avakahada.nadi],
                ["Sign", ext.avakahada.sign],
                ["Sign Lord", ext.avakahada.sign_lord],
                ["Nakshatra", ext.avakahada.nakshatra],
                ["Nakshatra Lord", ext.avakahada.nakshatra_lord],
                ["Charan", str(ext.avakahada.charan)],
                ["Yunja", ext.avakahada.yunja],
                ["Tatva", ext.avakahada.tatva],
                ["Name Alphabet", ext.avakahada.name_alphabet],
                ["Paya", ext.avakahada.paya],
            ]

            left_col = [
                self._p("Basic Details", "h2"),
                self._styled_table(None, basic_rows, [90, 140], pad_v=4),
                Spacer(1, 10),
                self._p("Ghat Chakra", "h2"),
                self._styled_table(None, ghat_rows, [90, 140], pad_v=4),
            ]
            right_col = [
                self._p("Panchang Details", "h2"),
                self._styled_table(None, panch_rows, [90, 140], pad_v=4),
                Spacer(1, 10),
                self._p("Avakahada (Astrological) Details", "h2"),
                self._styled_table(None, ava_rows, [90, 140], pad_v=4),
            ]
            two_col = Table([[left_col, right_col]], colWidths=[240, 240])
            two_col.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
            story.append(two_col)
        story.append(PageBreak())

        # PAGE 3: PLANETARY POSITIONS & FAVORABILITY CARDS
        story.append(self._section_banner("Planetary Positions & Favorability Overview"))
        story.append(Spacer(1, 10))
        planet_rows: list[list[object]] = []
        avastha_map = {pname: av.baladi for pname, av in bphs.avasthas.items()} if bphs else {}
        for pname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
            p = raw_kundli.planets[pname]
            planet_rows.append([
                pname,
                "Yes" if p.is_retrograde else "--",
                p.sign_name,
                p.formatted_degree,
                p.sign_lord,
                p.nakshatra.name,
                p.nakshatra.lord,
                str(p.nakshatra.pada),
                str(p.whole_sign_house),
                f"{avastha_map.get(pname, '-')}" + (" (Combust)" if p.is_combust else ""),
            ])
        asc = raw_kundli.ascendant
        planet_rows.append([
            "Ascendant", "--", asc.sign_name, asc.formatted_degree, asc.sign_lord,
            asc.nakshatra.name, asc.nakshatra.lord, str(asc.nakshatra.pada), "1", "Rising Degree",
        ])
        story.append(self._styled_table(
            ["Planets", "R", "Sign", "Degrees", "Sign Lord", "Nakshatra", "Nak. Lord", "Charan", "House", "Awastha"],
            planet_rows,
            [52, 22, 56, 48, 48, 66, 46, 30, 34, 78],
            pad_v=5,
        ))
        story.append(Spacer(1, 14))

        if ext is not None:
            story.append(self._p("Planetary Favorability Profile", "h2"))
            card_rows: list[list[Table]] = []
            cards = ext.favorability_cards
            for i in range(0, len(cards), 3):
                row_cells = []
                for card in cards[i:i + 3]:
                    color_hex = "#15803D" if "Highly" in card.status or card.status == "Favorable" else ("#0284C7" if card.status == "Neutral" else "#B91C1C")
                    box = Table([[
                        Paragraph(
                            f"<b>{_safe_text(card.planet)}</b><br/>"
                            f"<font size='8'>{_safe_text(card.sign)} • {_safe_text(card.nakshatra)}</font><br/>"
                            f"<font size='8'>House {card.house} • {_safe_text(card.dignity)}</font><br/>"
                            f"<font color='{color_hex}'><b>{_safe_text(card.status)}</b></font>",
                            self.styles["small"],
                        )
                    ]], colWidths=[152])
                    box.setStyle(TableStyle([
                        ("BOX", (0, 0), (-1, -1), 0.7, BORDER_SOFT),
                        ("BACKGROUND", (0, 0), (-1, -1), CREAM_BOX),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ]))
                    row_cells.append(box)
                while len(row_cells) < 3:
                    row_cells.append(Table([[""]], colWidths=[152]))
                card_rows.append(row_cells)
            story.append(Table(card_rows, colWidths=[160, 160, 160], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4)])))
        story.append(PageBreak())

        # PAGE 4: PERMANENT, TEMPORAL & FIVE-FOLD FRIENDSHIP MATRICES
        if ext is not None:
            story.append(self._section_banner("Panchadha Maitri — Planetary Friendship Tables"))
            story.append(Spacer(1, 8))
            f_pl = ext.friendships.planets
            hdr = ["Planets"] + f_pl
            w_f = [60.0] + [60.0] * len(f_pl)
            for label, mat in (
                ("Permanent Friendship (Naisargika Maitri)", ext.friendships.permanent),
                ("Temporal Friendship (Tatkalika Maitri)", ext.friendships.temporal),
                ("Composite Five-Fold Friendship (Panchadha Maitri)", ext.friendships.composite),
            ):
                story.append(self._p(label, "h2"))
                mrows = [[p1] + [mat[p1][p2] for p2 in f_pl] for p1 in f_pl]
                story.append(self._styled_table(hdr, mrows, w_f, pad_v=4))
                story.append(Spacer(1, 8))
            story.append(PageBreak())

        # PAGES 5-7: HOROSCOPE CHARTS & HOUSE CUSPS / CHALIT
        story.append(self._section_banner("Horoscope Charts & House Cusps (Bhav Sandhi)"))
        story.append(Spacer(1, 8))
        if ext is not None:
            c_d1 = self._draw_chart(raw_kundli.d1_chart, "Lagna Chart (D1)", chart_style=chart_style, size=205)
            c_mo = self._draw_chart(ext.moon_chart, "Moon Chart (Chandra)", chart_style=chart_style, size=205)
            c_d9 = self._draw_chart(raw_kundli.d9_chart, "Navamsa Chart (D9)", chart_style=chart_style, size=205)
            c_su = self._draw_chart(ext.sun_chart, "Sun Chart (Surya)", chart_style=chart_style, size=205)
            story.append(Table([[c_d1, c_mo], [c_d9, c_su]], colWidths=[240, 240], style=TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 6)])))
            story.append(PageBreak())

            story.append(self._p(f"House Cusps & Sandhi  (Ascendant: {raw_kundli.ascendant.formatted_degree}  |  Midheaven: {ext.midheaven_dms})", "h2"))
            cusp_rows = [
                [str(item.house), item.madhya_sign, item.madhya_deg_dms, item.sandhi_sign, item.sandhi_deg_dms]
                for item in ext.house_cusps_and_sandhi
            ]
            story.append(self._styled_table(
                ["House", "Madhya Sign", "Bhav Madhya", "Sandhi Sign", "Bhav Sandhi"],
                cusp_rows, [60, 105, 105, 105, 105], pad_v=4,
            ))
            story.append(Spacer(1, 14))
            chalit_d = self._draw_chart(raw_kundli.bhava_chalit_chart, "Bhava Chalit Chart", chart_style=chart_style, size=205)
            chalit_note = self._quote_box(
                "Bhava Chalit reveals the exact house boundaries (Madhya/Sandhi) where each planet delivers its strongest experiential results, highlighting any house shifts relative to the Rashi (D1) chart.",
                "Shripati Bhava Chalit Principle",
            )
            story.append(Table([[chalit_d, chalit_note]], colWidths=[225, 255], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")])))
            story.append(PageBreak())

        # PAGES 8-12: ALL 18 DIVISIONAL CHARTS (SHODASHVARGA + D5 & D8)
        if ext is not None and ext.divisional_charts:
            divs = ext.divisional_charts
            for page_start in range(0, len(divs), 4):
                batch = divs[page_start:page_start + 4]
                story.append(self._section_banner("Shodashvarga & Divisional Horoscope Charts"))
                story.append(Spacer(1, 8))
                grid_rows: list[list[object]] = []
                for bi in range(0, len(batch), 2):
                    pair = batch[bi:bi + 2]
                    cells = []
                    for div in pair:
                        cd = ChartData(
                            chart_type=div.code,  # type: ignore[arg-type]
                            ascendant_sign_index=div.ascendant_sign_index,
                            ascendant_sign_name=div.ascendant_sign_name,
                            houses=div.houses,
                        )
                        drw = self._draw_chart(cd, f"{div.code} — {div.name}", chart_style=chart_style, size=195)
                        desc_p = Paragraph(f"<b>{_safe_text(div.code)}</b>: {_safe_text(div.significance)}", self.styles["small"])
                        cells.append([drw, Spacer(1, 3), desc_p])
                    while len(cells) < 2:
                        cells.append([Spacer(1, 10)])
                    grid_rows.append(cells)
                story.append(Table(grid_rows, colWidths=[240, 240], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)])))
                story.append(PageBreak())

        # PAGE 13: SHADBALA, VIMSOPAKA BALA, UPAGRAHAS & CHARA KARAKAS
        if bphs is not None:
            story.append(self._section_banner("BPHS Classical Strength (Shadbala, Vimsopaka, Upagrahas & Karakas)"))
            story.append(Spacer(1, 8))
            story.append(self._p("Shadbala Six-Fold Strength (Rupas) & Vimsopaka Bala", "h2"))
            v_map = bphs.vimsopaka_bala
            sh_rows = [
                [
                    s.planet, f"{s.sthana_bala:.1f}", f"{s.dig_bala:.1f}", f"{s.kala_bala:.1f}",
                    f"{s.cheshta_bala:.1f}", f"{s.naisargika_bala:.1f}", f"{s.drik_bala:.1f}",
                    f"{s.total_rupas:.2f}", f"{s.required_rupas:.2f}",
                    "Strong" if s.is_strong else "Moderate", f"{v_map[s.planet].shodashvarga:.1f}" if s.planet in v_map else "-",
                ]
                for s in bphs.shadbala.values()
            ]
            story.append(self._styled_table(
                ["Planet", "Sthana", "Dig", "Kala", "Cheshta", "Naisarg.", "Drig", "Total Rupas", "Req.", "Status", "Vimsopaka"],
                sh_rows, [50, 42, 36, 40, 44, 46, 36, 52, 38, 42, 54], pad_v=4,
            ))
            story.append(Spacer(1, 10))

            ck_rows = [
                [
                    c.karaka_name, c.karaka_code, c.planet,
                    raw_kundli.planets[c.planet].sign_name if c.planet in raw_kundli.planets else c.navamsa_sign_name,
                    f"{c.degree_in_sign:.2f}°", c.navamsa_sign_name,
                ]
                for c in bphs.chara_karakas
            ]
            up_rows = [
                [u.name, u.sign_name, u.formatted_degree, str(u.whole_sign_house), f"{u.longitude:.2f}°"]
                for u in bphs.upagrahas.values()
            ]
            story.append(self._p("Jaimini Chara Karakas (Atmakaraka .. Darakaraka)", "h2"))
            story.append(self._styled_table(["Karaka", "Code", "Planet", "Sign", "Degree", "Navamsa"], ck_rows, [110, 50, 75, 90, 65, 90], pad_v=3))
            story.append(Spacer(1, 8))
            story.append(self._p("Upagrahas (Dhuma, Gulika, Mandi, Kala & Sensitive Points)", "h2"))
            story.append(self._styled_table(["Upagraha", "Sign", "Degrees", "House", "Longitude"], up_rows, [105, 100, 90, 65, 120], pad_v=3))
            story.append(PageBreak())

        # PAGES 14-15: KRISHNAMURTI PADDHATI (KP SYSTEM)
        if ext is not None:
            kp = ext.kp_system
            story.append(self._section_banner(f"Krishnamurti Paddhati (KP System)  •  KP Ayanamsa: {kp.ayanamsa_dms}"))
            story.append(Spacer(1, 8))
            story.append(self._p("KP Planetary Positions & Sub / Sub-Sub Lords", "h2"))
            kp_p_rows = [
                [
                    p.body, "R" if p.is_retrograde else "--", p.sign, p.full_deg_dms,
                    p.sign_lord, p.nakshatra, p.nakshatra_lord, str(p.charan), p.sub_lord, p.sub_sub_lord,
                ]
                for p in kp.planets
            ]
            story.append(self._styled_table(
                ["Body", "R", "Sign", "Longitude", "Sign Lord", "Nakshatra", "Star Lord", "Pad", "Sub Lord", "Sub-Sub"],
                kp_p_rows, [52, 20, 55, 55, 48, 66, 48, 24, 56, 56], pad_v=4,
            ))
            story.append(Spacer(1, 10))
            story.append(self._p("KP Placidus House Cusps & Cusp Sub Lords", "h2"))
            kp_c_rows = [
                [str(c.house), c.sign, c.deg_dms, c.sign_lord, c.nakshatra, c.nakshatra_lord, c.sub_lord, c.sub_sub_lord]
                for c in kp.house_cusps
            ]
            story.append(self._styled_table(
                ["House", "Sign", "Degrees", "Sign Lord", "Nakshatra", "Star Lord", "Sub Lord", "Sub-Sub"],
                kp_c_rows, [36, 62, 62, 54, 72, 60, 67, 67], pad_v=4,
            ))
            story.append(PageBreak())
            story.append(self._section_banner("KP Placidus Bhava Chart & House Sub-Lord Significators"))
            story.append(Spacer(1, 10))
            story.append(Table([[self._draw_chart(kp.kp_chart, "KP Placidus Bhava Chart", chart_style=chart_style, size=220)]], colWidths=[480], style=TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")])))
            story.append(Spacer(1, 12))
            kp_domain_rows = [
                [f"House {c.house}", c.sub_lord, c.sub_sub_lord, d_desc]
                for c, d_desc in zip(
                    kp.house_cusps,
                    [
                        "Self, Health, Longevity & Vitality",
                        "Accumulated Wealth, Family & Speech",
                        "Courage, Communication & Siblings",
                        "Home, Mother, Education & Property",
                        "Intellect, Speculation & Progeny",
                        "Service, Competition, Debt & Recovery",
                        "Marriage, Partnerships & Contracts",
                        "Longevity, Research & Transformation",
                        "Dharma, Fortune & Higher Learning",
                        "Career, Authority & Social Honor",
                        "Income Gains, Desires & Alliances",
                        "Foreign Lands, Expenditure & Liberation",
                    ],
                )
            ]
            story.append(self._styled_table(["Cusp", "Sub Lord", "Sub-Sub Lord", "Primary Life Domain Governed"], kp_domain_rows, [65, 80, 85, 250], pad_v=4))
            story.append(PageBreak())

        # PAGES 16-24: ASHTAKVARGA (8 BHINNASHTAKVARGA + SARVASHTAKVARGA)
        if ext is not None:
            av = ext.ashtakvarga
            sign_abbrs = [s[:3] for s in av.signs]
            bav_hdr = ["Planet \\ Sign"] + sign_abbrs + ["Tot"]
            bav_widths = [64.0] + [32.0] * 12 + [32.0]
            asc_s_idx = raw_kundli.ascendant.sign_index

            for b_name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Ascendant"):
                tbl_data = av.bhinnashtakvarga[b_name]
                story.append(self._section_banner(f"{b_name} Bhinnashtakvarga (Total Bindus: {tbl_data.total_bindus})"))
                story.append(Spacer(1, 6))
                b_rows: list[list[object]] = []
                for contrib in tbl_data.contributors:
                    b_rows.append([contrib] + [str(x) for x in tbl_data.rows[contrib]] + [str(sum(tbl_data.rows[contrib]))])
                b_rows.append(["TOTAL"] + [str(x) for x in tbl_data.totals_by_sign] + [str(tbl_data.total_bindus)])
                story.append(self._styled_table(bav_hdr, b_rows, bav_widths, pad_v=4))
                story.append(Spacer(1, 10))

                bav_chart = self._draw_ashtakvarga_chart(f"{b_name} Bhinnashtakvarga Bindu Chart", asc_s_idx, tbl_data.totals_by_sign, size=195)
                sig_box = self._quote_box(
                    f"Significances: {tbl_data.significance}. Signs scoring 5 or more bindus deliver auspicious results during transit, 4 bindus indicate mixed balance, and 0-3 require mindful steadiness.",
                    f"{b_name} BAV Guide",
                )
                story.append(Table([[bav_chart, sig_box]], colWidths=[220, 260], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")])))
                story.append(PageBreak())

            story.append(self._section_banner(f"Sarvashtakvarga Summary (Grand Total: {av.grand_total} Bindus)"))
            story.append(Spacer(1, 8))
            sav_rows = [[p_name] + [str(v) for v in av.sarvashtakvarga_rows[p_name]] + [str(sum(av.sarvashtakvarga_rows[p_name]))] for p_name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")]
            sav_rows.append(["TOTAL"] + [str(v) for v in av.sarvashtakvarga_totals] + [str(av.grand_total)])
            story.append(self._styled_table(bav_hdr, sav_rows, bav_widths, pad_v=5))
            story.append(Spacer(1, 12))
            sav_chart = self._draw_ashtakvarga_chart("Sarvashtakvarga House Strength Chart", asc_s_idx, av.sarvashtakvarga_totals, size=205)
            sav_note = self._quote_box(
                "Houses/Signs receiving 28 or more Sarvashtakvarga bindus signify innate strength, wealth capacity, and ease of manifestation. Houses with 30+ bindus become strong pillars of fortune.",
                "Sarvashtakvarga Classical Threshold (>28 Bindus)",
            )
            story.append(Table([[sav_chart, sav_note]], colWidths=[225, 255], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")])))
            story.append(PageBreak())

        # PAGES 25-27: VIMSHOTTARI DASHA (FULL 120-YEAR + SOOKSHMA)
        mds = raw_kundli.vimshottari_dasha.mahadashas
        for batch_idx, md_batch in enumerate((mds[:6], mds[6:])):
            if not md_batch:
                continue
            story.append(self._section_banner(f"Vimshottari Dasha — {'I' if batch_idx == 0 else 'II'} (120-Year Planetary Cycle)"))
            story.append(Spacer(1, 8))
            md_grid_rows: list[list[Table]] = []
            for r_i in range(0, len(md_batch), 3):
                row_cards = []
                for md in md_batch[r_i:r_i + 3]:
                    sub_rows = [[a.planet, str(a.end_date)] for a in md.antardashas]
                    card_tbl = Table(
                        [
                            [Paragraph(f"<b>{_safe_text(md.planet)}</b> ({md.years:.1f}y)", self.styles["th"])],
                            [Paragraph(f"<font size='7'>{md.start_date}  ->  {md.end_date}</font>", self.styles["small"])],
                            [self._styled_table(None, sub_rows, [62, 84], pad_v=2)],
                        ],
                        colWidths=[152],
                    )
                    card_tbl.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), SAFFRON),
                        ("BACKGROUND", (0, 1), (-1, 1), GOLD_LIGHT),
                        ("BOX", (0, 0), (-1, -1), 0.7, SAFFRON),
                    ]))
                    row_cards.append(card_tbl)
                while len(row_cards) < 3:
                    row_cards.append(Table([[""]], colWidths=[152]))
                md_grid_rows.append(row_cards)
            story.append(Table(md_grid_rows, colWidths=[160, 160, 160], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)])))

            if batch_idx == 1 and ext is not None:
                cd = ext.current_dasha
                story.append(Spacer(1, 8))
                story.append(self._p("Current Undergoing Dasha (Up to Sookshma Level)", "h2"))
                story.append(self._styled_table(
                    ["Dasha Level", "Planet", "Start Date", "End Date"],
                    [
                        ["MAHADASHA", cd.mahadasha, cd.mahadasha_start, cd.mahadasha_end],
                        ["ANTARDASHA", cd.antardasha, cd.antardasha_start, cd.antardasha_end],
                        ["PRATYANTAR DASHA", cd.pratyantardasha, cd.pratyantardasha_start, cd.pratyantardasha_end],
                        ["SOOKSHMA DASHA", cd.sookshma_dasha, cd.sookshma_start, cd.sookshma_end],
                    ],
                    [130, 110, 120, 120], pad_v=4,
                ))
                story.append(Spacer(1, 6))
                story.append(self._p(f"Sookshma Sub-Periods Inside Current {cd.pratyantardasha} Pratyantar Dasha", "h3"))
                sk_rows = [[s.lord, s.start_date, s.end_date, f"{s.duration_days:.2f} d"] for s in cd.sookshma_periods]
                story.append(self._styled_table(["Sookshma Lord", "Start", "End", "Days"], sk_rows, [120, 130, 130, 100], pad_v=3))
            story.append(PageBreak())

        # PAGES 28-32: YOGINI DASHA & JAIMINI CHARA DASHA
        if ext is not None:
            for b_i in range(0, len(ext.yogini_dasha), 6):
                y_batch = ext.yogini_dasha[b_i:b_i + 6]
                story.append(self._section_banner(f"Yogini Dasha — Part {b_i // 6 + 1} (36-Year Repeating Cycle)"))
                story.append(Spacer(1, 8))
                y_grid: list[list[Table]] = []
                for r_i in range(0, len(y_batch), 3):
                    rc = []
                    for yd in y_batch[r_i:r_i + 3]:
                        srows = [[a.lord, a.end_date] for a in yd.antardashas]
                        ct = Table(
                            [
                                [Paragraph(f"<b>{_safe_text(yd.yogini)} ({yd.years}y • {yd.planet_lord})</b>", self.styles["th"])],
                                [Paragraph(f"<font size='7'>{yd.start_date} -> {yd.end_date}</font>", self.styles["small"])],
                                [self._styled_table(None, srows, [60, 86], pad_v=2)],
                            ],
                            colWidths=[152],
                        )
                        ct.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), SAFFRON), ("BACKGROUND", (0, 1), (-1, 1), GOLD_LIGHT), ("BOX", (0, 0), (-1, -1), 0.7, SAFFRON)]))
                        rc.append(ct)
                    while len(rc) < 3:
                        rc.append(Table([[""]], colWidths=[152]))
                    y_grid.append(rc)
                story.append(Table(y_grid, colWidths=[160, 160, 160], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)])))
                story.append(PageBreak())

            for b_i in range(0, len(ext.chara_dasha), 6):
                c_batch = ext.chara_dasha[b_i:b_i + 6]
                story.append(self._section_banner(f"Jaimini Chara Dasha — Part {b_i // 6 + 1}"))
                story.append(Spacer(1, 8))
                c_grid: list[list[Table]] = []
                for r_i in range(0, len(c_batch), 3):
                    rc = []
                    for chd in c_batch[r_i:r_i + 3]:
                        srows = [[a.lord, a.end_date] for a in chd.antardashas]
                        ct = Table(
                            [
                                [Paragraph(f"<b>{_safe_text(chd.sign)} ({chd.years} Year)</b>", self.styles["th"])],
                                [Paragraph(f"<font size='7'>{chd.start_date} -> {chd.end_date}</font>", self.styles["small"])],
                                [self._styled_table(None, srows, [72, 74], pad_v=2)],
                            ],
                            colWidths=[152],
                        )
                        ct.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), SAFFRON), ("BACKGROUND", (0, 1), (-1, 1), GOLD_LIGHT), ("BOX", (0, 0), (-1, -1), 0.7, SAFFRON)]))
                        rc.append(ct)
                    while len(rc) < 3:
                        rc.append(Table([[""]], colWidths=[152]))
                    c_grid.append(rc)
                story.append(Table(c_grid, colWidths=[160, 160, 160], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)])))
                story.append(PageBreak())

            # PAGES 33-38: KAALSARP, MANGLIK, PITRA & SHANI SADE SATI DOSHAS
            ks = ext.kaalsarp_dosha
            story.append(self._section_banner("Kaalsarp Dosha Report & Remedies"))
            story.append(Spacer(1, 8))
            story.append(self._p(
                "Rahu and Ketu are the lunar nodes carrying deep karmic momentum. When all seven classical planets occupy one arc between Rahu and Ketu, Kaalsarp Yoga is formed.",
                "body",
            ))
            ks_badge = Table([[
                Paragraph(f"<b>Presence:</b> {'Yes — Present' if ks.is_present else 'No — Absent'}", self.styles["small_bold"]),
                Paragraph(f"<b>Kaalsarp Name:</b> {_safe_text(ks.kaalsarp_name or 'None')}", self.styles["small_bold"]),
                Paragraph(f"<b>Direction:</b> {_safe_text(ks.direction or 'None')}", self.styles["small_bold"]),
            ]], colWidths=[160, 160, 160])
            ks_badge.setStyle(TableStyle([
                ("BOX", (0, 0), (-1, -1), 1.0, SAFFRON),
                ("BACKGROUND", (0, 0), (-1, -1), RED_TINT if ks.is_present else GREEN_TINT),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(ks_badge)
            story.append(Spacer(1, 10))
            story.append(self._p(ks.summary, "body"))
            for line in ks.impact_analysis:
                story.append(self._p(f"• {line}", "body"))
            story.append(Spacer(1, 6))
            story.append(self._p("Remedies of Kaalsarp Dosha", "h2"))
            for rem in ks.remedies:
                story.append(self._p(f"• {rem}", "body"))
            story.append(PageBreak())

            mg = ext.manglik_dosha
            story.append(self._section_banner("Manglik Dosha & Pitra Dosha Analysis"))
            story.append(Spacer(1, 8))
            story.append(self._quote_box(
                "लग्ने व्यये सुखे वापि सप्तमे वा अष्टमे कुजे । शुभ दृग् योग हीने च पतिं हन्ति न संशयम् ॥",
                "Classical Manglik Reference (Mitigated by Benefic Aspects & Cancellations)",
            ))
            story.append(Spacer(1, 8))
            mg_box = Table([[
                Paragraph(
                    f"<b>Status:</b> {'Manglik Influences Detected' if mg.is_manglik else 'Non-Manglik'}  |  "
                    f"<b>Severity:</b> {_safe_text(mg.severity)}  |  "
                    f"<b>Total Manglik Percentage:</b> {mg.total_percentage:.2f}%<br/>{_safe_text(mg.summary)}",
                    self.styles["body"],
                )
            ]], colWidths=[480])
            mg_box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.0, SAFFRON), ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("LEFTPADDING", (0, 0), (-1, -1), 10)]))
            story.append(mg_box)
            story.append(Spacer(1, 6))
            story.append(Table([
                [
                    [self._p("Based On House", "h3")] + [self._p(f"• {x}", "small") for x in (mg.based_on_house or ["None"])],
                    [self._p("Based On Aspects", "h3")] + [self._p(f"• {x}", "small") for x in (mg.based_on_aspects or ["None"])],
                ]
            ], colWidths=[240, 240], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), 0.5, BORDER_SOFT), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)])))
            if mg.cancellations:
                story.append(self._p("Natural Cancellations / Mitigations", "h3"))
                for c_txt in mg.cancellations:
                    story.append(self._p(f"✓ {c_txt}", "body"))
            story.append(self._p("Remedies of Manglik Dosha", "h3"))
            for rem in mg.remedies:
                story.append(self._p(f"• {rem}", "small"))

            pt = ext.pitra_dosha
            story.append(Spacer(1, 10))
            story.append(self._p(f"Pitra Dosha Analysis — {'Present' if pt.is_present else 'Not Present (Free from Pitra Dosha)'}", "h2"))
            story.append(self._p(pt.summary, "body"))
            for ind in pt.indicators:
                story.append(self._p(f"• {ind}", "small"))
            story.append(PageBreak())

            ss = ext.sade_sati
            story.append(self._section_banner("Shani Sade Sati & Dhaiya Report (Overview & Current Status)"))
            story.append(Spacer(1, 8))
            story.append(self._p(
                "Sade Sati refers to the seven-and-a-half-year transit in which Saturn (Shani) moves through the 12th sign before natal Moon, the natal Moon sign itself (Peak), and the 2nd sign after natal Moon (Setting). Because Saturn takes approximately 2.5 years per sign, each complete cycle spans ~7.5 years and recurs roughly once every 29.5 years.",
                "body",
            ))
            story.append(self._styled_table(
                None,
                [
                    ["Consideration Date", ss.consideration_date],
                    ["Natal Moon Sign", ss.natal_moon_sign],
                    ["Current Saturn Transit", f"{ss.current_saturn_sign} ({'Retrograde' if ss.current_saturn_retrograde else 'Direct'})"],
                    ["Current Sade Sati Status", f"ACTIVE ({ss.current_phase} Phase)" if ss.is_present_now else "Not Currently Undergoing Sade Sati"],
                    ["Shani Dhaiya Status", ss.dhaiya_status],
                ],
                [170, 310], pad_v=5,
            ))
            story.append(Spacer(1, 10))
            story.append(self._p("Sade Sati & Shani Pacification Remedies", "h2"))
            for rem in ss.remedies:
                story.append(self._p(f"• {rem}", "body"))
            story.append(PageBreak())

            story.append(self._section_banner("Shani Sade Sati — Complete 100-Year Transit Timeline"))
            story.append(Spacer(1, 8))
            ss_rows = [
                [ev.moon_sign, ev.saturn_sign, "Yes" if ev.saturn_retrograde else "--", ev.phase_type, ev.date, ev.summary]
                for ev in ss.events
            ]
            if ss_rows:
                story.append(self._styled_table(
                    ["Moon Sign", "Saturn Sign", "Retro.", "Phase Type", "Ingress Date", "Phase Summary"],
                    ss_rows, [62, 62, 34, 74, 68, 180], pad_v=4,
                ))
            story.append(PageBreak())

            # PAGES 39-44: GEMSTONES, RUDRAKSHA & NUMEROLOGY
            story.append(self._section_banner("Personalized Gemstone, Rudraksha & Mantra Suggestions"))
            story.append(Spacer(1, 8))
            gem_overview = []
            for g in ext.gemstones:
                gem_overview.append([
                    Paragraph(
                        f"<b>{_safe_text(g.category)}</b><br/>"
                        f"<font size='11' color='#B45309'><b>{_safe_text(g.stone_name)}</b></font><br/>"
                        f"<font size='8'>Rules {g.house_ruled} ({g.planet})</font><br/><br/>"
                        f"<font size='7.8'>{_safe_text(g.rationale)}</font>",
                        self.styles["small"],
                    )
                ])
            story.append(Table(
                [[gem_overview[0][0], gem_overview[1][0], gem_overview[2][0]]],
                colWidths=[160, 160, 160],
                style=TableStyle([
                    ("GRID", (0, 0), (-1, -1), 0.9, SAFFRON),
                    ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]),
            ))
            story.append(Spacer(1, 14))
            rud = ext.rudraksha
            story.append(self._p(f"Rudraksha Report — {rud.title}", "h2"))
            story.append(self._quote_box(rud.mantra, f"Ruling Deity: {rud.ruling_deity}  |  Planetary Harmony: {rud.ruling_planet}"))
            story.append(Spacer(1, 6))
            story.append(self._p(rud.benefits, "body"))
            story.append(PageBreak())

            for g in ext.gemstones:
                story.append(self._section_banner(f"{g.category} — {g.stone_name}"))
                story.append(Spacer(1, 8))
                story.append(self._styled_table(
                    ["Specification", "Recommendation"],
                    [
                        ["Primary Gemstone", g.stone_name],
                        ["Substitutes", g.substitutes],
                        ["Recommended Finger", g.finger],
                        ["Ideal Weight", g.weight_carats],
                        ["Auspicious Day", g.day],
                        ["Presiding Deity", g.deity],
                        ["Setting Metal", g.metal],
                    ],
                    [150, 330], pad_v=5,
                ))
                story.append(Spacer(1, 10))
                for lbl, txt in (
                    ("Description & Cosmic Benefits", g.description),
                    ("Best Time to Wear", g.time_to_wear),
                    ("Energizing Rituals (Prana Pratishtha)", g.energizing_rituals),
                    ("Cautions & Gemstone Compatibility", g.caution),
                ):
                    story.append(self._p(lbl, "h3"))
                    story.append(self._p(txt, "body"))
                story.append(Spacer(1, 6))
                story.append(self._quote_box(g.mantra, f"Chant 108 times while energizing {g.stone_name}"))
                story.append(PageBreak())

            num = ext.numerology
            story.append(self._section_banner("Vedic Numerology Report & Favourable Points"))
            story.append(Spacer(1, 8))
            num_top = Table([[
                Paragraph(f"<b>{num.destiny_number}</b><br/><font size='8'>Destiny Number (Bhagyank)</font>", self.styles["quote"]),
                Paragraph(f"<b>{num.radical_number}</b><br/><font size='8'>Radical Number (Mulank)</font>", self.styles["quote"]),
                Paragraph(f"<b>{num.name_number}</b><br/><font size='8'>Name Number</font>", self.styles["quote"]),
            ]], colWidths=[160, 160, 160])
            num_top.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 1.0, SAFFRON), ("BACKGROUND", (0, 0), (-1, -1), GOLD_LIGHT), ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
            story.append(num_top)
            story.append(Spacer(1, 10))
            story.append(self._styled_table(
                None,
                [
                    ["Your Name", profile_name],
                    ["Date of Birth", dob_val.strftime("%d-%m-%Y")],
                    ["Radical Number & Ruler", f"{num.radical_number} ({num.radical_ruler})"],
                    ["Friendly / Neutral / Evil Numbers", f"Friendly: {', '.join(map(str, num.friendly_numbers))} | Neutral: {', '.join(map(str, num.neutral_numbers))} | Caution: {', '.join(map(str, num.evil_numbers))}"],
                    ["Favourable Days", ", ".join(num.favourable_days)],
                    ["Favourable Stone & Substitutes", f"{num.favourable_stone} ({num.favourable_substone})"],
                    ["Favourable Deity & Color", f"{num.favourable_god} | {num.favourable_color}"],
                    ["Favourable Metal & Mantra", f"{num.favourable_metal} | {num.favourable_mantra}"],
                    ["Lucky Vastu Direction", num.vastu_direction],
                ],
                [170, 310], pad_v=4,
            ))
            story.append(Spacer(1, 10))
            for title, prose in (
                ("About Your Core Nature & Radical Vibration", num.personality_summary),
                ("Favourable Fast & Color Harmonization", num.fasting_advice),
                ("Meditation, Gayatri & Dhyan Alignment", num.gayatri_and_dhyan),
                ("Favourable Timing & Career Momentum", num.favourable_timing),
                ("Favourable Vastu Direction", num.vastu_advice),
            ):
                story.append(self._p(title, "h3"))
                story.append(self._p(prose, "body"))
            story.append(PageBreak())

        # ASCENDANT REPORT
        asc_rep = ASCENDANT_REPORTS.get(asc.sign_index, ASCENDANT_REPORTS[9])
        story.append(self._section_banner(f"Ascendant Report — {asc_rep['sign']} Lagna"))
        story.append(Spacer(1, 8))
        story.append(self._styled_table(
            None,
            [
                ["Lord", str(asc_rep["lord"]), "Symbol", str(asc_rep["symbol"])],
                ["Characteristics", str(asc_rep["characteristics"]), "Lucky Gems", str(asc_rep["lucky_gems"])],
                ["Day of Fast", str(asc_rep["day_of_fast"]), "Lagna Nakshatra", f"{asc.nakshatra.name} (Pada {asc.nakshatra.pada})"],
            ],
            [85, 155, 85, 155], pad_v=5,
        ))
        story.append(Spacer(1, 10))
        story.append(self._quote_box(str(asc_rep["sloka"]), "Brihat Parashara / Classical Lagna Adhyaya"))
        story.append(Spacer(1, 10))
        for para in asc_rep["paragraphs"]:  # type: ignore[attr-defined]
            story.append(self._p(para, "body"))
        story.append(Spacer(1, 8))
        story.append(self._quote_box(str(asc_rep["spiritual_lesson"]), "Spiritual Lesson to Cultivate"))
        story.append(Spacer(1, 10))
        pos_list = list(asc_rep["positive_traits"])  # type: ignore[arg-type]
        neg_list = list(asc_rep["negative_traits"])  # type: ignore[arg-type]
        story.append(Table([[
            Paragraph(f"<font color='#15803D'><b>Positive Traits:</b></font> {'  •  '.join(pos_list)}", self.styles["body"]),
            Paragraph(f"<font color='#B91C1C'><b>Cautions / Negative Traits:</b></font> {'  •  '.join(neg_list)}", self.styles["body"]),
        ]], colWidths=[240, 240], style=TableStyle([("BOX", (0, 0), (-1, -1), 0.7, BORDER_SOFT), ("BACKGROUND", (0, 0), (-1, -1), CREAM_BOX), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)])))
        story.append(PageBreak())

        # PERSONALIZED PLANET PROFILES (ALL 9 PLANETS)
        fav_map = {c.planet: c.status for c in ext.favorability_cards} if ext else {}
        lord_map: dict[str, list[str]] = {p: [] for p in PLANET_META}
        from app.services.vedic_advanced_engine import RASHI_LORDS
        for h_num in range(1, 13):
            s_idx = ((asc.sign_index - 1 + h_num - 1) % 12) + 1
            lord_map[RASHI_LORDS[s_idx]].append(f"{h_num}")

        for pname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
            p = raw_kundli.planets[pname]
            p_meta = PLANET_META[pname]
            fav_status = fav_map.get(pname, p.dignity.replace("_", " ").title())
            ruled_str = ", ".join(lord_map.get(pname, [])) or "Nodal Significator"
            avastha = avastha_map.get(pname, "Kumara")

            story.append(self._section_banner(f"Personalized Planet Profile — {pname} ({p_meta['sanskrit']})"))
            story.append(Spacer(1, 8))
            h_quote, h_paras = build_planet_house_profile(pname, p.whole_sign_house, ruled_str, avastha, p.is_combust)
            story.append(self._p(f"{pname} in Your Horoscope in House {p.whole_sign_house}", "h2"))
            for hp in h_paras:
                story.append(self._p(hp, "body"))

            snapshot = self._styled_table(
                None,
                [
                    ["Zodiac Sign", p.sign_name],
                    ["Planet Degree", p.formatted_degree],
                    ["Nakshatra", f"{p.nakshatra.name} - {p.nakshatra.pada}"],
                    ["Lord Of House(s)", ruled_str],
                    ["Is in House", str(p.whole_sign_house)],
                    ["Combust / Awastha", f"{'Yes' if p.is_combust else 'No'} / {avastha}"],
                    ["Favorability", fav_status],
                ],
                [105, 115], pad_v=4,
            )
            story.append(Spacer(1, 6))
            story.append(Table([[snapshot, self._quote_box(h_quote, f"{pname} House Insight")]], colWidths=[230, 250], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")])))
            story.append(Spacer(1, 8))

            story.append(PageBreak())
            story.append(self._section_banner(f"Planet Sign Expression & Mantra — {pname} in {p.sign_name}"))
            story.append(Spacer(1, 10))
            s_quote, s_paras = build_planet_sign_profile(pname, p.sign_index, p.sign_name, fav_status)
            story.append(self._p(f"{pname} in Your Horoscope in {p.sign_name} Sign", "h2"))
            for sp in s_paras:
                story.append(self._p(sp, "body"))
            story.append(Spacer(1, 8))
            story.append(self._quote_box(s_quote, f"{pname} Sign Keyphrase"))
            story.append(Spacer(1, 12))
            story.append(self._quote_box(p_meta["mantra"], f"Prescribed {pname} Vedic Mantra (Recite 108 times on {pname}'s weekday)"))
            story.append(PageBreak())

        # YOGINI DASHA PREDICTIONS + 5-YEAR VARSHAPHAL
        if ext is not None:
            cur_idx = next((idx for idx, y in enumerate(ext.yogini_dasha) if y.is_current), 0)
            for y_period in ext.yogini_dasha[cur_idx:cur_idx + 2]:
                story.append(self._section_banner(f"Yogini Dasha Predictions — {y_period.yogini} Mahadasha"))
                story.append(Spacer(1, 8))
                y_meta = YOGINI_INTERPRETATIONS.get(y_period.yogini, YOGINI_INTERPRETATIONS["Bhadrika"])
                story.append(self._p(f"{y_period.yogini} Yogini Dasha ({y_period.start_date} to {y_period.end_date}) • Ruler: {y_period.planet_lord}", "h2"))
                story.append(self._p(str(y_meta["summary"]), "body"))
                story.append(self._quote_box(str(y_meta["mantra"]), f"{y_period.yogini} Pacification Mantra"))
                story.append(Spacer(1, 6))
                for rem in y_meta["remedies"]:  # type: ignore[attr-defined]
                    story.append(self._p(f"• {rem}", "small"))
                story.append(Spacer(1, 8))
                story.append(self._p(f"Sub-Periods (Antardashas) During {y_period.yogini} Mahadasha", "h2"))
                for ad in y_period.antardashas:
                    story.append(self._p(f"{y_period.yogini} — {ad.lord} ({ad.start_date} to {ad.end_date})", "h3"))
                    story.append(self._p(build_yogini_subperiod_note(y_period.yogini, ad.lord), "small"))
                story.append(PageBreak())

            story.append(self._section_banner("5-Year Future Prediction (Tajika Varshaphal / Annual Horoscope)"))
            story.append(Spacer(1, 8))
            for vy in ext.varshaphal_5_years:
                story.append(self._p(f"Age {vy.age}  •  Solar Return: {vy.solar_return_date}  •  Varsha Lagna: {vy.varsha_lagna}  •  Muntha: {vy.muntha_sign} (House {vy.muntha_house})", "h3"))
                story.append(self._quote_box(vy.key_theme, f"Annual Year Lord: {vy.year_lord}"))
                story.append(Spacer(1, 4))
                story.append(self._p(vy.prediction, "body"))
                story.append(Spacer(1, 6))
            story.append(PageBreak())

        # HOLISTIC LIFE AREAS & BPHS SCRIPTURAL DOSSIER
        life_sections = build_life_area_sections(raw_kundli, dossier)
        story.append(self._section_banner("Comprehensive Life Predictions & Government Job / Career Synthesis"))
        story.append(Spacer(1, 8))
        for key in ("career_and_govt", "finance_and_wealth", "marriage_and_family", "health_and_vitality"):
            sec = life_sections[key]
            story.append(self._p(str(sec["title"]), "h2"))
            story.append(self._quote_box(str(sec["headline"])))
            story.append(Spacer(1, 4))
            for p_txt in sec["paragraphs"]:  # type: ignore[attr-defined]
                story.append(self._p(p_txt, "body"))
            if "bphs_citations" in sec and sec["bphs_citations"]:
                story.append(self._p("Matched Brihat Parashara Hora Shastra (BPHS Vol. 1) Principles:", "h3"))
                for cite in sec["bphs_citations"]:  # type: ignore[attr-defined]
                    story.append(self._p(f"• {cite}", "small"))
            story.append(Spacer(1, 6))
        story.append(PageBreak())

        # DIRECT FINAL RESULTS (CROSS-CHECKED PHALADESH — DEFINITIVE OUTCOMES)
        direct = dossier.direct_results or raw_kundli.direct_results
        if direct is not None:
            story.append(self._section_banner("Final Direct Results (Cross-Checked Phaladesh — No Possibilities, Direct Outcomes)"))
            story.append(Spacer(1, 8))
            story.append(self._quote_box(direct.executive_verdict, "Executive Definitive Chart Verdict"))
            story.append(Spacer(1, 8))
            story.append(self._p("Chart Backbone & Coordinate Anchor", "h3"))
            for b_line in direct.lagna_and_chart_backbone:
                story.append(self._p(f"• {b_line}", "small"))
            story.append(Spacer(1, 6))
            story.append(self._quote_box(direct.current_dasha_trigger_verdict, "Active Dasha Delivery Status"))
            story.append(Spacer(1, 8))

            story.append(self._p("Live Sky Gochar (Current Planetary Transits vs Natal Chart)", "h2"))
            tr_rows = [
                [
                    t.planet,
                    t.transit_sign,
                    t.formatted_degree,
                    "Vakri" if t.is_vakri else "Direct",
                    f"H{t.house_from_lagna}",
                    f"H{t.house_from_moon}",
                    str(t.bav_bindus) if t.bav_bindus is not None else "-",
                    t.transit_effect,
                ]
                for t in direct.live_transits
            ]
            story.append(self._styled_table(
                ["Planet", "Sign", "Deg.", "Motion", "vs Lagna", "vs Moon", "BAV", "Live Gochar Result"],
                tr_rows, [48, 56, 46, 36, 42, 42, 28, 182], pad_v=3,
            ))
            story.append(Spacer(1, 8))
            story.append(Table([[
                [self._p("Guaranteed Positive Pillars", "h3")] + [self._p(f"✓ {x}", "small") for x in direct.top_guaranteed_strengths],
                [self._p("Direct Cautions & Restrictions", "h3")] + [self._p(f"• {x}", "small") for x in direct.top_critical_cautions],
            ]], colWidths=[240, 240], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), 0.7, BORDER_SOFT), ("BACKGROUND", (0, 0), (-1, -1), CREAM_BOX), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)])))
            story.append(PageBreak())

            for idx_v, pv in enumerate(direct.planet_verdicts):
                if idx_v % 2 == 0:
                    story.append(self._section_banner("Planetary Direct Final Results (Cross-Checked: Vakri, Yuti, Drishti, Avastha & BPHS)"))
                    story.append(Spacer(1, 6))
                v_badge = (
                    f"<b>{_safe_text(pv.headline)}</b><br/>"
                    f"<font size='7.5'>{_safe_text(pv.functional_role)} | {_safe_text(pv.avastha_summary)} | "
                    f"{_safe_text(pv.shadbala_status)} | {_safe_text(pv.ashtakvarga_summary)}</font>"
                )
                story.append(Table([[Paragraph(v_badge, self.styles["small"])]], colWidths=[480], style=TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), GREEN_TINT if "Positive" in pv.net_verdict else (GOLD_LIGHT if "Mixed" in pv.net_verdict else RED_TINT)),
                    ("BOX", (0, 0), (-1, -1), 0.8, SAFFRON),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ])))
                story.append(Spacer(1, 4))
                story.append(self._p(f"Cross-Checks: {' | '.join(pv.cross_check_factors[:4])}", "small"))
                story.append(self._p(f"Conjunctions: {', '.join(pv.conjunctions) or 'Solo'}  |  Incoming Aspects: {'; '.join(pv.incoming_aspects[:3])}  |  {pv.dasha_activation}", "small"))
                story.append(self._p(f"Live Transit: {pv.live_transit_summary}", "small"))
                for pr in pv.positive_results:
                    story.append(self._p(f"+ DIRECT POSITIVE: {pr}", "small"))
                for nr in pv.negative_results:
                    story.append(self._p(f"- DIRECT NEGATIVE / CAUTION: {nr}", "small"))
                story.append(self._p(f"Actionable Remedy: {pv.remedy_action}", "small_bold"))
                if pv.bphs_citations:
                    story.append(self._p(f"BPHS Citation: {pv.bphs_citations[0]}", "small"))
                story.append(Spacer(1, 8))
                if idx_v % 2 == 1 or idx_v == len(direct.planet_verdicts) - 1:
                    story.append(PageBreak())

        mar = raw_kundli.marriage_report
        if mar is not None:
            story.append(self._section_banner("Comprehensive Marriage Analysis — Years, Month Windows, Spouse & Bond Forecast"))
            story.append(Spacer(1, 6))
            story.append(self._quote_box(mar.headline_summary, f"{mar.marriage_type} | {mar.timing_horizon}"))
            story.append(Spacer(1, 6))
            story.append(self._p("Predicted Marriage Years & Best Month Windows (7-Year Dasha + Double Transit)", "h2"))
            m_rows = [
                [w.year_label, w.month_window, w.dasha_combination, w.transit_alignment, f"{w.probability_score}% ({w.confidence_tier})"]
                for w in mar.best_month_windows
            ]
            story.append(self._styled_table(
                ["Year", "Best Month Window", "Active Dasha", "Gochar Alignment", "Score"],
                m_rows, [45, 95, 115, 145, 80], pad_v=4,
            ))
            story.append(Spacer(1, 6))
            story.append(self._p("Future Spouse Profile (Appearance, Temperament, Career & Direction)", "h2"))
            sp = mar.spouse_profile
            story.append(self._p(f"Physical Appearance: {sp.physical_appearance}", "small"))
            story.append(self._p(f"Temperament & Values: {sp.temperament_and_values}", "small"))
            story.append(self._p(f"Career & Background: {sp.career_and_background}", "small"))
            story.append(self._p(f"Origin & Union Mode: {sp.partner_direction_hint} {sp.meeting_and_union_mode}", "small"))
            story.append(Spacer(1, 6))
            story.append(self._p(f"How Married Life Will Unfold (Harmony Score: {mar.relationship_trajectory.marital_happiness_score}/100)", "h2"))
            story.append(self._p(mar.relationship_trajectory.overall_bond_forecast, "small"))
            for st_item in mar.relationship_trajectory.strengths:
                story.append(self._p(f"+ Strength: {st_item}", "small"))
            for wt_item in mar.relationship_trajectory.watch_areas:
                story.append(self._p(f"- Watch Area: {wt_item}", "small"))
            story.append(self._p(f"Manglik & Upapada: {mar.relationship_trajectory.manglik_and_upapada_summary}", "small_bold"))
            story.append(Spacer(1, 6))
            story.append(self._p("BPHS Ch. 18 (S.28-34) Age Rules & Muhurta Guidance", "h2"))
            a_rows = [
                [r.bphs_ref, r.indicated_age, "Active" if r.applies_strongly else "Reference", r.rule_explanation]
                for r in mar.bphs_age_rules
            ]
            story.append(self._styled_table(["Ref", "Age Window", "Status", "BPHS Rule"], a_rows, [85, 85, 55, 255], pad_v=3))
            for rem_m in mar.remedies_and_muhurta_guidance:
                story.append(self._p(f"• {rem_m}", "small"))
            story.append(PageBreak())

        story.append(self._section_banner(f"Brihat Parashara Hora Shastra (BPHS Vol. 1) Scriptural Dossier ({dossier.total_rules_matched} Matched Rules)"))
        story.append(Spacer(1, 8))
        sections: list[tuple[str, list[BPHSRuleMatch]]] = [
            ("Lagna & Functional Nature", dossier.lagna_and_functional_nature),
            ("Bhava Lord Placement Effects (Chapter 24)", dossier.bhava_lord_effects),
            ("House-by-House Classical Effects", dossier.house_by_house_effects),
            ("Active Yogas & Doshas", dossier.active_yogas_and_doshas),
            ("Planetary Avasthas & Strengths", dossier.planetary_avasthas),
            ("Karakamsa, Padas & Upagrahas", dossier.karakamsa_and_padas + dossier.upagraha_effects),
            ("Shodashavarga, Shadbala & Maraka Rules", dossier.strength_and_longevity_principles),
        ]
        for sec_title, rule_list in sections:
            if not rule_list:
                continue
            story.append(self._p(sec_title, "h2"))
            r_rows = [
                [
                    f"Ch.{r.chapter_number}\n{r.shloka_range}\n(p.{r.page_number})",
                    r.rule_category.replace("_", " ").title(),
                    f"{r.title}\nWhy: {r.match_reason}",
                    f"{r.shloka_text}" + (f"\n\nMulti-Directional Analysis:\n{r.commentary_notes}" if r.commentary_notes else ""),
                ]
                for r in rule_list
            ]
            story.append(self._styled_table(
                ["Ref", "Category", "Rule & Match Reason", "BPHS Vol. 1 Text & Commentary"],
                r_rows, [48, 66, 156, 210], pad_v=4,
            ))
            story.append(PageBreak())

        if ai_interpretation is not None:
            story.append(Spacer(1, 8))
            story.append(self._p("Holistic Executive Jyotish Synthesis", "h2"))
            for hdr_lbl, txt in (
                ("Personality & Core Path", ai_interpretation.core_personality_and_lagna),
                ("Career & Financial Trajectory", ai_interpretation.career_and_financial_growth),
                ("Marriage & Relationships", ai_interpretation.marriage_and_relationships),
                ("Health & Wellbeing", ai_interpretation.health_tendencies),
                ("Current Dasha Forecast", ai_interpretation.active_dasha_forecast),
            ):
                story.append(self._p(hdr_lbl, "h3"))
                story.append(self._p(txt, "body"))

        doc.build(story, onFirstPage=self._page_decor, onLaterPages=self._page_decor)
        return buf.getvalue()
