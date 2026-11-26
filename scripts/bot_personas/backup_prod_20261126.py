"""Prod bot personas BEFORE the personas_v2 update (2026-11-26).
Each digit = which CURRENT pair (personas_v2.CURRENT) the bot at that position had, in prod order (= personas_v2.P order).
To restore: PATCH each bot with CURRENT[int(PAIR_IDX[i])]."""
PAIR_IDX = "012012003343412001141412431211203344214134034330430124100204121004223424303032410324232213"
