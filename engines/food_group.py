"""Which food group? A food, and the groups on the plate to choose from.

The groups follow the plate most countries' dietary advice draws: vegetables,
fruit, the starchy foods (bread, grains, rice, pasta, potatoes), protein foods
(meat, fish, eggs, beans and lentils), dairy, fats – and treats, which are
eaten now and then. A few foods are worth talking about: a tomato is a fruit
to a botanist but a vegetable on the plate, potatoes count as starch, beans
and lentils as protein, and cheese as dairy.
"""
from ovos_teacher_core.engine import BOTH, CHOICE, Param, Problem, Step, Engine

GROUPS = ["vegetables", "fruit", "starch", "protein", "dairy", "fat", "treats"]

FOODS = {
    "carrot": "vegetables", "broccoli": "vegetables", "cucumber": "vegetables", "lettuce": "vegetables",
    "onion": "vegetables", "tomato": "vegetables", "pepper": "vegetables",
    "apple": "fruit", "banana": "fruit", "orange": "fruit", "strawberry": "fruit", "pear": "fruit",
    "bread": "starch", "rye_bread": "starch", "rice": "starch", "pasta": "starch", "oats": "starch",
    "potato": "starch",
    "chicken": "protein", "fish": "protein", "egg": "protein", "beans": "protein", "lentils": "protein",
    "milk": "dairy", "cheese": "dairy", "yoghurt": "dairy",
    "butter": "fat", "oil": "fat",
    "sweets": "treats", "cake": "treats", "fizzy_drink": "treats",
    "salmon": "protein", "beef": "protein", "peas": "vegetables", "spinach": "vegetables", "kiwi": "fruit",
    "blueberries": "fruit", "chocolate": "treats", "crisps": "treats",
}

#: foods worth a word of their own, and the group a child often picks for them
TRICKY = {"tomato": "fruit", "potato": "vegetables", "beans": "vegetables", "lentils": "vegetables",
          "cheese": "protein"}


def group_of(food: str) -> str:
    return FOODS[food]


class FoodGroup(Engine):
    id = "food_group"
    grade_from, grade_to = "g1", "g6"
    voice_fit = BOTH
    explain_after_right = True
    params = [Param("foods", "list", ["carrot", "apple", "bread", "milk", "chicken"], choices=list(FOODS)),
              Param("groups", "list", ["vegetables", "fruit", "starch", "protein", "dairy"], choices=GROUPS)]
    levels = []   # curriculum/levels/food_group.yaml

    def make(self, params, rng):
        groups = [g for g in GROUPS if g in params["groups"]]
        foods = [f for f in params["foods"] if FOODS[f] in groups]
        food = rng.choice(foods)
        return self.problem(food, groups)

    def problem(self, food: str, groups=None) -> Problem:
        group = FOODS[food]
        groups = list(groups or GROUPS)
        data = {"food": food, "group": group, "choices": groups}
        steps = [Step("food_is_in", data)]
        if food in TRICKY:
            steps.append(Step("why_" + food, data))
        steps.append(Step("about_group_" + group, data))
        p = Problem(question="food_group", data=data, answer=group, kind=CHOICE, choices=groups,
                    display="?", drawing={"food": food, "group": group, "groups": groups},
                    steps=steps, hints=[Step("hint_group_" + group, data), Step("hint_not_it", data)])
        wrong = TRICKY.get(food)
        if wrong and wrong in groups:
            p.add_mistake(wrong, "tricky_" + food)
        return p
