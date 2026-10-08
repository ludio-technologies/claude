# Smart bots (AI players)

Bots can call an LLM through OpenRouter instead of moving at random. The feature is **opt-in per action**, and existing setups are unaffected. Vendor guide (Cupcake Development): https://docs.google.com/document/d/1xyCtb77annR1VrygIST8nrQ_CrL29em6xYNa5LEQA2M. It exports fine via `/export?format=txt` with curl. A copy was read 2026-09-25.

**Demo setups on staging (ptr):**
- Demo AI Pitfall `4b5ab870-f29d-4019-997c-d3a6a8b25e0b`. It is forked from an OLD pre-refactor Pitfall, so copy only the AI keys and nothing else.
- Demo AI Non Cards Features `86d52c96-6cd3-4818-901a-c7461a0ab7b1` (8 createInput/createVote examples)
- Demo AI Cards Features `e2e31f16-0d34-49b3-bcac-135c2be5224c` (createCardVote, selectCentralWidgetDeck, playCards)

**Lucky Letters, current (2026-10-03, prod `49f678e3`):** smart bots ONLY on the solve createInput, on
`deepseek/deepseek-v4-pro-0813` (Ankit wants a strong model there). The action choice and the letter pick have
`aiBotContext.enabled: false`, so they are plain random bot moves. `gen_lucky_letters.py` has `BOT_SOLVE_ONLY`.
(Before that, all three ran on mimo-v2.6-flash after Ankit dropped the solve image. The trick below was never verified.)
**Mixing a fast and a smart model in one game (Lucky Letters, 2026-10-02, UNVERIFIED):** models are per game, not
per action. Lucky Letters sets `aiBotModel` = mimo-v2.6-flash (letter picks) and `aiBotVisionModel` =
claude-sonnet-5, and gives only the solve createInput an `image` (its category tile), assuming image-bearing
actions go to the vision model. Confirm in a bot test before reusing the trick. The solve goal is a constraint
prompt: category + `_ _ L _ S S _ N G / _ N / ...` (one symbol per letter, / between words) + the uncalled letters.

**Model:** `gameInitOptions.aiBotModel` (text or multimodal) and `aiBotVisionModel` (must be multimodal). Both take OpenRouter ids. Demo Pitfall uses `xiaomi/mimo-v2.6-flash` for both. The two feature demos set neither, so a server default presumably exists.

**Enabling:** put `aiBotContext: {enabled, summary, goal, examples?, metadata?}` in `payload.preset`. Dotted keys (`"aiBotContext.summary"`) work in `computed`/`cached` for dynamic text such as formatString over cached values. Always set `enabled` explicitly.
- Write **facts + decision criterion only**. Don't restate the prompt (it is sent automatically). Don't describe the output format (it is enforced). Do spell out rules that live only in custom validators or preHandlers.
- The bot sees: self (id/name/role/team), the prompt, candidates with ids, visible players (score/role/team), the **last 12 visible history entries**, and the context. It never sees the full cache. A cached value reaches the bot only if the setup puts it into question/notification/aiBotContext.
- **Memory is the author's job:** anything older than 12 history entries (e.g. Pitfall clues already used) must be cached and injected via computed `aiBotContext.summary/goal`.

**Supported actions:** createInput (text/number, `image`), createVote (binary/target_poll/target_point; NOT mix_vote), createCardVote (needs a public face-up `videobox_<playerId>` deck per target, otherwise fallback), selectCentralWidgetDeck (list `decks` explicitly), playCards (hand + playable filters, up to 3 retries using rejection reasons), setMasterClue, teamTurn. On anything else (mixVote, selectRow, setBet, drawing, chat) the key is ignored.

**A Pitfall Guide clue of "signal 1" (or link/hint/idea/clueless) = the AI FAILED, not a bad clue.** It is the engine's fallback after the clue was rejected twice or no answer arrived.
- **FIRST CHECK THE OPENROUTER BALANCE.** On 2026-09-25 a whole afternoon of "signal 1", and later every AI game failing, turned out to be the OpenRouter account at a NEGATIVE balance. That was not the models, the prompts or the timers.
- Pricier models failed first, and cheap mimo-flash turned intermittent. This looked like "only mimo works", but it was billing.
- Ankit refilled the account. Symptoms of low credit: stronger models fail outright while cheap ones fail sometimes.
- Still avoid setMasterClue `examples` as a precaution. The "ocean 2 gets copied into the clue" theory was never confirmed.

**Ankit's prompt feedback (round 1, 2026-09-25), applied in `scripts/ai_bots/`:**
- No em-dashes in anything a bot types. `common.FREE_TEXT_RULE` is auto-appended to every createInput goal.
- BLANK: punctuation is OK, the committed word needn't be capitalised, and the answer must be exactly 4 words (the flash model miscounts).
- Handshake: vary it by thinking of 2 to 4 common answers and picking one at random. Multi-word answers are OK.
- Rhyme Time: bots lagged a round, rhyming with last round's word from history, and made false rhymes. Fix: inject the `prompt` cache ("THIS round's word…") and define a true rhyme.
- Pitfall: the Guide must test the clue against every non-team word (whale vs dodo, "animal" is unsafe). The Clicker stops after N correct, with one extra guess allowed only for a strong match to an earlier clue.

**Model choice (2026-09-25):**
- OpenAI tiers on OpenRouter run luna (cheapest, $0.10/M in) < sol ≈ terra ($2/M) < astra ($10/M). So "luna" is NOT the smart one.
- Rough Pitfall cost per game: sonnet-5 or gpt-6-sol about $1; mimo-v2.6-pro about $0.15.
- Unknown: whether the vendor backend turns on reasoning/effort for reasoning models. Ask the vendor if slow models still answer shallowly.
- Speed stats are not in OpenRouter's public API. Use `/api/v1/models` (price, supported_parameters) and `/models/<id>/endpoints` (uptime).

**2026-09-25 end state (after the credits were refilled):**
- Staging Pitfall runs `anthropic/claude-sonnet-5` for both slots with the round-2 prompts: "purple word (the Pitfall word)", a check against EVERY non-team word (whale/dodo example), and a Clicker that stops after N correct.
- Ankit is testing whether the stronger model plus those prompts plays better.
- Round 3 (Ankit's feedback on Sonnet):
  - Illegal clues: "drumroll" with roll on the grid, and "country-flag-symbol" with flag.
  - Shallow risk checks: "chemical 1" with compound and silicon both on the grid; "country 1" with flag and new zealand.
  - Fix: `CLUE_RULES` (the game's `strings.clueRules` plus the hyphen rule: only real common hyphenated words like tight-lipped) and an explicit 4-step Guide process (brainstorm 3-4 candidates, drop illegal ones, test each against every non-team word, pick the safest).
- Round 4 (after "couch potato" with couch on the grid):
  - Guide clues must be ONE word, with no hyphens or spaces at all.
  - Neither Guides nor Clickers are pointed at earlier clues in the history. Clickers could misattribute which team gave which clue. The Clicker now plays only the current clue: stop after N correct, or when the best match is loose.
  - The Guide is no longer told to avoid repeating clues. Ankit's devs will expose past clues + numbers; inject those instead of relying on history.
  - Round 5: the rules now apply to each word inside multi-word grid entries, after the Guide gave "square" with red square on the grid.
  - Sonnet-class alternatives (2026-09-25): gpt-6-sol, grok-4.7, glm-5.3-prime, kimi-k3, gemini-3.1-pro-preview. Opus-5.5 is a tier up. glm-5.3-prime lacks structured_outputs.
  - Pitfall was A/B tested on `deepseek/deepseek-v4-pro-0813` and Ankit reverted it. Pitfall runs `anthropic/claude-sonnet-5` in both slots.
- Party games moved to `deepseek/deepseek-v4-pro-0813`, with vision on `xiaomi/mimo-v2.6-pro` because DeepSeek is text-only. Risk: short AI timers (Handshake/Rhyme 30s, Wisecrack vote 20s, Galaxy prediction 20s, several 30s votes) may be too tight for a reasoning model.
- The mimo-pro, DeepSeek-pro, Luna and 10-min-timer "tests" that day are all invalid; they ran with no credit.

**The vendor's OpenRouter request DISABLES reasoning** (Ankit, 2026-09-25). Models whose OpenRouter entry has `reasoning.mandatory: true` can't be served and always fall back ("signal 1").
- Check `/api/v1/models` → `reasoning.mandatory` before proposing a model.
- Mandatory, so unusable: claude-opus-5.5, gpt-6-astra, grok-4.7, gemini-3.8-flash, gemini-3.1-pro-preview, glm-5.3-prime.
- Usable: claude-sonnet-5, claude-opus-5, gpt-6-sol/-pro, gpt-5.6-terra, kimi-k3, deepseek-v4-pro, mimo.
- Consequence: bots answer without extended thinking, so the prompt has to do the reasoning scaffolding. Ask the vendor about enabling reasoning with a low effort.

**Pitfall model (2026-09-25): settled on `anthropic/claude-sonnet-5`.** Ankit is happy with it.
- Opus 5.5 failed because it needs reasoning, which the request disables.
- `openai/gpt-6-sol` returned an opaque "provider returned an error"; Ankit is investigating.
- Reasoning models become an option if the vendor enables reasoning.

**Knockout AI (2026-09-25)**, `scripts/ai_bots/build_knockout_ai.py` → staging Knockout `990f63ea` (prod `3f7e7246`). Model is now `xiaomi/mimo-v2.6-flash` in both slots.
- Sonnet's letter guesses failed with "OpenRouter returned an empty response (finish=length, reasoningLength≈1000-1500)". So reasoning ISN'T fully off: the vendor's max-token cap lets thinking eat the whole output allowance.
- Fix: a non-thinking model plus short prompts. Discard and guess now end with `DECIDE_FAST` ("Decide quickly: do not list options or explain"). The guess goal is a frequency heuristic (e, a, r, i, o, t, n, s, l, c) plus obvious pattern fits.
- The vendor-side fix is to raise max tokens and/or set reasoning effort to low.
- DeepSeek-pro was briefly tried in between.
- 3 playCards decisions:
  - `.gameLoop[11]` discard (45s).
  - `.gameLoop[14]` play the word (240s). `checkIfValid` means the AI gets 3 tries using rejection reasons.
  - `.gameLoop[19][4]` guess a letter or play a colour card (50s).
- The board has no names. Words sit in decks `d<row>_2..9`, right-aligned, and rows follow cached `players`. The guess prompt injects the players, `playerToColor`, `wordLengths` (letters still hidden) and `knockedOut` via `listByDictionary`/`listToString`. The goal is `ifElse(knockoutMode, …)`.
- Validator gotcha: `d<i>_2` is flagged as an HTML `<i>` tag, so write `dN_2`.
- Knockouts were banned briefly, then RE-ALLOWED (Ankit, 2026-09-25, happy with flash + short prompts). The bar is high: only when the word is almost fully revealed and every hidden letter is certain.
- The guess hand is pre-narrowed by the game to letters that could still be hidden in the relevant words (all letters at the start; during a Knockout, only the target's). The prompt says to treat the hand as the list of possible letters.
- **Brawl only (Ankit, 2026-09-25):** Classic mode was removed on staging via `brawl_only()` in the Knockout builder. This is a GAME change, not AI; prod still has Classic until Ankit promotes it.
  - Prod's mode flag is cached `reset` (true = Brawl). The build hard-wires it and deletes the host mode vote, "Announce round", "Advance round", the `round` counter and the mode strings.
  - Discard `minCards` becomes 0; Brawl never left round 1 anyway.
  - Win = `NOT playAgain`.
  - The tutorial strings and the setup `rules` (the rulebook, PATCHed separately) say no "3 rounds" or "discard at least 3".
  - It runs AFTER the AI step, because the AI paths are prod positions and deleting steps shifts them.
- **Crash rule: never name-look-up an id that may have left the game.** getPlayerName(s)ById on a departed or placeholder id gives "undefined name". Cached lists (knockedOut, primeRhymer…) are not cleaned on leave; `players` IS refreshed.
  - Guard pattern: look up `L minus (L minus players)`, via listsSubtract.
  - Applied 2026-09-25, pushed to prod: Knockout's knocked-out names and Knockout target, and Rhyme Time's Prime Rhymer.
  - My earlier "human timing out on the word step" worry was WRONG: every player is appended to remainingPlayers and gets a wordLengths entry, 0 if no word.
- Prod backups live in `scripts/ai_bots/prod_backups/`: `<game>.pre_ai.json` (before smart bots) and `<game>.before_<UTC>.json` per push. promote_prod never overwrites. The first rhyme/knockout re-push overwrote their pre-AI backups; they were restored from scratch pulls, and the Rhyme one is raw only.
- **Engine gotcha: `ifElse` evaluates BOTH branches.** `getPlayerNameById(knockoutPlayer)` in the unused branch crashed the game with "undefined name", because knockoutPlayer is "NONE" outside a Knockout. Fixed by feeding the lookup `ifElse(knockoutMode, knockoutPlayer, currentPlayer)`. Any lookup inside a branch must be safe for the other state too.
- Deck `is_it_a_word` is identical on ptr and prod.

**2026-batch games (2026-09-27, staging only).** Wired in each game's OWN generator (not scripts/ai_bots/, which pulls prod), on deepseek-v4-pro-0813 / mimo-v2.6-pro.
- Definitely: the bluff createInput (invent a plausible fake; never recall the real answer) and the multi-actor selectCentralWidgetDeck vote (judge plausibility, skip your own fake). The bot sees each deck's top-card text, so there's no injection.
- Ballpark: Fermi createInput only ("random positive whole number, don't recall the value", per Ankit).
- Turing Test: the write-example createInput, role-branched in the goal (Human = at the code; Android = 2 to 4 away but sincere; "can't tell → vague"). Every writer is told the code.

**Fallbacks:** createInput submits `defaultValue` (so make it meaningful), votes are random, selectCentralWidgetDeck uses `defaultSelect`, setMasterClue uses generic "signal/link/hint…" with 1, teamTurn picks a random word.

**Timing:** the AI budget is `duration` minus about 5s (the default is 25s if there is no duration). Keep AI actions long, and longer still for images. Bots answer instantly, with no fake delay.

**Other rules:**
- Images must be public raster https (PNG/JPEG/WebP). SVGs are skipped.
- With `scope:"team"`, AI answers only if the whole team is bots.
- For Pitfall roles: only the first bot holding the active role acts, and never if a human holds it.

**SHIPPED TO PRODUCTION 2026-09-25 (Ankit's call):** all 11 games (9 party games, Pitfall, Knockout) via `scripts/ai_bots/promote_prod.py --push`.
- The script rebuilds from prod, refuses a game whose build ≠ staging, backs up prod to `scripts/ai_bots/prod_backups/<game>.json`, PATCHes raw (+ Knockout rules), and verifies the read-back.
- Models in prod: party games on deepseek-v4-pro-0813 (vision mimo-v2.6-pro; Ankit chose this over my mimo-flash suggestion), Pitfall on claude-sonnet-5, Knockout on mimo-v2.6-flash.
- Knockout's Brawl-only change is live in prod too.
- Builders are idempotent on the new prod: Knockout finds its decisions by step NAME, and brawl_only/brawl_rules no-op when already applied.

**Builds live in `scripts/ai_bots/`** (2026-09-25). Each one pulls PROD, layers only the AI fields on top, checks validator parity against prod, and `--deploy` PATCHes the same-named STAGING setup. Every staging setup is backed up once to `scripts/ai_bots/staging_backups/<game>.json` before its first overwrite. The party-game model is `common.py` MODEL (`xiaomi/mimo-v2.6-flash`); Pitfall has its own `PITFALL_MODEL`. Diagnostic: fallback submits `defaultValue`, and in BLANK that is the bare committed word.
- `build_pitfall_ai.py` → staging Pitfall `62cc055f` (2× setMasterClue, 2× teamTurn).
- `build_party_ai.py` covers 9 typed party games: BLANK in 4 Words, Handshake, Rhyme Time, Galaxy Brain, ROLF, Wisecrack, Groupthink, Clowns Applaud Insanity, Climb the Ladder.
  - Actions are addressed by path, with the key asserted.
  - Host-only, click-to-continue and play-again steps are left alone.
  - The Score was dropped: it is spoken storytelling.
- Tricks used to give bots private info:
  - BLANK reuses the input's own `defaultValue` expression, which is the committed word.
  - Rhyme Time injects `primeRhymer`'s name.
  - ROLF injects `judgeCard.startLetters/restrictedWords`, because a hidden validator enforces them.
  - Wisecrack's vote question lacks the prompt, so `currentPrompt` is injected.
  - Climb the Ladder: the secret number IS the role name, which the bot always sees.
- Open risk: Wisecrack gives players not in `allConnectedUsers` a 1s input and skips their vote. If bots don't count as connected, AI can't act there.
- Deck drift ptr vs prod: rolf (2 typo fixes) and clowns_applaud_insanity (prod "black" set is 54, staging 63). Not synced.
- Clue memory is NOT wired in. There is no documented way to read back what `setMasterClue` submitted, so the bot relies on the 12-entry history. Asked-for: ask the devs what the result shape is.
- 2026-09-25 survey: I listed prod games worth smart bots for Ankit. Excluded: social-deduction, drawing and spoken-clue games. Nexus (`createPuzzgrid`), Jackpot Genius (`wawBetting`) and Quantum Pitfall (`createOneWordClue`) use unsupported custom widgets.

Related: `Workflow.md`, `Things to remember.md`
