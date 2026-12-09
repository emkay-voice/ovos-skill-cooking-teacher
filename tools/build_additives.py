"""Build data/additives.json – the E numbers on ingredient lists, with their
names in every Emkay language – from Wikidata (CC0).

    curl -G https://query.wikidata.org/sparql --data-urlencode query@tools/enumbers.rq \
         -H "Accept: text/csv" -o enumbers.csv
    python tools/build_additives.py enumbers.csv

The kind of additive (colour, preservative …) follows the usual grouping of
E numbers by their hundreds; the teacher says it as "usually". The common
ones get our own plain-language explanation in the teacher's texts
(``e_<number>``).
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: Wikidata language -> Emkay language
LANGS = {"en": "en-us", "da": "da-dk", "sv": "sv-se", "nb": "nb-no", "de": "de-de", "nl": "nl-nl",
         "fr": "fr-fr", "es": "es-es", "ca": "ca-es", "gl": "gl-es", "eu": "eu-es", "it": "it-it",
         "pt": "pt-pt", "pt-br": "pt-br"}
#: hundreds -> kind; E1xxx (modified starches and other late additions) -> "other"
KINDS = [(100, 200, "colour"), (200, 300, "preservative"), (300, 400, "antioxidant"),
         (400, 500, "thickener"), (500, 600, "acidity"), (600, 700, "flavour"), (900, 1000, "sweetener_glaze"),
         (1000, 2000, "other")]
NUMBER = re.compile(r"^E\s?(\d{3,4})([a-z]?)(\s?\((?:[ivx]+)\))?$", re.I)


def norm(e: str):
    m = NUMBER.match(e.strip())
    if not m:
        return None
    return f"E{m.group(1)}{m.group(2).lower()}{(m.group(3) or '').replace(' ', '').lower()}"


def kind_of(e: str) -> str:
    n = int(re.match(r"E(\d+)", e).group(1))
    for lo, hi, kind in KINDS:
        if lo <= n < hi:
            return kind
    return "other"


def main(path: str):
    out = {}
    items = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        e = norm(r["e"])
        if not e:
            continue
        item = r["item"].rsplit("/", 1)[-1]
        # one item per E number: the first (lowest Q number) where several claim it
        if e in items and int(items[e][1:]) < int(item[1:]):
            continue
        if e not in items or int(items[e][1:]) > int(item[1:]):
            items[e] = item
            out[e] = {"wikidata": item, "kind": kind_of(e), "names": {}}
        label = (r.get("label") or "").strip()
        lang = LANGS.get(r["lang"])
        if label and lang and items[e] == item:
            out[e]["names"][lang] = label
    out = {e: v for e, v in sorted(out.items(), key=lambda kv: (int(re.match(r"E(\d+)", kv[0]).group(1)), kv[0]))
           if v["names"].get("en-us")}
    data = {"source": "Wikidata (www.wikidata.org), property P628 (E number)", "license": "CC0 1.0",
            "additives": out}
    dest = ROOT / "data" / "additives.json"
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{dest}: {len(out)} E numbers")


if __name__ == "__main__":
    main(sys.argv[1])
