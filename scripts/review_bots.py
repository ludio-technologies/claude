"""Smart-bot contexts for the free-text inputs of the 2026-batch games (Ankit, 2026-09-27).

review_patterns.bots() attaches these as aiBotContext on every text createInput in the named
action group. Write facts + the decision criterion; the prompt itself is sent automatically.
Memory note: ludio-ai-smart-bots.
"""
MODEL = "deepseek/deepseek-v4-pro-0813"
VISION_MODEL = "xiaomi/mimo-v2.6-pro"
NO_DASH = " Do not use em-dashes."

_PASSWORD_RULES = ("One Word is the TV game Password: on each turn a clue-giver sees the secret password and gives "
                   "ONE word so their teammate says it; the fewer clues needed, the more points.")
_MELD_RULES = ("Mind Meld is a word-clue team game: the clue-givers see a secret word and give short clues (each "
               "clue has a word limit) so their guesser says it. A clue may never contain the word or any part of "
               "it, and hyphenated words count as separate words.")
_FEUD_RULES = ("Crowd Pleaser is Family Feud: a panel of people was asked a question and their most common answers "
               "are hidden on the board, ranked by how many people gave each. You score by matching a hidden answer.")
_PALETTE_GRID = ("The board is 96 colour swatches labelled row letter + column number. Columns 1 to 12 go round the "
                 "colour wheel: 1 red, 2 orange, 3 yellow, 4 yellow-green, 5 green, 6 sea green, 7 cyan, 8 sky blue, "
                 "9 blue, 10 violet, 11 magenta, 12 pink-red. Rows go from A (very pale pastel) through D and E "
                 "(mid, vivid) to H (very deep and dark).")

BOTS = {
    "who_said_that": {
        "Write answers": (
            "Who Said What? is like The Game of Things: everyone anonymously answers the same prompt, the answers "
            "go on the board, and players take turns guessing who wrote which. Answers that stay untraced do well.",
            "Write one short, funny answer to the prompt (under about 10 words) that any player at the table could "
            "plausibly have written, so it is hard to trace back to you." + NO_DASH),
    },
    "one_word": {
        "Clue": (_PASSWORD_RULES,
                 "Type exactly one real word that points as directly as possible to the password. Never the password, "
                 "any part of it, or a form of it (no plurals, no shared roots)." + NO_DASH),
        "Show clue and guess": (_PASSWORD_RULES,
                                "Type ONE word: the word the clue most likely points to. No spaces or punctuation."),
        # the Lightning Round is spoken clues + card clicks (Fishbowl), so it has no text inputs
    },
    "my_favourite_things": {
        "Write favorites": (   # group names are American-spelled before bots are attached
            "My Favourite Things: each player lists their top five favourites in a category, in order, plus one "
            "they cannot stand; those lists become cards that other players then play.",
            "Answer with ONE short, specific item (1 to 4 words) that a real person might genuinely pick for this "
            "category and rank. Never repeat an item you already wrote this round (see the history). When asked "
            "for the one you cannot stand, pick a common dislike in the category." + NO_DASH),
    },
    "palette": {
        "Cue 1": (
            "Palette is Hues and Cues: you are the cue-giver and only you know the secret colour. " + _PALETTE_GRID +
            " The guessers place markers near the colour your cues suggest; close guesses score for them and you.",
            "Work out the colour from its label (column = hue, row = how light or deep), then type ONE word naming "
            "a thing famous for exactly that colour, like tangerine, avocado or denim. No colour names, no light or "
            "dark, no coordinates." + NO_DASH),
        "Cue 2": (
            "Palette is Hues and Cues: you are the cue-giver and only you know the secret colour. " + _PALETTE_GRID +
            " This is your second cue, given after seeing the first guesses.",
            "Type exactly TWO words that pin down the exact shade more precisely than your first cue, like ripe "
            "mango or faded jeans. No colour names, no light or dark, no coordinates." + NO_DASH),
    },
    "airlock": {
        "Run the test": (
            "Airlock: the crew hunts a hidden alien. Each test, the chosen crew members answer a prompt; humans all "
            "get the same prompt, while an alien secretly gets a slightly different one. Then everyone discusses "
            "whose answer looks off and may eject someone.",
            "Answer your prompt with a short, specific answer (a few words). If your role is Alien, your prompt may "
            "differ from the humans' one: answer it, but keep the answer general enough that it could also fit a "
            "slightly different prompt, so you do not stand out." + NO_DASH),
    },
    "crowd_pleaser": {
        g: (_FEUD_RULES,
            "Type ONE short answer (1 to 3 words): the obvious answer the most people in a survey would give, not "
            "a clever one. Never repeat an answer already on the board (listed in the question)." + NO_DASH)
        for g in ("Face-off input", "Answer", "Steal", "Fast Money question")
    },
    "mind_meld": {
        "Clue": (_MELD_RULES,
                 "Give a clue within the word limit stated in the question that points your guesser straight at the "
                 "word, building on the clues so far. Never use the word or any part of it." + NO_DASH),
        "Guess": (_MELD_RULES, "Type ONE word: your best guess at the secret word from the clues."),
        "Steal guess": (_MELD_RULES, "Type ONE word: your best guess at the secret word from the clues."),
    },
    "merch": {
        "Write slogans": (
            "Merch: everyone writes three short slogans; they are printed on T-shirts next to other players' "
            "drawings, and the table votes the best shirt through a bracket.",
            "Write one short, funny, printable T-shirt slogan (2 to 8 words). Use the suggested start if it helps. "
            "Family-friendly, and different from your other slogans this round." + NO_DASH),
    },
    "letterbox": {
        "Guess": (
            "Letterbox is Wordle: guess a hidden five-letter word in six tries; each guess is coloured on the board.",
            "Type one common five-letter English word with five different letters. Output only the word."),
    },
    "lucky_letters": {
        # all of Lucky Letters' bot context lives in gen_lucky_letters.py: the letter pick and the solve
        # (with a computed constraint goal); the spin / vowel / solve choice is deliberately random
    },
}
