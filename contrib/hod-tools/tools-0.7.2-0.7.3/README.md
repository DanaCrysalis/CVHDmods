# HoD Tools 0.7.2 and 0.7.3: what we did for your requests and reports

Thank you, Dana. Every item below started with something you asked for or reported. Each one says what changed, how to
use it, whether it was tried in the game, and which release has it. All of it is in 0.7.2-SUPERALPHA (published); the
game tests below ran afterwards on the same code. 0.7.3 is the next release and is not out yet: its notes repeat 0.7.2's
and add the test results.

All of it needs the HoD proxy and tools that come with the release. None of it changes your `.hodmod` files: a
mod that does not use a new key behaves as before. This note goes with [the 0.7.0 note](../tools-0.7.0/README.md) once
that one is merged (it has the checker and builder changes).

## Your requests and reports

### 1. Old familiar cards move to their new numbers at Start (your report and fix)

The old CVHDmods familiar cards sat at souls 111-115, so Alucard's card slot said "Unused slot". At Start the Mod
Loader now moves them to the numbers the cards have on the player's install. Copies add up (at most 9), an equipped
card stays equipped, and the save from before the move is kept in `save_backups`. Nothing to do: the next Start does it.

Game test: passed. The card slot shows the Bat Card and the copies are back.

### 2. Character Select voice for host characters

A host character may name `"select_voice": {"bank": ..., "cue": ..., "cue_ja": ...}`: one of the mod's sound banks and
a cue. The cue plays when the character is confirmed, as the game plays its own characters' voices (`cue_ja` is for the
Japanese voice setting). For scripts:

- the `menu` screen `"select-confirm"` fires once per confirm, with the confirmed character's number;
- the `"select"` screen now passes the character under the cursor as its second value;
- `hod.sound` works in `menu` handlers (on menus it plays without a position).

The game's own characters keep their own voices.

Game test: passed offline (a Simon-host test character on seat 13: the bank was queued on Character Select, the cue
played on confirm, Soma and Alucard kept their own voices, and the script hook fired once per confirm). The Japanese cue
(`cue_ja`) passed in the game too. Two players online are not tried yet.

### 3. Julius host: the character's own whip art

Julius's module always loaded his chain art (`p_wpa9.opd`) for the whip hold and the Magnes swing, so a character with
her own whip (Rusty's `p_wpe0.opd`) swung her whip on X but showed Julius's chain on those two. When the character's
package carries its own whip art with at least the clips and chain-link frames Julius's has, the character's host is now
built to load that file from the package. Stock Julius and every other character are unchanged. Whip art with fewer
clips keeps Julius's chain.

Game test: passed. Your own whip shows on both the whip hold and the Magnes swing (the swing is jump + up + RB), for
a Julius-host character whose package carries its own `p_wpXX.opd` (at least 9 clips and 2 chain frames, like Rusty's
`p_wpe0`).

### 4. Four new characters fit at once: seat 12 is pooled

Seat 12 is no longer kept for the retired compiled Nathan. Every character, the built-in Nathan too, takes its
preferred seat or the lowest free one of 12-15 (by UUID), so only a fifth character is turned away. Saves keep
everyone's progress: the old Nathan's rows on seat 12 move to his mod's save folder when another character takes the
seat (and come back only to him), the host Nathan's rows follow him to whatever seat he gets, and rows on 12 with no
record of their owner are parked like 13-15. The loader's refusal of the old Nathan's uuid in added mods stays.

Game test: passed (four host characters were seated on 12-15 and all were playable).

### 5. Item icons from Circle of the Moon and Rusty (PC-98)

- `rom-icon` reads `"rom": "AAME"` (a frame of the player's Circle of the Moon ROM) and `"rom": "PC98-RUSTY"` (a frame of
  Rusty's `.TBL` sheets, cropped and shrunk), besides the Symphony of the Night disc as before.
- `item-icon-art` takes up to 8 drawings (`item_icon2.png` ... `item_icon8.png` with `cell2` ... `cell8`) instead of 2.
- One mod may use `item-icon-art`, `rom-icon` and `sotn-card-icon` more than once on one sheet. Each runs on the sheet as
  the one before it left it.

Game test: passed. Nathan's card shows (CotM, cell 80) and Rusty's four sub-weapon pickups show (cells 48-51), and
three icon overlays chained on one sheet all showed. **One thing to know:** soul lists in the game draw the soul type's
orb, not the soul row's own cell, so a soul's icon shows only in the Item Compendium (for souls recorded as obtained).
Sub-weapons and other item kinds show their own icon everywhere.

### 6. `item_slots` sub-weapons can name the characters who may use them

`"characters"` was refused for sub-weapons. Their character mask is the u32 at row `+0x22` (the game's own check reads
it), so the loader now sets the listed characters' bits there, as it does for the other kinds. A sub-weapon sold in the
shop now needs a non-zero mask: one sold with a mask of 0 is refused, because no character could buy it (say
`"characters": [...]`). Its unused-slot rows are copies with mask 0 rather than rows of zeros.

Game test: passed (Simon and Jonathan could use a sub-weapon limited to them), and the `item_slots` `"characters"` key itself passed a second game check.

## Since 0.7.2 (development version, for 0.7.3 or later)

- **An enemy's own voice bank (`VXJ_`) with Japanese voices:** it loads and plays in the game. Game test: passed.
- **Dawn of Sorrow, Portrait of Ruin and Order of Ecclesia ROM art:** `rom-icon` and the art recipes read the USA ROMs,
  and Japanese and Korean ROMs are supported too. Game test: passed for the USA ROMs.
- **Order of Ecclesia glyph recipes for your Glyphs mod** (`ooe-refectio-art`, `ooe-arma-custos-art`): game test
  passed. The art showed on Shanoa when she cast each glyph, built from the USA ROM. The named kinds stay USA-only
  (game code YR9E). Players with the Japanese (YR9J) or Korean (YR9K) ROM get your drawn Refectio art and no Arma Custos
  art. We checked offline that the three releases make the same files byte for byte: every `so/` and `sc2/` file the art
  reads is identical, and only the two 68-byte palette blocks move:

  | Release | Refectio palette block | Arma Custos palette block |
  |---|---|---|
  | YR9E (USA) | 0xDA01C | 0xDA14C |
  | YR9J (Japan) | 0xDA08C | 0xDA1BC |
  | YR9K (Korea) | 0xDA2C0 | 0xDA3F0 |

  To take the other two releases, the mod would need, per release, an accept entry (game code plus the same four file
  sha256 values), the palette ranges at that release's offsets, and art overlays whose `rom-sprite` params name that
  release's code and offsets. Not tried in the game for Japan or Korea; this is optional.
- **Game Boy Advance ROM art:** every Circle of the Moon, Harmony of Dissonance and Aria of Sorrow release, plus the
  Double Pack. Game test: passed.
- **In progress, not usable yet:** more ROM-art sources (NES, Rosenkreuzstilette) and a per-character voice language
  mod.

## Also fixed

- **`air_jumps` modifier (a player's report that "the extra jump periodically just stops").** The count now
  starts again on every landing (holding forward, during an air attack, after a hit, leaving water), not only on two
  states. A character host's `move.air_jumps_max` follows. Game test: passed on all 11 base characters and two character
  hosts. Changing rooms mid-jump could not be tested.
- **Script draws online.** Online the game numbers the players from 32, but the proxy only knew 0-15, so every
  player's handlers ran as if they belonged to no player and everything drawn with `hod.draw` or `hod.draw_quads` was
  refused on both PCs. Online players now get their own slots (`hod.get(p, "index")` still gives the game's own number).
  Game test: offline passed; **the online part is not tried yet.** One consequence: script calls that act on the player
  (`hod.heal`, `hod.add_status` and the like) and `hod.net.send` now run online for the first time.

## "The Moonlight Within" (the tester's chapter)

A tester reported lag and Cerberus problems in "The Moonlight Within" (chapter 14, the Catacombs, which uses your
`cotm-enemies` v5). What we found:

- **Cerberus' HP is not cut.** The chapter sets Cerberus to 2500 HP, and the game test shows the 2500 from the chapter's
  row, dying at 0. Nothing in your mod lowers it.
- **The online desync was ours, and is fixed** (the scripted-enemies sync, in 0.7.2: the host
  sends each scripted enemy's position and the guests follow). No change is needed in your mod.
- **The stage has two boss chests (style 4) on top of each other** at the same place. The game registers only the first
  one as the boss chest, so the other one's contents are likely never given. That is for the stage's designer to fix; we
  plan a level-editor warning for more than one boss chest per level.

No change is needed in your mod for any of this.

Contributed under this repository's MIT License.
