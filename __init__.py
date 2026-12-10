"""Cooking Teacher: safe in the kitchen, clean hands and raw meat, the food
groups, measuring – and cooking a recipe together, step by step.

Built on ovos-teacher-core, which does the teaching – the lesson (I show you,
we do one together, you practise), quick practice, the quiz, levels, reviews
and learners. This skill brings the subject:

* **The engines** – what to do in the kitchen (``safe_or_not``), which food
  group (``food_group``) and measuring (``measure``).
* **Cooking together** – the recipe helper (ovos-skill-recipe-helper) owns
  the cookbooks; the teacher asks it over the bus (recipes.py) and cooks the
  recipe with you: hands first, a word about raw meat, "shall I show you how
  to whisk?", and what we learned. Whether the recipe helper just reads the
  recipe or hands it to the teacher is this skill's setting ("Recipes"); the
  recipe helper asks ``ovos.recipe.companion.ping``.
* **Answers in the pipeline** – "is a tomato a fruit?", "how many teaspoons
  in a tablespoon?", "how do you chop an onion?", "what do I do if the oil
  catches fire?", through OVOS' common query (teacher-core's answer_question).

Food is taught as knowledge – never as diets or goals, and nothing about
what anyone eats is kept.
"""
import re
from os.path import dirname, join

from ovos_bus_client.message import Message
from ovos_teacher_core.answer import Answer
from ovos_teacher_core.lesson import Lesson
from ovos_teacher_core.skill import TeacherSkill
from ovos_teacher_core.speech import Renderer, found
from ovos_utils import classproperty, create_daemon
from ovos_utils.process_utils import RuntimeRequirements

from . import board, food, words
from .engines import all_engines
from .engines.food_group import FOODS, TRICKY
from .engines.measure import FACTORS
from .recipes import CookTogether, Recipes
from .tours import Tour

#: values said by a dialog of their own: <field> -> <prefix><value>
NAMED = {"food": "food_", "group": "group_", "asked": "group_", "scene": "scene_", "ingredient": "ing_",
         "technique": "tech_name_", "a": "plain_", "b": "plain_", "more": "plain_", "plain": "plain_",
         "idea": "food_", "missing": "group_", "nutrient": "nutrient_", "kind": "e_kind_"}
#: amounts said with their unit: "3/tbsp" -> "3 spiseskefulde"
AMOUNTS = {"amount": "unit", "one": "unit", "one_is": "unit", "result": "unit", "per": "unit",
           "total": "unit", "have": "unit_food", "amount_a": "unit", "amount_b": "unit", "in_100": "unit",
           "in_piece": "unit", "kcal": "unit", "kj": "unit", "protein": "unit", "carbohydrate": "unit",
           "fat": "unit", "fibre": "unit"}
WRITTEN = {"tbsp": "tbsp", "tsp": "tsp", "ml": "ml", "dl": "dl", "l": "l", "g": "g", "pcs": "", "mg": "mg",
           "µg": "µg", "kcal": "kcal", "kJ": "kJ"}
#: languages that write a decimal comma
COMMA = ("da", "de", "sv", "nb", "nl", "fr", "es", "ca", "gl", "eu", "it", "pt")
#: the recipe setting: who cooks a recipe when the recipe helper starts one
MODES = ("ask", "plain", "together", "auto")
#: questions about a concept, and the topic to practise afterwards
ABOUT = {"food_groups": "food_group", "food_pyramid": "food_group", "dietary_advice": "food_group",
         "protein": "food_group", "carbohydrate": "food_group", "fat": "food_group", "fibre": "food_group",
         "vitamins": "compare", "energy": None, "wash_hands": "safe_or_not",
         "best_before_use_by": "safe_or_not", "varied_meal": "plate", "e_numbers": None, "sweeteners": None,
         "additives": None, "salt": "compare", "sugar": "compare",
         "vitamin_c": "compare", "vitamin_d": "compare", "vitamin_a": "compare", "vitamin_b12": None,
         "folate": None, "calcium": "compare", "iron": "compare"}
#: the nutrients whose answer names foods rich in them, and foods left out of
#: that (USDA's milk and juice have vitamins added in the USA)
RICH = {"vitamin_c", "vitamin_d", "vitamin_a", "vitamin_b12", "folate", "calcium", "iron", "fibre", "protein"}
NOT_RICH = {"vitamin_d": {"milk", "orange_juice"}, "vitamin_a": {"milk"}}
#: tours, and what a question about them offers
TOUR_OF = {"food_pyramid": "pyramid", "food_groups": "plate", "varied_meal": "plate"}
#: questions about kitchen safety and hygiene, answered without "what is": the
#: confidence, and the topic to practise afterwards
SAFETY = {"fat_fire": (1.0, "safe_or_not"), "rinse_chicken": (0.9, "safe_or_not"),
          "chicken_temp": (0.9, "safe_or_not"), "fridge_temp": (0.9, "safe_or_not"),
          "thaw": (0.9, "safe_or_not"), "leftovers": (0.9, "safe_or_not")}
CONF_ABOUT, CONF_GROUP, CONF_MEASURE, CONF_HOW, CONF_DIET = 0.85, 0.9, 0.9, 0.85, 0.85
CONF_NUTRITION, CONF_E = 0.85, 0.9


def _num(x) -> str:
    return f"{x:g}" if isinstance(x, float) else str(x)


class CookingTeacherSkill(TeacherSkill):
    teacher_id = "cooking"

    @classproperty
    def runtime_requirements(self):
        # everything happens on the device; the recipes come from the recipe helper
        return RuntimeRequirements(
            internet_before_load=False, network_before_load=False,
            requires_internet=False, requires_network=False,
            no_internet_fallback=True, no_network_fallback=True)

    @property
    def curriculum_dir(self):
        return join(dirname(__file__), "curriculum")

    def make_engines(self):
        return all_engines()

    def initialize(self):
        super().initialize()
        self.recipes = Recipes(self.bus)
        food.set_lang(lambda: self.lang)
        self.register_intent_file("cook_together.intent", self.handle_cook_together)
        self.register_intent_file("cook_this.intent", self.handle_cook_this)
        self.register_intent_file("tour_pyramid.intent", lambda m: self.tour("pyramid"))
        self.register_intent_file("tour_plate.intent", lambda m: self.tour("plate"))
        self.add_event("ovos.recipe.companion.ping", self.handle_companion_ping)
        self.add_event("ovos.recipe.together", self.handle_together)

    def shutdown(self):
        food.set_lang(lambda: None)
        super().shutdown()

    # ---- how values are said and written ------------------------------------------
    def _r(self, lang) -> Renderer:
        if not hasattr(self, "_renderers"):
            self._renderers = {}
        if lang not in self._renderers:
            self._renderers[lang] = Renderer(lang, [join(dirname(__file__), "locale")], self.say_value,
                                             write_value=self.write_value)
        return self._renderers[lang]

    def say_value(self, value, field, lang):
        r = self._r(lang)
        if field in NAMED and isinstance(value, str) and r.has(NAMED[field] + value):
            return r.line(NAMED[field] + value)
        if field in AMOUNTS and isinstance(value, str) and "/" in value:
            n, unit = value.split("/", 1)
            if lang.lower().startswith(COMMA):
                n = n.replace(".", ",")
            if unit == "pcs":
                return n
            many = "one" if n == "1" else "many"
            key = f"{AMOUNTS[field]}_{many}_{unit}"
            return f"{n} {r.line(key)}" if r.has(key) else value
        if field == "on_plate" and isinstance(value, list):
            return r.join([r.line("food_" + f) for f in value])
        if field == "unit" and isinstance(value, str) and r.has("unit_many_" + value):
            return r.line("unit_many_" + value)
        if field in ("base", "people") and isinstance(value, int):
            return r.line("people_one" if value == 1 else "people_many", {"n": value})
        if field == "choices" and isinstance(value, list):
            names = [self._choice_name(r, v) or str(v) for v in value]
            return r.join(names, "or")
        if field in ("answer", "given") and isinstance(value, str):
            return self._choice_name(r, value)
        return None

    def _choice_name(self, r, value):
        for key in ("group_", "choice_", "plain_"):
            if r.has(key + value):
                return r.line(key + value)
        return None

    def write_value(self, value, field, lang):
        """Written as on the board: "3 spsk", and names in the language."""
        r = self._r(lang)
        if field in AMOUNTS and isinstance(value, str) and "/" in value:
            n, unit = value.split("/", 1)
            if lang.lower().startswith(COMMA):
                n = n.replace(".", ",")
            short = r.line("unit_short_" + unit) if r.has("unit_short_" + unit) else WRITTEN.get(unit, unit)
            return f"{n} {short}".strip()
        if field == "unit" and isinstance(value, str) and r.has("unit_short_" + value):
            return r.line("unit_short_" + value)
        return self.say_value(value, field, lang)

    def draw_board(self, b):
        r = self._r(self.lang)
        return board.svg(b, lambda key: r.line(key) if r.has(key) else None)

    # ---- answers in a lesson ----------------------------------------------------------
    def parse_answer(self, utterance, problem, lang):
        """A food group or a choice in a kitchen situation; numbers and yes/no
        are teacher-core's."""
        if problem is None or not problem.choices or set(problem.choices) <= {"yes", "no"}:
            return super().parse_answer(utterance, problem, lang)
        table = {"food_group": "groups", "plate": "groups", "compare": "foods"}.get(problem.question, "choices")
        named = [n for n in words.said(utterance, lang, table) if n in problem.choices]
        return named[-1] if named else None

    # ---- questions asked of the whole assistant (common query) ------------------------
    def _answer(self, lang, lines, conf, eid=None, lesson=True, tour=None) -> Answer:
        """An answer (teacher-core's Answer): its lines, and "shall we practise
        it?" or "shall I go through it with a drawing?" afterwards."""
        r = self._r(lang)
        title = r.line("topic_" + eid) if eid and r.has("topic_" + eid) else r.line("subject")
        a = Answer(title, conf=conf)
        for line in lines:
            a.add(line)
        if tour:
            a.offer, a.then, a.offer_data = "qa_offer_tour", "tour", {"tour": tour}
        elif eid and lesson and eid in self.engines:
            # emkay-voice/ovos-teacher-core#60: core could offer the lesson itself
            a.offer, a.then = "qa_offer_lesson", "lesson"
            a.offer_data = {"topic": r.line("topic_" + eid) if r.has("topic_" + eid) else eid, "eid": eid}
        return a

    def answer_question(self, utterance):
        lang = self.lang
        r = self._r(lang)
        for kind in words.said(utterance, lang, "safety"):
            if kind in SAFETY:
                conf, eid = SAFETY[kind]
                return self._answer(lang, [r.pair("qa_" + kind)], conf, eid)
        if words.said(utterance, lang, "diet"):
            return self._answer(lang, [r.pair("qa_diet")], CONF_DIET)
        codes = food.e_numbers_in(utterance, lang)
        if codes:
            return self._answer(lang, self.e_lines(codes, lang), CONF_E)
        found = self.nutrition_in(utterance, lang)
        if found:
            return found
        asks_what = words.says(utterance, lang, "what_is")
        asks_how = words.says(utterance, lang, "how")
        asks_where = words.says(utterance, lang, "where_from")
        if asks_what or asks_how or asks_where:
            for kind in words.said(utterance, lang, "about"):
                if kind in ABOUT:
                    return self.about(kind, lang)
        measure = self.measure_in(utterance, lang)
        if measure:
            return measure
        if asks_how:
            techs = words.stems_in(utterance, lang, "techniques")
            if techs:
                t = techs[0]
                lines = []
                n = 1
                while r.has(f"tech_{t}_{n}"):
                    lines.append(r.pair(f"tech_{t}_{n}"))
                    n += 1
                return self._answer(lang, lines, CONF_HOW)
        return self.food_group_in(utterance, lang)

    def then_lesson(self, data):
        """Yes to "shall we practise it?": a lesson in the answer's topic."""
        eid = (data.get("offer_data") or {}).get("eid")
        learner = self._learner() if eid in self.engines else None
        if learner:
            self.run(Lesson(self._teacher(), learner, eid))

    def then_tour(self, data):
        """Yes to "shall I go through it with a drawing?": the pyramid or the plate."""
        self.tour((data.get("offer_data") or {}).get("tour") or "plate")

    def about(self, kind: str, lang: str) -> Answer:
        """A word explained – with the foods rich in it, a meal or two as
        examples, and a walk through the pyramid or the plate offered."""
        r = self._r(lang)
        lines = [r.pair("qa_" + kind)]
        if kind in RICH:
            rich = [f for f in food.rich_in(kind, 6, lang) if f not in NOT_RICH.get(kind, ())][:3]
            if rich:
                lines.append(r.pair("qa_rich_in", {"foods": r.join([r.line("plain_" + f) for f in rich])}))
        if kind == "varied_meal":
            lines.append(r.pair("qa_meal_example", {"meal": r.line("meal_%d" % (self._rng().randint(1, 8)))}))
        return self._answer(lang, lines, CONF_ABOUT, ABOUT.get(kind), tour=TOUR_OF.get(kind))

    def _rng(self):
        import random
        return random.Random()

    def e_lines(self, codes, lang) -> list:
        """"E330 er citronsyre: syren fra citroner …" for each E number, as (said, written)."""
        r = self._r(lang)
        lines = []
        for code in codes[:8]:
            name, _ = food.e_name(code, lang)
            key = "e_" + re.sub(r"\(.*\)", "", code).lower()
            if r.has(key):
                lines.append(r.pair("qa_e_known", {"code": code, "name": name, "what": r.line(key)}))
            else:
                lines.append(r.pair("qa_e_kind", {"code": code, "name": name, "kind": food.e_kind(code)}))
        if len(codes) > 8:
            lines.append(r.pair("qa_e_more", {"n": len(codes) - 8}))
        return lines

    def nutrition_in(self, utterance, lang):
        """"Hvor meget protein er der i et æg?", "hvor mange kalorier er der i
        en banan?", "hvad er der i broccoli?", "hvad har mest sukker, en banan
        eller et æble?" – from the nearest national food table, or USDA's."""
        hits = [n for n, _, _ in found(utterance, words.phrases(lang, "foods")) if n in food.nutrition()["foods"]]
        if not hits:
            return None
        nutrients = words.said(utterance, lang, "nutrients")
        r = self._r(lang)
        compared = self.engines["compare"].params[0].choices
        if len(hits) >= 2 and nutrients and words.says(utterance, lang, "most"):
            n = nutrients[0]
            if n in compared:
                p = self.engines["compare"].problem(n, hits[0], hits[1])
                lines = [r.pair("qa_compare", {**p.data, "more": p.answer}),
                         r.pair("step_per_100g", p.data), self.source_line(r, [hits[0], hits[1]], n, lang)]
                return self._answer(lang, lines, CONF_NUTRITION, "compare")
        f = hits[0]
        if nutrients and (words.says(utterance, lang, "how_much") or words.starts(utterance, lang, "is_there")):
            n = nutrients[0]
            v = food.per_100g(f, n, lang)
            if v is None:
                return None
            data = {"plain": f, "nutrient": n, "in_100": food.amount(v, n)}
            if food.rounded(v) == 0:
                lines = [r.pair("qa_almost_none", data)]
            elif food.piece(f, lang):
                pc = food.piece(f, lang)
                data.update({"piece": r.line(f"piece_{f}"), "grams": pc["grams"],
                             "in_piece": food.amount(food.in_piece(f, n, lang), n)})
                lines = [r.pair("qa_in_piece_energy" if n == "energy_kcal" else "qa_in_piece", data)]
            else:
                lines = [r.pair("qa_in_100_energy" if n == "energy_kcal" else "qa_in_100", data)]
            lines.append(self.source_line(r, [f], n, lang, with_piece="in_piece" in data))
            return self._answer(lang, lines, CONF_NUTRITION, "compare" if n in compared else None)
        if words.says(utterance, lang, "what_in"):
            v = {n: food.amount(food.per_100g(f, n, lang) or 0, n) for n in food.MAIN}
            lines = [r.pair("qa_what_in", {"plain": f, "kcal": v["energy_kcal"], "protein": v["protein"],
                                           "carbohydrate": v["carbohydrate"], "fat": v["fat"],
                                           "fibre": v["fibre"]}), self.source_line(r, [f], "energy_kcal", lang)]
            return self._answer(lang, lines, CONF_NUTRITION, "compare")
        return None

    @staticmethod
    def source_line(r, foods, nutrient, lang, with_piece=False) -> tuple:
        """"Tallene er fra Livsmedelsverket." – or from two tables, when one of
        them hadn't got the food (or the weight of a usual piece)."""
        names = []
        for f in foods:
            for name in [food.source_name(f, nutrient, lang)] + ([food.piece_source(f, lang)] if with_piece else []):
                if name not in names:
                    names.append(name)
        return r.pair("qa_source", {"source": r.join(names)})

    def food_group_in(self, utterance, lang):
        """"Er tomat en frugt?", "which food group is rice in?" – and, in
        languages that put the verb later, "tomate é uma fruta?", "tomatea
        fruta da?" (a copula from ``group_question_copula`` after the food)."""
        copula = words.said(utterance, lang, "group_question_copula") if \
            words.words(lang).get("group_question_copula") else []
        if not words.starts(utterance, lang, "group_question_start") and not copula:
            return None
        hits = [(name, at, phrase) for name, at, phrase in found(utterance, words.phrases(lang, "foods"))
                if name in FOODS]
        if not hits:
            return None
        food, at, phrase = hits[0]
        group = FOODS[food]
        # the food's own words are not a group ("er ost mælk og ost?")
        rest = utterance.lower().replace(phrase, " ", 1)
        named = words.said(rest, lang, "groups")
        r = self._r(lang)
        data = {"food": food, "group": group}
        if named and not words.says(utterance, lang, "group_question"):
            key = "qa_group_yes" if named[0] == group else "qa_group_no"
            lines = [r.pair(key, {**data, "asked": named[0]})]
        elif words.says(utterance, lang, "group_question"):
            lines = [r.pair("qa_group_is", data)]
        else:
            return None
        if food in TRICKY:
            lines.append(r.pair("step_why_" + food, data))
        return self._answer(lang, lines, CONF_GROUP, "food_group")

    def measure_in(self, utterance, lang):
        """"Hvor mange ml er 2 dl?", "how much is a tablespoon?"."""
        if not words.says(utterance, lang, "how_much"):
            return None
        units = words.said(utterance, lang, "units")
        if not units:
            return None
        r = self._r(lang)
        if len(units) == 1:
            key = "qa_unit_" + units[0]
            return self._answer(lang, [r.pair(key)], CONF_MEASURE, "measure") if r.has(key) else None
        to, frm = units[0], units[1]
        try:
            from ovos_number_parser import extract_number
            n = extract_number(utterance, lang=lang.lower()) or 1
        except Exception:      # noqa: BLE001
            n = 1
        if (frm, to) in FACTORS:
            result = n * FACTORS[(frm, to)]
        elif (to, frm) in FACTORS:
            result = n / FACTORS[(to, frm)]
        else:
            return None
        n, result = (int(x) if float(x).is_integer() else round(x, 2) for x in (n, result))
        data = {"amount": f"{_num(n)}/{frm}", "result": f"{_num(result)}/{to}"}
        return self._answer(lang, [r.pair("qa_measure", data)], CONF_MEASURE, "measure")

    # ---- walks through the pyramid and the plate ----------------------------------------
    def tour(self, which: str):
        session = Tour(self._teacher(), which)
        self.run(session)
        if session.practise:
            learner = self._learner()
            if learner:
                self.run(Lesson(self._teacher(), learner, session.practise))

    # ---- cooking together -------------------------------------------------------------
    def mode(self) -> str:
        """Who cooks a recipe the recipe helper starts: plain, ask or together."""
        mode = self.settings.get("recipes", "ask")
        if mode not in MODES:
            mode = "ask"
        if mode == "auto":
            learner = self.progress.learner()
            return "together" if learner and learner.get("grade") != "a" else "ask"
        return mode

    def handle_companion_ping(self, message):
        self.bus.emit(message.reply("ovos.recipe.companion.pong", {"skill_id": self.skill_id, "mode": self.mode()}))

    def _child(self) -> bool:
        learner = self.progress.learner()
        return bool(learner and learner.get("grade") != "a")

    def cook(self, found: dict, start: int = 0):
        """Get the recipe from the recipe helper and cook it together."""
        lang = found.get("lang") or self.lang
        recipe = self.recipes.get(found.get("source"), found.get("key"), lang)
        if recipe is None:
            self._say("need_recipe_helper")
            return
        if not recipe:
            self._say("cook_no_recipe", {"dish": found.get("title") or found.get("key") or ""})
            return
        recipe = {**found, **recipe}
        self.run(CookTogether(self._teacher(), recipe, start=start, child=self._child(),
                              on_step=lambda i: self.recipes.position(recipe, i, self.skill_id)))

    def handle_cook_together(self, message):
        """"Lad os lave pandekager sammen", "teach me to make bread"."""
        dish = (message.data.get("dish") or "").strip()
        if not dish or self.voc_match(dish, "subject"):
            # "lær mig at lave mad": the subject itself, a lesson
            return self.handle_lesson(message)
        results = self.recipes.search(dish, self.lang)
        if results is None:
            self._say("need_recipe_helper")
            return
        if not results:
            self._say("cook_no_recipe", {"dish": dish})
            return
        self.cook(results[0])

    def handle_cook_this(self, message):
        """"Lad os lave den sammen": the recipe the recipe helper is reading."""
        current = self.recipes.current()
        if current is None:
            self._say("need_recipe_helper")
            return
        if not current.get("key"):
            self._say("cook_which")
            return
        self.cook(current, int(current.get("step") or 0))

    def handle_together(self, message):
        """The recipe helper hands a recipe over (mode together, or "next step"
        in a recipe the teacher was cooking)."""
        data = dict(message.data or {})
        if not data.get("key"):
            return
        # off the bus's thread: a lesson waits for answers
        create_daemon(self.cook, args=(data, int(data.get("step") or 0)))
