# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-cooking-teacher/main/icon.png' card_color='#1E2735' width='50' height='50' style='vertical-align:bottom'/> Cooking Teacher

A patient cooking teacher: safe in the kitchen, clean hands and raw meat, the
food groups, measuring – and cooking a recipe together, step by step. Made for
[Emkay](https://emkay.ai), works on any OpenVoiceOS.

It is one of Emkay's teachers, built on
[ovos-teacher-core](https://github.com/emkay-voice/ovos-teacher-core), and it
uses the cookbooks of the
[recipe helper](https://github.com/emkay-voice/ovos-skill-recipe-helper).

[![Build](https://github.com/emkay-voice/ovos-skill-cooking-teacher/actions/workflows/publish.yml/badge.svg)](https://github.com/emkay-voice/ovos-skill-cooking-teacher/actions/workflows/publish.yml)

> **⚠️ Early alpha – please read before you let a child use it.**
> Some parts of this teacher still need a read-through by people who know
> them (#2). Until then, treat them as a first draft:
>
> - **Kitchen safety and hygiene** – fat fires, raw chicken, fridge
>   temperature, thawing, leftovers, dates on the packet. Each language
>   names whose advice it is: the country's own agency where we found it
>   (Fødevarestyrelsen, Livsmedelsverket, Mattilsynet, BfR, Voedingscentrum,
>   Anses, AESAN, ISS and Ministero della Salute, INSA, Anvisa), otherwise
>   the EU's EFSA or the USDA – see `data/facts.yaml`. The emergency number
>   is 112 (110 in Norway, 193 in Brazil).
> - **Nutrition, vitamins and E numbers in plain words** – written for
>   children, short on purpose, not checked by a dietitian.
> - **The diet line** – what the teacher says when asked about losing weight.
> - **12 of the 14 languages** – Swedish, Norwegian, German, Dutch, French,
>   Spanish, Catalan, Galician, Basque, Italian, Portuguese and Brazilian
>   Portuguese were translated without a native speaker. Danish and English
>   are the originals. Basque and Brazilian Portuguese are the roughest.
>
> The numbers themselves come from public food tables and say where they are
> from. Corrections are very welcome – open an issue.

## Examples

- "Teach me cooking" · "Let's practise the food groups" · "Kitchen quiz"
- "Let's make pancakes together" · "Let's cook it together"
- "Is a tomato a fruit?" · "Which food group is rice in?"
- "How many teaspoons are in a tablespoon?" · "How many millilitres is 2 decilitres?"
- "How do you chop an onion?" · "How do you whisk cream?"
- "What do I do if the oil catches fire?" · "Should you rinse raw chicken?"
- "How much protein is in an egg?", "how many calories in a banana?", "what's
in broccoli?" are answered per 100 g, and for one usual piece (an egg, a slice
of rye bread, a can of cola), always saying where the numbers come from
("The numbers are from Livsmedelsverket.").

The numbers come from the **national food table nearest the language** when
it is installed, and from USDA FoodData Central's SR Legacy (public domain,
always there, `data/nutrition.json`) for anything it hasn't got. Each national
table is its own data package with its own licence and licence notes, kept
out of this Apache-2.0 code:

| Package | Table | Licence | Used for |
|---|---|---|---|
| [ovos-teacher-data-food-se](https://github.com/emkay-voice/ovos-teacher-data-food-se) | Livsmedelsverket (Sweden) | CC BY 4.0 | sv, then da, nb |
| [ovos-teacher-data-food-no](https://github.com/emkay-voice/ovos-teacher-data-food-no) | Matvaretabellen (Norway) | open data, credit required | nb/nn, then sv, da |
| [ovos-teacher-data-food-gb](https://github.com/emkay-voice/ovos-teacher-data-food-gb) | CoFID, McCance and Widdowson's (UK) | Open Government Licence v3.0 | en-GB and other English |
| [ovos-teacher-data-food-fr](https://github.com/emkay-voice/ovos-teacher-data-food-fr) | Ciqual 2025, Anses (France) | Licence Ouverte 2.0 | fr, es, ca, gl, eu, it, pt |
| [ovos-teacher-data-food-dk](https://github.com/emkay-voice/ovos-teacher-data-food-dk) | Frida 6.1, DTU (Denmark) | CC BY 4.0 | da, then sv, nb |

The order per language is `food.CHAINS`; American English and Brazilian
Portuguese use USDA. The packages are found through the `ovos.teacher.data` entry point, so
installing one is all it takes:

    pip install ovos-teacher-data-food-se
    pip install ovos-skill-cooking-teacher[food-data]   # all that are released

Every food is one chosen food in its table (its code is kept), so every
number can be traced back. Tables differ, and that is real: USDA's milk and
bread have vitamins and calcium added, Norwegian butter has vitamin D – so
milk is never given as an example of vitamin D.

"What does vitamin C do?" · "Where do you get vitamin D?"
- "What is E330?" · "Ingredients: sugar, E300, E412 and E129" · "What are artificial sweeteners?"
- "Go through the food pyramid" · "Show me the plate" · "What is a balanced meal?"
- "What is the food pyramid?" · "What's the difference between best before and use by?"
- "Lad os lave pandekager sammen" · "Er tomat en frugt?" · "Hvordan hakker man et løg?"

## What it teaches

| Topic | What | From |
|---|---|---|
| **Kitchen safety and hygiene** (`safe_or_not`) | Small situations – wash your hands first, oven gloves, the claw grip, the pan handle turned in, raw chicken, oil on fire, leftovers, thawing, "best before" and "use by" – and why | grade 1 |
| **The food groups** (`food_group`) | Vegetables, fruit, bread and potatoes, meat and fish, milk and cheese, fats and treats – and the foods that fool you: the tomato, the potato, beans, lentils and cheese | grade 1 |
| **A varied meal** (`plate`) | Half vegetables, a quarter bread and potatoes, a quarter meat, fish, eggs or beans: what is missing on the plate? | grade 1 |
| **Measuring** (`measure`) | Tablespoons, teaspoons, millilitres, decilitres and litres – and a recipe made for more or fewer people | grade 3 |
| **What is in the food** (`compare`) | Which has more protein, sugar, fibre, vitamin C, calcium, iron …? With the numbers per 100 g from the nearest national food table (or USDA's) – only clear differences, and treats only for sugar and fat | grade 3 |

Each topic is taught the teacher-core way: *I show you, we do one together,
you practise*, with hints, levels and reviews. The curriculum
(`curriculum/map.yaml`) is our own reading of what children can learn about
food and cooking – inspired by the Danish school subject *madkundskab*, not
copied from any curriculum. The kitchen parts are meant to be done with a
grown-up.

The measures are metric, as in the Nordic kitchen: a tablespoon is 15 ml and
a teaspoon 5 ml.

## The food pyramid and the plate

"Go through the food pyramid" and "show me the plate" are walks through a
drawing, a line at a time: what to eat most of, some of and a little of; half
the plate vegetables, a quarter bread and potatoes, a quarter meat, fish, eggs
or beans – and examples of varied meals. Then "shall we practise it?". The
pyramid and the plate are our own drawings of the general shapes dietary
advice uses, not any one organisation's design.

## What is in the food

"How much protein is in an egg?", "how many calories in a banana?", "what's
in broccoli?" are answered from USDA FoodData Central's SR Legacy (public
domain) – per 100 g, and for one usual piece (an egg of 50 g, a slice of rye
bread, a can of cola), always saying where the numbers come from.
`tools/build_nutrition.py` builds `data/nutrition.json`; each food is one
chosen USDA food, so every number can be traced back. USDA's foods are
American: its rye bread isn't Danish rugbrød, and its milk has vitamin D
added – so milk is never given as an example of vitamin D. Nordic numbers
(Livsmedelsverket, maybe Frida) are #1.

"What does vitamin C do?" and "where do you get iron?" explain the vitamin or
mineral and name the everyday foods with most of it.

## E numbers

Say or type an E number – or a whole ingredient list – and the teacher says
what each one is, in plain words: "E330 is citric acid: the acid from lemons.
It gives a sour taste and keeps food fresh." The names come from Wikidata
(CC0) in every Emkay language (`tools/build_additives.py`, 577 E numbers);
the kind of additive follows the usual grouping by hundreds and is said as
"usually"; about 45 common ones have our own explanation – where they come
from, and that many are found in nature (E300 is vitamin C). The teacher
says that E numbers are approved in the EU and that there are rules for how
much may be used – it doesn't judge them.

## Cooking together

The recipe helper owns the cookbooks – the search, the translated recipes,
"where was I?" – and still answers "recipe for pancakes". The teacher never
reads the cookbooks itself: it asks the recipe helper over the bus, and cooks
the recipe *with* you:

1. Hands washed with soap first, long hair up – and, for a child, a grown-up
   with them for knives, the stove and the oven.
2. Everything found first: the ingredients are read and shown.
3. One step at a time. Say "next" when you're ready, "again" to hear it once
   more, "I need a break" for a break.
4. When a step uses a technique – chopping, dicing, whisking, kneading,
   frying, thickening a sauce … – "Shall I show you how?"
5. A word when there is raw meat, fish or egg: wash your hands after.
6. At the end: what we used today, and cleaning up.

The teacher tells the recipe helper where you are as you go, so a cake in the
oven can wait: say "next step" later, and the recipe helper hands it back.

Who cooks a recipe the recipe helper starts is this teacher's setting
**Recipes**: *offer to cook it together* (the recipe helper reads it and ends
with "…or say 'let's cook it together'"), *just the recipe*, *always
together*, or *together for children*.

### The bus messages

| Message | From → to | Data | Reply (`<name>.response`) |
|---|---|---|---|
| `ovos.recipe.companion.ping` | recipe helper → teacher | `{lang}` | `ovos.recipe.companion.pong` `{skill_id, mode}` – `plain`, `ask` or `together` |
| `ovos.recipe.search` | teacher → recipe helper | `{query, lang}` | `{results: [{source, key, title}]}` |
| `ovos.recipe.get` | teacher → recipe helper | `{source, key, lang}` | `{title, servings, time, ingredients, steps, notice}` |
| `ovos.recipe.current` | teacher → recipe helper | `{}` | `{source, key, lang, step}` or `{}` |
| `ovos.recipe.together` | recipe helper → teacher | `{source, key, lang, step}` | – the teacher takes over from `step` |
| `ovos.recipe.position` | teacher → recipe helper | `{source, key, lang, step, by}` | – kept as "where was I" |

## Answers in the pipeline

Questions asked of the whole assistant are answered through OVOS' common
query, beside Wikipedia – and followed by "shall we practise it?":

- **Kitchen safety and hygiene** – oil on fire (straight away, before
  anything else), rinsing chicken, how hot chicken must be, how cold the
  fridge, thawing, leftovers. Each answer says whose advice it is; where it
  comes from is in `data/facts.yaml`.
- **The food groups** – "is a tomato a fruit?", "which food group is rice in?"
- **Measures** – "how many teaspoons in a tablespoon?", "how many millilitres
  is 2 decilitres?"
- **Words** – the food pyramid, the food groups, dietary advice, protein,
  carbohydrates, fat, fibre, vitamins, energy, washing hands, best before and
  use by.
- **Techniques** – "how do you chop an onion?"

- **What is in the food, vitamins and E numbers** – see above.

A recipe ("how do I make carbonara?") is the recipe helper's.

## The board

While the teacher talks, the screen shows a drawing on the left and what is
said on the right: the plate with the food's group lit up once the answer is
known, two bars to compare (the numbers come once you've answered), spoons
and jugs, people for a recipe made for more, a small picture of each kitchen
situation, the pyramid, and – while cooking together – the step's technique
and how far through the recipe you are.

## Food as knowledge, never as a diet

The teacher is used by children. Energy and calories are taught as knowledge
about food – what gives you strength to play and think – never as goals,
diets or numbers about anyone's body. Asked how to lose weight, it says that
isn't something it helps with, and points to a grown-up, the school nurse or
a doctor. Nothing about what anyone eats is counted or kept.

## Safe and calm

Like every Emkay teacher, it is built on
[ovos-teacher-core](https://github.com/emkay-voice/ovos-teacher-core), and so
it has teacher-core's **safety layer**, which can't be turned off. If someone
tells something serious – someone hurts them, they are afraid at home, they
are being bullied, they want to hurt themselves – in the middle of a lesson
or while cooking, the teacher answers calmly and kindly, never asks about it
and never promises to keep it a secret, points to a grown-up they feel
safe with, gives the country's children's helpline and the
emergency number, and stops. Nothing about it is kept. See
[teacher-core's docs/safety.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/safety.md).
A child who isn't allowed to eat, won't eat or hates their body is proposed
for the safety layer in ovos-teacher-core#40.

A grown-up in the home can turn on **calm mode** per learner in the control panel – short
sentences, the same words each time, the plan said first, more time to answer
– and **"I need a break"** works for everyone. See
[teacher-core's docs/calm.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/calm.md).

## Settings

On the teacher's page in the control panel: the learners and their progress
(also as a PDF, alone or with every other teacher), problems per lesson,
time to think, "write on the screen", "answer questions" – and **Recipes**.

## Without the control panel

The settings are in `~/.config/mycroft/skills/ovos-skill-cooking-teacher.emkay-voice/settings.json`:

| Setting | Default | What it does |
|---|---|---|
| `practice_count` | `6` | Questions or problems per lesson, 3–20 |
| `explain` | `"normal"` | `"normal"`: a level the learner already knows starts with one done together. `"short"`: straight to practice |
| `answer_seconds` | `60` | How long the teacher waits for an answer before asking again, 20–300 seconds |
| `answer_questions` | `true` | Answer questions about the subject when they're asked of the assistant, before Wikipedia and others, and offer to show more |
| `show_board` | `true` | Write on the screen while the teacher talks |
| `demo_pause` | `2` | "Show me all the examples": the pause between them, in seconds |
| `recipes` | `"ask"` | When the [recipe helper](https://github.com/emkay-voice/ovos-skill-recipe-helper) starts a recipe: `"ask"` offers to cook it together, `"plain"` just reads it, `"together"` always cooks it together, `"auto"` does so when the learner is a child |
| `learners_file` | not set | Another file for the learners and their progress than the one all the teachers share |

For example, always cook the recipes together:

```json
{
  "recipes": "together"
}
```

OpenVoiceOS makes the file the first time the skill runs: add your line inside its `{ }` and keep
the rest. Changes work from the next lesson; restart OpenVoiceOS after changing `learners_file`.

## Languages

All 14 Emkay languages: Danish, English, Swedish, Norwegian, German, Dutch,
French, Spanish, Catalan, Galician, Basque, Italian, Portuguese and
Brazilian Portuguese. Danish and English are the originals; the other twelve
are first translations that need a native read-through (see the warning at
the top). The texts are plain OpenVoiceOS files – one `teacher.json` and one
`words.json` per language – so OVOS Localize can take them over.

The recipes come from the recipe helper, which has its cookbooks in all
14 languages. The numbers come from the nearest food table for the language
(see *What is in the food*).

## Category

**Education**

## Tags

#education #cooking #food #recipes #foodsafety #teacher #family

## Questions and ideas

Ask, share an idea or show what you made in [Teachers](https://github.com/orgs/emkay-voice/discussions/categories/teachers) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-cooking-teacher/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
