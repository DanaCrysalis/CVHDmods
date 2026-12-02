# Glyphs `.hodmod` (v9 and later): weapons back, chest removals, index pin, Cubus, real hashes

For your `hodmods/glyphs/` (v8). Everything here needs HoD Tools **after 0.6.1**.

- **Arcus, Ascia and Scutum can come back (`WEAPONS = True`).** Your README says the weapon gate is a code patch only
  the tools' own glyphs can carry. Since the tools stopped shipping your mods, a file with your glyphs' id and uuid
  keeps the powers of the last glyphs the tools built, and that one carried the gate. So yours may carry **exactly the
  same writes**: add `"code-patch"` to `needs` and put [`shanoa-weapon-glyphs.json`](shanoa-weapon-glyphs.json) in
  `groups` as it is (`"groups": [<that object>]`). Each write is matched by its target, expect and value, so change
  nothing in it; any other code write is refused. It replaces `glyphs_v8.py`'s `gate_group()`: that form (other
  target fields) is not the shipped one and would be refused. Checked offline: your v8 manifest with these two additions passes the
  tools' check. The five writes raise dllShanoa's 138 to 163 (0x8A -> 0xA3) in the glyph-shot path; your builder's
  `glyphs_v8.py` gate note describes the same thing.
- **Arcus, Ascia and Scutum stay at 163 or below** (the gate opens 139-163): add `"max_index": 163` to each of their
  `item_slots`. The loader numbers capped items first and never above the cap; an older registry entry above 163
  moves down, with a note. If nothing is free up to 163, the mod can't be on and says so.
- **Lapiste and Pneuma out of the Ch5 and Ch6 gold chests:** add `"remove": [[3, 133], [3, 134]]` to those chests'
  `chest-items` params (style 4; use your own targets and `expect_chests`). A recipe may also be remove-only:
  `{"style": 4, "remove": [...]}`.
- **Cubus:** your README says it needs terrain the behaviour API can't make. It can now: `hod.solid_box(owner, x0, y0,
  x1, y1, ticks)` makes the 16 x 16 cells in a box solid for a time (only empty cells; at most 64 per mod; freed when
  the time runs out, the owner is gone, the mod is off, or the stage starts or ends), `hod.solid_clear(owner [, box])`
  empties them, `hod.cell(x, y)` reads a cell. Lua and WASM. Online, nothing is sent: each machine fills its own
  cells from its own script, and a glyph's cast reaches the other machines as the game's spawn event, so a script
  driven by that cast makes the block on each of them. Spec: `BEHAVIOUR_API_SPEC.md`, "Solid cells"; reference
  `HODMOD_REFERENCE_FOR_AI.md` §10.3.
- **Real result hashes** (overlays with zero hashes list the mod as "potential"): `hodtools check glyphs.hodmod`, then
  `hodtools build-hashes glyphs.hodmod --in-place`, from the tools folder (in a release: `HoD Editor Files\tools\hodtools.exe`
  from a terminal). Run it once per option value that switches overlays (`--option id=value`). The OoE art recipes need
  the ROM taken in the Mod Loader first.
- **Lua check at Add:** the Mod Loader refuses a script with more than 200 locals active in one function, so `dss.lua`
  (Nathan) has little room for new top-level locals.

Reference: `HODMOD_REFERENCE_FOR_AI.md` in HoD Tools' `docs\` (the `chest-items` row, "An item's highest index", the
`hodtools` commands, "Solid cells"). Not tried in the game.
