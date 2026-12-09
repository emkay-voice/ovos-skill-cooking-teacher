"""The words the teacher listens for, per language, and the facts it tells.

``locale/<lang>/words.json`` holds the phrases: foods, food groups, the
choices in the kitchen situations, units, techniques, what is raw, and the
questions it answers. One file per language instead of hundreds of small
.voc files – Emkay unpacks every file at every start.

Techniques and raw foods are matched by the start of a word ("hak" finds
"hakket" and "hakkede"), since recipes bend their verbs every way; the rest
are whole phrases, the longest winning where they overlap.

``data/facts.yaml`` says where each piece of kitchen-safety and hygiene
advice comes from, when it was checked, and whether someone who knows it
has read our words through yet.
"""
import json
import re
from functools import lru_cache
from os.path import dirname, isfile, join

import yaml

from ovos_teacher_core.speech import _words, found, lang_dir

ROOT = dirname(__file__)
LOCALE = join(ROOT, "locale")


@lru_cache(maxsize=None)
def words(lang: str) -> dict:
    d = lang_dir(LOCALE, lang) or lang_dir(LOCALE, "en-US")
    path = join(d, "words.json")
    if not isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=None)
def facts() -> dict:
    with open(join(ROOT, "data", "facts.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def phrases(lang: str, table: str) -> dict:
    """``{name: [phrases]}`` of a table ("foods", "groups" …)."""
    t = words(lang).get(table) or {}
    return t if isinstance(t, dict) else {"": t}


def said(utterance: str, lang: str, table: str) -> list:
    """The names of a table said in ``utterance``, in the order said, the
    longest phrase winning where they overlap."""
    return [name for name, _, _ in found(utterance or "", phrases(lang, table))]


def says(utterance: str, lang: str, table: str) -> bool:
    """Is any phrase of a plain list ("how", "what_is" …) in the utterance?"""
    return bool(found(utterance or "", {"x": words(lang).get(table) or []}))


def starts(utterance: str, lang: str, table: str) -> bool:
    """Does the utterance start with one of a list's phrases?"""
    text = _words(utterance or "")
    return any(text == _words(p) or text.startswith(_words(p) + " ") for p in words(lang).get(table) or [])


def stems_in(text: str, lang: str, table: str) -> list:
    """Names whose stems begin a word in ``text`` ("hak" in "hakket løg"),
    in the order first found, each once."""
    low = (text or "").lower()
    hits = []
    for name, stems in phrases(lang, table).items():
        at = [m.start() for s in stems
              for m in re.finditer(r"(?<!\w)" + re.escape(s.lower()), low)]
        if at:
            hits.append((min(at), name))
    return [name for _, name in sorted(hits)]
