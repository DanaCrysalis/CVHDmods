# Patches from HoD Tools for the `.hodmod` versions of these mods

HoD Tools (the editor and Mod Loader for HarmonyRecomp) no longer ships its own copies of Nathan, Glyphs, Shield Rod,
Familiars and the CotM enemies: they are yours. When we find something they need, we send it here instead.

This repository holds the C++ versions, and the Lua/`.hodmod` versions (Nathan v8, Glyphs v8) aren't published yet,
so these are **patch files and notes to apply by hand**, not edits to files in this tree. Nothing here changes a
build. Delete this folder once you've taken what you want.

| Folder | For | What |
|---|---|---|
| [`nathan-whip-fix`](nathan-whip-fix) | host-Lua Nathan (v8+) | A player's bug: since the host Nathan, he swings Simon (8-bit)'s visible, short whip, so there are two whips, a short hit area and misplaced card effects; and `weapon_clip` filters the wrong row |
| [`nathan-pluto-summon`](nathan-pluto-summon) | host-Lua Nathan (v8+) | Your notes: Pluto + Unicorn cancelling native sub-weapon hits, summons hitting the camera's view, and the online whip spin (built, no script change) |
| [`rusty-subweapons`](rusty-subweapons) | a scripted Rusty | Your request 9: the new `cast_fire` event and a worked example of a thrown sub-weapon as a Lua actor, with how to do all four |
| [`glyphs-chests-and-pins`](glyphs-chests-and-pins) | Glyphs `.hodmod` (v10+) | Your requests: removing Lapiste/Pneuma from the Ch5/Ch6 gold chests, keeping Arcus/Ascia/Scutum at index 163 or below, real result hashes |

All of it needs HoD Tools **after 0.6.1** (the next release); on older tools the new keys and calls are refused or do
nothing. **None of it has been tried in the game yet.**

Contributed under this repository's MIT License.
