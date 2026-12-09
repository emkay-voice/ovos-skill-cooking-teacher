"""The engines, the texts, the curriculum and the facts."""
import datetime
import json
from pathlib import Path

import pytest

from ovos_teacher_core import curriculum
from ovos_teacher_core.testing import check_curriculum, check_dialogs, check_engine, check_locale

from ovos_skill_cooking_teacher import words
from ovos_skill_cooking_teacher.engines import ORDER, all_engines
from ovos_skill_cooking_teacher.engines.food_group import FOODS, GROUPS
from ovos_skill_cooking_teacher.engines.safe_or_not import CHOICES, SCENES
from ovos_skill_cooking_teacher.engines.measure import FACTORS, INGREDIENTS
from ovos_skill_cooking_teacher.recipes import raw_in, techniques_in

ROOT = Path(__file__).resolve().parents[1]
LANGS = sorted(p.name for p in (ROOT / "locale").iterdir() if p.is_dir())
ENGINES = all_engines()
curriculum.load(str(ROOT / "curriculum"), ENGINES)


@pytest.mark.parametrize("engine", ENGINES, ids=lambda e: e.id)
def test_engine(engine):
    assert check_engine(engine) == []


def test_texts():
    assert check_dialogs(ENGINES, str(ROOT / "locale"), LANGS) == []


def test_locale():
    assert check_locale(str(ROOT / "locale"), LANGS) == []


def test_curriculum():
    assert check_curriculum(str(ROOT / "curriculum"), ENGINES) == []


def test_every_engine_is_taught():
    assert set(ORDER) == {e.id for e in ENGINES}


@pytest.mark.parametrize("lang", LANGS)
def test_the_same_files_in_every_language(lang):
    names = {p.name for p in (ROOT / "locale" / "en-US").iterdir()}
    assert {p.name for p in (ROOT / "locale" / lang).iterdir()} == names


@pytest.mark.parametrize("lang", LANGS)
def test_every_name_is_there(lang):
    t = json.loads((ROOT / "locale" / lang / "teacher.json").read_text(encoding="utf-8"))
    w = words.words(lang)
    for food in FOODS:
        assert "food_" + food in t and food in w["foods"], food
    for group in GROUPS:
        assert "group_" + group in t and group in w["groups"], group
    for choice in CHOICES:
        assert "choice_" + choice in t, choice
        assert choice in w["choices"] or choice in ("yes", "no"), choice
    for scene in SCENES:
        assert "scene_" + scene in t and "step_why_" + scene in t, scene
    for ing in INGREDIENTS:
        assert "ing_" + ing in t, ing
    for frm, to in FACTORS:
        for unit in (frm, to):
            assert "unit_one_" + unit in t and "unit_many_" + unit in t and unit in w["units"], unit
    for tech in w["techniques"]:
        assert "tech_name_" + tech in t and "tech_%s_1" % tech in t, tech
    for kind in w["raw"]:
        assert "cook_raw_" + kind in t
    for kind in [*w["about"], *w["safety"]]:
        assert "qa_" + kind in t, kind
    # the same tables in every language
    en = words.words("en-US")
    for table in ("foods", "groups", "choices", "units", "techniques", "raw", "about", "safety"):
        assert set(w[table]) == set(en[table]), table


@pytest.mark.parametrize("lang", LANGS)
def test_every_food_and_e_number_is_named(lang):
    from ovos_skill_cooking_teacher import food
    t = json.loads((ROOT / "locale" / lang / "teacher.json").read_text(encoding="utf-8"))
    for f in food.foods():
        assert "plain_" + f in t and f in words.words(lang)["foods"], f
        if food.piece(f):
            assert "piece_" + f in t, f
    for n in food.nutrition()["units"]:
        assert "nutrient_" + n in t, n
    for key in t:
        if key.startswith("e_e"):
            code = "E" + key[3:]
            assert code in food.additives() or code + "(i)" in food.additives(), key
    for kind in {v["kind"] for v in food.additives().values()}:
        assert "e_kind_" + kind in t, kind


def test_nutrition_and_additives_say_where_they_come_from():
    from ovos_skill_cooking_teacher import food
    assert "USDA" in food.nutrition()["source"] and "CC0" in food.nutrition()["license"]
    assert len(food.foods()) >= 45
    assert food.per_100g("egg", "protein") == 12.56 and food.piece("egg") == {"kind": "piece", "grams": 50}
    assert food.e_numbers_in("E330, e 202 og E-412") == ["E330", "E202", "E412"]
    assert food.e_name("E330", "da-DK") == ("citronsyre", True)


def test_every_fact_has_a_source_a_date_and_is_not_reviewed_yet():
    for name, fact in words.facts().items():
        assert fact.get("sources"), name
        assert all(s.get("name") for s in fact["sources"]), name
        assert isinstance(fact.get("checked"), datetime.date), name
        assert fact.get("reviewed") is False, name     # until #2 is done


def test_techniques_and_raw_in_recipe_steps():
    assert techniques_in("Hak løget fint og steg det i smør.", "da-DK") == ["chop", "fry"]
    assert techniques_in("Tilsæt hakkekød og brun det.", "da-DK") == []      # minced meat isn't chopping
    assert techniques_in("Whisk the eggs, then fry them.", "en-US") == ["whisk", "fry"]
    assert raw_in("Skær kyllingen i tern og slå æggene ud.", "da-DK") == ["meat", "egg"]
    assert raw_in("Add the minced beef.", "en-US") == ["meat"]
    assert raw_in("Pisk fløden.", "da-DK") == []
