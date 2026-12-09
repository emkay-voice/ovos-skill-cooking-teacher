"""The Cooking Teacher's engines. They know no language: ids in, ids out – the
teacher's dialogs say them.

* ``food_group`` – which food group a food belongs to (the plate).
* ``measure`` – spoons, decilitres and litres, and a recipe for more or fewer.
* ``safe_or_not`` – what you do in the kitchen: hands, knives, hot pans, raw
  meat, the fridge and the dates on the packet.
"""
from .food_group import FoodGroup
from .measure import Measure
from .safe_or_not import SafeOrNot

#: in the order they are taught
ORDER = ["safe_or_not", "food_group", "measure"]


def all_engines():
    return [SafeOrNot(), FoodGroup(), Measure()]
