"""With the real recipe helper on the same bus (ovos-skill-recipe-helper#12):
cooking a recipe together, a break and "next step" later, and the recipe
helper asking who cooks. Skipped until the installed recipe helper speaks
the bus messages (0.2.0a3)."""
import tempfile
import time

import pytest
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

rh = pytest.importorskip("ovos_skill_recipe_helper")
if not hasattr(getattr(rh, "RecipeHelper", object), "handle_bus_search"):
    pytest.skip("the installed recipe helper doesn't speak the bus messages yet", allow_module_level=True)

from ovos_skill_cooking_teacher import CookingTeacherSkill   # noqa: E402

DISH = "kikærtepandekage"       # in the Danish cookbook, so nothing is fetched


class Screen(dict):
    def __getattr__(self, name):
        return lambda *a, **k: None


@pytest.fixture
def both(monkeypatch):
    for cls in (CookingTeacherSkill, rh.RecipeHelper):
        monkeypatch.setattr(cls, "__del__", lambda self: None, raising=False)
        monkeypatch.setattr(cls, "lang", property(lambda self: "da-DK"))
    bus = FakeBus()
    helper = rh.RecipeHelper(bus=bus, skill_id="ovos-skill-recipe-helper.test")
    helper.gui = Screen()
    teacher = CookingTeacherSkill(bus=bus, skill_id="ovos-skill-cooking-teacher.test")
    teacher.settings["learners_file"] = tempfile.mktemp()
    teacher.initialize()
    said, answers = [], []
    teacher.say = lambda text, *a, **k: said.append(text)
    helper.speak = lambda text, *a, **k: said.append(text)
    teacher.wait_for_answer = lambda: answers.pop(0) if answers else None
    teacher.listen_on = teacher.listen_as_before = teacher.keep_listening = lambda *a, **k: None
    teacher.gui = None
    yield helper, teacher, said, answers
    teacher.shutdown()
    helper.shutdown()


def test_cook_together_through_the_recipe_helper(both):
    helper, teacher, said, answers = both
    answers += ["klar"] + ["nej", "næste"] * 6
    teacher.handle_cook_together(Message("x", {"dish": DISH}))
    text = " ".join(said)
    assert "Kikærtepandekage" in text and "2 dl kikærtemel" in text
    assert "Trin 1: Pisk kikærtemel" in text and "I dag brugte du at piske og at stege." in text
    assert helper._load_state()["by"] == teacher.skill_id


def test_a_break_and_next_step_later(both):
    helper, teacher, said, answers = both
    answers += ["klar", "nej", "næste", "nej", None, None, None]     # quiet: the lesson pauses
    teacher.handle_cook_together(Message("x", {"dish": DISH}))
    assert helper._load_state()["step"] == 2
    said.clear()
    answers += ["næste"]
    helper.handle_next_step(Message("x", {}))     # "next step", said to the recipe helper
    time.sleep(1.5)
    assert said[0].endswith("Vi var ved trin 4.") and "Sidste trin, 4" in said[1]


def test_ask_offers_to_cook_it_together(both):
    helper, teacher, said, answers = both
    helper.handle_recipe(Message("x", {"dish": DISH, "lang": "da-DK"}))
    assert said[-1].endswith("Eller sig lad os lave den sammen.")
    said.clear()
    answers += ["klar"] + ["nej", "næste"] * 6
    teacher.handle_cook_this(Message("x", {}))
    assert said[0].startswith("Kikærtepandekage") or "Kikærtepandekage" in said[0]
