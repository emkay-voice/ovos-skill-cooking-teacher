"""What is in the food, and what the E numbers on a packet are.

* ``data/nutrition.json`` – USDA FoodData Central, SR Legacy (public domain):
  energy, protein, fat, carbohydrate, fibre, sugar, vitamins and minerals per
  100 g, and one usual piece (an egg, a slice of rye bread, a can of cola).
  Built by tools/build_nutrition.py. Always there, the last in every chain.
* national food tables, each in its own data package with its own licence
  (ovos-teacher-data-food-se, -no, -gb, -fr …, entry point group
  ``ovos.teacher.data``, name ``food-<country>``). The numbers for a language
  come from the first package in CHAINS[language] that has the food and the
  nutrient, then USDA – a Swedish carrot for Swedish, a French one for French.
  The teacher says where the numbers are from (``source_name``).
* ``data/additives.json`` – the E numbers with their names in every Emkay
  language, from Wikidata (CC0). Built by tools/build_additives.py.

Numbers are rounded the way a teacher would say them: whole numbers from 10,
one decimal under 10, and "almost none" under 0.1.
"""
import json
import re
from functools import lru_cache
from os.path import dirname, join
from typing import Callable, List, Optional, Tuple

DATA = join(dirname(__file__), "data")

#: language -> the national tables to try, nearest first; USDA always comes last.
#: A language not listed uses DEFAULT_CHAIN. food-dk (Frida) waits for DTU's
#: licence answer; until then Danish gets the Swedish numbers.
CHAINS = {
    "da": ["food-dk", "food-se", "food-no"],
    "sv": ["food-se", "food-no", "food-dk"],
    "nb": ["food-no", "food-se", "food-dk"], "nn": ["food-no", "food-se", "food-dk"],
    "no": ["food-no", "food-se", "food-dk"],
    "en": ["food-gb"],
    "fr": ["food-fr"],
    "es": ["food-fr", "food-gb"], "ca": ["food-fr", "food-gb"], "gl": ["food-fr", "food-gb"],
    "eu": ["food-fr", "food-gb"], "it": ["food-fr", "food-gb"], "pt": ["food-fr", "food-gb"],
    "de": ["food-fr", "food-gb"], "nl": ["food-gb", "food-fr"],
}
DEFAULT_CHAIN = ["food-gb", "food-fr"]
USDA_NAME = "USDA"

#: the language asked in; the skill sets it (set_lang) so engines needn't know it
_lang: Callable[[], Optional[str]] = lambda: None


def set_lang(getter: Callable[[], Optional[str]]):
    global _lang
    _lang = getter


def current_lang() -> Optional[str]:
    try:
        return _lang()
    except Exception:  # noqa: BLE001 – a skill that is gone: no language
        return None


def chain(lang: Optional[str]) -> List[str]:
    """"da-DK" -> ["food-dk", "food-se", "food-no"]; "pt-BR" -> [] (USDA)."""
    if not lang:
        return []
    lang = lang.lower()
    if lang == "pt-br":
        return []
    if lang == "en-us":
        return []
    return CHAINS.get(lang.split("-")[0], DEFAULT_CHAIN)


@lru_cache(maxsize=None)
def package(name: str) -> Optional[dict]:
    """A national food table's food.json, or None when it isn't installed
    (or has no data yet)."""
    try:
        from ovos_teacher_core.data import get
        info = get(name)
    except Exception:  # noqa: BLE001
        return None
    if not info or not info.get("ready") or not info.get("file"):
        return None
    try:
        with open(info["file"], encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    data.setdefault("name", info.get("name", name))
    return data


def sources(lang: Optional[str] = None) -> List[dict]:
    """The tables for a language, nearest first, USDA last."""
    if lang is None:
        lang = current_lang()
    found = [p for p in (package(n) for n in chain(lang)) if p]
    return found + [nutrition()]


def lookup(food: str, nutrient: str, lang: Optional[str] = None) -> Tuple[Optional[float], Optional[dict]]:
    """(value per 100 g, the table it is from) – the nearest table that has it."""
    for s in sources(lang):
        v = s.get("foods", {}).get(food, {}).get("per_100g", {}).get(nutrient)
        if v is not None:
            return v, s
    return None, None


def source_name(food: str, nutrient: str, lang: Optional[str] = None) -> str:
    """"Livsmedelsverket", "Matvaretabellen", "USDA" …"""
    _, s = lookup(food, nutrient, lang)
    return (s or {}).get("name") or USDA_NAME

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


def per_100g(food: str, nutrient: str, lang: Optional[str] = None) -> Optional[float]:
    return lookup(food, nutrient, lang)[0]


def piece(food: str, lang: Optional[str] = None) -> Optional[dict]:
    """{"kind": "piece"|"slice"|"glass"|"can", "grams": 50} or None – the
    national table's usual piece when it has one (a Norwegian egg is 55 g)."""
    return _piece(food, lang)[0]


def piece_source(food: str, lang: Optional[str] = None) -> str:
    """The table the usual piece is from."""
    return (_piece(food, lang)[1] or {}).get("name") or USDA_NAME


def _piece(food, lang):
    for s in sources(lang):
        p = s.get("foods", {}).get(food, {}).get("piece")
        if p:
            return p, s
    return None, None


def in_piece(food: str, nutrient: str, lang: Optional[str] = None) -> Optional[float]:
    p, v = piece(food, lang), per_100g(food, nutrient, lang)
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


def rich_in(nutrient: str, n: int = 3, lang: Optional[str] = None) -> List[str]:
    """The everyday foods with most of a nutrient per 100 g."""
    ranked = sorted(((per_100g(f, nutrient, lang) or 0, f) for f in foods() if f not in NOT_AN_EXAMPLE), reverse=True)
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
