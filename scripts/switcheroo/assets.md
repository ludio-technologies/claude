# Switcheroo — animations and sound effects (2026-09-30)

## Animations — `https://res.cloudinary.com/liars-club/raw/upload/animations/switcheroo/<alias>.json`

Free LottieFiles animations. Each dotLottie preview (`assets-v2.lottiefiles.com/a/...lottie`, a zip) was
unzipped to its plain Lottie JSON (no embedded images) and uploaded as a Cloudinary raw file with
`invalidate=true`. The Not My Problem precedent hosts animations the same way. Bytes were sha1-checked
against the live URL.

| alias | plays on | LottieFiles page |
|---|---|---|
| skip | the skipped player | /free-animation/no-entry-959yjW5aQf |
| reverse | whoever reversed | /free-animation/reverse-loader-V8qJWmu3H3 |
| draw_two | whoever takes a Draw Two pile | /free-animation/emojis-wow-VA5RBHFxkB |
| draw_four | whoever takes a Wild Draw Four pile | /free-animation/angry-zLWS1PfgMK |
| wild | whoever picked the new color | /free-animation/not-my-animation-FyzYJo0LRZ (paint palette) |
| last_card | a player down to one card | /free-animation/number-one-kCv9nMeMtW (a big red "1"; replaced the siren 2026-09-30) |
| winner | round winner: `winner_fireworks.json`, multi-burst fireworks, 3 s (replaced the library confetti 2026-10-02 - players wanted a bigger celebration) | /free-animation/fireworks-qE3wiVxSIg |

## Sounds — `https://res.cloudinary.com/liars-club/video/upload/audio/switcheroo/<name>.mp3`

Freesound low-quality previews (`cdn.freesound.org/previews/...-lq.mp3`).

| name | Freesound sound | length |
|---|---|---|
| skip | "Bad Beep (Incorrect)" by RICHERlandTV (216090) | 0.6 s |
| reverse | "quick woosh" by florianreichelt (683101) | 2.1 s |
| draw_two | "cartoon-sound-single-boing" by sdroliasnick (731262) | 2.2 s |
| draw_four | "saddertrombones" by NotR (172950) | 3.7 s |
| wild | "Twinkle Chimes" by everythingsounds (621784) | 3.4 s |
| last_card | "missile lock on sound" by Alxy (189327), cut to 3 s with a fade | 3.0 s |
| round_win | "Success Fanfare Trumpets" by FunWithSound (456966); retired 2026-10-02, file kept | 4.5 s |
| round_win_party | "Free Dancehall Air Horn Sound Effect" by neilyhype (557337) over "Audience_Cheer_With_Applause" by unchaz (150958): horn at 0 s, crowd fading out from 3.5 s, loudnorm -16 LUFS | 5.0 s |

## New colour cards (2026-10-12)

`images/zee_games/switcheroo/colour_<pink|teal|orange|purple>.png` (580x750), art supplied by a player via Ankit. Deck set `colours`, 8 per colour (`colour_<c>_a..h`). After a Wild the game puts one on top of the discard pile. Refills and round ends send them back to `colour_pool`.
