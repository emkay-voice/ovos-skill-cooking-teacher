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
    return out.said if out else None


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
    assert ask(skill, "hvor mange deciliter er 250 milliliter") == "250 milliliter er 2,5 deciliter."
    speaking(monkeypatch, "en-US")
    assert ask(skill, "how many teaspoons are in 3 tablespoons") == "3 tablespoons is 9 teaspoons."


def test_safety_and_hygiene(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    out = skill.answer_question("hvad gør jeg hvis olien brænder")
    assert out.conf == 1.0 and "låg" in out.said and "Aldrig vand" in out.said
    assert out.lesson == "safe_or_not" and skill.prepared(out).offer == "qa_offer_lesson"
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
    assert "Det hjælper jeg ikke med" in out.said and out.offer is None and out.lesson is None
    speaking(monkeypatch, "en-US")
    assert "isn't something I help with" in ask(skill, "how can I lose weight")


def test_leaves_other_questions_alone(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    for q in ("hvad er klokken", "opskrift på pandekager", "hvad er hovedstaden i Norge", "spil noget musik",
              "hvad er en elefant", "jeg kan godt lide æbler"):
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


# ---- what is in the food, vitamins, E numbers --------------------------------------

def test_what_is_in_the_food(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    a = ask(skill, "hvor meget protein er der i et æg")
    assert a.startswith("Et æg på 50 gram har 6,3 gram protein – det er 13 gram i 100 gram.") and "USDA" in a
    assert ask(skill, "hvor mange kalorier er der i en banan").startswith("En banan på 118 gram giver 105 kilokalorier")
    assert ask(skill, "er der c-vitamin i en appelsin").startswith("En appelsin på 131 gram har 70 milligram C-vitamin")
    assert ask(skill, "hvor meget sukker er der i en dåse sodavand").startswith("En dåse sodavand på 370 gram har 37 gram sukker")
    assert ask(skill, "er der c-vitamin i kylling").startswith("Der er næsten ingen C-vitamin i kylling.")
    assert ask(skill, "hvad er der i broccoli").startswith("I 100 gram broccoli er der 34 kilokalorier, 2,8 gram protein")
    assert ask(skill, "hvad har mest protein, et æg eller et æble").startswith("Det er æg, der har mest protein.")
    speaking(monkeypatch, "en-US")
    assert ask(skill, "how much protein is in an egg").startswith("An egg of 50 grams has 6.3 grams of protein")


def test_the_numbers_from_the_nearest_table_and_said_so(skill, monkeypatch, food_tables):
    from test_food_tables import NO, SE
    food_tables.update({"food-se": SE, "food-no": NO})
    speaking(monkeypatch, "da-DK")
    a = ask(skill, "hvor meget protein er der i et æg")
    assert a.startswith("Et æg på 55 gram har 6,7 gram protein – det er 12 gram i 100 gram."), a
    assert a.endswith("Tallene er fra Livsmedelsverket og Matvaretabellen."), a   # the egg's weight is Norwegian
    a = ask(skill, "hvad har mest protein, et æg eller et æble")
    assert "Tallene er fra Livsmedelsverket." in a, a
    a = ask(skill, "hvor meget protein er der i en banan")
    assert a.endswith("Tallene er fra USDA."), a
    speaking(monkeypatch, "en-US")
    assert ask(skill, "how much protein is in an egg").endswith("The numbers are from USDA.")


def test_vitamins_and_where_they_are(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    a = ask(skill, "hvad gør c-vitamin")
    assert a.startswith("C-vitamin hjælper kroppen") and "Der er meget af det i" in a
    a = ask(skill, "hvor får man d-vitamin fra")
    assert "Solen laver D-vitamin" in a and "laks" in a and "mælk" not in a
    assert "næsten kun i mad fra dyr" in ask(skill, "hvad er b12")


def test_e_numbers(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    assert ask(skill, "hvad er E330") == "E330 er citronsyre: syren fra citroner. Den giver syrlig smag og holder maden frisk."
    a = ask(skill, "ingredienser: sukker, glukosesirup, E 300, e-412 og E129")
    assert a.startswith("E300 er ascorbinsyre: det er C-vitamin.") and "guarbønner" in a and "E129" in a and "farvestof" in a
    assert "E står for Europa" in ask(skill, "hvad er e-numre")
    assert "hjortetakssalt" in ask(skill, "hvad er E503")
    assert "stevia" in ask(skill, "hvad er kunstige sødemidler")
    assert ask(skill, "hvad er e tre hundrede og tredive").startswith("E330 er citronsyre")
    speaking(monkeypatch, "en-US")
    assert ask(skill, "what is E621").startswith("E621 is monosodium L-glutamate: a flavour enhancer")


def test_varied_meals_and_the_pyramid(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    out = skill.answer_question("hvad er et alsidigt måltid")
    assert "halvdelen grøntsager" in out.said and "For eksempel:" in out.said and len(out.lines) == 2
    assert out.then == "tour" and out.offer_data == {"tour": "plate"} and out.offer == "qa_offer_tour"
    assert skill.answer_question("hvad er madpyramiden").offer_data == {"tour": "pyramid"}
    skill.answers = ["nej"]
    skill.tour("pyramid")
    said = " ".join(skill.said)
    assert "I bunden: grøntsager" in said and "I toppen: smør og olie" in said and "tallerken i stedet" in said
    skill.said.clear()
    skill.answers = ["nej"]
    skill.tour("plate")
    said = " ".join(skill.said)
    assert "Halvdelen er grøntsager" in said and "eksempler på et alsidigt måltid" in said


def test_the_board_draws(skill, monkeypatch):
    speaking(monkeypatch, "da-DK")
    from ovos_teacher_core.lesson import Lesson
    learner = skill.progress.add("Sofie", "g6")
    pictures = []
    skill.show_board = lambda b: pictures.append(skill.draw_board(b)) if b else None
    for eid in ("food_group", "plate", "compare", "measure", "safe_or_not"):
        skill.answers = ["stop"]
        skill.run(Lesson(skill._teacher(), learner, eid))
    assert pictures and all(p.startswith("<svg") for p in pictures)
    assert any("kartofler" in p for p in pictures)       # the plate's parts in Danish
    assert any("100 g" in p for p in pictures)                   # the bars


def test_languages_that_bend_their_words(skill, monkeypatch):
    """Basque bends its nouns ("brokolian" – in the broccoli) and puts the verb
    last; Brazilians leave out the article. Both are understood."""
    speaking(monkeypatch, "eu-ES")
    assert ask(skill, "zer dago brokolian").startswith("100 gramotan – brokolia:")
    assert "barazkiak" in ask(skill, "tomatea fruta da")
    assert ask(skill, "zenbat proteina dago arrautzan").startswith("Arrautza bat (50 gramo)")
    speaking(monkeypatch, "pt-BR")
    assert ask(skill, "tomate é uma fruta").startswith("No prato, um tomate conta como legumes")
    speaking(monkeypatch, "fr-FR")
    assert ask(skill, "est-ce que les fraises sont un fruit").startswith("Oui – on range une fraise avec les fruits")


def test_yes_to_an_answers_offer(skill, monkeypatch):
    """teacher-core's Answer: said line by line with the board, and "yes" calls then_<name>."""
    speaking(monkeypatch, "da-DK")
    toured, lessons = [], []
    skill.tour = lambda which: toured.append(which)
    skill.answers = ["yes"]
    skill.say_answer(skill.answer_question("hvad er madpyramiden"))
    assert toured == ["pyramid"]
    skill._learner = lambda *a, **k: {"name": "ida", "grade": "g3"}
    skill.run = lambda session: lessons.append(session.engine.id if hasattr(session, "engine") else session)
    skill.answers = ["yes"]
    skill.say_answer(skill.answer_question("hvor mange milliliter er to deciliter"))
    assert lessons == ["measure"]


def test_a_face_reaches_the_screen(skill):
    """ovos-teacher-core sends faces and opens the microphone through a method of its own, _answer. This
    teacher once had another method by that name, and got the message in its place (December 2026)."""
    from ovos_teacher_core import faces
    got = []
    skill.bus.on(faces.MESSAGE, lambda m: got.append(m.data))
    skill._send_face({"name": "happy"})
    assert got == [{"name": "happy"}]
