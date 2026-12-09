"""The Cooking Teacher's board: a drawing on the left, what is said on the
right – the plate, the pyramid, two bars to compare, spoons and jugs, and a
small picture of each kitchen situation and technique.

All drawings are our own, in Emkay's colours. The plate and the pyramid are
the general shapes dietary advice uses – not any one organisation's design.

``name(key)`` gives the words drawn (group names, foods) in the teacher's
language, or None.
"""
from html import escape
from textwrap import wrap
from typing import Callable, Optional

from ovos_teacher_core import board as core

W, H = 960, 600
FONT = 'font-family="DejaVu Sans, Arial, sans-serif"'
WHITE, DIM, ACCENT, AMBER = core.TEXT, core.DIM, core.ACCENT, core.AMBER
GREEN, RED, BLUE, YELLOW = "#4cd28a", "#ef5b5b", "#22a7f0", "#f5c518"
#: the picture's box: centre and half size
CX, CY, R = 225, 350, 160
#: the plate's parts and where the other groups go
PART_OF = {"vegetables": "vegetables", "fruit": "vegetables", "starch": "starch", "protein": "protein",
           "dairy": "drink", "fat": "little", "treats": "little"}
COLOURS = {"vegetables": GREEN, "starch": AMBER, "protein": RED, "drink": BLUE, "little": YELLOW}


def svg(b: dict, name: Callable[[str], Optional[str]]) -> str:
    d = b.get("drawing") or {}
    picture = _picture(b, d, name)
    if picture is None:
        return core.svg(b)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="{core.BACKGROUND}"/>',
           f'<rect x="16" y="16" width="{W - 32}" height="{H - 32}" rx="28" fill="{core.CARD}" '
           f'stroke="{core.LINE}" stroke-width="3"/>']
    if b.get("note"):
        out.append(_text(W / 2, 44, b["note"], 18, DIM, "middle"))
    title = b.get("title") or ""
    if title:
        size = 52 if len(title) <= 28 else max(30, int(52 * 28 / len(title)))
        out.append(_text(W / 2, 100, title, size, WHITE, "middle", bold=True))
        out.append(f'<line x1="60" y1="126" x2="{W - 60}" y2="126" stroke="{core.LINE}" stroke-width="3"/>')
    out.append(picture)
    out += _lines(b)
    if b.get("source_label"):
        out.append(_text(W - 50, H - 34, b["source_label"], 16, DIM, "end"))
    out.append("</svg>")
    return "".join(out)


def _text(x, y, s, size, fill, anchor="start", bold=False) -> str:
    weight = ' font-weight="bold"' if bold else ""
    return (f'<text x="{x}" y="{y}" {FONT} font-size="{size}" fill="{fill}" text-anchor="{anchor}"{weight}>'
            f'{escape(str(s))}</text>')


def _lines(b: dict) -> list:
    """The newest lines on the right, the one being said lit up."""
    current = (b.get("current") or "").strip()
    lines = [x for x in (b.get("lines") or [])][-4:]
    rows = []
    for line in lines:
        for k, part in enumerate(wrap(line, 29) or [""]):
            rows.append((part, line.strip() == current))
    rows = rows[-11:]
    out, y = [], 175
    for part, lit in rows:
        out.append(_text(510, y, part, 26, WHITE if lit else DIM))
        y += 36
    return out


def _picture(b: dict, d: dict, name) -> Optional[str]:
    step = b.get("step")
    revealed = step is not None and step >= 0 and not b.get("solving")
    if "plate" in d:
        return plate(d, name, revealed)
    if "groups" in d and "food" in d:
        return plate({"plate": [], "highlight": PART_OF.get(d.get("group")) if revealed else None,
                      "food": d["food"], "group": d.get("group")}, name, revealed)
    if "pyramid" in d:
        return pyramid(d.get("pyramid"), name)
    if "bars" in d:
        return bars(d, name, revealed)
    if "from" in d:
        return measure(d, name)
    if "base" in d and "people" in d:
        return people(d["base"], d["people"])
    if "scene" in d:
        return icon(SCENE_ICON.get(d["scene"], "hands"))
    if "cook" in d:
        return cook(d, name)
    return None


# ---- the plate and the pyramid ----------------------------------------------------

def _sector(a0, a1, r, fill, opacity):
    import math
    x0, y0 = CX + r * math.cos(math.radians(a0)), CY + r * math.sin(math.radians(a0))
    x1, y1 = CX + r * math.cos(math.radians(a1)), CY + r * math.sin(math.radians(a1))
    large = 1 if (a1 - a0) % 360 > 180 else 0
    return (f'<path d="M{CX},{CY} L{x0:.1f},{y0:.1f} A{r},{r} 0 {large} 1 {x1:.1f},{y1:.1f} Z" '
            f'fill="{fill}" opacity="{opacity}" stroke="{core.CARD}" stroke-width="6"/>')


def plate(d: dict, name, revealed: bool) -> str:
    """Half vegetables and fruit (left), a quarter bread and potatoes (top
    right), a quarter meat and fish (bottom right); milk to drink, and a
    little dish for fats and treats."""
    lit = d.get("highlight")
    on = d.get("plate") or []
    missing = d.get("missing")
    r = R - 20
    out = [f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="#e9eef4"/>']
    parts = {"vegetables": (90, 270), "starch": (270, 360), "protein": (0, 90)}
    labels = {"vegetables": (CX - 70, CY + 6), "starch": (CX + 55, CY - 45), "protein": (CX + 55, CY + 55)}
    for part, (a0, a1) in parts.items():
        dim = lit not in (None, part) or (missing == part and not revealed)
        fill = core.LINE if missing == part and not revealed else COLOURS[part]
        out.append(_sector(a0, a1, r, fill, 0.3 if dim and lit else 1))
        x, y = labels[part]
        words = None
        if on or missing:
            items = [f for f in on if _part_of_food(f, part)]
            if missing == part:
                words = (name("plain_" + d["idea"]) if revealed else "?")
            elif items:
                words = name("plain_" + items[0])
        words = words or name("plate_" + part) or ""
        for k, w in enumerate(wrap(words, 10)[:2]):
            out.append(_text(x, y + k * 20, w, 18, "#10151c", "middle", bold=True))
    # milk or water beside the plate, and a little dish for fats and treats
    glass = 0.3 if lit not in (None, "drink") else 1
    out.append(f'<path d="M{CX + 180},{CY - 150} h48 l-7,96 h-34 z" fill="{BLUE}" opacity="{glass}"/>')
    for k, w in enumerate(wrap(name("plate_drink") or "", 8)[:2]):
        out.append(_text(CX + 204, CY - 32 + k * 20, w, 16, DIM, "middle"))
    dish = 0.3 if lit not in (None, "little") else 1
    out.append(f'<ellipse cx="{CX + 200}" cy="{CY + 140}" rx="34" ry="17" fill="{YELLOW}" opacity="{dish}"/>')
    out.append(_text(CX + 200, CY + 180, name("plate_little") or "", 16, DIM, "middle"))
    if d.get("food"):
        out.append(_text(CX, CY + R + 40, name("plain_" + d["food"]) or "", 26, WHITE, "middle", bold=True))
    return "".join(out)


def _part_of_food(food: str, part: str) -> bool:
    from .engines.plate import ON_THE_PLATE
    return food in ON_THE_PLATE.get(part, [])


def pyramid(layer: Optional[int], name) -> str:
    """Three layers: eat most of the bottom, some of the middle, a little of the top."""
    top, base_y, half = 150, 540, 190
    rows = [(GREEN, 410, 540, "pyramid_bottom"), (AMBER, 280, 410, "pyramid_middle"), (RED, 150, 280, "pyramid_top")]
    out = []
    for k, (fill, y0, y1, key) in enumerate(rows):
        w0 = half * (y0 - top) / (base_y - top)
        w1 = half * (y1 - top) / (base_y - top)
        opacity = 1 if layer in (None, k) else 0.3
        out.append(f'<path d="M{CX - w0:.0f},{y0} L{CX + w0:.0f},{y0} L{CX + w1:.0f},{y1} L{CX - w1:.0f},{y1} Z" '
                   f'fill="{fill}" opacity="{opacity}" stroke="{core.CARD}" stroke-width="6"/>')
        label = name(key) or ""
        out.append(_text(CX, (y0 + y1) / 2 + 12 + (14 if k == 2 else 0), label, 22 if k < 2 else 18,
                         "#10151c", "middle", bold=True))
    return "".join(out)


# ---- numbers ----------------------------------------------------------------------

def bars(d: dict, name, revealed: bool) -> str:
    """Two bars, the numbers on top once the answer is known."""
    va, vb = float(d.get("va") or 0), float(d.get("vb") or 0)
    top = max(va, vb) or 1
    out = [_text(CX, 175, name("nutrient_" + d["bars"]) or "", 26, WHITE, "middle", bold=True)]
    for k, (food, v, colour) in enumerate(((d["a"], va, ACCENT), (d["b"], vb, AMBER))):
        x = CX - 120 + k * 150
        h = max(6, 300 * v / top) if revealed else 150
        out.append(f'<rect x="{x}" y="{520 - h:.0f}" width="90" height="{h:.0f}" rx="10" fill="{colour}" '
                   f'opacity="{1 if revealed else 0.35}"/>')
        out.append(_text(x + 45, 552, name("plain_" + food) or food, 22, WHITE, "middle"))
        out.append(_text(x + 45, 510 - h, f'{v:g} {d.get("unit", "")}' if revealed else "?", 24, WHITE, "middle",
                         bold=True))
    out.append(_text(CX, 585, "100 g", 16, DIM, "middle"))
    return "".join(out)


def measure(d: dict, name) -> str:
    """As many spoons, jugs or cartons as the problem says, and what to find."""
    n = int(d.get("n") or 1)
    shape = {"tbsp": spoon(1.0), "tsp": spoon(0.65), "ml": cup(), "dl": jug(), "l": carton()}[d["from"]]
    cols = min(n, 4)
    out = []
    for i in range(min(n, 10)):
        x = CX - (cols - 1) * 55 + (i % 4) * 110
        y = 250 + (i // 4) * 120
        out.append(f'<g transform="translate({x - 50},{y - 50})">{shape}</g>')
    out.append(_text(CX, 560, f'= ? {name("unit_short_" + d["to"]) or d["to"]}', 34, WHITE, "middle", bold=True))
    return "".join(out)


def people(base: int, target: int) -> str:
    out = []
    for row, (n, y, colour) in enumerate(((base, 230, ACCENT), (target, 420, AMBER))):
        for i in range(n):
            x = CX - (n - 1) * 26 + i * 52
            out.append(f'<circle cx="{x}" cy="{y}" r="16" fill="{colour}"/>'
                       f'<path d="M{x - 22},{y + 62} q22,-50 44,0 z" fill="{colour}"/>')
    out.append(f'<path d="M{CX},{300} v60" stroke="{WHITE}" stroke-width="8" stroke-linecap="round"/>'
               f'<path d="M{CX - 18},{342} l18,22 l18,-22" fill="none" stroke="{WHITE}" stroke-width="8" '
               f'stroke-linecap="round"/>')
    return "".join(out)


# ---- small pictures (100 x 100, white lines) ----------------------------------------

S = f'fill="none" stroke="{WHITE}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"'


def spoon(scale: float) -> str:
    return (f'<g transform="translate(50,50) scale({scale}) translate(-50,-50)">'
            f'<ellipse cx="50" cy="28" rx="20" ry="26" {S}/><path d="M50 54 v42" {S}/></g>')


def cup() -> str:
    return f'<path d="M30 30 h40 l-6 50 h-28 z" {S}/>'


def jug() -> str:
    return (f'<path d="M28 20 h44 v70 h-44 z" {S}/><path d="M72 35 q18 8 0 30" {S}/>'
            f'<path d="M28 45 h12 M28 60 h12 M28 75 h12" {S}/>')


def carton() -> str:
    return f'<path d="M30 30 l20 -16 l20 16 v62 h-40 z" {S}/><path d="M30 30 h40" {S}/>'


ICONS = {
    "hands": f'<path d="M30 90 v-40 q0 -8 7 -8 q7 0 7 8 v-20 q0 -8 7 -8 q7 0 7 8 v20 q0 -8 7 -8 q7 0 7 8 v40" {S}/>'
             f'<path d="M80 18 q6 10 0 16 q-6 -6 0 -16" {S}/>',
    "oven": f'<rect x="12" y="14" width="76" height="76" rx="8" {S}/><rect x="24" y="40" width="52" height="38" rx="4" {S}/>'
            f'<path d="M26 26 h8 M44 26 h8" {S}/>',
    "knife": f'<path d="M12 70 L72 22 q12 -6 10 8 L30 80 z" {S}/><path d="M30 80 l-14 14" {S}/>',
    "pan": f'<path d="M10 50 h60 q0 30 -30 30 q-30 0 -30 -30 z" {S}/><path d="M70 54 h26" {S}/>',
    "fire": f'<path d="M10 62 h60 q0 26 -30 26 q-30 0 -30 -26 z" {S}/><path d="M70 66 h26" {S}/>'
            f'<path d="M40 52 q-18 -18 0 -42 q2 16 12 22 q8 -10 4 -18 q16 18 0 38" fill="{RED}" stroke="{RED}" stroke-width="4"/>',
    "chicken": f'<path d="M30 70 q-18 -30 10 -50 q30 -14 40 14 q6 22 -22 30 z" {S}/><path d="M30 70 l-14 16" {S}/>'
               f'<circle cx="14" cy="88" r="5" {S}/>',
    "board": f'<rect x="10" y="30" width="70" height="50" rx="8" {S}/><circle cx="88" cy="55" r="5" {S}/>',
    "fridge": f'<rect x="24" y="8" width="52" height="86" rx="6" {S}/><path d="M24 38 h52 M34 20 v10 M34 50 v14" {S}/>',
    "snow": f'<path d="M50 10 v80 M15 30 l70 40 M15 70 l70 -40" {S}/>',
    "tap": f'<path d="M14 30 h40 q14 0 14 14 v10" {S}/><path d="M68 66 q6 10 0 16 q-6 -6 0 -16" {S}/><path d="M30 30 v-12 h-10 h20" {S}/>',
    "label": f'<rect x="12" y="24" width="76" height="52" rx="6" {S}/><path d="M24 42 h52 M24 58 h30" {S}/>',
    "whisk": f'<path d="M50 96 v-36" {S}/><path d="M50 60 q-26 -24 0 -52 q26 28 0 52 M50 60 q-10 -24 0 -52 q10 28 0 52" {S}/>',
    "peeler": f'<path d="M50 94 v-40" {S}/><rect x="36" y="10" width="28" height="44" rx="6" {S}/><path d="M50 18 v28" {S}/>',
    "grater": f'<path d="M30 90 l8 -72 h24 l8 72 z" {S}/><path d="M40 36 h6 M54 50 h6 M40 64 h6 M54 78 h6" {S}/>',
    "dough": f'<path d="M14 80 q0 -40 36 -40 q36 0 36 40 z" {S}/><path d="M36 34 q4 -16 14 -16 q10 0 14 16" {S}/>',
    "pot": f'<path d="M18 46 h64 v34 q0 12 -12 12 h-40 q-12 0 -12 -12 z" {S}/><path d="M12 40 h76" {S}/>'
           f'<path d="M34 28 q-6 -8 0 -16 M50 28 q-6 -8 0 -16 M66 28 q-6 -8 0 -16" {S}/>',
}
SCENE_ICON = {"before_cooking": "hands", "raw_chicken_hands": "chicken", "hot_dish": "oven",
              "knife_fingers": "knife", "pan_handle": "pan", "fat_fire": "fire", "raw_chicken_board": "board",
              "leftovers": "fridge", "thaw": "snow", "rinse_chicken": "tap", "best_before": "label",
              "use_by": "label"}
TECH_ICON = {"chop": "knife", "dice": "knife", "slice": "knife", "peel": "peeler", "grate": "grater",
             "whisk": "whisk", "knead": "dough", "simmer": "pot", "boil": "pot", "fry": "pan", "thicken": "whisk"}


def icon(which: str, size: int = 300) -> str:
    s = size / 100
    return (f'<g transform="translate({CX - size / 2},{CY - size / 2}) scale({s})">{ICONS[which]}</g>')


def cook(d: dict, name) -> str:
    """The step's technique, and how far through the recipe we are."""
    techs = d.get("cook") or []
    out = [icon(TECH_ICON.get(techs[0], "pot") if techs else "pot", 260)]
    if techs:
        out.append(_text(CX, CY + 175, name("tech_name_" + techs[0]) or "", 26, WHITE, "middle", bold=True))
    total, at = int(d.get("of") or 0), int(d.get("step") or 0)
    for i in range(min(total, 12)):
        x = CX - (min(total, 12) - 1) * 14 + i * 28
        fill = ACCENT if i < at else core.LINE
        out.append(f'<circle cx="{x}" cy="{CY + 215}" r="9" fill="{fill}"/>')
    return "".join(out)
