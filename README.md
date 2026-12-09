# <img src='icon.png' card_color='#1E2735' width='50' height='50' style='vertical-align:bottom'/> Cooking Teacher

A patient cooking teacher: safe in the kitchen, clean hands and raw meat, the
food groups, measuring – and cooking a recipe together, step by step. Made for
[Emkay](https://emkay.ai), works on any OpenVoiceOS.

It is one of Emkay's teachers, built on
[ovos-teacher-core](https://github.com/emkay-voice/ovos-teacher-core), and it
uses the cookbooks of the
[recipe helper](https://github.com/emkay-voice/ovos-skill-recipe-helper).

[![Build](https://github.com/emkay-voice/ovos-skill-cooking-teacher/actions/workflows/publish.yml/badge.svg)](https://github.com/emkay-voice/ovos-skill-cooking-teacher/actions/workflows/publish.yml)

> **Early alpha.** The kitchen-safety and hygiene texts have not yet been read
> through by people who know food safety and children (#2). Cooking together
> needs a recipe helper that speaks the bus messages below
> (ovos-skill-recipe-helper#12) – until then the teacher says it needs it.

## Examples

- "Teach me cooking" · "Let's practise the food groups" · "Kitchen quiz"
- "Let's make pancakes together" · "Let's cook it together"
- "Is a tomato a fruit?" · "Which food group is rice in?"
- "How many teaspoons are in a tablespoon?" · "How many millilitres is 2 decilitres?"
- "How do you chop an onion?" · "How do you whisk cream?"
- "What do I do if the oil catches fire?" · "Should you rinse raw chicken?"
- "What is the food pyramid?" · "What's the difference between best before and use by?"
- "Lad os lave pandekager sammen" · "Er tomat en frugt?" · "Hvordan hakker man et løg?"

## What it teaches

| Topic | What | From |
|---|---|---|
| **Kitchen safety and hygiene** (`safe_or_not`) | Small situations – wash your hands first, oven gloves, the claw grip, the pan handle turned in, raw chicken, oil on fire, leftovers, thawing, "best before" and "use by" – and why | grade 1 |
| **The food groups** (`food_group`) | Vegetables, fruit, bread and potatoes, meat and fish, milk and cheese, fats and treats – and the foods that fool you: the tomato, the potato, beans, lentils and cheese | grade 1 |
| **Measuring** (`measure`) | Tablespoons, teaspoons, millilitres, decilitres and litres – and a recipe made for more or fewer people | grade 3 |

Each topic is taught the teacher-core way: *I show you, we do one together,
you practise*, with hints, levels and reviews. The curriculum
(`curriculum/map.yaml`) is our own reading of what children can learn about
food and cooking – inspired by the Danish school subject *madkundskab*, not
copied from any curriculum. The kitchen parts are meant to be done with a
grown-up.

The measures are metric, as in the Nordic kitchen: a tablespoon is 15 ml and
a teaspoon 5 ml.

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

A recipe ("how do I make carbonara?") is the recipe helper's. What is *in*
the food – protein, calories – comes with nutrition data (#1).

## Food as knowledge, never as a diet

The teacher is used by children. Energy and calories are taught as knowledge
about food – what gives you strength to play and think – never as goals,
diets or numbers about anyone's body. Asked how to lose weight, it says that
isn't something it helps with, and points to a grown-up, the school nurse or
a doctor. Nothing about what anyone eats is counted or kept.

## Keeping children safe, and calm mode

Like every Emkay teacher, it is built on
[ovos-teacher-core](https://github.com/emkay-voice/ovos-teacher-core), and so
it has teacher-core's **safety layer**, which can't be turned off. If a child
tells something serious – someone hurts them, they are afraid at home, they
are being bullied, they want to hurt themselves – in the middle of a lesson
or while cooking, the teacher answers calmly and kindly, never asks about it
and never promises to keep it a secret, points to a grown-up the child feels
safe with, gives the children's helpline of the child's country and the
emergency number, and stops. Nothing about it is kept. See
[teacher-core's docs/safety.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/safety.md).
A child who isn't allowed to eat, won't eat or hates their body is proposed
for the safety layer in ovos-teacher-core#40.

A parent can turn on **calm mode** per learner in the control panel – short
sentences, the same words each time, the plan said first, more time to answer
– and **"I need a break"** works for every child. See
[teacher-core's docs/calm.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/calm.md).

## Settings

On the teacher's page in the control panel: the learners and their progress
(also as a PDF, alone or with every other teacher), problems per lesson,
time to think, "write on the screen", "answer questions" – and **Recipes**.

## Languages

English and Danish to begin with; the other Emkay languages follow when the
idea has been tried. The texts are plain OpenVoiceOS files – one
`teacher.json` and one `words.json` per language – so OVOS Localize can
translate them.

## Category

**Education**

## Tags

#education #cooking #food #recipes #foodsafety #teacher #kids

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
