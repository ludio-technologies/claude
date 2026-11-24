# Expired — per-carton draw sounds (2026-09-30)

`soundboard.card_<type>` = `https://res.cloudinary.com/liars-club/video/upload/audio/expired/<type>.mp3`

Each sound plays in an emptyAction, without waiting for it to end, just before the drawn carton moves
from the fridge to the "Just drawn" pile. The sound is picked from the cached `cardType`.

All four are Freesound low-quality previews, loudness-normalized (`loudnorm I=-16`).

| type | sound | length |
|---|---|---|
| fresh | "pouring milk1.mp3" by mystudio (573997). Trimmed: 0.33 s of lead-in silence cut, 2.1 s kept, faded out | 2.1 s |
| double | "Cash Register" by kiddpark (201159) | 2.1 s |
| ice | "Ice Faling into Glass SFX.mp3" by dkelly99 (40702) | 2.6 s |
| expired | "yuck.mp3" by dorr1 (338960) | 0.5 s |

Trick-win animations for the sibling games, both LottieFiles free animations hosted as Cloudinary raw JSON:
- Pickle: `animations/pickle/trick_win.json`, from "pickle-time-UNHpec1RTu" (a waving pickle)
- Kryptonite: `animations/kryptonite/trick_win.json`, from "crystal-sims-RBUVSvTItz" (a green crystal, 1.3 MB)
