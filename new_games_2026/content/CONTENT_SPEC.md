# Content banks — spec

Each bank is one JSON file at `new_games_2026/content/<slug>.json`, reviewable by Ankit before it ships. Voice: playful, adult-but-clean unless noted, US/UK-neutral, no brand-bashing, no real private people, no politics/religion. Nothing copied from the original games' cards. Every item must be usable on a video call by strangers.

```json
{ "slug": "…", "version": 1, "notes": "how the bank is used + any tagging rules", "items": [ … ] }
```

| slug | shape of each item | target count |
|---|---|---|
| party_crasher | `{"name": "Kids' birthday party", "roles": ["clown", "exhausted parent", "sugar-high kid", "magician", "the birthday kid", "grandma", "neighbour who wasn't invited"]}` — 7 roles, all plausible attendees, no role gives the party away by itself | 40 parties |
| ballpark | `{"label": "Post boxes in the UK", "value": 115000, "unit": "count", "source": "https://…", "asof": "2023"}` — units: `count`, `per_year`, `km`, `m`, `kg`, `usd`, `years`, `percent`, `people`; only pair within a unit; prefer 2020s figures; source must be a real page you fetched | 300 items, ≥ 25 per unit |
| who_said_that | `{"prompt": "Things you shouldn't say at a funeral", "spice": 1}` — every prompt starts with "Things…"; spice 1 (anyone) / 2 (cheeky) | 200 prompts, ≤ 30% spice 2 |
| one_word | `{"word": "umbrella", "level": "easy"}` — common single English nouns/verbs/adjectives; easy = everyday concrete, medium = abstract or compound, hard = rare but known | 450 words (200/150/100) |
| hot_streak | `{"question": "Out of 100 people, how many say they've cried at work?", "answer": 58, "source": "https://…"}` — 0–100 answers only; surveys, percentages, "out of 100" framings; include both survey-style and fact-style | 150 questions |
| my_favourite_things | `{"category": "pizza toppings", "hint": "the ones you'd actually order"}` — categories where 5 favourites + 1 hated are easy for anyone; avoid anything needing expertise | 150 categories |
| stitch_up | `{"prompt": "a rockstar octopus"}` — a creature/character with a clear head-torso-legs body; 2–5 words | 150 prompts |

Write items, not lists of ideas. Vary them. Check for duplicates and near-duplicates before saving.

## Wave 2 banks

| slug | shape of each item | target count |
|---|---|---|
| definitely | `{"category": "Words" \| "People" \| "Initials" \| "Movies" \| "Laws", "prompt": "Callipygian", "answer": "Having shapely buttocks"}` — real, verifiable, obscure enough that nobody knows it, answer ≤ 12 words in the same register a bluffer would use | 200 (≈ 60 Words, 40 People, 30 Initials, 40 Movies, 30 Laws) |
| turing_test | `{"prompt": "Life events", "low": "not memorable", "high": "unforgettable"}` — a 1–10 scale anyone can place a personal example on; the example must be sayable in a few words | 150 |
| crowd_pleaser | `{"question": "Name something people lose at the beach", "answers": [{"text": "Sunglasses", "count": 34}, …]}` — 4–8 answers, counts descending, sum ≤ 100, plausible "our panel's top answers" (NOT presented as a real survey); include 30 short "fast money" style questions flagged `"fast": true` | 120 boards + 30 fast |
| airlock | `{"type": "draw" \| "write" \| "choice", "human": "Draw a cat", "alien": "Draw a fox", "options": ["…4 options, only for choice…"]}` — the alien variant must be close enough to be defensible but different enough to be noticed on inspection | 150 (60 draw, 60 write, 30 choice) |
| merch | `{"prompt": "a very tired sun"}` — optional drawing nudges; and a separate top-level list `"slogan_seeds"` of 40 fill-in slogan starters ("I survived ___") | 100 prompts + 40 seeds |

## Wave 3 banks

| slug | shape of each item | target count |
|---|---|---|
| hot_take | `{"question": "You must fight one animal the size of a duck or…"}` — outlandish, debatable, answerable aloud in 60 s; plus a separate top-level list `"awards"` of `{"title": "Bold Move", "points": 3}` (points 1–6, funny award names, ~45 unique, varied) | 150 questions + 45 awards |
| same_prompt | `{"prompt": "Draw your go-to comfort food"}` — every player can draw a personal answer in 75 s; personal-but-safe (no politics/religion/body) | 150 |
| letterbox | `{"word": "crane"}` — common 5-letter English words, lowercase, no proper nouns, no plurals ending in s unless the word is standalone (e.g. "glass" ok), no offensive words; mix of easy and medium | 600 |
| main_event | `{"title": "Falling Asleep in Meetings"}` — completes "The Champion of ___"; drawable, funny, 2–5 words | 150 |

## Wave 4 banks

| slug | shape of each item | target count |
|---|---|---|
| cold_case | top-level lists: `"evidence"` (`{"text": "Umbrella"}` — concrete objects/clues a culprit might leave, 1–2 words), `"methods"` (`{"text": "Poison"}` — ways it was done, 1–2 words, non-graphic), `"scenes"` (`{"title": "Cause of death", "options": ["Suffocation","Poison","Blade","Fall","Illness","Accident"]}` — exactly 6 options each; include the two mandatory tiles "Cause of death" and "Location", plus ~30 others: time, weather, victim's build, victim's job, motive, sound heard, smell, item missing, relationship…) | 200 evidence, 90 methods, 32 scenes |
| lucky_letters | `{"category": "Phrase", "phrase": "BETTER LATE THAN NEVER"}` — uppercase A–Z and spaces only, 1–4 words, ≤ 26 letters; categories from a small fixed set (Phrase, Thing, Place, Person, Food & Drink, Living Thing, Event, Occupation, Title, Around the House) | 300 |
| going_once | top-level lists: `"prompts"` (`{"prompt": "the Mona Lisa from memory"}` — art-auction-flavoured drawing prompts) and `"tips"` (`{"template": "This lot is by ($artist)", "kind": "artist"}` / `{"template": "The true value is ($value) coins", "kind": "value"}` / `{"template": "This is the most valuable lot of the round", "kind": "rank"}` — 30 tip templates, kinds artist/value/rank) | 150 prompts + 30 tips |
