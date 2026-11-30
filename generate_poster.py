#!/usr/bin/env python3
"""Deterministic front-page newspaper poster generator for 29 November 2026 world news."""

from __future__ import annotations

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1024
HEIGHT = 1024

# Palette strictly following the design specification
BG_PAPER = "#F7F3E8"
CARD_PAPER = "#FCF9F2"
STRIP_PAPER = "#EFE9D8"
NAVY_MASTHEAD = "#0F2040"
RED_ACCENT = "#C0392B"  # Strictly reserved for hero tag and date line only
INK_HEADLINE = "#0F2040"
INK_BODY = "#1C2833"
INK_MUTED = "#2E4053"
RULE_DARK = "#0F2040"
RULE_LIGHT = "#CFC6B2"

# Distinct non-red region tag colours for secondary cards and strip
TAG_MIDEAST = "#1B3B5F"
TAG_ISRAEL = "#145369"
TAG_EUROPE = "#1E3A6E"
TAG_ATLANTIC = "#135D54"
TAG_NAMERICA = "#283747"
TAG_ASIA = "#1A365D"
TAG_SASIA = "#214E63"


def _find_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    search_dirs = [
        r"C:\Windows\Fonts",
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/liberation",
        "/usr/share/fonts/truetype/freefont",
        "/usr/share/fonts/TTF",
        "/System/Library/Fonts",
    ]
    for name in candidates:
        if os.path.isabs(name) and os.path.exists(name):
            return ImageFont.truetype(name, size=size)
        for d in search_dirs:
            path = os.path.join(d, name)
            if os.path.exists(path):
                return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def load_fonts() -> dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont]:
    serif_bold = ["georgiab.ttf", "timesbd.ttf", "DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"]
    serif_reg = ["georgia.ttf", "times.ttf", "DejaVuSerif.ttf", "LiberationSerif-Regular.ttf"]
    serif_italic = ["georgiai.ttf", "timesi.ttf", "DejaVuSerif-Italic.ttf", "LiberationSerif-Italic.ttf"]
    sans_bold = ["segoeuib.ttf", "arialbd.ttf", "verdanab.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
    sans_reg = ["segoeui.ttf", "arial.ttf", "verdana.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]

    return {
        "masthead": _find_font(serif_bold, 52),
        "dateline": _find_font(sans_bold, 17),
        "hero_head": _find_font(serif_bold, 34),
        "hero_body": _find_font(sans_reg, 18),
        "sub_head": _find_font(serif_bold, 20),
        "sub_body": _find_font(sans_reg, 18),
        "card_head": _find_font(serif_bold, 22),
        "card_body": _find_font(sans_reg, 18),
        "tag": _find_font(sans_bold, 13),
        "strip_tag": _find_font(sans_bold, 12),
        "strip_head": _find_font(sans_bold, 16),
        "strip_body": _find_font(sans_reg, 16),
        "section_lbl": _find_font(sans_bold, 13),
        "map_lbl": _find_font(sans_bold, 12),
        "footer_italic": _find_font(serif_italic, 16),
        "footer_date": _find_font(sans_bold, 15),
    }


class LayoutTracker:
    """Tracks rendered text bounding boxes to guarantee zero clipping and zero overlap."""

    def __init__(self, draw: ImageDraw.ImageDraw) -> None:
        self.draw = draw
        self.boxes: list[tuple[str, tuple[int, int, int, int]]] = []

    def text(
        self,
        xy: tuple[int, int],
        content: str,
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        fill: str,
        max_right: int = WIDTH - 24,
        anchor: str | None = None,
    ) -> tuple[int, int, int, int]:
        bbox_kwargs: dict[str, object] = {"font": font}
        if anchor:
            bbox_kwargs["anchor"] = anchor
        bbox = self.draw.textbbox(xy, content, **bbox_kwargs)
        x0, y0, x1, y1 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
        if x0 < 16 or y0 < 12 or x1 > max_right or y1 > HEIGHT - 12:
            raise ValueError(f"Text out of bounds: {content!r} -> {bbox} (max_right={max_right})")
        for prev_text, pb in self.boxes:
            # Check strict intersection (with 1px tolerance for font ascender/descender padding)
            if x0 < pb[2] - 1 and x1 > pb[0] + 1 and y0 < pb[3] - 2 and y1 > pb[1] + 2:
                raise ValueError(f"Text overlap between {content!r} {bbox} and {prev_text!r} {pb}")
        draw_kwargs: dict[str, object] = {"font": font, "fill": fill}
        if anchor:
            draw_kwargs["anchor"] = anchor
        self.draw.text(xy, content, **draw_kwargs)
        self.boxes.append((content, (x0, y0, x1, y1)))
        return (x0, y0, x1, y1)


def draw_tag(
    draw: ImageDraw.ImageDraw,
    tracker: LayoutTracker,
    x: int,
    y: int,
    label: str,
    bg_color: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fixed_w: int | None = None,
    h: int = 24,
) -> int:
    tb = draw.textbbox((0, 0), label, font=font)
    tw = tb[2] - tb[0]
    w = fixed_w if fixed_w is not None else tw + 18
    draw.rounded_rectangle((x, y, x + w, y + h), radius=3, fill=bg_color)
    tx = x + w // 2
    ty = y + h // 2
    tracker.text((tx, ty), label, font=font, fill="#FFFFFF", max_right=x + w + 2, anchor="mm")
    return w


def draw_gulf_map(
    draw: ImageDraw.ImageDraw,
    tracker: LayoutTracker,
    rect: tuple[int, int, int, int],
    font_lbl: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> None:
    """Draws a crisp code-only map motif: dark sea band, ship silhouette, and three region dots."""
    x0, y0, x1, y1 = rect
    # Landmass background (sandstone paper tint)
    draw.rounded_rectangle(rect, radius=4, fill="#EDE4CE", outline=RULE_DARK, width=2)

    # Subtle latitude/longitude grid lines
    for frac in (0.33, 0.66):
        gx = int(x0 + (x1 - x0) * frac)
        gy = int(y0 + (y1 - y0) * frac)
        draw.line((gx, y0 + 2, gx, y1 - 2), fill="#D8CEB8", width=1)
        draw.line((x0 + 2, gy, x1 - 2, gy), fill="#D8CEB8", width=1)

    # Dark sea band (Red Sea -> Bab el-Mandeb -> Gulf of Aden wide sea channel)
    sea_poly = [
        (x0 + 14, y0 + 18),
        (x0 + 98, y0 + 18),
        (x0 + 178, y1 - 62),
        (x1 - 14, y1 - 62),
        (x1 - 14, y1 - 14),
        (x0 + 116, y1 - 14),
        (x0 + 14, y0 + 88),
    ]
    draw.polygon(sea_poly, fill=NAVY_MASTHEAD)

    # Persian Gulf corner water accent (top-right)
    gulf_poly = [
        (x1 - 78, y0 + 14),
        (x1 - 14, y0 + 14),
        (x1 - 14, y0 + 62),
        (x1 - 50, y0 + 50),
    ]
    draw.polygon(gulf_poly, fill="#1B3B5F")

    # Coastline highlight strokes
    draw.line([(x0 + 98, y0 + 18), (x0 + 178, y1 - 62), (x1 - 14, y1 - 62)], fill="#F7F3E8", width=2)
    draw.line([(x0 + 14, y0 + 88), (x0 + 116, y1 - 14)], fill="#F7F3E8", width=2)

    # Ship silhouette cleanly centered inside the wide southern sea band
    sx, sy = x0 + 236, y1 - 33
    hull = [
        (sx - 34, sy),
        (sx + 36, sy),
        (sx + 27, sy + 12),
        (sx - 27, sy + 12),
    ]
    draw.polygon(hull, fill="#F7F3E8")
    # Superstructure / bridge blocks & mast
    draw.rectangle((sx - 19, sy - 8, sx - 5, sy), fill="#F7F3E8")
    draw.rectangle((sx + 1, sy - 6, sx + 12, sy), fill="#D6EAF8")
    draw.rectangle((sx + 15, sy - 13, sx + 24, sy), fill="#F7F3E8")
    draw.line((sx + 19, sy - 20, sx + 19, sy - 13), fill="#F7F3E8", width=2)
    # Wake lines behind ship (strictly inside sea band)
    draw.line((sx - 48, sy + 5, sx - 32, sy + 5), fill="#85C1E9", width=2)
    draw.line((sx - 43, sy + 10, sx - 30, sy + 10), fill="#85C1E9", width=1)

    # Three region dots (Jeddah, Riyadh, Ras Isa) - high-contrast gold/navy markers
    points = [
        ("Riyadh", (x0 + 206, y0 + 56), (x0 + 219, y0 + 56), "lm"),
        ("Jeddah", (x0 + 104, y0 + 66), (x0 + 117, y0 + 64), "lm"),
        ("Ras Isa", (x0 + 156, y0 + 118), (x0 + 169, y0 + 112), "lm"),
    ]
    # Connecting strike lines between sites
    draw.line([points[0][1], points[2][1]], fill="#5D6D7E", width=2)
    draw.line([points[1][1], points[2][1]], fill="#5D6D7E", width=2)

    for name, (px, py), (lx, ly), anc in points:
        draw.ellipse((px - 8, py - 8, px + 8, py + 8), fill=NAVY_MASTHEAD, outline="#FFFFFF", width=2)
        draw.ellipse((px - 4, py - 4, px + 4, py + 4), fill="#F4D03F")
        lb = draw.textbbox((lx, ly), name, font=font_lbl, anchor=anc)
        pad = 3
        draw.rounded_rectangle(
            (lb[0] - pad, lb[1] - 2, lb[2] + pad, lb[3] + 2),
            radius=3,
            fill="#FCF9F2",
            outline="#85929E",
            width=1,
        )
        tracker.text((lx, ly), name, font=font_lbl, fill=INK_HEADLINE, max_right=x1 - 4, anchor=anc)


def draw_card_motif(draw: ImageDraw.ImageDraw, kind: str, cx: int, cy: int) -> None:
    """Minimal geometric editorial icons drawn purely with shapes."""
    if kind == "satellite":
        # Tilted satellite body + solar wings + signal arcs
        draw.rectangle((cx - 6, cy - 6, cx + 6, cy + 6), fill=TAG_MIDEAST)
        draw.rectangle((cx - 22, cy - 4, cx - 9, cy + 4), fill="#2E6B9E", outline=TAG_MIDEAST, width=1)
        draw.rectangle((cx + 9, cy - 4, cx + 22, cy + 4), fill="#2E6B9E", outline=TAG_MIDEAST, width=1)
        draw.line((cx - 9, cy, cx + 9, cy), fill=TAG_MIDEAST, width=2)
        draw.arc((cx - 10, cy + 4, cx + 10, cy + 20), start=30, end=150, fill=TAG_MIDEAST, width=2)
        draw.arc((cx - 16, cy + 6, cx + 16, cy + 28), start=35, end=145, fill=TAG_MIDEAST, width=2)
    elif kind == "rotation":
        # Two opposing arrows / seats representing PM rotation
        draw.arc((cx - 14, cy - 14, cx + 14, cy + 14), start=200, end=340, fill=TAG_ISRAEL, width=3)
        draw.polygon([(cx + 14, cy - 5), (cx + 8, cy - 11), (cx + 17, cy - 12)], fill=TAG_ISRAEL)
        draw.arc((cx - 14, cy - 14, cx + 14, cy + 14), start=20, end=160, fill=TAG_ISRAEL, width=3)
        draw.polygon([(cx - 14, cy + 5), (cx - 8, cy + 11), (cx - 17, cy + 12)], fill=TAG_ISRAEL)
    elif kind == "ballot":
        # Ballot box + paper ballot entering slot
        draw.rectangle((cx - 14, cy - 2, cx + 14, cy + 14), outline=TAG_EUROPE, fill="#EBF0F7", width=2)
        draw.line((cx - 9, cy - 2, cx + 9, cy - 2), fill=TAG_EUROPE, width=3)
        draw.rectangle((cx - 6, cy - 14, cx + 6, cy - 2), outline=TAG_EUROPE, fill="#FFFFFF", width=2)
    elif kind == "court_oil":
        # Balanced scales of justice
        draw.line((cx - 14, cy - 7, cx + 14, cy - 7), fill=TAG_ATLANTIC, width=2)
        draw.line((cx, cy - 14, cx, cy + 12), fill=TAG_ATLANTIC, width=2)
        draw.line((cx - 8, cy + 12, cx + 8, cy + 12), fill=TAG_ATLANTIC, width=3)
        draw.polygon([(cx - 11, cy - 6), (cx - 15, cy + 4), (cx - 7, cy + 4)], fill=TAG_ATLANTIC)
        draw.polygon([(cx + 11, cy - 6), (cx + 7, cy + 4), (cx + 15, cy + 4)], fill=TAG_ATLANTIC)
    elif kind == "bank":
        # Classical bank pediment + columns
        draw.polygon([(cx - 16, cy - 5), (cx, cy - 15), (cx + 16, cy - 5)], fill=TAG_NAMERICA)
        for bx in (cx - 11, cx - 3, cx + 5, cx + 11):
            draw.line((bx, cy - 4, bx, cy + 10), fill=TAG_NAMERICA, width=2)
        draw.rectangle((cx - 16, cy + 10, cx + 16, cy + 14), fill=TAG_NAMERICA)


def build_poster(output_path: Path) -> None:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_PAPER)
    draw = ImageDraw.Draw(img)
    fonts = load_fonts()
    tracker = LayoutTracker(draw)

    margin = 32
    right_edge = WIDTH - margin

    # Outer newspaper frame border
    draw.rectangle((16, 16, WIDTH - 16, HEIGHT - 16), outline=RULE_DARK, width=2)
    draw.rectangle((20, 20, WIDTH - 20, HEIGHT - 20), outline=RULE_LIGHT, width=1)

    # 1. MASTHEAD (#0F2040)
    mast_x0, mast_y0, mast_x1, mast_y1 = margin, 28, right_edge, 108
    draw.rectangle((mast_x0, mast_y0, mast_x1, mast_y1), fill=NAVY_MASTHEAD)
    tracker.text(
        (WIDTH // 2, (mast_y0 + mast_y1) // 2),
        "THE WORLD IN ONE DAY",
        font=fonts["masthead"],
        fill="#FFFFFF",
        max_right=mast_x1,
        anchor="mm",
    )

    # 2. DATE LINE (#C0392B red accent strictly used here and on the hero tag)
    date_y0, date_y1 = 108, 142
    draw.rectangle((mast_x0, date_y0, mast_x1, date_y1), fill=RED_ACCENT)
    tracker.text(
        (WIDTH // 2, (date_y0 + date_y1) // 2),
        "SUNDAY, 29 NOVEMBER 2026  —  WORLD NEWS IN ONE IMAGE",
        font=fonts["dateline"],
        fill="#FFFFFF",
        max_right=mast_x1,
        anchor="mm",
    )

    # 3. HERO PANEL (Top half: Lead Story #1 + Map Motif, paired with Story #2)
    hero_y0, hero_y1 = 154, 376
    draw.rounded_rectangle((margin, hero_y0, right_edge, hero_y1), radius=4, fill=CARD_PAPER, outline=RULE_DARK, width=2)

    hx = margin + 16
    draw_tag(draw, tracker, hx, hero_y0 + 14, "MIDDLE EAST / GULF", RED_ACCENT, fonts["tag"])
    tracker.text(
        (hx + 178, hero_y0 + 26),
        "LEAD REPORT",
        font=fonts["section_lbl"],
        fill=INK_MUTED,
        max_right=630,
        anchor="lm",
    )

    # Large hero headline (2 lines)
    tracker.text((hx, hero_y0 + 44), "Saudi Coalition & Houthis", font=fonts["hero_head"], fill=INK_HEADLINE, max_right=642)
    tracker.text((hx, hero_y0 + 83), "Trade Strikes; Pakistan Aids", font=fonts["hero_head"], fill=INK_HEADLINE, max_right=642)

    # Factual lines for Story #1
    hero_lines = [
        "Houthis claim hits on a Jeddah terminal and on Riyadh;",
        "Saudi-led coalition strikes Yemen's port of Ras Isa.",
        "Pakistan says it will send troops & support to Saudi Arabia.",
    ]
    for idx, line in enumerate(hero_lines):
        tracker.text(
            (hx, hero_y0 + 128 + idx * 26),
            line,
            font=fonts["hero_body"],
            fill=INK_BODY,
            max_right=642,
        )

    # Code-drawn map motif on the right of the hero panel
    draw_gulf_map(draw, tracker, (652, hero_y0 + 14, right_edge - 14, hero_y1 - 14), fonts["map_lbl"])

    # Story #2 (Secondary Mideast story in main 6 selection)
    sub_y0, sub_y1 = 386, 464
    draw.rounded_rectangle((margin, sub_y0, right_edge, sub_y1), radius=4, fill=CARD_PAPER, outline=RULE_LIGHT, width=2)
    draw.rounded_rectangle((margin, sub_y0 + 2, margin + 5, sub_y1 - 2), radius=2, fill=TAG_MIDEAST)
    draw_card_motif(draw, "satellite", margin + 36, (sub_y0 + sub_y1) // 2 - 2)
    sx = margin + 70
    tag2_w = draw_tag(draw, tracker, sx, sub_y0 + 12, "MIDDLE EAST", TAG_MIDEAST, fonts["tag"])
    tracker.text(
        (sx + tag2_w + 12, sub_y0 + 11),
        "Report: Iran Used Starlink in Attacks; SpaceX Denies",
        font=fonts["sub_head"],
        fill=INK_HEADLINE,
        max_right=right_edge - 12,
    )
    tracker.text(
        (sx, sub_y0 + 44),
        "A report says Iran used Musk's Starlink in attacks on US forces; SpaceX rejects the report.",
        font=fonts["sub_body"],
        fill=INK_BODY,
        max_right=right_edge - 12,
    )

    # 4. MIDDLE GRID (2 columns x 2 rows: Stories #3, #4, #5, #6)
    grid_top = 476
    col_gap = 20
    row_gap = 14
    card_w = (right_edge - margin - col_gap) // 2  # 470 px
    card_h = 144

    cards = [
        {
            "tag": "MIDDLE EAST / ISRAEL",
            "color": TAG_ISRAEL,
            "icon": "rotation",
            "headline": "Netanyahu Offers PM Rotation",
            "lines": [
                "Offers to rotate prime minister role with rival",
                "Gadi Eisenkot and let him go first; talks under way.",
            ],
        },
        {
            "tag": "EUROPE",
            "color": TAG_EUROPE,
            "icon": "ballot",
            "headline": "Spain Votes in Key Election",
            "lines": [
                "Voters cast ballots as conservatives and the far",
                "right seek to end Prime Minister Sanchez's rule.",
            ],
        },
        {
            "tag": "SOUTH ATLANTIC",
            "color": TAG_ATLANTIC,
            "icon": "court_oil",
            "headline": "Falklands Oil Bid Rejected",
            "lines": [
                "An international court rejects Argentina's bid",
                "to halt the Falklands oil project.",
            ],
        },
        {
            "tag": "NORTH AMERICA",
            "color": TAG_NAMERICA,
            "icon": "bank",
            "headline": "United Fidelity Bank Seized",
            "lines": [
                "Biggest US bank failure since 2024: 22 branches",
                "shut down and taken over by First Citizens Bank.",
            ],
        },
    ]

    # Wait: verify Eisenkot first name! In prompt story #3:
    # "Netanyahu offers to rotate the Israeli prime minister role with Eisenkot and let his rival go first; coalition talks are under way."
    # Prompt rule: "Do not invent dates, numbers, names, or quotes. If a detail below is uncertain, leave that detail out rather than guessing."
    # Use ONLY "Eisenkot" (not "Gadi Eisenkot") so zero unstated names are added!
    cards[0]["lines"] = [
        "Offers to rotate Israeli PM role with Eisenkot",
        "and let his rival go first; coalition talks under way.",
    ]

    for idx, card in enumerate(cards):
        r = idx // 2
        c = idx % 2
        cx0 = margin + c * (card_w + col_gap)
        cy0 = grid_top + r * (card_h + row_gap)
        cx1 = cx0 + card_w
        cy1 = cy0 + card_h

        draw.rounded_rectangle((cx0, cy0, cx1, cy1), radius=4, fill=CARD_PAPER, outline=RULE_LIGHT, width=2)
        draw.rounded_rectangle((cx0, cy0 + 2, cx0 + 5, cy1 - 2), radius=2, fill=card["color"])

        ix = cx0 + 16
        draw_tag(draw, tracker, ix, cy0 + 12, card["tag"], card["color"], fonts["tag"])
        draw_card_motif(draw, card["icon"], cx1 - 28, cy0 + 25)

        tracker.text(
            (ix, cy0 + 44),
            card["headline"],
            font=fonts["card_head"],
            fill=INK_HEADLINE,
            max_right=cx1 - 12,
        )
        for l_idx, line in enumerate(card["lines"]):
            tracker.text(
                (ix, cy0 + 78 + l_idx * 26),
                line,
                font=fonts["card_body"],
                fill=INK_BODY,
                max_right=cx1 - 12,
            )

    # 5. BOTTOM STRIP (Stories #7, #8, #9, #10 as one-line items with region tags)
    strip_hdr_y = 788
    draw.line((margin, strip_hdr_y, right_edge, strip_hdr_y), fill=RULE_DARK, width=2)
    strip_box_y0, strip_box_y1 = 796, 956
    draw.rounded_rectangle((margin, strip_box_y0, right_edge, strip_box_y1), radius=4, fill=STRIP_PAPER, outline=RULE_LIGHT, width=1)

    strip_items = [
        ("NORTH AMERICA", TAG_NAMERICA, "Mike Love Dies at 85", "US musician and Beach Boys co-founder dies at 85."),
        ("ASIA", TAG_ASIA, "Kamchatka 6.2 Quake", "Magnitude-6.2 earthquake strikes Russia's Kamchatka Peninsula."),
        ("ASIA", TAG_ASIA, "Kunar School Blast", "Explosion near a school in Kunar, eastern Afghanistan, kills & injures dozens."),
        ("SOUTH ASIA", TAG_SASIA, "Bangladesh Lockdown", "The Awami League launches a two-day nationwide lockdown."),
    ]

    for idx, (stag, scol, shead, sfact) in enumerate(strip_items):
        ry = strip_box_y0 + 10 + idx * 38
        if idx > 0:
            draw.line((margin + 10, ry - 5, right_edge - 10, ry - 5), fill="#DDD5C3", width=1)
        sx0 = margin + 12
        draw_tag(draw, tracker, sx0, ry, stag, scol, fonts["strip_tag"], fixed_w=126, h=24)
        hx0 = sx0 + 136
        hb = tracker.text(
            (hx0, ry + 2),
            shead + " — ",
            font=fonts["strip_head"],
            fill=INK_HEADLINE,
            max_right=right_edge - 10,
        )
        tracker.text(
            (hb[2] + 2, ry + 2),
            sfact,
            font=fonts["strip_body"],
            fill=INK_BODY,
            max_right=right_edge - 10,
        )

    # 6. FOOTER
    foot_y = 966
    draw.line((margin, foot_y, right_edge, foot_y), fill=RULE_DARK, width=2)
    tracker.text(
        (margin + 4, foot_y + 10),
        "Six stories shaping Sunday — read the image, not the feed.",
        font=fonts["footer_italic"],
        fill=INK_HEADLINE,
        max_right=right_edge - 130,
    )
    tracker.text(
        (right_edge - 4, foot_y + 10),
        "29 NOV 2026",
        font=fonts["footer_date"],
        fill=NAVY_MASTHEAD,
        max_right=right_edge + 2,
        anchor="ra",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG", optimize=True)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "entry.png"
    build_poster(out)
    print(f"Generated {out} ({out.stat().st_size} bytes)")
