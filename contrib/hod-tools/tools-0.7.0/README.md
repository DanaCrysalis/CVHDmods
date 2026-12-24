# HoD Tools 0.7.0-SUPERALPHA: your checker needs the 0.6.1 files

HoD Tools 0.7.0-SUPERALPHA is out (2026-12-03). It ships none of your mods (and the 0.6.1 downloads were repacked
without them too), which changes how `hodmods/tools/` can check and build them.

## What stops working on a fresh 0.7.0 install

0.7.0's `tools/modloader/mods/` has no `nathan`, `glyphs`, `familiars` or `shield-rod` `.hodmod`, and its
`shipped.json` has no record for them. So:

- `base <id>`, `pack <id>` and the builders that start from the shipped file (`unpack_fresh` / `shipped_path`:
  `nathan_v8.py`, `nathan_v9.py`, `glyphs_v8.py`, `familiars_v9.py`) stop with "no shipped <id>.hodmod". They still
  work while `hodmods/_shipped/` holds the copies made from an earlier install (0.6.1 or older), so keep that folder:
  a fresh 0.6.1 or 0.7.0 download no longer has those files.
- `update_rules` finds no record and prints "update rules not checked".

## What 0.7.0 checks instead

`hodlib/shippedmods.py`, `FORMER`: a file with one of your mods' ids keeps the tools' own mods' rules only with the
same uuid and no power the last version the tools built didn't have (that is why the Glyphs weapon gate may stay, and
nothing else compiled or code-writing may come in). There is no "version must be higher" rule any more; when two
copies are there (one added, one left in the tools' folder by an older install), the higher version is used, the
added one on a tie. Your current versions (Nathan 9, Glyphs 8, Familiars 9, Shield Rod 7) are all at or above what
0.6.1 shipped (7, 7, 8, 7), so yours are the ones used.

## Suggestions

- Build the next versions from your own committed `hodmods/<id>/` folders (as `nathan_v9.py --work` does from a v8
  working copy), not from the tools' file.
- Check a finished file with the tools themselves: `hodtools check <file>.hodmod` runs the Mod Loader's own check on
  your PC, and `hodtools build-hashes <file>.hodmod --in-place` writes the real result hashes (in a release:
  `HoD Editor Files\tools\hodtools.exe`, from a terminal).

Checked offline on 0.7.0: your four current `hodmods/` folders, packed as they are, pass these rules, and
`hodtools check` loads all their scripts. Not tried in the game.
