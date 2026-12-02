# .hodmod versions (HoD Tools Mod Loader)

Since 2026-11-25 the mods are released as `.hodmod` files for the **HoD Tools Mod Loader** instead of a patched exe. The HoD Tools developer ported Nathan, the familiars, the Shield Rod and the glyphs (Refectio and Arma Custos) from this repository's native sections; since tools 0.6.0 they run as Lua `behaviour` scripts inside the tools' proxy, with no native code of their own. The tools ship these four as built-in mods. The folders here are **updates of those built-ins**, made with the Mod Loader's rules: same uuid and id, a higher version, every shipped uuid kept, and no built-in-only power the shipped version lacks.

Since HoD Tools 0.6.1 an update is installed with the Mod Loader's **Add**, like any mod. It is stored in the loader's own data and survives tools updates until the tools ship the same or a newer version.

| Folder | Mod | Version | Changes over the shipped version |
| --- | --- | --- | --- |
| [`nathan/`](nathan) | Nathan Graves (host character, DSS) | 9 | v9 (from HoD Tools, needs tools after 0.6.1): his own invisible whip `p_wpf0`-`2` instead of Simon's (one whip, his reach, the pairs' whip shapes), Pluto + Unicorn cancels his sub-weapons' hits too. v8: bug-note fixes: pierce once, Black Dog, spin damage scaling, Pluto + Unicorn, summons that Card Swap or an attack can no longer end, Mars + Griffin charge per slash, Mars + Thunderbird art per press, Mars hit boxes from the effect frame, Saturn targets need line of sight, Manticore attacks behind and lunges, lunges stop at terrain, air whip landing returns to idle |
| [`glyphs/`](glyphs) | Shanoa's glyphs | 8 | Arma Custos halved; the OoE ROM is now required (Refectio's drawn stand-in art removed); adds the spell Umbra (OoE art 1:1 from the player's ROM, Chapter 5 gold chest). Arcus, Ascia and Scutum are written but left out (`WEAPONS = False`): Shanoa's weapon gate is a code patch, which only the tools' own glyphs can carry. Cubus needs terrain the behaviour API cannot make |
| [`familiars/`](familiars) | Alucard's familiars | 9 | Ghost: −25 % damage; heal cap 1 → 2 HP |
| [`shield-rod/`](shield-rod) | Alucard's Shield Rod | 7 | the shipped version, kept as the working copy for the next update |

Untested in game as `.hodmod` files: they pass this folder's checker (`tools/hodmod_dropin.py check`); the Mod Loader is the final judge. Still open for Nathan: online spin (needs a two-player test), summon area size, a DSS power-row rework, a Charm crash, the Defensive Gear card icon, and a Card Swap equipment item (that needs the tools developer).

Each folder is the unpacked mod: `hodmod.json` (manifest) and `files/` (Lua behaviour scripts, settings, small hand-made art). Like the rest of the repository it holds **no game assets**: art and data are built by the Mod Loader on the player's machine from their own HoD files and ROMs (`resources` recipes).

Credit: the mods are Dana's; the Lua ports and the Mod Loader are by the HoD Tools developer ([Castlevania-Harmony-of-Despair-Tools](https://github.com/diabloterrorgf/Castlevania-Harmony-of-Despair-Tools)).

## Tools (`tools/`)

Standalone Python, run with `python -I`. They find the game through `HOD_LOADER_GAME_DIR`, or `"loader_game_dir"` / `"game_dir"` in the repo's `hodmods.local.json`, or the repo's parent folder.

```
python -I hodmods/tools/hodmod_dropin.py base <id>     # unpack the tools' shipped mod into hodmods/_shipped (pristine copy)
python -I hodmods/tools/hodmod_dropin.py pack <id>     # check hodmods/<id>/ against the update rules, write hodmods/out/<id>.hodmod
python -I hodmods/tools/hodmod_dropin.py check <file>  # check any .hodmod with the same rules
python -I hodmods/tools/nathan_v8.py                   # rebuild the Nathan v8 working copy from the shipped v7 (for HoD Tools 0.6.1)
python -I hodmods/tools/nathan_v9.py                   # rebuild the Nathan v9 working copy (v8, then the whip fix)
python -I hodmods/tools/glyphs_v8.py                   # the same for the glyphs (glyphs_v8/ holds Umbra's Lua)
python -I hodmods/tools/familiars_v9.py                # the same for the familiars
```

The `*_v*.py` builders edit the shipped text with exact, single replacements (`replace_once`), so they refuse to run if the shipped version changes, rather than guess. `_shipped/` and `out/` are not committed.

`tools/familiar_save_remap.py <savedata.dat> <backup folder>` moves Alucard's familiar cards in a save from the numbers the native familiars used (souls 111-115) to the Mod Loader's (119-123), with a backup first. A save that came from the native builds needs it once.

The checks in `hodmod_dropin.py` re-implement the tools' reference (HODMOD_REFERENCE_FOR_AI.md, 0.6.1): the tools ship no Python source, so the loader's own parser cannot run here.
