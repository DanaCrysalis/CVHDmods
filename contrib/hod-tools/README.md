# Notes from HoD Tools for the `.hodmod` versions of these mods

HoD Tools (the editor and Mod Loader for HarmonyRecomp) no longer ships its own copies of Nathan, Glyphs, Shield Rod,
Familiars and the CotM enemies: they are yours. When we find something they need, we send it here.

**Nathan's whip fix is now a real change, not a note:** `hodmods/nathan/` is version 9, built by the new
`hodmods/tools/nathan_v9.py` (your v8 changes, then ours; `nathan_v8.py` only gained a `change()` function that
`nathan_v9.py` reuses). See that builder's docstring for every edit. `python -I hodmods/tools/nathan_v9.py --work`
applies only the v9 changes to a v8 working copy. **v9 needs HoD Tools after 0.6.1:** 0.6.1 refuses the whip row's
new `sprites` key, so keep v8 for 0.6.1 players and release v9 with the next tools release.

The folders below are notes for the rest. Delete this folder once you've taken what you want.

| Folder | For | What |
|---|---|---|
| [`nathan-pluto-summon`](nathan-pluto-summon) | Nathan (v9+) | The summon area (`hod.camera()`), the online whip spin (built, no script change) and Card Swap as an item. Pluto + Unicorn's sub-weapons are now in v9 |
| [`rusty-subweapons`](rusty-subweapons) | a `.hodmod` Rusty | Your request 9: the new `cast_fire` event and a worked example of a thrown sub-weapon as a Lua actor, and the three things `mods/rusty/README.md` lists as missing, now in the tools |
| [`glyphs-chests-and-pins`](glyphs-chests-and-pins) | Glyphs `.hodmod` (v9+) | Removing Lapiste/Pneuma from the Ch5/Ch6 gold chests, Arcus/Ascia/Scutum back (the weapon gate), keeping them at index 163 or below, Cubus' terrain, real hashes |
| [`tools-0.7.0`](tools-0.7.0) | `hodmod_dropin.py`, the builders | 0.7.0 ships none of your mods: what that does to the checker and builders, and what 0.7.0 checks instead |

All of it needs HoD Tools **0.7.0-SUPERALPHA or later** (out 2026-12-03); on 0.6.1 the new keys and calls are refused or do
nothing. **None of it has been tried in the game yet.**

Contributed under this repository's MIT License.
