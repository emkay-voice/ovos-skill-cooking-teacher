"""Build data/nutrition.json from USDA FoodData Central's SR Legacy (public
domain, CC0): what is in 100 g of each food the teacher knows, and in one
usual piece of it.

    curl -LO https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip
    unzip FoodData_Central_sr_legacy_food_csv_2018-04.zip
    python tools/build_nutrition.py FoodData_Central_sr_legacy_food_csv_2018-04

Each food is one chosen USDA food (FOODS: fdc_id), so a number can always be
traced back. SR Legacy is USDA's final release of its standard reference
(2018); it doesn't change any more, so this needs running only when foods are
added.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: food -> (fdc_id, the usual piece: (kind, its portion as USDA writes it) or None)
FOODS = {
    "carrot": (170393, ("piece", "1 medium")), "broccoli": (170379, None),
    "cucumber": (168409, ("piece", "1 cucumber (8-1/4\")")), "lettuce": (169248, None),
    "onion": (170000, ("piece", "1 medium (2-1/2\" dia)")), "tomato": (170457, ("piece", "1 medium whole (2-3/5\" dia)")),
    "pepper": (170108, ("piece", "1 medium (approx 2-3/4\" long, 2-1/2 dia.)")),
    "apple": (171688, ("piece", "1 medium (3\" dia)")), "banana": (173944, ("piece", "1 medium (7\" to 7-7/8\" long)")),
    "orange": (169097, ("piece", "1 fruit (2-5/8\" dia)")), "strawberry": (167762, ("piece", "1 medium (1-1/4\" dia)")),
    "pear": (169118, ("piece", "1 medium")), "bread": (172686, ("slice", "1 slice")),
    "rye_bread": (172684, ("slice", "1 slice, regular")), "rice": (168878, None), "pasta": (169737, None),
    "oats": (173904, None), "potato": (170438, ("piece", "1 potato (2-1/2\" dia, sphere)")),
    "chicken": (171477, None), "fish": (171956, None), "egg": (171287, ("piece", "1 large")),
    "beans": (173740, None), "lentils": (172421, None), "milk": (171267, ("glass", "1 cup")),
    "cheese": (173414, ("slice", "1 slice (1 oz)")), "yoghurt": (171284, None), "butter": (173410, None),
    "oil": (171413, None), "sweets": (167990, ("piece", "1 piece")), "cake": (172706, ("piece", "1 piece (1/12 of 16 oz cake)")),
    "fizzy_drink": (174852, ("can", "1 can or bottle (12 fl oz)")),
    "salmon": (175168, None), "beef": (174032, None), "nuts": (170567, None), "peas": (170017, None),
    "spinach": (168462, None), "kiwi": (168153, ("piece", "1 fruit (2\" dia)")), "blueberries": (171711, None),
    "avocado": (171705, ("piece", "1 avocado, NS as to Florida or California")),
    "chocolate": (170273, None), "crisps": (169677, None), "orange_juice": (169098, ("glass", "1 cup")),
    "honey": (169640, None), "liver_paste": (172930, None), "peanut_butter": (172470, None),
}

#: what we keep -> USDA nutrient id
NUTRIENTS = {
    "energy_kcal": 1008, "energy_kj": 1062, "protein": 1003, "fat": 1004, "carbohydrate": 1005,
    "fibre": 1079, "sugar": 2000, "vitamin_c": 1162, "vitamin_a": 1106, "vitamin_d": 1114,
    "vitamin_b12": 1178, "folate": 1177, "calcium": 1087, "iron": 1089, "potassium": 1092,
    "sodium": 1093, "magnesium": 1090, "zinc": 1095,
}
UNITS = {"energy_kcal": "kcal", "energy_kj": "kJ", "vitamin_a": "µg", "vitamin_d": "µg", "vitamin_b12": "µg",
         "folate": "µg", "vitamin_c": "mg", "calcium": "mg", "iron": "mg", "potassium": "mg", "sodium": "mg",
         "magnesium": "mg", "zinc": "mg"}


def main(folder: str):
    d = Path(folder)
    ids = {str(fid): food for food, (fid, _) in FOODS.items()}
    wanted = {str(n): name for name, n in NUTRIENTS.items()}
    desc = {r["fdc_id"]: r["description"] for r in csv.DictReader(open(d / "food.csv", encoding="utf-8"))
            if r["fdc_id"] in ids}
    values = {food: {} for food in FOODS}
    with open(d / "food_nutrient.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["fdc_id"] in ids and r["nutrient_id"] in wanted:
                values[ids[r["fdc_id"]]][wanted[r["nutrient_id"]]] = round(float(r["amount"]), 2)
    portions = {}
    for r in csv.DictReader(open(d / "food_portion.csv", encoding="utf-8")):
        food = ids.get(r["fdc_id"])
        if food and FOODS[food][1]:
            kind, label = FOODS[food][1]
            if f"{float(r['amount']):g} {r['modifier']}".strip() == label:
                portions[food] = {"kind": kind, "grams": round(float(r["gram_weight"]))}
    out = {
        "source": "USDA, Agricultural Research Service. FoodData Central, SR Legacy (2018). fdc.nal.usda.gov",
        "license": "Public domain (CC0 1.0)",
        "per": "100 g",
        "units": {n: UNITS.get(n, "g") for n in NUTRIENTS},
        "foods": {},
    }
    for food, (fid, piece) in FOODS.items():
        if piece and food not in portions:
            raise SystemExit(f"{food}: no portion {piece[1]!r} in USDA's data")
        missing = {"energy_kcal", "protein", "fat", "carbohydrate"} - set(values[food])
        if missing:
            raise SystemExit(f"{food}: {sorted(missing)} missing")
        out["foods"][food] = {"fdc_id": fid, "usda": desc[str(fid)], "piece": portions.get(food),
                              "per_100g": values[food]}
    path = ROOT / "data" / "nutrition.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{path}: {len(out['foods'])} foods")


if __name__ == "__main__":
    main(sys.argv[1])
