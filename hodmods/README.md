# .hodmod versions (HoD Tools Mod Loader)

Since 2026-11-25 the mods are released as `.hodmod` files for the **HoD Tools Mod Loader** instead of a patched exe. The HoD Tools developer ported Nathan, the familiars, the Shield Rod and the glyphs (Refectio and Arma Custos) from this repository's native sections; since tools 0.6.0 they run as Lua `behaviour` scripts inside the tools' proxy, with no native code of their own. The tools ship these four as built-in mods. The folders here are **updates of those built-ins**, made with the Mod Loader's rules: same uuid and id, a higher version, every shipped uuid kept, and no built-in-only power the shipped version lacks.

Since HoD Tools 0.6.1 an update is installed with the Mod Loader's **Add**, like any mod. It is stored in the loader's own data and survives tools updates until the tools ship the same or a newer version.

| Folder | Mod | Version | Changes over the shipped version |
| --- | --- | --- | --- |
| [`nathan/`](nathan) | Nathan Graves (host character, DSS) | 11 | v11: Pluto + Serpent works: each sub-weapon he throws (the game's `cast` event; the old trigger tested button 0x10, the Simon host's sub-weapon button is 0x80) brings the game's own second one of any sub-weapon he can equip, Cross and the retro ones included (`hod.cast_skill`, `dss.json` `pluto_serpent_delay` 0.45 s later; not seen by partners online); Pluto + Unicorn also cancels hits whose source is his body or a shot he owns when the tools give no `by` (tried in the game: whip, sub-weapons, Tackle, slide and dive kick deal no damage); the menus before a stage read his loadout from the save (`hod.saved_equip`, tools 0.8.0); the equipment list headers read "Action Card" (RB) and "Attribute Card" (Enchanted) (`menu_labels`, needs tools 0.8.0; older proxies keep the game's headers); the Attribute cards' pair descriptions follow an Action card changed in the equip menu (the `equip` event's item, not the slot read back); hit boxes fitted to the drawn whip (Mercury's too; up to 8 a frame along the lash, carried as box-only `p_wpf0`-`2` under their own names) and to Mars's weapon art (`nathan_hitboxes.py`); the DSS layers, Mars weapons and their boxes drawn at his body's origin (`feet_y` + 1), not the body box's centre `p.y` (~20 px too high); the DSS card icon from the player's own CotM ROM on all 20 cards (`nathan_card_icon.py`, needs tools 0.7.3); Hard boss chest cards 1 % -> 3 % (`nathan_chests_v11.py`); eight enemy cards moved from drop slot A to B (an empty B ate the roll at high luck; `drops_slot_b.py`). v10 (needs tools 0.7.0): Card Swap back in his Y slot (a "utility" weapon row, as the tools' own v9 of 0.7.0 makes it; seats that already played him get it once at Start); each summon also strikes the whole view (`hod.camera`) at `summon_view_power` (0.5) x the pair's power. v9 (from HoD Tools, needs tools after 0.6.1): his own invisible whip `p_wpf0`-`2` instead of Simon's (one whip, his reach, the pairs' whip shapes), Pluto + Unicorn cancels his sub-weapons' hits too. v8: bug-note fixes: pierce once, Black Dog, spin damage scaling, Pluto + Unicorn, summons that Card Swap or an attack can no longer end, Mars + Griffin charge per slash, Mars + Thunderbird art per press, Mars hit boxes from the effect frame, Saturn targets need line of sight, Manticore attacks behind and lunges, lunges stop at terrain, air whip landing returns to idle |
| [`glyphs/`](glyphs) | Shanoa: New Glyphs | 12 | v12: a falling Cubus block no longer stops the mod (its hit asked the engine for a 4 s repeat; 2 s is the most), which had turned every glyph off; Ascia flies up through one-way platforms and only clangs off solid ceilings. v11: Refectio in the Chapter 7 Normal gold and Hard purple and gold chests only; Arma Custos in no official stage (a custom stage places it); new title, warning and description. v10 (needs tools 0.7.0): Arcus, Ascia and Scutum back (the tools' own weapon-gate group, items pinned at index 163 or below); Cubus (glyph 11, a block that lands, stacks and is solid terrain through `hod.solid_box`, Chapter 6 gold chest); Lapiste and Pneuma out of the Chapter 5 and 6 gold chests. v8: Arma Custos halved; the OoE ROM is now required (Refectio's drawn stand-in art removed); adds the spell Umbra (OoE art 1:1 from the player's ROM, Chapter 5 gold chest). Arcus, Ascia and Scutum are written but left out (`WEAPONS = False`): Shanoa's weapon gate is a code patch, which only the tools' own glyphs can carry. Cubus needs terrain the behaviour API cannot make |
| [`familiars/`](familiars) | Alucard: Shield Rod and Familiars | 11 | v11: Bat, Ghost and Demon cards in drop slot B, as Nathan v11; Alucard's Enchanted list header reads "Familiar" (`menu_labels`, needs tools 0.8.0). v10: the Shield Rod (v7) merged in, as an update of Familiars; conflicts with the separate Shield Rod mod. v9: Ghost: −25 % damage; heal cap 1 → 2 HP |
| [`shield-rod/`](shield-rod) | Alucard's Shield Rod | 7 | the separate Shield Rod: now only the source `alucard_v10.py` merges into `familiars/`; not released on its own |
| [`cotm-enemies/`](cotm-enemies) | CotM enemies (Poison Worm, Cerberus, Skeleton Bomber) | 5 | v5: the Cerberus soul, Lightning Orb and Skeleton Bomber soul run at the same speed at any frame rate (v4 ran them once a frame); the bomber and small worms turn on the game's own wall contacts; a small worm ends with its death spray |
| [`rusty/`](rusty) | Rusty (PC-98), a new character on the Julius host | 1 | new (needs tools 0.7.0 and Julius's DLC): her body, whip and sub-weapon art and sounds made from the player's own Rusty hard-disk image (rom-sprite / rom-sound, pc98-hdi), menu art cut from a carried portrait, eight palettes, no whip hold, her four sub-weapons (Chappy, Hourglass, Mind Slasher, Shadow Dance) as item slots run by `rusty.lua`, with their own icons from her disk, usable by her alone at whatever seat she gets, "Yatta!" on Character Select, and her own chain on the Magnes swing (needs tools 0.7.3). Work in progress: she loads in the game, with some known issues. She has all four sub-weapons from the start and masters them to power up (like Yoko's spells); they never drop, by design. The builder writes zero hashes: run `build-hashes` after it |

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
python -I hodmods/tools/nathan_v10.py                  # v10 on the v9 working copy (summon over the view)
python -I hodmods/tools/rusty_hodmod.py                # Rusty v1 from rusty_v1/ (a new mod: no shipped base)
python -I hodmods/tools/glyphs_v8.py                   # the same for the glyphs (glyphs_v8/ holds Umbra's Lua)
python -I hodmods/tools/glyphs_v10.py                  # v10 on the v8 working copy (glyphs_v10/: the script, the gate group)
python -I hodmods/tools/glyphs_v11.py                  # v11 on the v10 working copy (title, texts, Chapter 7 chests)
python -I hodmods/tools/familiars_v9.py                # the same for the familiars
python -I hodmods/tools/alucard_v10.py                 # v10 on the familiars v9 working copy, plus shield-rod/
python -I hodmods/tools/cotm_enemies_v5.py            # CotM enemies v5 on the shipped v4
python -I hodmods/tools/drops_slot_b.py                # Nathan v11 and Alucard v11 on their v10 working copies
python -I hodmods/tools/nathan_card_icon.py            # Nathan v11: the card icon (cell 80) from the CotM ROM, in place
python -I hodmods/tools/nathan_hitboxes.py             # Nathan v11: whip and Mars hit boxes from the converted art's pixels (writes the box-only p_wpf0-2, kept out of git as *.opd; run before pack)
```

The `*_v*.py` builders edit the shipped text with exact, single replacements (`replace_once`), so they refuse to run if the shipped version changes, rather than guess. `_shipped/` and `out/` are not committed.

`tools/familiar_save_remap.py <savedata.dat> <backup folder>` moves Alucard's familiar cards in a save from the numbers the native familiars used (souls 111-115) to the Mod Loader's (119-123), with a backup first. A save that came from the native builds needs it once.

The checks in `hodmod_dropin.py` re-implement the tools' reference (HODMOD_REFERENCE_FOR_AI.md, 0.6.1): the tools ship no Python source, so the loader's own parser cannot run here.

## Versions for HoD Tools 0.6.1 and later

Nathan v9-v10 and glyphs v10 use calls and keys that only HoD Tools **0.7.0** and later know (the whip row's `sprites` and `utility`, `hod.camera`, `hod.solid_box`, `max_index`, chest `remove`, and the glyphs' code group); 0.6.1 refuses them. For 0.6.1 players keep Nathan v8 and glyphs v8: check out the commit before v9, or run `nathan_v8.py` / `glyphs_v8.py` with the tools' shipped mod as the base. HoD Tools 0.7.0 no longer ships Dana's mods: an added file with the mod's id and uuid keeps the tools' rules at any version, with no more built-in powers than the last version the tools shipped (`hodmod_dropin.py` checks this, code writes by digest; glyphs keeps exactly the five weapon-gate writes). The v9 and later builders start from the previous version's working copy instead.

New built-file hashes are zeros until `hodtools build-hashes <file> --in-place` fills them (until then the Mod Loader lists the mod as "potential").
