"""Cooking a recipe together – with the recipe helper's cookbooks.

The recipe helper (ovos-skill-recipe-helper) owns the cookbooks: the search,
the translated recipes, "where was I?". The teacher never reads them itself;
it asks over the bus (ovos-skill-recipe-helper#12):

* ``ovos.recipe.search`` ``{query, lang}`` → ``{results: [{source, key, title}]}``
* ``ovos.recipe.get`` ``{source, key, lang}`` → ``{title, ingredients, steps, …}``
* ``ovos.recipe.current`` → ``{source, key, lang, step}`` or ``{}``
* ``ovos.recipe.position`` ``{source, key, lang, step, by}`` – where we are,
  so "next step" later finds its way back here (``ovos.recipe.together``).

:class:`CookTogether` is the lesson: the same steps as the recipe helper,
with what a teacher adds – hands and finding the things first, a word when
there is raw meat or egg, "shall I show you how to whisk?" when a step uses a
technique, and what we learned at the end.
"""
from typing import Callable, List, Optional

from ovos_bus_client.message import Message

from . import words
from .tours import Waiting

#: how long to wait for the recipe helper to answer (seconds)
TIMEOUT = 3
#: techniques done with a knife: a child does them with a grown-up
KNIFE = ("chop", "dice", "slice")


class Recipes:
    """The recipe helper, asked over the bus. Every call gives None when it
    doesn't answer (not installed, or too old to know these messages)."""

    def __init__(self, bus):
        self.bus = bus

    def _ask(self, name: str, data: dict) -> Optional[dict]:
        try:
            reply = self.bus.wait_for_response(Message(name, data), name + ".response", timeout=TIMEOUT)
        except Exception:     # noqa: BLE001 – no bus, or it went away
            return None
        return reply.data if reply else None

    def search(self, query: str, lang: str) -> Optional[list]:
        got = self._ask("ovos.recipe.search", {"query": query, "lang": lang})
        return None if got is None else list(got.get("results") or [])

    def get(self, source: str, key: str, lang: str) -> Optional[dict]:
        """The recipe; ``{}`` when the recipe helper doesn't have it, None
        when it doesn't answer."""
        got = self._ask("ovos.recipe.get", {"source": source, "key": key, "lang": lang})
        if got is None:
            return None
        return got if got.get("steps") else {}

    def current(self) -> Optional[dict]:
        return self._ask("ovos.recipe.current", {})

    def position(self, recipe: dict, step: int, by: str):
        self.bus.emit(Message("ovos.recipe.position", {
            "source": recipe.get("source"), "key": recipe.get("key"), "lang": recipe.get("lang"),
            "step": step, "by": by}))


def techniques_in(text: str, lang: str) -> List[str]:
    return words.stems_in(text, lang, "techniques")


def raw_in(text: str, lang: str) -> List[str]:
    return words.stems_in(text, lang, "raw")


class CookTogether(Waiting):
    """A recipe, cooked together. ``recipe`` is what ``ovos.recipe.get``
    gave; ``start`` the step to begin at (0: from the beginning, with hands
    and finding the things first). ``child``: a child cooks – knives and the
    stove with a grown-up. ``on_step(i)`` is told each step as it is said."""

    def __init__(self, teacher, recipe: dict, start: int = 0, child: bool = False,
                 on_step: Optional[Callable[[int], None]] = None, seed: Optional[int] = None):
        super().__init__(teacher, seed)
        self.recipe = recipe
        self.start_at = max(0, min(int(start or 0), len(recipe.get("steps") or []) - 1))
        self.child = child
        self.on_step = on_step or (lambda i: None)
        self.shown: List[str] = []       # techniques explained, in order
        self.used: List[str] = []        # techniques the recipe used
        self.finished = False

    def _run(self):
        r, lang = self.r, self.r.lang
        steps = list(self.recipe.get("steps") or [])
        title = self.recipe.get("title") or ""
        self.board.clear(title, {"cook": [], "step": 0, "of": len(steps)})
        if self.start_at == 0:
            self.say("cook_intro", {"title": title})
            self.say("cook_hands")
            if self.child:
                self.say("cook_grown_up")
            ingredients = list(self.recipe.get("ingredients") or [])
            if ingredients:
                self.say("cook_find")
                for line in ingredients:
                    self._emit((line, line))
                yield from self.wait(r.pair("cook_ready"))
            self.say("cook_how")
        else:
            self.say("cook_back", {"title": title, "n": self.start_at + 1})
        raw_told = set()
        for i in range(self.start_at, len(steps)):
            text = steps[i]
            self.on_step(i)
            techs = techniques_in(text, lang)
            # the board: the recipe at the top, the step's technique drawn
            self.board.clear(title, {"cook": techs[:1], "step": i + 1, "of": len(steps)})
            for t in techs:
                if t not in self.used:
                    self.used.append(t)
            for t in techs:
                if t in self.shown:
                    continue
                if self.child and t in KNIFE and "knife" not in raw_told:
                    raw_told.add("knife")
                    self.say("cook_knife_grown_up")
                said = yield from self.wait(r.pair("cook_offer_show", {"technique": t}))
                if said == "yes":
                    self.show(t)
            for kind_of_raw in raw_in(text, lang):
                if kind_of_raw not in raw_told:
                    raw_told.add(kind_of_raw)
                    self.say("cook_raw_" + kind_of_raw)
            key = "cook_step_last" if i == len(steps) - 1 else "cook_step"
            while True:
                said = yield from self.wait(r.pair(key, {"n": i + 1, "text": text}))
                if said in ("hint", "dont_know") and techs:
                    for t in techs:
                        self.show(t)
                    continue
                break
        self.finished = True
        self.say("cook_done", {"title": title})
        if self.used:
            names = [r.line("tech_name_" + t) for t in self.used]
            self.say("cook_learned", {"techniques": r.join(names)})
        self.say("cook_clean")

    def show(self, technique: str):
        """The technique, a line at a time (``tech_<t>_1``, ``_2`` …), drawn."""
        self.board.drawing = {**(self.board.drawing or {}), "cook": [technique]}
        n = 1
        while self.r.has(f"tech_{technique}_{n}"):
            self.say(f"tech_{technique}_{n}")
            n += 1
        if technique not in self.shown:
            self.shown.append(technique)
