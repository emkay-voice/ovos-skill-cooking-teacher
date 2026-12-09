"""What do you do? Small kitchen situations – hands, knives, hot pans, raw meat,
the fridge and the dates on the packet – with two or three things you could
do. The "why" is said after a right answer too: it is the point.

The advice is the general advice of food-safety authorities (WHO's five keys
to safer food, the Danish Food Administration, the USDA); data/facts.yaml says
where each piece comes from.
"""
from ovos_teacher_core.engine import BOTH, CHOICE, Param, Problem, Step, Engine

#: scene -> (choices, the safe one)
SCENES = {
    "before_cooking": (["wash_hands", "just_start"], "wash_hands"),
    "hot_dish": (["oven_mitts", "bare_hands", "wet_cloth"], "oven_mitts"),
    "knife_fingers": (["claw", "flat"], "claw"),
    "pan_handle": (["handle_in", "handle_out"], "handle_in"),
    "raw_chicken_hands": (["wash_hands", "wipe_apron", "go_on"], "wash_hands"),
    "fat_fire": (["lid_on", "water", "carry"], "lid_on"),
    "raw_chicken_board": (["clean_board", "same_board"], "clean_board"),
    "leftovers": (["fridge_soon", "counter_night"], "fridge_soon"),
    "thaw": (["in_fridge", "on_counter"], "in_fridge"),
    "rinse_chicken": (["yes", "no"], "no"),
    "best_before": (["look_smell", "throw_out"], "look_smell"),
    "use_by": (["look_smell", "throw_out"], "throw_out"),
}
CHOICES = sorted({c for choices, _ in SCENES.values() for c in choices})


class SafeOrNot(Engine):
    id = "safe_or_not"
    grade_from, grade_to = "g1", "g7"
    voice_fit = BOTH
    explain_after_right = True
    params = [Param("scenes", "list", ["before_cooking", "hot_dish"], choices=list(SCENES))]
    levels = []   # curriculum/levels/safe_or_not.yaml

    def make(self, params, rng):
        return self.problem(rng.choice(params["scenes"]))

    def problem(self, scene: str) -> Problem:
        choices, safe = SCENES[scene]
        data = {"scene": scene, "choices": list(choices), "answer": safe}
        return Problem(question="scene", data=data, answer=safe, kind=CHOICE, choices=list(choices),
                       display="?", drawing={"scene": scene},
                       steps=[Step("why_" + scene, data)],
                       hints=[Step("hint_" + scene, data), Step("hint_not_it", data)])
