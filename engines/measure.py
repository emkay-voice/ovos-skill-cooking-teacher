"""Measuring in the kitchen: spoons, decilitres and litres – and a recipe made
for more or fewer people.

Amounts travel as "<number>/<unit>" ("3/tbsp", "200/g"), so the teacher can
say "3 spiseskefulde" and write "3 spsk". The units are metric: a
tablespoon is 15 ml and a teaspoon 5 ml, as in the Nordic kitchen.
"""
from ovos_teacher_core.engine import BOTH, NUMBER, Param, Problem, Step, Engine

#: (from, to) -> how many ``to`` in one ``from``
FACTORS = {("tbsp", "tsp"): 3, ("tsp", "ml"): 5, ("tbsp", "ml"): 15, ("dl", "ml"): 100, ("l", "dl"): 10,
           ("l", "ml"): 1000}
CONVERSIONS = [f"{a}_{b}" for a, b in FACTORS]

#: per person, in its unit
INGREDIENTS = {"flour": (50, "g"), "sugar": (25, "g"), "butter": (25, "g"), "milk": (1, "dl"),
               "oats": (1, "dl"), "egg": (1, "pcs")}
KINDS = ["convert", "scale"]


def amount(n, unit: str) -> str:
    return f"{n:g}/{unit}" if isinstance(n, float) else f"{n}/{unit}"


def convert(n, frm: str, to: str):
    return n * FACTORS[(frm, to)]


class Measure(Engine):
    id = "measure"
    grade_from, grade_to = "g3", "g7"
    voice_fit = BOTH
    params = [Param("kind", "choice", "convert", choices=KINDS),
              Param("conversions", "list", ["tbsp_tsp", "tsp_ml"], choices=CONVERSIONS),
              Param("max", "int", 4, min=1, max=10),
              Param("ingredients", "list", list(INGREDIENTS), choices=list(INGREDIENTS)),
              Param("people", "list", [2, 4, 6], choices=[1, 2, 3, 4, 6, 8])]
    levels = []   # curriculum/levels/measure.yaml

    def make(self, params, rng):
        if params["kind"] == "scale":
            return self.scale(params, rng)
        frm, to = rng.choice(params["conversions"]).split("_")
        n = rng.randint(1, params["max"])
        return self.conversion(n, frm, to)

    def conversion(self, n: int, frm: str, to: str) -> Problem:
        factor = FACTORS[(frm, to)]
        answer = n * factor
        data = {"amount": amount(n, frm), "n": n, "unit": to, "factor": factor, "answer": answer,
                "one": amount(1, frm), "one_is": amount(factor, to), "result": amount(answer, to)}
        p = Problem(question="convert", data=data, answer=answer, kind=NUMBER,
                    display=f"{n} {frm} = ? {to}", drawing={"from": frm, "to": to, "n": n},
                    steps=[Step("one_is", data), Step("times", data, ask=answer, ask_key="times")],
                    hints=[Step("step_one_is", data), Step("hint_times", data)])
        if n > 1:
            p.add_mistake(n, "same_number")
            p.add_mistake(factor, "only_one")
        return p

    def scale(self, params, rng) -> Problem:
        ingredient = rng.choice(params["ingredients"])
        per, unit = INGREDIENTS[ingredient]
        people = [x for x in params["people"] if not (unit == "pcs" and x == 1)]
        base = rng.choice([2, 4])
        target = rng.choice([x for x in people if x != base])
        have = per * base
        answer = per * target
        # "have" is said with the food ("200 grams of flour"); "per" and "total" without it
        data = {"ingredient": ingredient, "base": base, "people": target, "n_base": base, "n_people": target,
                "have": amount(have, unit), "per": amount(per, unit), "total": amount(answer, unit),
                "answer": answer}
        p = Problem(question="scale", data=data, answer=answer, kind=NUMBER,
                    display=f"{base} → {target}", drawing={"ingredient": ingredient, "base": base, "people": target},
                    steps=[Step("per_person", data), Step("for_people", data, ask=answer, ask_key="for_people")],
                    hints=[Step("hint_per_person", data), Step("step_per_person", data)])
        if have * target != answer:
            p.add_mistake(have * target, "forgot_divide")
        if have + (target - base) not in (answer, have * target):
            p.add_mistake(have + (target - base), "added_people")
        return p
