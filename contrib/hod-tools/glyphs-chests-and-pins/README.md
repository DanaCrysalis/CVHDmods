# Glyphs `.hodmod` (v10 and later): chest removals, index pin, real hashes

Your requests, now in HoD Tools after 0.6.1. Changes for your Glyphs `.hodmod`:

- **Lapiste and Pneuma out of the Ch5 and Ch6 gold chests:** add `"remove": [[3, 133], [3, 134]]` to the existing
  `chest-items` params for those chests (style 4, `data/stage/stage05_*_set*.dat` / `stage06_*`; use your own
  targets and `expect_chests`). A recipe may also be remove-only: `{"style": 4, "remove": [...]}`.
- **Arcus, Ascia and Scutum stay at 163 or below** (Shanoa's weapon gate opens 139-163): add `"max_index": 163` to
  each of their `item_slots`. The loader numbers capped items first and never above the cap; an older registry entry
  above 163 moves down, with a note. If nothing is free up to 163, the mod can't be on and says so.
- **Real result hashes** (your 20 new overlays carry zeros, so the mod lists as "potential"): run
  `hodtools check glyphs.hodmod`, then `hodtools build-hashes glyphs.hodmod --in-place`, from the tools folder (in a
  release: `HoD Editor Files\tools\hodtools.exe` from a terminal). Run it once per option value that switches
  overlays (`--option id=value`). The OoE art recipes need the ROM taken in the Mod Loader first.
- **Lua check at Add:** the Mod Loader now refuses a script with more than 200 locals active in one function, so
  `dss.lua` (Nathan) has little room for new top-level locals.

Reference: `HODMOD_REFERENCE_FOR_AI.md` in HoD Tools' `docs\` (the `chest-items` row, "An item's highest index",
the `hodtools` commands). Not tried in the game.
