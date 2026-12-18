"""Hindi (Devanagari) Complete BPHS & Sanatan-Style Kundli PDF Generator using PyMuPDF Story + Vector SVGs."""

from __future__ import annotations

import os
import tempfile
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Literal

import pymupdf

from app.schemas import (
    BPHSMatchedDossier,
    BPHSRuleMatch,
    BirthProfileRead,
    ChartData,
    KundliAIInterpretation,
    RawKundliData,
)
from app.services.hindi_localization import (
    AVASTHA_HI,
    DIGNITY_HI,
    FAVORABILITY_HI,
    FRIENDSHIP_HI,
    GAN_HI,
    NADI_HI,
    NET_VERDICT_HI,
    PAKSHA_HI,
    PAYA_HI,
    PLANET_ABBR_HI,
    RASHI_SHORT_HI,
    TATVA_HI,
    VAARA_HI,
    VARGA_NAME_HI,
    VARNA_HI,
    VASHYA_HI,
    hi_dignity,
    hi_gemstone,
    hi_nakshatra,
    hi_planet,
    hi_sign,
    hi_yogini,
    localize_text_terms_hi,
)
from app.services.kundli_narrative_bank import (
    ASCENDANT_REPORTS_HI,
    PLANET_META_HI,
    YOGINI_INTERPRETATIONS_HI,
    build_life_area_sections,
    build_planet_house_profile,
    build_planet_sign_profile,
    build_yogini_subperiod_note,
)


def _e(v: object) -> str:
    return escape("" if v is None else str(v)).replace("\n", "<br/>")


def _p_abbr(name: str) -> str:
    return PLANET_ABBR_HI.get(name, hi_planet(name)[:2])


def _chart_svg(
    chart: ChartData,
    title: str,
    chart_style: Literal["north", "south"] = "north",
    size: int = 210,
) -> bytes:
    """Build crisp Devanagari North Indian Diamond or South Indian Square vector SVG."""
    s = float(size)
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size + 22}" viewBox="0 0 {size} {size + 22}">',
        f'<text x="{s/2:.1f}" y="13" text-anchor="middle" font-family="Deva" font-size="10.5" font-weight="bold" fill="#1C2245">{_e(title)}</text>',
        '<g transform="translate(0,18)">',
        f'<rect x="1" y="1" width="{s-2:.1f}" height="{s-2:.1f}" fill="#FFF7BC" stroke="#E8710A" stroke-width="1.4"/>',
    ]

    if chart_style == "north":
        half = s / 2.0
        parts.extend([
            f'<line x1="0" y1="0" x2="{s}" y2="{s}" stroke="#E8710A" stroke-width="1.1"/>',
            f'<line x1="{s}" y1="0" x2="0" y2="{s}" stroke="#E8710A" stroke-width="1.1"/>',
            f'<polygon points="{half},0 {s},{half} {half},{s} 0,{half}" fill="none" stroke="#E8710A" stroke-width="1.2"/>',
        ])
        centers: dict[int, tuple[float, float]] = {
            1: (0.50, 0.25), 2: (0.25, 0.12), 3: (0.12, 0.25), 4: (0.25, 0.50),
            5: (0.12, 0.75), 6: (0.25, 0.88), 7: (0.50, 0.75), 8: (0.75, 0.88),
            9: (0.88, 0.75), 10: (0.75, 0.50), 11: (0.88, 0.25), 12: (0.75, 0.12),
        }
        for house in chart.houses:
            cx, cy = centers[house.house_number]
            px, py = cx * s, cy * s
            pls = [_p_abbr(p) for p in house.planets_in_house]
            parts.append(
                f'<text x="{px:.1f}" y="{py - 6:.1f}" text-anchor="middle" font-family="Deva" font-size="9" font-weight="bold" fill="#B45309">{house.sign_index}</text>'
            )
            if pls:
                l1 = " ".join(pls[:3])
                l2 = " ".join(pls[3:6])
                parts.append(
                    f'<text x="{px:.1f}" y="{py + 6:.1f}" text-anchor="middle" font-family="Deva" font-size="8.5" font-weight="bold" fill="#1C2245">{_e(l1)}</text>'
                )
                if l2:
                    parts.append(
                        f'<text x="{px:.1f}" y="{py + 16:.1f}" text-anchor="middle" font-family="Deva" font-size="8.5" font-weight="bold" fill="#1C2245">{_e(l2)}</text>'
                    )
    else:
        cell = s / 4.0
        for i in range(1, 4):
            parts.append(f'<line x1="{cell*i:.1f}" y1="0" x2="{cell*i:.1f}" y2="{s}" stroke="#E8710A" stroke-width="1"/>')
            parts.append(f'<line x1="0" y1="{cell*i:.1f}" x2="{s}" y2="{cell*i:.1f}" stroke="#E8710A" stroke-width="1"/>')
        parts.append(f'<rect x="{cell:.1f}" y="{cell:.1f}" width="{cell*2:.1f}" height="{cell*2:.1f}" fill="#FFFDF5" stroke="#E8710A" stroke-width="1.2"/>')
        south_coords = {
            12: (0, 0), 1: (0, 1), 2: (0, 2), 3: (0, 3),
            4: (1, 3), 5: (2, 3), 6: (3, 3), 7: (3, 2),
            8: (3, 1), 9: (3, 0), 10: (2, 0), 11: (1, 0),
        }
        sign_map: dict[int, list[str]] = {i: [] for i in range(1, 13)}
        for h in chart.houses:
            for p in h.planets_in_house:
                sign_map[h.sign_index].append(_p_abbr(p))
        for sign_idx, (row, col) in south_coords.items():
            x0, y0 = col * cell, row * cell
            is_asc = sign_idx == chart.ascendant_sign_index
            lbl = RASHI_SHORT_HI[sign_idx - 1] + (" (ल)" if is_asc else "")
            parts.append(
                f'<text x="{x0 + 4:.1f}" y="{y0 + 11:.1f}" font-family="Deva" font-size="7.5" font-weight="bold" fill="#B45309">{_e(lbl)}</text>'
            )
            pls = sign_map[sign_idx]
            if pls:
                l1 = " ".join(pls[:3])
                l2 = " ".join(pls[3:6])
                parts.append(
                    f'<text x="{x0 + cell/2:.1f}" y="{y0 + cell*0.56:.1f}" text-anchor="middle" font-family="Deva" font-size="8" font-weight="bold" fill="#1C2245">{_e(l1)}</text>'
                )
                if l2:
                    parts.append(
                        f'<text x="{x0 + cell/2:.1f}" y="{y0 + cell*0.76:.1f}" text-anchor="middle" font-family="Deva" font-size="8" font-weight="bold" fill="#1C2245">{_e(l2)}</text>'
                    )

    parts.append("</g></svg>")
    return "".join(parts).encode("utf-8")


def _tbl(headers: list[str] | None, rows: list[list[str]], col_widths: list[str] | None = None) -> str:
    h_html = ""
    if headers:
        ths = "".join(
            f'<th style="{f"width:{col_widths[i]};" if col_widths and i < len(col_widths) else ""}">{_e(h)}</th>'
            for i, h in enumerate(headers)
        )
        h_html = f"<thead><tr>{ths}</tr></thead>"
    r_html = "".join(
        "<tr>"
        + "".join(
            f'<td style="{f"width:{col_widths[i]};" if col_widths and i < len(col_widths) else ""}">{_e(cell)}</td>'
            for i, cell in enumerate(row)
        )
        + "</tr>"
        for row in rows
    )
    return f"<table>{h_html}<tbody>{r_html}</tbody></table>"


def _banner(title: str) -> str:
    return f'<div class="banner">{_e(title)}</div>'


def _quote(text: str, label: str = "") -> str:
    l_html = f'<div class="qlabel">{_e(label)}</div>' if label else ""
    return f'<div class="quote">{l_html}<div class="qtxt">“{_e(text)}”</div></div>'


def generate_hindi_kundli_pdf(
    *,
    profile_name: str,
    birth_profile: BirthProfileRead | None,
    raw_kundli: RawKundliData,
    dossier: BPHSMatchedDossier,
    ai_interpretation: KundliAIInterpretation | None = None,
    chart_style: Literal["north", "south"] = "north",
) -> bytes:
    """Render a complete, textbook-clean Hindi Devanagari BPHS Kundli PDF via PyMuPDF Story."""
    font_dir = Path(r"C:\Windows\Fonts")
    if not font_dir.is_dir():
        font_dir = Path("/usr/share/fonts")
    archive = pymupdf.Archive(str(font_dir))

    font_css = ""
    if (font_dir / "Nirmala.ttc").is_file():
        font_css = '@font-face { font-family: "Deva"; src: url("Nirmala.ttc"); }'
    elif (font_dir / "Nirmala.ttf").is_file():
        font_css = '@font-face { font-family: "Deva"; src: url("Nirmala.ttf"); }'
    else:
        font_css = ""

    local_dt = datetime.fromisoformat(raw_kundli.birth_datetime_local)
    dob_val = birth_profile.dob if birth_profile is not None else local_dt.date()
    tob_val = birth_profile.tob if birth_profile is not None else local_dt.time()
    place_val = birth_profile.place_name if birth_profile is not None else "अक्षांश-देशांतर आधारित"
    lat_val = birth_profile.latitude if birth_profile is not None else raw_kundli.latitude
    lon_val = birth_profile.longitude if birth_profile is not None else raw_kundli.longitude
    tz_val = birth_profile.timezone_offset if birth_profile is not None else raw_kundli.timezone_offset

    ext = raw_kundli.comprehensive_extras
    bphs = raw_kundli.bphs_extended

    svg_count = 0

    def _add_svg(chart: ChartData, title: str, size: int = 215) -> str:
        nonlocal svg_count
        svg_count += 1
        fname = f"kchart_{svg_count}.svg"
        archive.add(_chart_svg(chart, title, chart_style=chart_style, size=size), fname)
        return f'<img src="{fname}" width="{size}" height="{size + 22}"/>'

    sections: list[str] = []

    # 1. COVER PAGE
    lagna_svg = _add_svg(raw_kundli.d1_chart, "लग्न कुण्डली (D1)", size=220)
    cur_md = hi_planet(raw_kundli.vimshottari_dasha.current_active.mahadasha)
    cur_ad = hi_planet(raw_kundli.vimshottari_dasha.current_active.antardasha)
    moon = raw_kundli.planets["Moon"]

    sections.append(f"""
    <div class="cover-top">श्री गणेशाय नमः &nbsp;|&nbsp; बृहत् पाराशर होरा शास्त्र एवं कृष्णमूर्ति पद्धति</div>
    <div class="cover-card">
      <h1>संपूर्ण वैदिक जन्म कुण्डली एवं जीवन फलादेश</h1>
      <p>वैदिक ज्योतिष • षोडशवर्ग • के.पी. पद्धति • अष्टकवर्ग • विंशोत्तरी/योगिनी/चर दशा • दोष एवं रत्न उपाय</p>
    </div>
    <div class="center-box">{lagna_svg}</div>
    {_tbl(None, [
        ["जातक का नाम", profile_name, "लग्न (Ascendant)", f"{hi_sign(raw_kundli.ascendant.sign_name)} ({raw_kundli.ascendant.formatted_degree})"],
        ["जन्म तिथि", dob_val.strftime("%d/%m/%Y"), "चन्द्र राशि एवं नक्षत्र", f"{hi_sign(moon.sign_name)} ({hi_nakshatra(moon.nakshatra.name)} - चरण {moon.nakshatra.pada})"],
        ["जन्म समय", tob_val.strftime("%H:%M:%S"), "सक्रिय विंशोत्तरी दशा", f"{cur_md} महादशा / {cur_ad} अंतर्दशा"],
        ["जन्म स्थान", place_val, "मिलान किए गए बृहत् पाराशर नियम", f"{dossier.total_rules_matched} शास्त्रीय नियम"],
    ], ["18%", "32%", "20%", "30%"])}
    <div class="pagebreak"></div>
    """)

    # 2. BASIC DETAILS, PANCHANG, AVAKAHADA, GHAT CHAKRA
    if ext is not None:
        lat_dms = f"{int(abs(lat_val))} {'उ.' if lat_val >= 0 else 'द.'} {int((abs(lat_val)%1)*60)}"
        lon_dms = f"{int(abs(lon_val))} {'पू.' if lon_val >= 0 else 'प.'} {int((abs(lon_val)%1)*60)}"
        tz_sign = "+" if tz_val >= 0 else "-"
        tz_abs = abs(tz_val)
        tz_str = f"{tz_sign}{int(tz_abs):02d}:{int(round((tz_abs%1)*60)):02d}"

        basic_tbl = _tbl(["मूल जन्म विवरण", "मान"], [
            ["जन्म तिथि", dob_val.strftime("%d/%m/%Y")],
            ["जन्म समय", tob_val.strftime("%H:%M")],
            ["जन्म स्थान", place_val],
            ["अक्षांश / देशांतर", f"{lat_dms} / {lon_dms}"],
            ["टाइमज़ोन / लाहिड़ी अयनांश", f"{tz_str} / {ext.panchang.ayanamsa_dms}"],
            ["सूर्योदय / सूर्यास्त", f"{ext.panchang.sunrise} / {ext.panchang.sunset}"],
        ])
        panch_tbl = _tbl(["जन्म पंचांग एवं घात चक्र", "विवरण"], [
            ["तिथि एवं पक्ष", f"{ext.panchang.tithi} ({PAKSHA_HI.get(ext.panchang.paksha, ext.panchang.paksha)})"],
            ["योग / करण", f"{ext.panchang.yog} / {ext.panchang.karan}"],
            ["नक्षत्र (चरण)", f"{hi_nakshatra(ext.panchang.nakshatra)} (चरण {ext.panchang.nakshatra_pada})"],
            ["वार / हिन्दू मास", f"{VAARA_HI.get(ext.panchang.vaara, ext.panchang.vaara)} / {ext.panchang.hindu_month}"],
            ["घात मास / तिथि / वार", f"{ext.ghat_chakra.month} / {ext.ghat_chakra.tithi} / {VAARA_HI.get(ext.ghat_chakra.day, ext.ghat_chakra.day)}"],
            ["घात नक्षत्र / योग / प्रहर", f"{hi_nakshatra(ext.ghat_chakra.nakshatra)} / {ext.ghat_chakra.yog} / प्रहर {ext.ghat_chakra.prahar}"],
        ])
        ava_tbl = _tbl(["अवकहड़ा चक्र", "विवरण", "अवकहड़ा चक्र", "विवरण"], [
            ["वर्ण", VARNA_HI.get(ext.avakahada.varna, ext.avakahada.varna), "राशि एवं स्वामी", f"{hi_sign(ext.avakahada.sign)} ({hi_planet(ext.avakahada.sign_lord)})"],
            ["वश्य", VASHYA_HI.get(ext.avakahada.vashya, ext.avakahada.vashya), "नक्षत्र (चरण)", f"{hi_nakshatra(ext.avakahada.nakshatra)} ({ext.avakahada.charan})"],
            ["योनि", ext.avakahada.yoni, "तत्व", TATVA_HI.get(ext.avakahada.tatva, ext.avakahada.tatva)],
            ["गण", GAN_HI.get(ext.avakahada.gan, ext.avakahada.gan), "पाया", PAYA_HI.get(ext.avakahada.paya, ext.avakahada.paya)],
            ["नाड़ी", NADI_HI.get(ext.avakahada.nadi, ext.avakahada.nadi), "नामाक्षर (युंजा)", f"{ext.avakahada.name_alphabet} ({ext.avakahada.yunja})"],
        ])
        sections.append(f"""
        {_banner("मूल जन्म विवरण, पंचांग, अवकहड़ा एवं घात चक्र")}
        <div class="two-col"><div>{basic_tbl}</div><div>{panch_tbl}</div></div>
        <h3>अवकहड़ा चक्र (नाम एवं गुण मिलान आधार)</h3>
        {ava_tbl}
        <div class="pagebreak"></div>
        """)

    # 3. PLANETARY POSITIONS + FAVORABILITY
    p_rows: list[list[str]] = []
    for p in [*raw_kundli.planets.values(), raw_kundli.ascendant]:
        av_st = bphs.avasthas.get(p.name) if bphs else None
        av_lbl = AVASTHA_HI.get(av_st.baladi, av_st.baladi) if av_st else "--"
        comb_lbl = "अस्त" if p.is_combust else "नहीं"
        p_rows.append([
            hi_planet(p.name),
            "वक्री" if p.is_retrograde else "--",
            hi_sign(p.sign_name),
            p.formatted_degree,
            hi_planet(p.sign_lord),
            f"{hi_nakshatra(p.nakshatra.name)} ({p.nakshatra.pada})",
            hi_planet(p.nakshatra.lord),
            f"भाव {p.whole_sign_house}",
            hi_dignity(p.dignity),
            f"{comb_lbl} / {av_lbl}",
        ])
    sections.append(f"""
    {_banner("ग्रह स्पष्ट स्थिति, नक्षत्र, बल एवं अवस्था विवरण")}
    {_tbl(["ग्रह", "वक्री", "राशि", "अंश", "राशिपति", "नक्षत्र (चरण)", "नक्षत्र स्वामी", "भाव", "स्थिति", "अस्त / अवस्था"], p_rows)}
    """)
    if ext is not None:
        fav_rows = [
            [hi_planet(c.planet), hi_sign(c.sign), hi_nakshatra(c.nakshatra), f"भाव {c.house}", hi_dignity(c.dignity), FAVORABILITY_HI.get(c.status, c.status)]
            for c in ext.favorability_cards
        ]
        sections.append(f"<h3>ग्रह शुभता आकलन</h3>{_tbl(['ग्रह', 'राशि', 'नक्षत्र', 'भाव', 'बल', 'शुभता'], fav_rows)}")
    sections.append('<div class="pagebreak"></div>')

    # 4. CORE CHARTS + SHODASHVARGA
    if ext is not None:
        c_lagna = _add_svg(raw_kundli.d1_chart, "लग्न कुण्डली (D1)", size=205)
        c_moon = _add_svg(ext.moon_chart, "चन्द्र कुण्डली", size=205)
        c_nav = _add_svg(raw_kundli.d9_chart, "नवांश कुण्डली (D9)", size=205)
        c_chal = _add_svg(raw_kundli.bhava_chalit_chart, "चलित कुण्डली", size=205)
        sections.append(f"""
        {_banner("मुख्य कुण्डली चक्र — लग्न, चन्द्र, नवांश (D9) एवं चलित")}
        <div class="two-col center-box"><div>{c_lagna}</div><div>{c_moon}</div></div>
        <div class="two-col center-box"><div>{c_nav}</div><div>{c_chal}</div></div>
        <div class="pagebreak"></div>
        """)

        varga_svgs: list[str] = []
        varga_rows: list[list[str]] = []
        for div in ext.divisional_charts:
            hi_name, hi_sig = VARGA_NAME_HI.get(div.code, (div.name, div.significance))
            varga_rows.append([div.code, hi_name, hi_sign(div.ascendant_sign_name), hi_sig])
            if div.code in ("D2", "D3", "D4", "D7", "D10", "D12", "D16", "D24"):
                v_chart = ChartData(
                    chart_type=div.code,  # type: ignore[arg-type]
                    ascendant_sign_index=div.ascendant_sign_index,
                    ascendant_sign_name=div.ascendant_sign_name,
                    houses=div.houses,
                )
                varga_svgs.append(_add_svg(v_chart, hi_name, size=190))

        sections.append(f"""
        {_banner("षोडशवर्ग कुण्डलियां (16 विभागीय वर्ग तालिका एवं मुख्य वर्ग चक्र)")}
        {_tbl(["वर्ग", "नाम", "वर्ग लग्न", "जीवन क्षेत्र महत्व"], varga_rows)}
        <div class="two-col center-box"><div>{varga_svgs[0] if len(varga_svgs)>0 else ''}</div><div>{varga_svgs[1] if len(varga_svgs)>1 else ''}</div></div>
        <div class="two-col center-box"><div>{varga_svgs[2] if len(varga_svgs)>2 else ''}</div><div>{varga_svgs[3] if len(varga_svgs)>3 else ''}</div></div>
        <div class="pagebreak"></div>
        """)

        # 5. CUSPS + FRIENDSHIPS
        cusp_rows = [
            [f"भाव {hc.house}", hi_sign(hc.madhya_sign), hc.madhya_deg_dms, hi_sign(hc.sandhi_sign), hc.sandhi_deg_dms]
            for hc in ext.house_cusps_and_sandhi
        ]
        fr_planets = [hi_planet(p) for p in ext.friendships.planets]
        comp_rows = [
            [hi_planet(p)] + [FRIENDSHIP_HI.get(ext.friendships.composite.get(p, {}).get(q, "--"), "--") for q in ext.friendships.planets]
            for p in ext.friendships.planets
        ]
        sections.append(f"""
        {_banner("भाव स्पष्ट (मध्य व संधि) एवं पंचधा मैत्री चक्र")}
        <p><b>लग्न अंश:</b> {raw_kundli.ascendant.formatted_degree} &nbsp;|&nbsp; <b>दशम मध्य (MC):</b> {ext.midheaven_dms}</p>
        {_tbl(["भाव", "मध्य राशि", "भाव मध्य", "संधि राशि", "भाव संधि"], cusp_rows)}
        <h3>पंचधा मैत्री (संयुक्त मैत्री चक्र)</h3>
        {_tbl(["ग्रह"] + fr_planets, comp_rows)}
        <div class="pagebreak"></div>
        """)

        # 6. KP SYSTEM & ASHTAKVARGA
        kp_p_rows = [
            [hi_planet(kp.body), hi_nakshatra(kp.nakshatra), str(kp.charan), hi_planet(kp.nakshatra_lord), hi_planet(kp.sub_lord), hi_planet(kp.sub_sub_lord)]
            for kp in ext.kp_system.planets
        ]
        kp_c_rows = [
            [f"भाव {kc.house}", hi_sign(kc.sign), kc.deg_dms, hi_planet(kc.sign_lord), hi_nakshatra(kc.nakshatra), hi_planet(kc.sub_lord)]
            for kc in ext.kp_system.house_cusps
        ]
        sav_row = ["सर्वाष्टकवर्ग"] + [str(v) for v in ext.ashtakvarga.sarvashtakvarga_totals] + [str(ext.ashtakvarga.grand_total)]
        bav_rows: list[list[str]] = [sav_row]
        for bname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
            bt = ext.ashtakvarga.bhinnashtakvarga.get(bname)
            if bt:
                bav_rows.append([hi_planet(bname)] + [str(x) for x in bt.totals_by_sign] + [str(bt.total_bindus)])

        sections.append(f"""
        {_banner("कृष्णमूर्ति पद्धति (KP System) एवं सर्वाष्टकवर्ग तालिका")}
        <p><b>के.पी. अयनांश:</b> {ext.kp_system.ayanamsa_dms}</p>
        {_tbl(["ग्रह", "नक्षत्र", "चरण", "नक्षत्रेश", "उप-स्वामी (Sub)", "उप-उप स्वामी"], kp_p_rows)}
        <h3>के.पी. भाव संधि</h3>
        {_tbl(["भाव", "राशि", "अंश", "राशि स्वामी", "नक्षत्र", "उप-स्वामी"], kp_c_rows)}
        <h3>सर्वाष्टकवर्ग व भिन्नाष्टकवर्ग (28+ बिंदु = अत्यंत शुभ)</h3>
        {_tbl(["ग्रह"] + list(RASHI_SHORT_HI) + ["कुल"], bav_rows)}
        <div class="pagebreak"></div>
        """)

        # 7. VIMSHOTTARI, YOGINI, CHARA & 5-YEAR VARSHAPHAL
        dasha_rows = [
            [hi_planet(m.planet), f"{m.years:.1f} वर्ष", f"{m.start_date} से {m.end_date}",
             ", ".join(f"{hi_planet(a.planet)} ({a.end_date})" for a in m.antardashas[:5])]
            for m in raw_kundli.vimshottari_dasha.mahadashas
        ]
        cd = ext.current_dasha
        yog_rows = [
            [f"{hi_yogini(yd.yogini)} ({yd.years}व • {hi_planet(yd.planet_lord)})", f"{yd.start_date} → {yd.end_date}", "सक्रिय ★" if yd.is_current else "--"]
            for yd in ext.yogini_dasha[:12]
        ]
        chara_rows = [
            [hi_sign(c.sign), f"{c.years} वर्ष", f"{c.start_date} → {c.end_date}", "सक्रिय ★" if c.is_current else "--"]
            for c in ext.chara_dasha
        ]
        varsh_html = "".join(
            f'<div class="card"><b>आयु {vy.age} वर्ष • वर्ष प्रवेश: {vy.solar_return_date} • वर्ष लग्न: {hi_sign(vy.varsha_lagna)} • मुंथा: {hi_sign(vy.muntha_sign)} (भाव {vy.muntha_house})</b>'
            f'<p style="color:#B45309;font-weight:bold;margin:3px 0;">{_e(vy.key_theme)} (वर्षेश: {hi_planet(vy.year_lord)})</p>'
            f'<p>{_e(vy.prediction)}</p></div>'
            for vy in ext.varshaphal_5_years
        )
        sections.append(f"""
        {_banner("विंशोत्तरी दशा (120 वर्ष), योगिनी दशा, जैमिनी चर दशा एवं वर्षफल")}
        <h3>वर्तमान सक्रिय दशा स्तर</h3>
        {_tbl(["स्तर", "ग्रह", "आरंभ", "समाप्ति"], [
            ["महादशा", hi_planet(cd.mahadasha), cd.mahadasha_start, cd.mahadasha_end],
            ["अंतर्दशा", hi_planet(cd.antardasha), cd.antardasha_start, cd.antardasha_end],
            ["प्रत्यंतर दशा", hi_planet(cd.pratyantardasha), cd.pratyantardasha_start, cd.pratyantardasha_end],
            ["सूक्ष्म दशा", hi_planet(cd.sookshma_dasha), cd.sookshma_start, cd.sookshma_end],
        ])}
        <h3>विंशोत्तरी महादशा समय-सारणी</h3>
        {_tbl(["महादशा", "अवधि", "समयावधि", "प्रमुख अंतर्दशाएं"], dasha_rows)}
        <div class="two-col">
          <div><h3>योगिनी दशा</h3>{_tbl(["योगिनी", "अवधि", "स्थिति"], yog_rows)}</div>
          <div><h3>जैमिनी चर दशा</h3>{_tbl(["राशि", "वर्ष", "अवधि", "स्थिति"], chara_rows)}</div>
        </div>
        <h3>5-वर्षीय भविष्यफल (ताजिक वर्षफल)</h3>
        {varsh_html}
        <div class="pagebreak"></div>
        """)

        # 8. DOSHAS, SADE SATI, GEMSTONES, RUDRAKSHA, NUMEROLOGY
        ks = ext.kaalsarp_dosha
        mg = ext.manglik_dosha
        pt = ext.pitra_dosha
        ss = ext.sade_sati
        gem_html = "".join(
            f'<div class="card"><b>{hi_gemstone(g.stone_name)}</b> ({hi_planet(g.planet)} • {g.weight_carats} रत्ती/कैरेट • धातु: {g.metal} • वार: {g.day})'
            f'<p>{_e(g.description)}</p><p><b>मंत्र:</b> {_e(g.mantra)} | <b>विधि:</b> {_e(g.time_to_wear)}</p></div>'
            for g in ext.gemstones
        )
        rud = ext.rudraksha
        num = ext.numerology
        ss_rows = [
            [hi_sign(ev.saturn_sign), ev.phase_type, ev.date, ev.summary]
            for ev in ss.events[:16]
        ]
        ss_status_txt = (
            f"हाँ — वर्तमान में साढ़ेसाती सक्रिय ({ss.current_phase or 'प्रभावी'} चरण)"
            if ss.is_present_now
            else f"नहीं — वर्तमान में साढ़ेसाती नहीं है ({hi_sign(ss.natal_moon_sign)} चन्द्र • शनि {hi_sign(ss.current_saturn_sign)} में) • {ss.dhaiya_status}"
        )
        sections.append(f"""
        {_banner("दोष विश्लेषण (कालसर्प, मांगलिक, पितृ, साढ़ेसाती) एवं रत्न / रुद्राक्ष उपाय")}
        <div class="card"><h3>कालसर्प दोष</h3><p>{_e(ks.summary)}</p><p><b>उपाय:</b> {_e(' • '.join(ks.remedies))}</p></div>
        <div class="card"><h3>मांगलिक दोष ({mg.total_percentage:.2f}%)</h3><p>{_e(mg.summary)}</p><p><b>उपाय:</b> {_e(' • '.join(mg.remedies))}</p></div>
        <div class="card"><h3>पितृ दोष</h3><p>{_e(pt.summary)}</p><p><b>उपाय:</b> {_e(' • '.join(pt.remedies))}</p></div>
        <div class="card"><h3>शनि साढ़ेसाती</h3><p>{_e(ss_status_txt)}</p>
        {_tbl(["शनि राशि", "चरण", "तिथि", "विवरण"], ss_rows) if ss_rows else ''}
        <p><b>उपाय:</b> {_e(' • '.join(ss.remedies))}</p></div>
        <h3>रत्न सुझाव (जीवन रत्न, कारक रत्न व भाग्य रत्न)</h3>
        {gem_html}
        <div class="card"><h3>रुद्राक्ष एवं अंक ज्योतिष सारांश</h3>
          <p><b>{_e(rud.title)}</b> (देवता: {_e(rud.ruling_deity)} | मंत्र: {_e(rud.mantra)}) — {_e(rud.benefits)}</p>
          <p><b>मूलांक {num.radical_number} ({hi_planet(num.radical_ruler)}), भाग्यांक {num.destiny_number}, नामांक {num.name_number}:</b> {_e(num.personality_summary)} {_e(num.vastu_advice)}</p>
        </div>
        <div class="pagebreak"></div>
        """)

    # 9. ASCENDANT REPORT & PLANET PROFILES
    asc_rep = ASCENDANT_REPORTS_HI.get(raw_kundli.ascendant.sign_index, ASCENDANT_REPORTS_HI[1])
    asc_paras = "".join(f"<p>{_e(p)}</p>" for p in asc_rep["paragraphs"])  # type: ignore[attr-defined]
    sections.append(f"""
    {_banner(f"लग्न फल — {asc_rep['sign']} लग्न")}
    {_tbl(["स्वामी", "प्रतीक", "तत्व व स्वभाव", "शुभ रत्न", "व्रत वार"], [[asc_rep["lord"], asc_rep["symbol"], asc_rep["characteristics"], asc_rep["lucky_gems"], asc_rep["day_of_fast"]]])}
    {_quote(str(asc_rep["sloka"]), "लग्न श्लोक")}
    {asc_paras}
    <p><b>सकारात्मक गुण:</b> {_e(', '.join(asc_rep['positive_traits']))} &nbsp;|&nbsp; <b>सावधानी:</b> {_e(', '.join(asc_rep['negative_traits']))}</p>
    <p><b>आध्यात्मिक सीख:</b> {_e(asc_rep['spiritual_lesson'])}</p>
    <div class="pagebreak"></div>
    """)

    for pname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        pos = raw_kundli.planets[pname]
        p_meta = PLANET_META_HI[pname]
        av_st = bphs.avasthas.get(pname) if bphs else None
        av_lbl = av_st.baladi if av_st else "Kumar"
        fav_card = next((c for c in ext.favorability_cards if c.planet == pname), None) if ext else None
        fav_lbl = fav_card.status if fav_card else "Neutral"
        lords = ", ".join(str(h) for h in range(1, 13) if raw_kundli.d1_chart.houses[h - 1].sign_lord == pname) or "Lagna"
        q1, h_paras = build_planet_house_profile(pname, pos.whole_sign_house, lords, av_lbl, pos.is_combust, lang="hi")
        q2, s_paras = build_planet_sign_profile(pname, pos.sign_index, pos.sign_name, fav_lbl, lang="hi")
        sections.append(f"""
        <div class="card">
          <h3>{hi_planet(pname)} ({p_meta['sanskrit']}) — {hi_sign(pos.sign_name)} {pos.formatted_degree} • भाव {pos.whole_sign_house} • नक्षत्र {hi_nakshatra(pos.nakshatra.name)} (चरण {pos.nakshatra.pada})</h3>
          <p>{_e(p_meta['karaka'])}</p>
          {_quote(q1, "भाव फल सारांश")}
          {''.join(f'<p>{_e(x)}</p>' for x in h_paras)}
          <p><i>{_e(q2)}</i></p>
          {''.join(f'<p>{_e(x)}</p>' for x in s_paras)}
          <p><b>मंत्र:</b> {_e(p_meta['mantra'])}</p>
        </div>
        """)
    sections.append('<div class="pagebreak"></div>')

    # 10. COMPREHENSIVE LIFE PREDICTIONS & DIRECT FINAL RESULTS
    life_sections = build_life_area_sections(raw_kundli, dossier, lang="hi")
    life_html = ""
    for key in ("career_and_govt", "finance_and_wealth", "marriage_and_family", "health_and_vitality"):
        sec = life_sections[key]
        life_html += f"<h3>{_e(sec['title'])}</h3>{_quote(str(sec['headline']))}"
        life_html += "".join(f"<p>{_e(p)}</p>" for p in sec["paragraphs"])  # type: ignore[attr-defined]
    sections.append(f"""
    {_banner("विस्तृत जीवन फलादेश — शिक्षा, करियर, सरकारी नौकरी, धन, विवाह एवं स्वास्थ्य")}
    {life_html}
    <div class="pagebreak"></div>
    """)

    direct = dossier.direct_results or raw_kundli.direct_results
    if direct is not None:
        tr_rows = [
            [hi_planet(t.planet), hi_sign(t.transit_sign), t.formatted_degree, "वक्री" if t.is_vakri else "मार्गी",
             f"भाव {t.house_from_lagna}", f"भाव {t.house_from_moon}", str(t.bav_bindus or "-"), t.transit_effect]
            for t in direct.live_transits
        ]
        v_cards = ""
        for pv in direct.planet_verdicts:
            v_hi = NET_VERDICT_HI.get(pv.net_verdict, pv.net_verdict)
            pos_li = "".join(f"<li>+ {_e(x)}</li>" for x in pv.positive_results)
            neg_li = "".join(f"<li>- {_e(x)}</li>" for x in pv.negative_results)
            v_cards += f"""
            <div class="card">
              <b>{_e(pv.headline)} ({_e(v_hi)})</b>
              <p style="color:#5B627B;font-size:8.2pt;">{_e(pv.functional_role)} | {_e(pv.avastha_summary)} | {_e(pv.shadbala_status)} | {_e(pv.ashtakvarga_summary)}</p>
              <p><b>नियम जांच:</b> {_e(' '.join(pv.cross_check_factors[:4]))}</p>
              <div class="two-col">
                <div class="pos-box"><b>शुभ परिणाम (Direct Positive):</b><ul>{pos_li}</ul></div>
                <div class="neg-box"><b>सावधानी / नकारात्मक (Caution):</b><ul>{neg_li}</ul></div>
              </div>
              <p><b>दशा एवं गोचर:</b> {_e(pv.dasha_activation)} | {_e(pv.live_transit_summary)}</p>
              <p><b>प्रभावी उपाय:</b> {_e(pv.remedy_action)}</p>
            </div>
            """
        sections.append(f"""
        {_banner("प्रत्यक्ष अंतिम फलादेश (Direct Final Results — क्रॉस-चेक निष्कर्ष)")}
        {_quote(direct.executive_verdict, "समग्र निर्णायक निष्कर्ष")}
        <p>{_e(' • '.join(direct.lagna_and_chart_backbone))}</p>
        {_quote(direct.current_dasha_trigger_verdict, "वर्तमान सक्रिय दशा फल")}
        <h3>आज का लाइव ग्रह गोचर</h3>
        {_tbl(["ग्रह", "गोचर राशि", "अंश", "गति", "लग्न से", "चन्द्र से", "बिंदु", "प्रत्यक्ष गोचर फल"], tr_rows)}
        {v_cards}
        <div class="pagebreak"></div>
        """)

    # 10B. DEDICATED MARRIAGE YEAR, MONTH WINDOWS & SPOUSE PROFILE
    mar = raw_kundli.marriage_report
    if mar is not None:
        win_rows = [
            [w.year_label, w.month_window, w.dasha_combination, w.transit_alignment, f"{w.probability_score}% ({w.confidence_tier})"]
            for w in mar.best_month_windows
        ]
        age_rows = [
            [r.bphs_ref, r.indicated_age, "सक्रिय" if r.applies_strongly else "संदर्भ", r.rule_explanation]
            for r in mar.bphs_age_rules
        ]
        s_items = "".join(f"<li>+ {_e(s)}</li>" for s in mar.relationship_trajectory.strengths)
        w_items = "".join(f"<li>• {_e(w)}</li>" for w in mar.relationship_trajectory.watch_areas)
        rem_items = "".join(f"<li>{_e(x)}</li>" for x in mar.remedies_and_muhurta_guidance)
        sections.append(f"""
        {_banner("विस्तृत विवाह विश्लेषण — वर्ष, शुभ मास, जीवनसाथी का स्वरूप व दांपत्य भविष्य")}
        {_quote(mar.headline_summary, f"{mar.marriage_type} | {mar.timing_horizon}")}
        <h3>संभावित विवाह वर्ष एवं शुभ मास (दशा + गुरु-शनि दोहरा गोचर)</h3>
        {_tbl(["वर्ष", "शुभ मास अवधि", "सक्रिय दशा", "गोचर स्थिति", "प्रबलता"], win_rows, ["10%", "20%", "24%", "28%", "18%"])}
        <h3>जीवनसाथी का स्वरूप, स्वभाव, करियर व दिशा</h3>
        <div class="card">
          <p><b>शारीरिक रूप-रंग व आकर्षण:</b> {_e(mar.spouse_profile.physical_appearance)}</p>
          <p><b>स्वभाव व मूल्य:</b> {_e(mar.spouse_profile.temperament_and_values)}</p>
          <p><b>करियर व पृष्ठभूमि:</b> {_e(mar.spouse_profile.career_and_background)}</p>
          <p><b>दिशा एवं मिलन विधि:</b> {_e(mar.spouse_profile.partner_direction_hint)} {_e(mar.spouse_profile.meeting_and_union_mode)}</p>
        </div>
        <h3>दांपत्य जीवन कैसा चलेगा? (स्कोर: {mar.relationship_trajectory.marital_happiness_score}/100)</h3>
        <div class="card">
          <p>{_e(mar.relationship_trajectory.overall_bond_forecast)}</p>
          <div class="two-col">
            <div class="pos-box"><b>मजबूत पक्ष:</b><ul>{s_items}</ul></div>
            <div class="neg-box"><b>सावधानी व संतुलन बिंदु:</b><ul>{w_items}</ul></div>
          </div>
          <p><b>उपपद व मांगलिक सार:</b> {_e(mar.relationship_trajectory.manglik_and_upapada_summary)}</p>
        </div>
        <h3>बृहत् पाराशर अध्याय 18 विवाह आयु सूत्र एवं मुहूर्त मार्गदर्शन</h3>
        {_tbl(["शास्त्र संदर्भ", "आयु योग", "स्थिति", "विवरण"], age_rows, ["18%", "18%", "12%", "52%"])}
        <div class="card"><b>उपाय एवं शुद्ध मुहूर्त निर्देश:</b><ul>{rem_items}</ul></div>
        <div class="pagebreak"></div>
        """)

    # 11. BPHS RULES + EXECUTIVE AI SYNTHESIS
    bphs_cat_hi = {
        "lagna_nature": "लग्न एवं योगकारक",
        "bhava_lord_effect": "भावेश फल (अ. 24)",
        "house_effect": "भाव फल (अ. 12-23)",
        "yoga": "योग फल",
        "raj_yoga": "राजयोग",
        "dhana_yoga": "धनयोग",
        "nabhasa_yoga": "नाभस योग",
        "avastha": "ग्रह अवस्था (अ. 45)",
        "karakamsa": "कारकांश (अ. 33)",
        "pada": "आरूढ़ पद (अ. 29)",
        "upagraha": "उपग्रह (अ. 25)",
        "strength_principle": "षड्बल सिद्धांत",
        "longevity_maraka": "आयु व मारक",
    }
    bphs_list: list[BPHSRuleMatch] = (
        dossier.lagna_and_functional_nature
        + dossier.bhava_lord_effects
        + dossier.house_by_house_effects
        + dossier.active_yogas_and_doshas
        + dossier.planetary_avasthas
        + dossier.karakamsa_and_padas
        + dossier.upagraha_effects
        + dossier.strength_and_longevity_principles
    )[:100]
    bphs_cards = ""
    for r in bphs_list:
        cat_hi = bphs_cat_hi.get(r.rule_category, r.rule_category)
        notes_html = (
            f'<div style="margin-top:4px;padding:5px 7px;background:#FFF9DF;border-left:2.5px solid #D4AF37;font-size:7.8pt;line-height:1.45;">{_e(r.commentary_notes)}</div>'
            if r.commentary_notes
            else ""
        )
        bphs_cards += f"""
        <div class="card">
          <div style="font-weight:bold;color:#1C2245;font-size:8.6pt;">{_e(r.title)} • <span style="color:#B45309;">{_e(r.match_reason)}</span></div>
          <div style="color:#6B7280;font-size:7.4pt;margin-bottom:3px;">बृहत् पाराशर अध्याय {r.chapter_number}, श्लोक {r.shloka_range} (पृ.{r.page_number}) • {_e(cat_hi)}</div>
          <p>{_e(r.shloka_text)}</p>
          {notes_html}
        </div>
        """
    ai_block = ""
    if ai_interpretation is not None:
        ai_block = f"""
        <h3>समग्र वैदिक एआई (AI) निष्कर्ष</h3>
        <div class="card"><p><b>सारांश:</b> {_e(ai_interpretation.executive_summary)}</p>
        <p><b>व्यक्तित्व व लग्न:</b> {_e(ai_interpretation.core_personality_and_lagna)}</p>
        <p><b>करियर एवं धन:</b> {_e(ai_interpretation.career_and_financial_growth)}</p>
        <p><b>विवाह एवं परिवार:</b> {_e(ai_interpretation.marriage_and_relationships)}</p>
        <p><b>स्वास्थ्य:</b> {_e(ai_interpretation.health_tendencies)}</p>
        <p><b>वर्तमान दशा भविष्यफल:</b> {_e(ai_interpretation.active_dasha_forecast)}</p></div>
        """

    sections.append(f"""
    {_banner(f"बृहत् पाराशर होरा शास्त्र नियम संदर्भ ({dossier.total_rules_matched} मिलान नियम)")}
    {bphs_cards}
    {ai_block}
    """)

    html = f"""
    <html>
    <head>
    <style>
      {font_css}
      body {{ font-family: "Deva", sans-serif; font-size: 9pt; color: #1F2437; line-height: 1.45; }}
      .cover-top {{ background: #1C2245; color: #FFFFFF; text-align: center; padding: 10px; font-weight: bold; font-size: 10pt; }}
      .cover-card {{ background: #1C2245; color: #FFFFFF; border: 2px solid #D4AF37; padding: 18px; text-align: center; margin: 14px 0; }}
      .cover-card h1 {{ color: #D4AF37; font-size: 19pt; margin: 0 0 6px 0; }}
      .cover-card p {{ margin: 0; font-size: 9.5pt; color: #F4F6FB; }}
      .banner {{ background: #FFF9DF; border: 1.4px solid #E8710A; color: #E8710A; font-weight: bold; font-size: 12pt; text-align: center; padding: 7px 10px; margin: 6px 0 10px 0; }}
      .quote {{ background: #FFFDF5; border: 1px solid #D4AF37; padding: 8px 12px; margin: 8px 0; text-align: center; }}
      .qlabel {{ color: #B45309; font-weight: bold; font-size: 8.5pt; margin-bottom: 3px; }}
      .qtxt {{ color: #1C2245; font-weight: bold; font-size: 9.2pt; }}
      h3 {{ color: #1C2245; font-size: 10.5pt; margin: 10px 0 4px 0; border-bottom: 1px solid #E5B567; padding-bottom: 2px; }}
      p {{ margin: 4px 0; }}
      ul {{ margin: 3px 0 3px 14px; padding: 0; }}
      table {{ width: 100%; border-collapse: collapse; margin: 6px 0; font-size: 7.8pt; }}
      th {{ background: #E8710A; color: #FFFFFF; font-weight: bold; padding: 4px 5px; border: 0.6px solid #E5B567; text-align: left; }}
      td {{ padding: 4px 5px; border: 0.6px solid #E5B567; vertical-align: top; }}
      tr:nth-child(even) td {{ background: #FFF0F3; }}
      .two-col {{ display: flex; gap: 10px; width: 100%; margin: 6px 0; }}
      .two-col > div {{ flex: 1; }}
      .center-box {{ text-align: center; margin: 10px 0; }}
      .card {{ border: 0.8px solid #E5B567; background: #FFFDF5; padding: 7px 10px; margin: 6px 0; }}
      .pos-box {{ background: #DCFCE7; padding: 6px; border: 0.6px solid #16A34A; font-size: 8pt; }}
      .neg-box {{ background: #FEE2E2; padding: 6px; border: 0.6px solid #DC2626; font-size: 8pt; }}
      .pagebreak {{ page-break-before: always; }}
    </style>
    </head>
    <body>{"".join(sections)}</body>
    </html>
    """

    story = pymupdf.Story(html=html, archive=archive)
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (34, 34, -34, -34)

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        writer = pymupdf.DocumentWriter(tmp_path)
        more = True
        while more:
            dev = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(dev, None)
            writer.end_page()
        writer.close()
        return Path(tmp_path).read_bytes()
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
