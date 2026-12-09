"""What is in the food, and what the E numbers on a packet are.

* ``data/nutrition.json`` – USDA FoodData Central, SR Legacy (public domain):
  energy, protein, fat, carbohydrate, fibre, sugar, vitamins and minerals per
  100 g, and one usual piece (an egg, a slice of rye bread, a can of cola).
  Built by tools/build_nutrition.py.
* ``data/additives.json`` – the E numbers with their names in every Emkay
  language, from Wikidata (CC0). Built by tools/build_additives.py.

Numbers are rounded the way a teacher would say them: whole numbers from 10,
one decimal under 10, and "almost none" under 0.1.
"""
import json
import re
from functools import lru_cache
from os.path import dirname, join
from typing import List, Optional, Tuple

DATA = join(dirname(__file__), "data")

#: what a child can ask about, and the order they are told in "what is in it?"
MAIN = ["energy_kcal", "protein", "carbohydrate", "fat", "fibre", "sugar"]
VITAMINS = ["vitamin_c", "vitamin_d", "vitamin_a", "vitamin_b12", "folate", "calcium", "iron", "potassium",
            "magnesium", "zinc"]
#: foods that aren't everyday: never the "rich in" example
NOT_AN_EXAMPLE = {"sweets", "cake", "fizzy_drink", "crisps", "chocolate", "honey", "butter", "oil", "liver_paste"}


@lru_cache(maxsize=None)
def nutrition() -> dict:
    with open(join(DATA, "nutrition.json"), encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=None)
def additives() -> dict:
    with open(join(DATA, "additives.json"), encoding="utf-8") as f:
        return json.load(f)["additives"]


def foods() -> List[str]:
    return list(nutrition()["foods"])


def unit(nutrient: str) -> str:
    return nutrition()["units"].get(nutrient, "g")


def per_100g(food: str, nutrient: str) -> Optional[float]:
    return nutrition()["foods"].get(food, {}).get("per_100g", {}).get(nutrient)


def piece(food: str) -> Optional[dict]:
    """{"kind": "piece"|"slice"|"glass"|"can", "grams": 50} or None."""
    return nutrition()["foods"].get(food, {}).get("piece")


def in_piece(food: str, nutrient: str) -> Optional[float]:
    p, v = piece(food), per_100g(food, nutrient)
    if not p or v is None:
        return None
    return v * p["grams"] / 100


def rounded(x: float):
    """12.56 -> 13, 2.04 -> 2, 0.37 -> 0.4, 0.04 -> 0."""
    if x >= 10:
        return int(round(x))
    if x < 0.1:
        return 0
    r = round(x, 1)
    return int(r) if r == int(r) else r


def amount(x: float, nutrient: str) -> str:
    """"13/g", "53/mg", "143/kcal" – said and written by the teacher."""
    return f"{rounded(x)}/{unit(nutrient)}"


def rich_in(nutrient: str, n: int = 3) -> List[str]:
    """The everyday foods with most of a nutrient per 100 g."""
    ranked = sorted(((per_100g(f, nutrient) or 0, f) for f in foods() if f not in NOT_AN_EXAMPLE), reverse=True)
    return [f for v, f in ranked[:n] if v > 0]


# ---- E numbers --------------------------------------------------------------------

_SPOKEN_E = re.compile(r"(?<![\w])e[\s-]?(\d{3,4})\s?([a-i])?(?![\w])", re.I)


def e_numbers_in(text: str, lang: str = "en-us") -> List[str]:
    """The E numbers in a sentence or an ingredient list, in the order
    written: "E330, E 202 og e-412" -> ["E330", "E202", "E412"]. A spoken
    one ("e tre hundrede og tredive") is found too, when the number parser
    can read it."""
    known = additives()
    out = []
    for m in _SPOKEN_E.finditer(text or ""):
        code = f"E{m.group(1)}{(m.group(2) or '').lower()}"
        if code not in known and f"E{m.group(1)}" in known:
            code = f"E{m.group(1)}"
        if code not in known and f"{code}(i)" in known:      # E503 is listed as E503(i) and (ii)
            code = f"{code}(i)"
        if code in known and code not in out:
            out.append(code)
    if out:
        return out
    m = re.search(r"(?<![\w])e[\s-]+(\D.*)$", text or "", re.I)
    if m:
        try:
            from ovos_number_parser import extract_number
            n = extract_number(m.group(1), lang=lang.lower())
        except Exception:      # noqa: BLE001
            n = None
        if n and float(n).is_integer():
            for code in (f"E{int(n)}", f"E{int(n)}(i)"):
                if code in known:
                    return [code]
    return []


def e_name(code: str, lang: str) -> Tuple[str, bool]:
    """(the additive's name in ``lang``, whether it is in that language) –
    English when Wikidata has no name in the language."""
    names = additives().get(code, {}).get("names", {})
    own = names.get(lang.lower())
    return (own, True) if own else (names.get("en-us", code), False)


def e_kind(code: str) -> str:
    return additives().get(code, {}).get("kind", "other")
