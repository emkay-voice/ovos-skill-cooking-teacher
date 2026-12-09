"""Which has more? Two foods and one thing in food – protein, sugar, fibre,
vitamin C, calcium … – with the numbers per 100 g from the nearest national
food table for the language, or USDA's.

Only clear differences are asked (at least twice as much, and enough to
matter), so the answer is never a coin toss.
"""
from ovos_teacher_core.engine import BOTH, CHOICE, Engine, Param, Problem, Step

from .. import food

NUTRIENTS = ["protein", "sugar", "fibre", "fat", "vitamin_c", "calcium", "iron", "vitamin_d"]
#: below this per 100 g a difference isn't worth asking about
ENOUGH = {"protein": 3, "sugar": 3, "fibre": 1.5, "fat": 3, "vitamin_c": 10, "calcium": 40, "iron": 1,
          "vitamin_d": 1}
EVERYDAY = ["carrot", "broccoli", "tomato", "apple", "banana", "orange", "strawberry", "bread", "rye_bread",
            "rice", "pasta", "oats", "potato", "chicken", "fish", "egg", "beans", "lentils", "milk", "cheese",
            "yoghurt", "salmon", "nuts", "peas", "spinach", "kiwi", "fizzy_drink", "sweets", "cake", "crisps",
            "pepper", "orange_juice"]


#: treats are compared only for sugar and fat – "iron in cola or crisps?" teaches nothing
TREATS = {"fizzy_drink", "sweets", "cake", "crisps", "chocolate", "honey"}


def pairs(foods, nutrient):
    """Every pair (more, less) with a clear difference."""
    if nutrient not in ("sugar", "fat"):
        foods = [f for f in foods if f not in TREATS]
    lang = food.current_lang()      # once: asking the skill for each food is slow
    value = {f: food.per_100g(f, nutrient, lang) or 0 for f in foods}
    out = []
    for a in foods:
        va = value[a]
        if va < ENOUGH[nutrient]:
            continue
        for b in foods:
            vb = value[b]
            if a != b and va >= 2 * vb:
                out.append((a, b))
    return out


class Compare(Engine):
    id = "compare"
    grade_from, grade_to = "g3", "g7"
    voice_fit = BOTH
    explain_after_right = True
    params = [Param("nutrients", "list", ["protein", "sugar"], choices=NUTRIENTS),
              Param("foods", "list", EVERYDAY, choices=food.foods())]
    levels = []   # curriculum/levels/compare.yaml

    def make(self, params, rng):
        options = [(n, p) for n in params["nutrients"] for p in pairs(params["foods"], n)]
        nutrient, (more, less) = rng.choice(options)
        first, second = (more, less) if rng.random() < 0.5 else (less, more)
        return self.problem(nutrient, first, second)

    def problem(self, nutrient: str, a: str, b: str) -> Problem:
        lang = food.current_lang()
        va, vb = food.per_100g(a, nutrient, lang) or 0, food.per_100g(b, nutrient, lang) or 0
        more = a if va >= vb else b
        data = {"nutrient": nutrient, "a": a, "b": b, "choices": [a, b], "more": more,
                "amount_a": food.amount(va, nutrient), "amount_b": food.amount(vb, nutrient)}
        return Problem(question="compare", data=data, answer=more, kind=CHOICE, choices=[a, b],
                       display="?", drawing={"bars": nutrient, "a": a, "b": b,
                                             "va": food.rounded(va), "vb": food.rounded(vb),
                                             "unit": food.unit(nutrient)},
                       steps=[Step("per_100g", data), Step("what_" + nutrient, data)],
                       hints=[Step("hint_" + nutrient, data), Step("hint_not_it", data)])
