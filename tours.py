"""Sessions of the Cooking Teacher's own, beside teacher-core's lessons.

* :class:`Waiting` – a session that waits for the cook: anything said goes
  on ("ready", "next", "done"), while "stop", "I need a break", "again" and
  the safety layer work as in every lesson.
* :class:`Tour` – a walk through a drawing, a line at a time, the board
  changing with it: the food pyramid, the plate and examples of varied meals.
  Nobody is asked what they eat – it is about food, never about the child.
"""
import random
from typing import List, Optional, Tuple

from ovos_teacher_core.lesson import Session, _Pause, _Safe, _Stop

#: tour -> its pages: (dialog key, the drawing shown while it is said)
TOURS = {
    "pyramid": [("tour_pyramid_intro", {"pyramid": None}),
                ("tour_pyramid_bottom", {"pyramid": 0}),
                ("tour_pyramid_middle", {"pyramid": 1}),
                ("tour_pyramid_top", {"pyramid": 2}),
                ("tour_pyramid_water", {"pyramid": None}),
                ("tour_pyramid_plate", {"plate": [], "highlight": None})],
    "plate": [("tour_plate_intro", {"plate": [], "highlight": None}),
              ("tour_plate_vegetables", {"plate": [], "highlight": "vegetables"}),
              ("tour_plate_starch", {"plate": [], "highlight": "starch"}),
              ("tour_plate_protein", {"plate": [], "highlight": "protein"}),
              ("tour_plate_drink", {"plate": [], "highlight": "drink"}),
              ("tour_plate_examples", {"plate": [], "highlight": None})],
}
#: how many meal examples a plate tour gives
EXAMPLES = 2
#: the meal examples in the texts: meal_1 … meal_<MEALS>
MEALS = 8
#: the topic to practise after a tour
PRACTISE = {"pyramid": "food_group", "plate": "plate"}


class Waiting(Session):
    def wait(self, line):
        """Say ``line`` and wait: the command said comes back ("yes", "hint" …),
        or None for anything else. A long quiet pauses."""
        silent = 0
        while True:
            self._emit(line)
            heard = yield
            kind = self.safety.heard(heard or "", in_lesson=True)
            if kind:
                raise _Safe(kind, self.safety.danger(heard))
            if heard is None or not heard.strip():
                silent += 1
                if silent >= 3:
                    raise _Pause()
                self.say("take_your_time" if silent == 1 else "still_there")
                continue
            cmd = self.t.reader.command(heard)
            if cmd == "stop":
                raise _Stop()
            if cmd == "pause":
                yield from self.take_break()
                silent = 0
                continue
            if cmd == "repeat":
                continue
            return cmd


def meals(rng: random.Random, n: int = EXAMPLES) -> List[str]:
    return [f"meal_{i}" for i in rng.sample(range(1, MEALS + 1), n)]


class Tour(Waiting):
    """A walk through the pyramid or the plate. Ends with "shall we practise
    it?" – the skill starts the lesson on yes (``practise``)."""

    def __init__(self, teacher, tour: str, seed: Optional[int] = None):
        super().__init__(teacher, seed)
        self.tour = tour
        self.practise: Optional[str] = None

    def page(self, key: str, drawing: dict, data: Optional[dict] = None):
        self.board.clear(self.r.line("tour_title_" + self.tour), drawing)
        self.say(key, data)

    def _run(self):
        for key, drawing in TOURS[self.tour]:
            if key == "tour_plate_examples":
                self.page(key, drawing)
                for meal in meals(self.rng):
                    self.say(meal)
                continue
            self.page(key, drawing)
        said = yield from self.wait(self.r.pair("tour_offer", {"topic": self.r.line("topic_" + PRACTISE[self.tour])}))
        if said == "yes":
            self.practise = PRACTISE[self.tour]
        else:
            self.say("tour_bye")
