"""Print-inspired, offline PNG keepsakes for published tastings."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).parent / "static" / "fonts"
WIDTH = 1200
PAPER = "#F8F3EA"
INK = "#30252B"
MUTED = "#695B60"
WINE = "#361B2A"
PLUM = "#652941"
GOLD = "#BE945C"
PALE_GOLD = "#E4C695"
RULE = "#DCCDBD"
WHITE = "#FFFCF6"


@lru_cache(maxsize=64)
def font(size, style="body"):
    if style == "serif":
        return ImageFont.truetype(str(FONTS / "DMSerifDisplay-Regular.ttf"), size)
    face = ImageFont.truetype(str(FONTS / "DMSans.ttf"), size)
    face.set_variation_by_axes([min(40, max(9, size)), 700 if style == "bold" else 400])
    return face


def lines(draw, value, face, width, limit=2):
    """Wrap labels, including long unbroken words, within a fixed column."""
    text = " ".join(str(value or "").split())
    result = []
    current = ""
    for word in text.split():
        candidate = (current + " " + word).strip()
        if draw.textlength(candidate, font=face) <= width:
            current = candidate
            continue
        if current:
            result.append(current)
        current = word
        while draw.textlength(current, font=face) > width and len(current) > 1:
            cut = len(current) - 1
            while cut > 1 and draw.textlength(current[:cut], font=face) > width:
                cut -= 1
            result.append(current[:cut])
            current = current[cut:]
    if current:
        result.append(current)
    if len(result) > limit:
        result = result[:limit]
        last = result[-1].rstrip()
        while last and draw.textlength(last + "…", font=face) > width:
            last = last[:-1]
        result[-1] = last + "…"
    return result or [""]


def text_lines(draw, xy, values, face, color, leading):
    x, y = xy
    for value in values:
        draw.text((x, y), value, font=face, fill=color, anchor="lt")
        y += leading


def number(value):
    return "—" if value is None else f"{value:.2f}"


def glass_engraving(draw, x, y):
    """A fine-line glass motif, drawn in the header's gold ink."""
    bowl = [(x-49, y-66), (x-43, y-20), (x-31, y+1), (x-13, y+14),
            (x, y+17), (x+13, y+14), (x+31, y+1), (x+43, y-20), (x+49, y-66)]
    draw.line(bowl, fill=PALE_GOLD, width=3, joint="curve")
    draw.line((x-49, y-66, x+49, y-66), fill=PALE_GOLD, width=3)
    draw.line((x-40, y-26, x+40, y-26), fill=PALE_GOLD, width=2)
    draw.line((x, y+18, x, y+67), fill=PALE_GOLD, width=3)
    draw.line((x-29, y+68, x+29, y+68), fill=PALE_GOLD, width=3)


def render_card(data, personal=False):
    """Return PNG bytes. Data contains only labels permitted by reveal settings."""
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    body = font(29, "bold")
    rows = []
    for row in data["rows"]:
        label = lines(probe, row["label"], body, 490, 2)
        rows.append((row, label, 88 + (len(label)-1)*34))

    traits = data.get("traits", []) if personal else []
    trait_lines = lines(probe, "  ·  ".join(traits) or "Tasting participant", font(27), 1020, 5) if personal else []
    picks = lines(probe, data.get("picks", ""), font(25), 1020, 3) if personal else []
    trait_height = 88 + len(trait_lines)*35 + len(picks)*32 if personal else 0
    awards = data.get("awards", []) if not personal else []
    award_lines = [lines(probe, f"{label}  ·  {name}", font(26), 1000, 2)
                   for label, name in awards]
    award_height = 75 + sum(len(item)*34 + 12 for item in award_lines) if awards else 0
    height = 320 + 148 + 84 + trait_height + 86 + sum(r[2] for r in rows) + award_height + 105
    image = Image.new("RGB", (WIDTH, height), PAPER)
    draw = ImageDraw.Draw(image)

    # Header, fine concentric rings, and a small engraved glass.
    draw.rectangle((0, 0, WIDTH, 320), fill=WINE)
    for radius in range(112, 285, 23):
        draw.arc((1100-radius, 155-radius, 1100+radius, 155+radius),
                 90, 270, fill="#583446", width=2)
    # Clip the engraving to the header before drawing the content.
    draw.rectangle((0, 321, WIDTH, 450), fill=PAPER)
    glass_engraving(draw, 1060, 155)
    draw.text((64, 38), "W I N E   T A S T I N G", font=font(20, "bold"), fill=PALE_GOLD, anchor="lt")
    title = data["title"]
    title_face = font(68, "serif")
    title_lines = lines(draw, title, title_face, 850, 2)
    text_lines(draw, (62, 82), title_lines, title_face, WHITE, 74)
    subtitle = lines(draw, data["subtitle"], font(26), 840, 1)
    text_lines(draw, (65, 244), subtitle, font(26), PALE_GOLD, 32)
    draw.rectangle((0, 316, WIDTH, 320), fill=GOLD)

    # Three compact facts, with generous whitespace and consistent baselines.
    metrics = data["metrics"][:3]
    for i, (label, value) in enumerate(metrics):
        x = 64 + i*360
        if i:
            draw.line((x-20, 352, x-20, 434), fill=RULE, width=2)
        text_lines(draw, (x, 352), lines(draw, label.upper(), font(19, "bold"), 325, 1),
                   font(19, "bold"), MUTED, 24)
        text_lines(draw, (x, 385), lines(draw, value, font(36, "serif"), 325, 1),
                   font(36, "serif"), PLUM, 42)
    draw.line((64, 458, 1136, 458), fill=RULE, width=2)
    y = 480
    if personal:
        draw.text((64, y), "Personality overview", font=font(34, "serif"), fill=INK, anchor="lt")
        text_lines(draw, (64, y+49), trait_lines, font(27), PLUM, 35)
        text_lines(draw, (64, y+55+len(trait_lines)*35), picks, font(25), MUTED, 32)
        y += trait_height
    draw.text((64, y), "Your scores" if personal else "Wine rankings",
              font=font(40, "serif"), fill=INK, anchor="lt")
    y += 60
    draw.rounded_rectangle((54, y, 1146, y+52), radius=10, fill=PLUM)
    headings = ("WINE", "YOUR SCORE", "GROUP") if personal else ("WINE", "RANK", "AVERAGE")
    for x, label in zip((78, 660, 942), headings):
        draw.text((x, y+15), label, font=font(19, "bold"), fill=WHITE, anchor="lt")
    y += 52
    for i, (row, label_lines, row_height) in enumerate(rows):
        if i % 2 == 0:
            draw.rectangle((54, y, 1146, y+row_height), fill=WHITE)
        text_lines(draw, (78, y+20), label_lines, body, INK, 34)
        draw.text((660, y+23), str(row["primary"]), font=font(30, "bold"), fill=PLUM, anchor="lt")
        draw.text((942, y+23), str(row["secondary"]), font=font(30), fill=INK, anchor="lt")
        y += row_height
        draw.line((64, y, 1136, y), fill=RULE, width=1)
    if awards:
        y += 24
        draw.text((64, y), "Tasting awards", font=font(36, "serif"), fill=INK, anchor="lt")
        y += 51
        for item in award_lines:
            text_lines(draw, (64, y), item, font(26), PLUM, 34)
            y += len(item)*34 + 12
    footer = height - 70
    draw.line((64, footer-14, 1136, footer-14), fill=GOLD, width=2)
    draw.text((64, footer+4), "TASTING KEEPSAKE", font=font(18, "bold"), fill=MUTED, anchor="lt")
    draw.text((1136, footer+4), "P E R S O N A L" if personal else "E V E N T  S U M M A R Y",
              font=font(18, "bold"), fill=MUTED, anchor="rt")
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()
