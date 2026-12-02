# Rusty: a 13th character from the PC-98 game

Rustea "Rusty" Sprincul from C-Lab's PC-98 *Rusty* (1993), as HoD character 13 in package 23. She is built on **Julius**: his code module is rebased as `dllRusty` and patched, so she keeps his whip in every direction, his diagonal whips, the Magnes swing and the hold-Up pose, with her own sprites, sounds and four sub-weapons.

Manifest: [`mod.json`](mod.json). Technical notes: [`docs/RUSTY_NOTES.md`](docs/RUSTY_NOTES.md). Hooks: [`docs/HOOKS.md`](../../docs/HOOKS.md).

**Test install only**, like the Catacombs chapter: it is built into the test exe (`rebuild_recomp.py ON POISONWORM`) and installed into the test copy. It stays native code (recomp C++ plus a rebased module), not a `.hodmod`, for now: the HoD Tools have no Julius host template, a `.hodmod` cannot ship a guest DLL, and there is no PC-98 disk-image resource source (see the notes).

## What she has

- **Whip** (weapon 0xA4, item 0xD7): Julius's whip with her own strand drawn from her disk's art. ATK 3 to 60, scaling with her four sub-weapons' mastery (the native vampire-hunter collection, mode 2).
- **Sub-weapons** (hers only; Julius's six are taken away from her):

  | Item | Sub-weapon | MP | What it does |
  | --- | --- | --- | --- |
  | 0x623 | Chappy | 12 | her owl flies out and strikes |
  | 0x624 | Time Slow | 50 | a haste on her: faster movement and jump (frame time ×1.6) and a faster whip (shorter animations), 8 s + 0.5 s per level |
  | 0x625 | Mind Slasher | 30 | a spiral of stars and white discs centred on her |
  | 0x626 | Shadow Dance | 70 | afterimages, and she cannot be hurt, 4 s + 0.3 s per level |

  Time Slow and Shadow Dance make no attack, so they earn mastery once a second while they run through the game's own awarder (the Master Ring applies). The gain is not capped (user decision).
- **Sounds**: her own effects, death sound and "Yatta!" (on Character Select and at the end of her spin) from her disk, as the bank `SE_RUSTY`. Julius's voice lines are silent.
- **Equipment**: every armour Shanoa can wear (293 rows get her bit 0x1000).

Confirmed in game: taunt, hold-Up twirl, names, select "Yatta!", sounds, the whip in all directions, diagonal arm frames, swing rotation, the haste's movement speed and jump, sub-weapon MP costs (the Astral Ring applies). Built, awaiting a test: the hasted whip strand, the two buffs' mastery, the whip's ATK rising with that mastery.

Open: the Magnes swing against real Julius; menu and select portraits are still Julius's; his special shows her arm-up pose.

## Native code

| File | Where | Does |
| --- | --- | --- |
| `src/rusty_voice.cpp` | `dllRusty` (her module) | sound bank preload; the haste's motion-table swap to the fast whip slots; hides the held attack unless just pressed, in reach or hanging; hold-Up twirl after 300 ticks, "Yatta!" at the end of it; death sound |
| `src/rusty_time_scale.cpp` | exe | 82446AD8 (player tick): frame time ×1.6 while the haste runs; hub chain `kIncomingDamage`: Shadow Dance cancels hits |
| `src/rusty_select.cpp` | exe | 823DC320 (select voice): "Yatta!" for ID 13 |
| `src/rusty_{wing,hourglass,bomber,shield}_module.cpp` | `dllshotSubRusty{Wing,Hour,Bomb,Shld}` | the four sub-weapons, over the glyph pack's shot engine (`mods/glyphs/src/shanoa_glyph_shot.h`) |
| `src/rusty_haste_guest.h`, `src/rusty_audio_guest.h` | both | state shared between her modules and the exe (published guest addresses) |

Her hasted whip strand and the select-screen bank preload ride on overrides in `mods/nathan/src/nathan_dss_damage.cpp` (824699B8 / 82469D18 weapon scope, 823D31C8 / 823D4098 clip lookups, 82412880 preview), under `#if HODMOD_RUSTY` and her runtime switch, so build her with Nathan on.

Runtime switch: `rusty` (package 23 listed in `dlc_packages.txt`, or `hod_native_mods.txt`).

## Build

Input: the player's own *Rusty* disk image (`Rusty (C-Lab).hdi`, Anex86 format). Tell the tools where it is with `"rusty_hdi"` in `hodmods.local.json` or `HOD_RUSTY_HDI`. Everything is extracted from it (`tools/rusty_extract.py`); nothing from the game or the disk is in this repository.

```
python mods/rusty/tools/rusty_audio.py install        # SE_RUSTY bank + rusty_audio.h
python mods/rusty/tools/rusty.py module               # rebase + patch Julius's module as dllRusty
python mods/rusty/tools/rusty_subweapons.py module    # the four sub-weapon modules
python mods/rusty/tools/rusty.py codegen              # (and rusty_subweapons.py codegen; use --all after constant changes)
python mods/rusty/tools/rusty.py build
python core/tools/rebuild_recomp.py ON POISONWORM     # the test exe, with Nathan
python mods/catacombs/tools/poison_worm.py install-exe
python mods/rusty/tools/rusty.py package
python mods/rusty/tools/rusty.py install              # package 23 + modules into the test copy
python mods/rusty/tools/rusty_equipment.py install    # her armour bit
```

`rusty.py grant` puts her whip in the test save (backed up); `rusty.py preview` and `rusty_subweapons.py preview` render PNGs of what the game will draw. `tools/legacy/rusty_simon.py` is the retired first version built on Simon.
