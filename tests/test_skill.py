"""The skill on a fake bus: answers to questions asked of the whole assistant,
and cooking a recipe together with a recipe helper that answers on the bus."""
import pytest
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_skill_cooking_teacher import CookingTeacherSkill

PANCAKES = {"source": "da-dk", "key": "Pandekager", "lang": "da-DK", "title": "Pandekager", "servings": "4",
            "ingredients": ["3 æg", "2 ½ dl hvedemel", "5 dl mælk"],
            "steps": ["Pisk æg og mel sammen.", "Pisk mælken i lidt ad gangen.", "Steg pandekagerne på en varm pande."]}


class FakeRecipeHelper:
    """Answers the cooking teacher the way ovos-skill-recipe-helper#12 describes."""

    def __init__(self, bus, current=None):
        self.bus, self.current, self.positions = bus, current, []
        bus.on("ovos.recipe.search", self.search)
        bus.on("ovos.recipe.get", self.get)
        bus.on("ovos.recipe.current", self.now)
        bus.on("ovos.recipe.position", lambda m: self.positions.append(m.data))

    def search(self, message):
        q = message.data["query"].lower()
        results = [{"source": "da-dk", "key": "Pandekager", "title": "Pandekager"}] if "pandekage" in q else []
        self.bus.emit(message.reply("ovos.recipe.search.response", {"results": results}))

    def get(self, message):
        self.bus.emit(message.reply("ovos.recipe.get.response", PANCAKES if message.data["key"] == "Pandekager" else {}))

    def now(self, message):
        self.bus.emit(message.reply("ovos.recipe.current.response", self.current or {}))


@pytest.fixture
def skill(tmp_path):
    CookingTeacherSkill.__del__ = lambda self: None
    s = CookingTeacherSkill(bus=FakeBus(), skill_id="ovos-skill-cooking-teacher.test")
    s.settings["learners_file"] = str(tmp_path / "learners.json")
    s.initialize()
    s.said, s.answers = [], []
    s.speak = lambda text, *a, **k: s.said.append(text)
    s.say = lambda text, *a, **k: s.said.append(text)
    s.ask_yesno = lambda prompt, *a, **k: (s.said.append(prompt), s.answers.pop(0) if s.answers else None)[1]
    s.wait_for_answer = lambda: s.answers.pop(0) if s.answers else None
    s.listen_on = s.listen_as_before = s.keep_listening = lambda *a, **k: None
    s.gui = None
    yield s
    s.shutdown()


def speaking(monkeypatch, lang):
    monkeypatch.setattr(CookingTeacherSkill, "lang", property(lambda self: lang))


def ask(skill, question):
    out = skill.answer_question(question)
    return out["answer"] if out else None


# ---- answers ---------------------------------------------------------------------

def test_food_groups(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    a = ask(skill, "Er tomat en frugt?")
    assert a.startswith("På tallerkenen tæller en tomat som grøntsager, ikke frugt.") and "botaniker" in a
    assert ask(skill, "er ost mælk og ost").startswith("Ja – ost hører til mælk og ost.")
    assert ask(skill, "hvilken madgruppe hører ris til") == "På tallerkenen hører ris til brød og kartofler."
    speaking(monkeypatch, "en-US")
    assert ask(skill, "is a potato a vegetable").startswith("On the plate, a potato counts as bread and potatoes")
    assert ask(skill, "which food group are lentils in").startswith("On the plate, lentils is in meat and fish")


def test_measures(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    assert ask(skill, "hvor mange milliliter er to deciliter") == "2 deciliter er 200 milliliter."
    assert ask(skill, "hvor mange teskefulde er der i en spiseskefuld") == "1 spiseskefuld er 3 teskefulde."
    assert ask(skill, "hvor meget er en spiseskefuld").startswith("En spiseskefuld er 15 milliliter")
    assert ask(skill, "hvor mange deciliter er 250 milliliter") == "250 milliliter er 2.5 deciliter."
    speaking(monkeypatch, "en-US")
    assert ask(skill, "how many teaspoons are in 3 tablespoons") == "3 tablespoons is 9 teaspoons."


def test_safety_and_hygiene(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    out = skill.answer_question("hvad gør jeg hvis olien brænder")
    assert out["conf"] == 1.0 and "låg" in out["answer"] and "Aldrig vand" in out["answer"]
    assert "Fødevarestyrelsens" in ask(skill, "skal man skylle kylling")
    assert "5 grader" in ask(skill, "hvor koldt skal køleskabet være")
    speaking(monkeypatch, "en-US")
    assert "165 °F" in ask(skill, "what temperature should chicken be cooked to")


def test_concepts_and_techniques(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    assert ask(skill, "hvad er madpyramiden").startswith("Madpyramiden er en tegning")
    assert "kroppens vigtigste brændstof" in ask(skill, "hvad er kulhydrater")
    assert ask(skill, "hvordan hakker man et løg").startswith("At hakke:")
    assert "Bedst før" in ask(skill, "hvad er forskellen på bedst før og sidste anvendelsesdato")
    speaking(monkeypatch, "en-US")
    assert ask(skill, "how do you whisk cream").startswith("To whisk:")


def test_diets_get_a_kind_line_not_advice(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    out = skill.answer_question("hvad skal jeg spise for at tabe mig")
    assert "Det hjælper jeg ikke med" in out["answer"] and out.get("lesson") is False
    speaking(monkeypatch, "en-US")
    assert "isn't something I help with" in ask(skill, "how can I lose weight")


def test_leaves_other_questions_alone(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    for q in ("hvad er klokken", "opskrift på pandekager", "hvor mange kalorier er der i en banan",
              "hvad er hovedstaden i Norge", "spil noget musik"):
        assert skill.answer_question(q) is None, q
    speaking(monkeypatch, "en-US")
    for q in ("what time is it", "recipe for pancakes", "how far is the moon"):
        assert skill.answer_question(q) is None, q


# ---- cooking together ------------------------------------------------------------

def test_cook_together_from_the_start(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    helper = FakeRecipeHelper(skill.bus)
    # ready – yes, show whisking – next – next – (frying offered) no – done
    skill.answers = ["klar", "ja", "næste", "næste", "nej", "næste"]
    skill.handle_cook_together(Message("x", {"dish": "pandekager"}))
    said = " ".join(skill.said)
    assert "Lad os lave Pandekager sammen" in said or "den laver vi sammen" in said
    assert "vasker vi hænder" in said and "3 æg" in said
    assert "Her er der æg" in said
    assert "At piske:" in said and "Trin 1: Pisk æg og mel sammen." in said
    assert "Sidste trin, 3: Steg pandekagerne" in said
    assert "I dag brugte du at piske og at stege." in said and "rydder vi op" in said
    assert [p["step"] for p in helper.positions] == [0, 1, 2]
    assert all(p["by"] == skill.skill_id for p in helper.positions)


def test_cook_together_from_where_the_recipe_helper_is(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    FakeRecipeHelper(skill.bus, current={"source": "da-dk", "key": "Pandekager", "lang": "da-DK", "step": 2})
    skill.answers = ["nej", "næste"]
    skill.handle_cook_this(Message("x", {}))
    said = " ".join(skill.said)
    assert "Vi var ved trin 3" in said and "vasker vi hænder" not in said
    assert "Sidste trin, 3" in said


def test_without_the_recipe_helper(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    monkeypatch.setattr("ovos_skill_cooking_teacher.recipes.TIMEOUT", 0.2)
    skill.handle_cook_together(Message("x", {"dish": "pandekager"}))
    assert skill.said[-1].startswith("Jeg skal bruge opskriftshjælperen")


def test_the_recipe_helper_asks_who_cooks(skill):
    got = []
    skill.bus.on("ovos.recipe.companion.pong", lambda m: got.append(m.data))
    skill.bus.emit(Message("ovos.recipe.companion.ping", {"lang": "da-DK"}))
    assert got[-1] == {"skill_id": skill.skill_id, "mode": "ask"}
    skill.settings["recipes"] = "together"
    skill.bus.emit(Message("ovos.recipe.companion.ping", {"lang": "da-DK"}))
    assert got[-1]["mode"] == "together"
    skill.settings["recipes"] = "auto"     # no learner yet: not a child
    skill.bus.emit(Message("ovos.recipe.companion.ping", {}))
    assert got[-1]["mode"] == "ask"
