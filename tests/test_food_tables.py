"""The numbers come from the nearest national food table, then USDA – and
the teacher says which."""
import pytest

from ovos_skill_cooking_teacher import food

SE = {"name": "Livsmedelsverket", "license": "CC BY 4.0", "units": food.nutrition()["units"],
      "foods": {"egg": {"code": "1225", "per_100g": {"protein": 12.1, "energy_kcal": 136}},
                "apple": {"code": "588", "per_100g": {"protein": 0.3, "energy_kcal": 50}}}}
NO = {"name": "Matvaretabellen", "license": "open", "units": food.nutrition()["units"],
      "foods": {"egg": {"code": "02.001", "per_100g": {"protein": 13.0, "vitamin_d": 2.5},
                        "piece": {"kind": "piece", "grams": 55}}}}


def test_the_chain_per_language():
    assert food.chain("da-DK") == ["food-dk", "food-se", "food-no"]
    assert food.chain("sv-SE")[0] == "food-se" and food.chain("nb-NO")[0] == "food-no"
    assert food.chain("fr-FR") == ["food-fr"] and food.chain("es-ES")[0] == "food-fr"
    assert food.chain("en-GB") == ["food-gb"] and food.chain("en-US") == [] and food.chain("pt-BR") == []
    assert food.chain(None) == []


def test_without_tables_it_is_usda(food_tables):
    assert food.per_100g("egg", "protein", "da-DK") == 12.56
    assert food.source_name("egg", "protein", "da-DK") == "USDA"


def test_the_nearest_table_wins_and_usda_fills_the_gaps(food_tables):
    food_tables.update({"food-se": SE, "food-no": NO})
    assert food.per_100g("egg", "protein", "da-DK") == 12.1                  # Sweden before Norway
    assert food.source_name("egg", "protein", "da-DK") == "Livsmedelsverket"
    assert food.per_100g("egg", "protein", "nb-NO") == 13.0
    assert food.per_100g("egg", "vitamin_d", "da-DK") == 2.5                # Sweden hasn't it: Norway
    assert food.source_name("banana", "protein", "da-DK") == "USDA"         # nobody has it: USDA
    assert food.per_100g("egg", "protein", "en-US") == 12.56                # American English: USDA
    assert food.piece("egg", "nb-NO") == {"kind": "piece", "grams": 55}     # a Norwegian egg
    assert food.piece("egg", "da-DK") == {"kind": "piece", "grams": 55}     # SE has no piece: next table
    assert food.piece("egg", "fr-FR") == {"kind": "piece", "grams": 50}     # USDA's


def test_the_language_comes_from_the_skill(food_tables):
    food_tables["food-se"] = SE
    food.set_lang(lambda: "sv-SE")
    try:
        assert food.per_100g("egg", "protein") == 12.1
    finally:
        food.set_lang(lambda: None)
    assert food.per_100g("egg", "protein") == 12.56


@pytest.mark.real_tables
def test_the_installed_tables_are_complete():
    """Whatever ovos-teacher-data-food-* is installed has the teacher's units,
    known foods and a licence and credit."""
    from ovos_teacher_core.data import available
    tables = {n: d for n, d in available().items() if n.startswith("food-")}
    if not tables:
        pytest.skip("no national food tables installed")
    for name, info in tables.items():
        assert info.get("license") and info.get("credit"), name
        data = food.package(name)
        if not info.get("ready"):
            assert data is None, name
            continue
        assert set(data["units"]) == set(food.nutrition()["units"]), name
        assert set(data["foods"]) <= set(food.foods()), name
        assert data["name"], name
