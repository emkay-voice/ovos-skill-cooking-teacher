"""A varied meal: what is missing on the plate?

The plate most countries' dietary advice draws: half vegetables (and fruit),
a quarter bread, potatoes, rice or pasta, and a quarter meat, fish, eggs,
beans or lentils. A meal is two of the three parts; which part is missing,
and what could it be?
"""
from ovos_teacher_core.engine import BOTH, CHOICE, Engine, Param, Problem, Step

PARTS = ["vegetables", "starch", "protein"]
#: everyday foods for each part of the plate
ON_THE_PLATE = {
    "vegetables": ["carrot", "broccoli", "peas", "lettuce", "tomato", "cucumber", "pepper", "spinach"],
    "starch": ["potato", "rice", "pasta", "bread", "rye_bread"],
    "protein": ["chicken", "fish", "salmon", "egg", "beans", "lentils", "beef"],
}


class Plate(Engine):
    id = "plate"
    grade_from, grade_to = "g1", "g6"
    voice_fit = BOTH
    explain_after_right = True
    params = [Param("missing", "list", PARTS, choices=PARTS)]
    levels = []   # curriculum/levels/plate.yaml

    def make(self, params, rng):
        missing = rng.choice(params["missing"])
        on = [rng.choice(ON_THE_PLATE[p]) for p in PARTS if p != missing]
        idea = rng.choice(ON_THE_PLATE[missing])
        return self.problem(on, missing, idea)

    def problem(self, on, missing: str, idea: str) -> Problem:
        data = {"on_plate": list(on), "missing": missing, "idea": idea, "choices": list(PARTS),
                "group": missing}
        return Problem(question="plate", data=data, answer=missing, kind=CHOICE, choices=list(PARTS),
                       display="?", drawing={"plate": list(on), "missing": missing, "idea": idea},
                       steps=[Step("plate_rule", data), Step("plate_add", data)],
                       hints=[Step("hint_plate_" + missing, data), Step("hint_not_it", data)])
