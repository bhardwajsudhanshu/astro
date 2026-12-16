"""Server-side branded BPHS Vol. 1 Complete Kundli PDF Generator (zero runtime AI tokens)."""

from __future__ import annotations

import io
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

from app.schemas import (
    BPHSMatchedDossier,
    BPHSRuleMatch,
    BirthProfileRead,
    ChartData,
    KundliAIInterpretation,
    PlanetPosition,
    RawKundliData,
)

OBSIDIAN = colors.HexColor("#0B0D17")
INDIGO_DEEP = colors.HexColor("#131629")
GOLD = colors.HexColor("#D4AF37")
GOLD_DARK = colors.HexColor("#9C7A14")
GOLD_LIGHT = colors.HexColor("#FDF8E8")
SLATE_TEXT = colors.HexColor("#1E2235")
MUTED_TEXT = colors.HexColor("#5B617A")
BORDER_SOFT = colors.HexColor("#D9D2B8")
TEAL_BADGE = colors.HexColor("#0F766E")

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

RASHI_SHORT: tuple[str, ...] = (
    "Ari", "Tau", "Gem", "Can", "Leo", "Vir",
    "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis",
)


def _safe_text(value: str) -> str:
    """Escape XML special characters and strip control bytes for ReportLab Paragraph."""
    cleaned = "".join(
        ch if (ch == "\n" or ch == "\t" or ord(ch) >= 32) else " "
        for ch in (value or "")
    )
    return escape(cleaned).replace("\n", "<br/>")


def _resolve_fonts() -> tuple[str, str]:
    """Register a Unicode TTF font if present on host OS, else fall back to Helvetica."""
    candidates = [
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
                    pdfmetrics.registerFont(TTFont(font_name, str(path)))
                except Exception:
                    continue
            return font_name, font_name
    return "Helvetica", "Helvetica-Bold"


def _format_planet_tag(name: str, planets: dict[str, PlanetPosition]) -> str:
    abbr = PLANET_ABBR.get(name, name[:2])
    pos = planets.get(name)
    if pos is None:
        return abbr
    return f"{abbr}{'*' if pos.is_retrograde else ''}{'^' if pos.is_combust else ''}"


def _draw_kundli_chart(
    chart: ChartData,
    planets: dict[str, PlanetPosition],
    style_mode: Literal["north", "south"],
    title: str,
    size: float = 215.0,
) -> Drawing:
    """Render a crisp vector North or South Indian Kundli chart."""
    d = Drawing(size, size + 20)
    d.add(
        String(
            size / 2,
            size + 6,
            title,
            textAnchor="middle",
            fontName="Helvetica-Bold",
            fontSize=9.5,
            fillColor=INDIGO_DEEP,
        )
    )

    bg = Rect(0, 0, size, size, fillColor=GOLD_LIGHT, strokeColor=GOLD_DARK, strokeWidth=1.4)
    d.add(bg)

    if style_mode == "north":
        # Lagna top diamond tint
        d.add(
            Polygon(
                [size * 0.5, size, size * 0.75, size * 0.75, size * 0.5, size * 0.5, size * 0.25, size * 0.75],
                fillColor=colors.HexColor("#F8EDC8"),
                strokeColor=GOLD_DARK,
                strokeWidth=0.6,
            )
        )
        # Diagonals & inscribed diamond
        d.add(Line(0, 0, size, size, strokeColor=GOLD_DARK, strokeWidth=1.0))
        d.add(Line(0, size, size, 0, strokeColor=GOLD_DARK, strokeWidth=1.0))
        d.add(
            Polygon(
                [size * 0.5, size, size, size * 0.5, size * 0.5, 0, 0, size * 0.5],
                fillColor=None,
                strokeColor=GOLD_DARK,
                strokeWidth=1.1,
            )
        )

        # ReportLab Drawing y=0 is bottom
        centers = {
            1: (0.50 * size, 0.75 * size),
            2: (0.25 * size, 0.89 * size),
            3: (0.11 * size, 0.75 * size),
            4: (0.25 * size, 0.50 * size),
            5: (0.11 * size, 0.25 * size),
            6: (0.25 * size, 0.11 * size),
            7: (0.50 * size, 0.25 * size),
            8: (0.75 * size, 0.11 * size),
            9: (0.89 * size, 0.25 * size),
            10: (0.75 * size, 0.50 * size),
            11: (0.89 * size, 0.75 * size),
            12: (0.75 * size, 0.89 * size),
        }

        for house in chart.houses:
            cx, cy = centers[house.house_number]
            labels = " ".join(_format_planet_tag(p, planets) for p in house.planets_in_house)
            d.add(
                String(
                    cx,
                    cy + (5 if labels else -2),
                    str(house.sign_index),
                    textAnchor="middle",
                    fontName="Helvetica-Bold",
                    fontSize=7.5,
                    fillColor=GOLD_DARK,
                )
            )
            if labels:
                d.add(
                    String(
                        cx,
                        cy - 6,
                        labels,
                        textAnchor="middle",
                        fontName="Helvetica-Bold",
                        fontSize=7.5,
                        fillColor=SLATE_TEXT,
                    )
                )
        return d

    # South Indian Square (4x4 clockwise from Pisces at top-left)
    cell = size / 4.0
    south_coords = {
        12: (0, 0), 1: (0, 1), 2: (0, 2), 3: (0, 3),
        4: (1, 3), 5: (2, 3), 6: (3, 3), 7: (3, 2),
        8: (3, 1), 9: (3, 0), 10: (2, 0), 11: (1, 0),
    }
    by_sign = {h.sign_index: h for h in chart.houses}

    for sign_idx, (row, col) in south_coords.items():
        x = col * cell
        y = (3 - row) * cell
        is_asc = sign_idx == chart.ascendant_sign_index
        d.add(
            Rect(
                x,
                y,
                cell,
                cell,
                fillColor=colors.HexColor("#F8EDC8") if is_asc else GOLD_LIGHT,
                strokeColor=GOLD_DARK,
                strokeWidth=0.9,
            )
        )
        if is_asc:
            d.add(Line(x, y + cell - 9, x + 9, y + cell, strokeColor=GOLD_DARK, strokeWidth=1.0))
            d.add(Line(x, y + cell - 14, x + 14, y + cell, strokeColor=GOLD_DARK, strokeWidth=1.0))

        house = by_sign.get(sign_idx)
        sign_lbl = RASHI_SHORT[sign_idx - 1] + (" •Asc" if is_asc else "")
        d.add(
            String(
                x + cell / 2,
                y + cell - 10,
                sign_lbl,
                textAnchor="middle",
                fontName="Helvetica-Bold",
                fontSize=6.8,
                fillColor=GOLD_DARK if is_asc else MUTED_TEXT,
            )
        )
        if house and house.planets_in_house:
            p_lbl = " ".join(_format_planet_tag(p, planets) for p in house.planets_in_house)
            d.add(
                String(
                    x + cell / 2,
                    y + cell / 2 - 4,
                    p_lbl,
                    textAnchor="middle",
                    fontName="Helvetica-Bold",
                    fontSize=7.2,
                    fillColor=SLATE_TEXT,
                )
            )

    # Center 2x2 label
    d.add(Rect(cell, cell, cell * 2, cell * 2, fillColor=colors.white, strokeColor=GOLD_DARK, strokeWidth=0.9))
    d.add(
        String(
            size / 2,
            size / 2 + 4,
            f"{chart.chart_type} Chart",
            textAnchor="middle",
            fontName="Helvetica-Bold",
            fontSize=9,
            fillColor=INDIGO_DEEP,
        )
    )
    d.add(
        String(
            size / 2,
            size / 2 - 9,
            f"Lagna: {chart.ascendant_sign_name}",
            textAnchor="middle",
            fontName="Helvetica",
            fontSize=7.8,
            fillColor=MUTED_TEXT,
        )
    )
    return d


class KundliPdfService:
    """Generates a complete branded BPHS Vol. 1 Natal Kundli PDF on the backend."""

    def generate_pdf(
        self,
        profile_name: str,
        birth_profile: BirthProfileRead | None,
        raw_kundli: RawKundliData,
        dossier: BPHSMatchedDossier,
        ai_interpretation: KundliAIInterpretation | None = None,
        chart_style: Literal["north", "south"] = "north",
    ) -> bytes:
        """Render the complete multi-page AstroAI BPHS Kundli PDF to bytes."""
        buffer = io.BytesIO()
        reg_font, bold_font = _resolve_fonts()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=36,
            rightMargin=36,
            topMargin=56,
            bottomMargin=44,
            title=f"AstroAI BPHS Kundli - {profile_name}",
            author="AstroAI Vedic Jyotish Engine",
        )

        base_styles = getSampleStyleSheet()
        h1 = ParagraphStyle(
            "AstroH1",
            parent=base_styles["Heading1"],
            fontName=bold_font,
            fontSize=15,
            leading=19,
            textColor=INDIGO_DEEP,
            spaceBefore=12,
            spaceAfter=6,
        )
        h2 = ParagraphStyle(
            "AstroH2",
            parent=base_styles["Heading2"],
            fontName=bold_font,
            fontSize=11.5,
            leading=15,
            textColor=GOLD_DARK,
            spaceBefore=10,
            spaceAfter=4,
        )
        body = ParagraphStyle(
            "AstroBody",
            parent=base_styles["BodyText"],
            fontName=reg_font,
            fontSize=9.2,
            leading=13.5,
            textColor=SLATE_TEXT,
            alignment=TA_LEFT,
            spaceAfter=5,
        )
        small = ParagraphStyle(
            "AstroSmall",
            parent=base_styles["BodyText"],
            fontName=reg_font,
            fontSize=8.0,
            leading=11.0,
            textColor=MUTED_TEXT,
            spaceAfter=4,
        )
        banner_title = ParagraphStyle(
            "BannerTitle",
            fontName=bold_font,
            fontSize=18,
            leading=22,
            textColor=GOLD,
            alignment=TA_CENTER,
        )
        banner_sub = ParagraphStyle(
            "BannerSub",
            fontName=reg_font,
            fontSize=9.5,
            leading=13,
            textColor=colors.white,
            alignment=TA_CENTER,
        )

        story: list[object] = []

        # ------------------------------------------------------------------
        # 1. Cover Banner & Natal Summary
        # ------------------------------------------------------------------
        banner_table = Table(
            [
                [Paragraph("AstroAI • Complete BPHS Janam Kundli Dossier", banner_title)],
                [
                    Paragraph(
                        _safe_text(
                            f"Native: {profile_name}  |  Sidereal Lahiri Ayanamsa ({raw_kundli.ayanamsa_value:.4f}°)  |  "
                            f"Matched BPHS Rules: {dossier.total_rules_matched}"
                        ),
                        banner_sub,
                    )
                ],
            ],
            colWidths=[doc.width],
        )
        banner_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), OBSIDIAN),
                    ("TOPPADDING", (0, 0), (-1, 0), 16),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 14),
                    ("BOX", (0, 0), (-1, -1), 1.5, GOLD),
                ]
            )
        )
        story.append(banner_table)
        story.append(Spacer(1, 12))

        place_str = birth_profile.place_name if birth_profile else "Coordinates Provided"
        dob_str = str(birth_profile.dob) if birth_profile else raw_kundli.birth_datetime_local[:10]
        tob_str = str(birth_profile.tob) if birth_profile else raw_kundli.birth_datetime_local[11:19]
        dasha_now = raw_kundli.vimshottari_dasha.current_active

        meta_rows = [
            ["Date of Birth", dob_str, "Ascendant (Lagna)", f"{raw_kundli.ascendant.sign_name} ({raw_kundli.ascendant.formatted_degree})"],
            ["Time of Birth", tob_str, "Moon Sign & Star", f"{raw_kundli.planets['Moon'].sign_name} • {raw_kundli.vimshottari_dasha.birth_nakshatra} (P{raw_kundli.planets['Moon'].nakshatra.pada})"],
            ["Birth Place", place_str, "Active Mahadasha", f"{dasha_now.mahadasha} ({dasha_now.mahadasha_start} to {dasha_now.mahadasha_end})"],
            ["Coordinates", f"{raw_kundli.latitude:.4f}°, {raw_kundli.longitude:.4f}° (UTC{raw_kundli.timezone_offset:+.2f})", "Active Antardasha", f"{dasha_now.antardasha} / {dasha_now.pratyantardasha}"],
        ]
        meta_table = Table(meta_rows, colWidths=[85, 175, 100, doc.width - 360])
        meta_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), GOLD_LIGHT),
                    ("BACKGROUND", (2, 0), (2, -1), GOLD_LIGHT),
                    ("FONTNAME", (0, 0), (0, -1), bold_font),
                    ("FONTNAME", (2, 0), (2, -1), bold_font),
                    ("FONTNAME", (1, 0), (1, -1), reg_font),
                    ("FONTNAME", (3, 0), (3, -1), reg_font),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                    ("TEXTCOLOR", (0, 0), (-1, -1), SLATE_TEXT),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER_SOFT),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(meta_table)
        story.append(Spacer(1, 12))

        # ------------------------------------------------------------------
        # 2. Vector North/South Indian Charts (D1, D9, Bhava Chalit)
        # ------------------------------------------------------------------
        story.append(Paragraph(f"Natal Charts ({chart_style.title()} Indian Style)", h1))
        d1_draw = _draw_kundli_chart(raw_kundli.d1_chart, raw_kundli.planets, chart_style, "D1 Rashi (Lagna Chart)", size=235)
        d9_draw = _draw_kundli_chart(raw_kundli.d9_chart, raw_kundli.planets, chart_style, "D9 Navamsa Chart", size=235)
        charts_row = Table([[d1_draw, d9_draw]], colWidths=[doc.width / 2, doc.width / 2])
        charts_row.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        story.append(charts_row)
        story.append(Spacer(1, 6))
        story.append(Paragraph("* Retrograde   •   ^ Combust   •   Numbers denote Rashi (1=Aries .. 12=Pisces)", small))

        # ------------------------------------------------------------------
        # 3. Sidereal Planetary Positions Table
        # ------------------------------------------------------------------
        story.append(Paragraph("Sidereal Planetary Positions (Lahiri)", h1))
        planet_rows = [["Graha", "Rashi & Degree", "Nakshatra (Pada)", "D1", "Bhava", "D9", "Dignity", "Status"]]
        for p in [raw_kundli.ascendant, *raw_kundli.planets.values()]:
            flags = []
            if p.is_retrograde:
                flags.append("Retro")
            if p.is_combust:
                flags.append("Combust")
            planet_rows.append(
                [
                    f"{p.name}",
                    f"{p.sign_name} {p.formatted_degree}",
                    f"{p.nakshatra.name} (P{p.nakshatra.pada})",
                    f"H{p.whole_sign_house}",
                    f"H{p.bhava_chalit_house}",
                    f"{RASHI_SHORT[p.navamsa_sign_index - 1]} (H{p.navamsa_house})",
                    p.dignity.replace("_", " ").title(),
                    ", ".join(flags) or "Direct",
                ]
            )
        p_table = Table(planet_rows, colWidths=[56, 104, 96, 28, 36, 62, 74, doc.width - 456], repeatRows=1)
        p_table.setStyle(self._styled_grid_table(reg_font, bold_font))
        story.append(p_table)

        ext = raw_kundli.bphs_extended
        if ext is not None:
            # Lagna Functional Profile
            prof = ext.lagna_functional_profile
            story.append(Spacer(1, 8))
            story.append(
                Paragraph(
                    _safe_text(
                        f"BPHS Ch. 34 Functional Nature for {prof.lagna_sign} Lagna — "
                        f"Yogakarakas: {', '.join(prof.yogakarakas) or 'None'} | "
                        f"Benefics: {', '.join(prof.functional_benefics) or 'None'} | "
                        f"Malefics: {', '.join(prof.functional_malefics) or 'None'} | "
                        f"Marakas: {', '.join(prof.maraka_planets) or 'None'}"
                    ),
                    body,
                )
            )

            # --------------------------------------------------------------
            # 4. Shodashvarga (16 Divisional Charts) & Vimsopaka Bala
            # --------------------------------------------------------------
            story.append(PageBreak())
            story.append(Paragraph("BPHS Ch. 6–7: All 16 Divisional Charts (Shodashvarga)", h1))
            v_cols = ["D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60"]
            v_rows = [["Body", *v_cols]]
            for body_name, v_data in ext.shodashvarga.items():
                v_dict = v_data.model_dump()
                v_rows.append([body_name[:6], *[RASHI_SHORT[v_dict[c] - 1] for c in v_cols]])

            col_w = (doc.width - 46) / 16.0
            v_table = Table(v_rows, colWidths=[46, *[col_w] * 16], repeatRows=1)
            v_table.setStyle(self._styled_grid_table(reg_font, bold_font, font_size=6.8))
            story.append(v_table)

            story.append(Spacer(1, 10))
            story.append(Paragraph("Vimsopaka Bala (Strength Out of 20.0)", h2))
            vim_rows = [["Planet", "Shadvarga", "Saptavarga", "Dasavarga", "Shodashvarga"]]
            for vim in ext.vimsopaka_bala.values():
                vim_rows.append([vim.planet, f"{vim.shadvarga:.2f}", f"{vim.saptavarga:.2f}", f"{vim.dasavarga:.2f}", f"{vim.shodashvarga:.2f}"])
            vim_table = Table(vim_rows, colWidths=[doc.width / 5] * 5, repeatRows=1)
            vim_table.setStyle(self._styled_grid_table(reg_font, bold_font))
            story.append(vim_table)

            # --------------------------------------------------------------
            # 5. Shadbala, Ishta/Kashta Bala & Planetary Avasthas
            # --------------------------------------------------------------
            story.append(Paragraph("BPHS Ch. 27–28: Shadbala (Six-Fold Strength) & Ishta/Kashta Bala", h1))
            sb_rows = [["Planet", "Sthana", "Dig", "Kala", "Cheshta", "Naisarg.", "Drik", "Rupas (Req)", "Ishta / Kashta"]]
            for sb in ext.shadbala.values():
                status = "Strong" if sb.is_strong else "Moderate"
                sb_rows.append(
                    [
                        sb.planet,
                        f"{sb.sthana_bala:.1f}",
                        f"{sb.dig_bala:.1f}",
                        f"{sb.kala_bala:.1f}",
                        f"{sb.cheshta_bala:.1f}",
                        f"{sb.naisargika_bala:.1f}",
                        f"{sb.drik_bala:.1f}",
                        f"{sb.total_rupas:.2f} ({sb.required_rupas:.1f}) {status}",
                        f"{sb.ishta_bala:.1f} / {sb.kashta_bala:.1f}",
                    ]
                )
            sb_table = Table(sb_rows, colWidths=[52, 46, 38, 46, 48, 48, 40, 118, doc.width - 436], repeatRows=1)
            sb_table.setStyle(self._styled_grid_table(reg_font, bold_font, font_size=7.4))
            story.append(sb_table)

            story.append(Spacer(1, 10))
            story.append(Paragraph("BPHS Ch. 45: Planetary Avasthas", h2))
            av_rows = [["Planet", "Baladi", "Jagradadi", "Deeptadi", "Lajjitadi", "Sayanadi"]]
            for av in ext.avasthas.values():
                av_rows.append([av.planet, av.baladi, av.jagradadi, av.deeptadi, ", ".join(av.lajjitadi), av.sayanadi])
            av_table = Table(av_rows, colWidths=[55, 95, 92, 65, 115, doc.width - 422], repeatRows=1)
            av_table.setStyle(self._styled_grid_table(reg_font, bold_font, font_size=7.5))
            story.append(av_table)

            # --------------------------------------------------------------
            # 6. Chara Karakas, Bhava Padas & Upagrahas
            # --------------------------------------------------------------
            story.append(Paragraph("BPHS Ch. 25, 29–33: Chara Karakas, Arudha Padas & Upagrahas", h1))
            ck_rows = [["Karaka", "Role", "Planet", "Degree in Sign", "Navamsa (Karakamsa for AK)"]]
            for ck in ext.chara_karakas:
                ck_rows.append([ck.karaka_code, ck.karaka_name, ck.planet, f"{ck.degree_in_sign:.2f}°", ck.navamsa_sign_name])
            ck_table = Table(ck_rows, colWidths=[50, 115, 70, 90, doc.width - 325], repeatRows=1)
            ck_table.setStyle(self._styled_grid_table(reg_font, bold_font, font_size=7.8))
            story.append(ck_table)
            story.append(Spacer(1, 8))

            pada_summary = "  |  ".join(f"{bp.code}: {bp.sign_name} (H{bp.pada_house_from_lagna})" for bp in ext.bhava_padas)
            story.append(Paragraph(_safe_text(f"Arudha & Bhava Padas: {pada_summary}"), body))

            upa_rows = [["Upagraha", "Rashi", "Degree", "House"]]
            for u in ext.upagrahas.values():
                upa_rows.append([u.name, u.sign_name, u.formatted_degree, f"H{u.whole_sign_house}"])
            upa_table = Table(upa_rows, colWidths=[doc.width / 4] * 4, repeatRows=1)
            upa_table.setStyle(self._styled_grid_table(reg_font, bold_font, font_size=7.8))
            story.append(upa_table)

        # ------------------------------------------------------------------
        # 7. 120-Year Vimshottari Mahadasha Timeline
        # ------------------------------------------------------------------
        story.append(PageBreak())
        story.append(Paragraph("120-Year Vimshottari Mahadasha & Antardasha Timeline", h1))
        d_rows = [["Mahadasha", "Period", "Years", "Antardasha Sequence"]]
        for m in raw_kundli.vimshottari_dasha.mahadashas:
            antars = ", ".join(f"{a.planet} (till {a.end_date})" for a in m.antardashas)
            d_rows.append([m.planet, f"{m.start_date} to {m.end_date}", f"{m.years:.2f}", Paragraph(_safe_text(antars), small)])
        d_table = Table(d_rows, colWidths=[68, 120, 42, doc.width - 230], repeatRows=1)
        d_table.setStyle(self._styled_grid_table(reg_font, bold_font, font_size=7.6))
        story.append(d_table)

        # ------------------------------------------------------------------
        # 8. Deterministic BPHS Vol. 1 Scriptural Analysis (from PostgreSQL)
        # ------------------------------------------------------------------
        story.append(PageBreak())
        story.append(Paragraph("Brihat Parashara Hora Shastra — Personalized Scriptural Analysis", h1))
        story.append(
            Paragraph(
                "Every passage below is matched deterministically from Maharshi Parashara's "
                "Brihat Parashara Hora Shastra (Vol. 1, R. Santhanam) stored in AstroAI's PostgreSQL knowledge base.",
                small,
            )
        )

        sections: list[tuple[str, list[BPHSRuleMatch]]] = [
            ("1. Ascendant & Functional Planetary Nature (Ch. 4 & 34)", dossier.lagna_and_functional_nature),
            ("2. Bhava Lords in Houses — All 12 Placements (Ch. 24)", dossier.bhava_lord_effects),
            ("3. House-by-House Planetary Effects (Ch. 12–23)", dossier.house_by_house_effects),
            ("4. Active Yogas & Doshas (Ch. 35–42)", dossier.active_yogas_and_doshas),
            ("5. Planetary Avasthas — Sayanadi & Lajjitadi (Ch. 45)", dossier.planetary_avasthas),
            ("6. Karakamsa, Arudha Padas & Upapada (Ch. 29–33)", dossier.karakamsa_and_padas),
            ("7. Non-Luminous Sub-Planets / Upagrahas (Ch. 25)", dossier.upagraha_effects),
            ("8. Divisional Strength, Shadbala & Maraka Principles (Ch. 7, 27, 28, 44)", dossier.strength_and_longevity_principles),
        ]

        for sec_title, items in sections:
            if not items:
                continue
            story.append(Paragraph(_safe_text(sec_title), h2))
            for rule in items:
                header_line = (
                    f"<b>[{_safe_text(rule.match_reason)}]</b> — "
                    f"<i>BPHS Ch. {rule.chapter_number}, Shloka {rule.shloka_range} (p. {rule.page_number})</i>"
                )
                story.append(Paragraph(header_line, body))
                excerpt = rule.shloka_text[:1400] + ("..." if len(rule.shloka_text) > 1400 else "")
                story.append(Paragraph(_safe_text(excerpt), body))
                if rule.commentary_notes:
                    notes_excerpt = rule.commentary_notes[:900] + ("..." if len(rule.commentary_notes) > 900 else "")
                    story.append(Paragraph(f"<i>Commentary Notes:</i> {_safe_text(notes_excerpt)}", small))
                story.append(Spacer(1, 4))

        # ------------------------------------------------------------------
        # 9. AI Jyotish Synthesis & Traditional Vedic Remedies
        # ------------------------------------------------------------------
        if ai_interpretation is not None:
            story.append(PageBreak())
            story.append(Paragraph("AstroAI Jyotish Synthesis & Traditional Vedic Remedies", h1))
            pillars = [
                ("Executive Summary", ai_interpretation.executive_summary),
                ("Core Personality & Lagna", ai_interpretation.core_personality_and_lagna),
                ("Career & Financial Growth", ai_interpretation.career_and_financial_growth),
                ("Marriage & Relationships", ai_interpretation.marriage_and_relationships),
                ("Health Tendencies", ai_interpretation.health_tendencies),
                ("Active Dasha Forecast", ai_interpretation.active_dasha_forecast),
            ]
            for p_title, p_text in pillars:
                story.append(Paragraph(_safe_text(p_title), h2))
                story.append(Paragraph(_safe_text(p_text), body))

            if ai_interpretation.traditional_vedic_remedies:
                story.append(Paragraph("Traditional Vedic Remedies", h2))
                for rem in ai_interpretation.traditional_vedic_remedies:
                    rem_line = f"<b>• {_safe_text(rem.title)} ({_safe_text(rem.category)}):</b> {_safe_text(rem.instruction)}"
                    story.append(Paragraph(rem_line, body))

        def _draw_chrome(canvas: object, doc_obj: object) -> None:
            c = canvas
            c.saveState()
            width, height = A4
            c.setStrokeColor(GOLD)
            c.setLineWidth(0.75)
            c.line(36, height - 38, width - 36, height - 38)
            c.setFont("Helvetica-Bold", 8)
            c.setFillColor(GOLD_DARK)
            c.drawString(36, height - 32, f"AstroAI • BPHS Kundli Report — {profile_name}")
            c.setFont("Helvetica", 7.5)
            c.setFillColor(MUTED_TEXT)
            c.drawRightString(width - 36, 24, f"Page {doc_obj.page}")
            c.drawString(36, 24, "Deterministic Swiss Ephemeris (Lahiri) & Brihat Parashara Hora Shastra Vol. 1")
            c.restoreState()

        doc.build(story, onFirstPage=_draw_chrome, onLaterPages=_draw_chrome)
        return buffer.getvalue()

    @staticmethod
    def _styled_grid_table(
        reg_font: str,
        bold_font: str,
        font_size: float = 8.0,
    ) -> TableStyle:
        return TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INDIGO_DEEP),
                ("TEXTCOLOR", (0, 0), (-1, 0), GOLD),
                ("FONTNAME", (0, 0), (-1, 0), bold_font),
                ("FONTNAME", (0, 1), (-1, -1), reg_font),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GOLD_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.45, BORDER_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
