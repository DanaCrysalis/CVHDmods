# Cubus: technical writeup

Cubus is Shanoa's glyph spell 11 in package 20. It drops a stone block that anyone can stand on. Blocks stack and crumble soon after landing.

This document describes the test-build implementation in `<test copy>` (2026-11-24, confirmed in game in tests 2–8). It holds enough detail to rebuild Cubus from scratch.

All addresses are guest (Xbox 360) addresses in the World XBLA executable or in the cloned shot module. Positions are world pixels with y pointing down. A "tick" is one game update (60 per second).

Source files (under `.setup/package/src/src/` unless noted):

| File | Role |
|---|---|
| `shanoa_glyph_cubus_module.cpp` | The block's behaviour (the state machine in §5) |
| `shanoa_glyph_shot.h` | Shared shot engine: update wrapper, drawing, owner helpers, terrain probes |
| `shanoa_glyph_bridge.cpp` | The exe side: the tile-attribute override that makes blocks solid (§6) |
| `shanoa_glyph_guest.h` | The shared block table in guest memory (§7) |
| `shanoa_glyphs_balance.h` | Generated constants (index, item, animation numbers) |
| `modding/shanoa_glyphs.json` | The glyph's data: element, power, MP, motion, rarity, text |
| `modding/tools/shanoa_glyphs.py`, `ooe_glyph_art.py` | Module clone, table rows and art conversion |

---

## 1. Design (the user's spec)

- The original request was "drops a block that can be stood upon, stacked, fades quickly". The block comes from Order of Ecclesia's Cubus.
- It is a **spell** glyph, cast with the glyph button, and not a weapon.
- The block forms in front of Shanoa and falls. It lands on stage floors **or on other Cubus blocks**, which is how blocks stack.
- When the block under it crumbles, a block falls again (test 1 request).
- **Anyone** must be able to stand on a block: players, enemies and items. This matters for multiplayer (test 8 request). An earlier version that only Shanoa could use was rejected.
- Art is OoE's own (`ram10`), converted 1:1 from the user's ROM. No code-drawn stand-ins are allowed, and no assets ship in the patch.

## 2. Data

### 2.1 Glyph table row

- File: `data/item/glyphset_dlc20.dat`. The header is `"GLYP"`, then version, count and first index (big-endian u32s), then 62-byte rows.
- A DLC glyph table is **one contiguous run of indexes**. Package 20 holds 8 Refectio, 9 Arma Custos, 10 Umbra and 11 Cubus.
- The Cubus row is a copy of **Luminatio's** row (package 07) with these fields changed. Offsets are from the row's start:

| Offset | Size | Value | Meaning |
|---|---|---|---|
| +0x04 / +0x08 | u32 ×2 | 3, 3 | Name and description indexes in text groups 13/14 of this package |
| +0x10 | u16 | 2 | Element: strike |
| +0x20 / +0x22 | s16 ×2 | 4 / 32 | Power at mastery 1 / max |
| +0x28 | u16 | 10 | MP cost |
| +0x2E | u32 | 0x20 | Who can use it: Shanoa |
| +0x38 | u16 | 111 | Cast motion (Shanoa's spell-cast animation) |
| +0x3C | u16 | 2 | Rarity |

- Everything else, including the icon, stays as in Luminatio's row.

### 2.2 Other data

- **Item.** The inventory item is `0x818` (`kCubusItem`). Test copies are granted straight into the save, never through chests.
- **Text.** The name and description sit in `textres20_<lang>.txrc`, groups 13/14, slot 3. They exist in six languages. English: "Cubus" / "Drops a block that can be\nstood on. It soon crumbles."
- **Damage.** Damage is native. The module's category is 3 (glyph shot), so the spell-power code (82533878) uses the row's power plus INT. The element is strike.

## 3. The shot module

Cubus is its own host module, `dllshotGlyphCubus`. It is a rebased clone of the 8-bit DLC's **R. Zombie soul** module, `dllshotSoulFCzombi` from package 04, because that module's class code is a plain, self-contained shot.

**Rebase and info block**

- The template is based at 0x84200000. The clone is placed in its own 0x80000 slot at **0x85C80000**.
- The info block sits at template 0x842119D0. Three instructions in it are patched:
  - category: `li r10,3` at +0x0C (template 0x842119DC);
  - ID: `li r11,11` at +0x10 (0x842119E0);
  - attack attributes: `li r8,2` at +0x1C (0x842119EC), as every native glyph module uses.
- The sprite path string is replaced with `data/skill/ram10/p_ram10.opd`. HoD's own OoE glyphs use the same `data/skill/<ooe id>/` layout.

**Overridden functions**

These offsets are from the module base:

| Function | Override | Purpose |
|---|---|---|
| `+0x11D38` (vtable slot 9, per-tick update) | `Update` | While the shot is alive, our code drives it and the template's update never runs |
| `+0x12038` (slot 16, "end now") | `EndRequest` | Ignored while our code drives the shot; afterwards the template's own runs |

**Shot object model**

The engine creates two objects for each shot. In the exe's wrapper:

- +0x04 is the handle;
- +0xA4 is the owner handle;
- +0xB8/+0xBC are what the last contact struck;
- +0x180 is the module object.

In the module object (`r3` in its functions):

- +0x5C/+0x60 is the position (float);
- +0x64/+0x68 is the velocity in px/s;
- +0x204 is the level (u8);
- +0x258 is the sprite request;
- +0x324 is the facing (±1.0);
- +0x320/+0x32C is the lifetime timer and limit.

**Finding the wrapper**

- The module object's back-pointer is not kept by this class. The wrapper is therefore found once by scanning the handle table and then cached.
- The table is reached through `[0x8291D9F0]`, whose `+0xAC..+0xB0` holds 16-byte entries `{handle, object}`. The wrapper is the entry whose object's +0x180 equals this module object.
- This is the one allowed scan. It reads the engine's own table and follows no pointers out of game objects.

**Moving the shot**

- Our code never writes the position directly. Each tick it sets the velocity to `(wanted − current) / dt`, and the engine moves the shot.
- After the shot's first 2 ticks, a single step is capped at 16 px.

**Ending the shot**

- To end, our code sets the lifetime timer to limit + 1 (`+0x320 = +0x32C + 1`) and calls the template's update once. The template then destroys the shot.
- The module's state is kept in a host-side map keyed by module object, with the handle checked because objects are reused. Ended entries are forgotten after 600 ticks.

**Owner helpers**

- The owner entity is `ObjectOf(+0xA4 handle)`. A player has bit 2 set at +8.
- Body centre: +0x8EC/+0x8F0.
- Facing: (+0x924)+0x250 == 1 means left.

## 4. Art

The art is OoE sprite **`ram10`**, read from the user's own OoE ROM:

| Piece | Value |
|---|---|
| so file | FAT id 2488 |
| sc2 file | FAT id 2116 |
| Effect table entry | 0xF7E2C (`{palette pointer, gfx ID, sprite ID, list}`; ID = FAT index − 0x58) |
| Page | 128×128, 4 bpp (the sc2 page is the csr with its nibbles swapped) |
| Palettes | 2 sixteen-colour sets: 0 grey stone, 1 the forming flash |

SHA-1 of the source files, for verification:

- so: `937347dec00e67167d7a5b1d7c0e1d2c3475acc7`
- sc2: `c91f20e3761702be0de0856c9e9cf6350fe965c6`
- palettes: `be8bd1f15bf26d07b3769a33df7f7ea5471ddab3`

**Frames.** There are 21 frames. Each frame is one 16×16 part at (−8, −8) on page 0, with no flip, so the block is centred on the shot's position. Frames 0–13 use palette 0 and frames 14–20 use palette 1. Only frames **0 and 7** carry a hitbox, (−8, −8, 16, 16).

**OoE animations.** Each step is (frame, ticks):

| # | Content | Used for |
|---|---|---|
| 0 | (0,1) | The block (falling and standing) |
| 1 | frames 0–6, 2 ticks each | Crumble |
| 2 | (7,1) | Unused |
| 3 | frames 7–13, 2 ticks each | Unused |
| 4 | frames 14–20, 2 ticks each | The flash it forms from |

**Conversion rules** (`ooe_glyph_art.py`; they reproduce HoD's own OoE conversions byte for byte):

- Part bytes in OoE: +0xC page, +0xD flip (1 vertical, 2 horizontal), +0xE palette. HoD packs them as `flags = palette << 8 | flip`.
- HoD lists each frame's parts in **reverse** order.
- HoD reads boxes **cumulatively**: a frame's boxes follow on from the previous frame's in the shared list.
- An animation entry is 8 bytes, `{count, offset}`. A step is 8 bytes, `{frame, ticks}`.

**HoD animation numbers** (generated into `shanoa_glyphs_balance.h`):

| Range | Content |
|---|---|
| 0–4 | OoE's 5 animations |
| 5–25 | One animation per frame (`kCubusHeld = 5`) |
| 26 | Blank (`kCubusBlank`) |
| 27+ | Box-less "ghost" copies (unused by Cubus) |

**Sprite request settings.** The sprite request is at module object +0x258. Our code writes these each tick:

| Offset | Value | Notes |
|---|---|---|
| +0x00 | Animation | On a change, also set +0x1C = 1 (apply) and +0x10 = 1.0 (speed) |
| +0x29 | Shown | |
| +0x30 | 0 | Not mirrored |
| +0x38/+0x3C | 1.0 | Scale |
| +0x50 | 0 | Rotation |
| +0x5C (u16) | **0** | Palette selector. The template sets 1, which picks the wrong palette. |
| +0x14 | **20000** | Draw depth. Players draw at 15000 + index and enemies at about 25000, so the block draws above every player. |

**Without the ROM.** Without the user's ROM, the package has no art. The block still works, but it is invisible.

## 5. Behaviour (one tick at a time)

### 5.1 Constants

| Name | Value |
|---|---|
| Flash | 14 ticks |
| Stay | 150 ticks |
| Crumble | 14 ticks |
| Max fall | 240 ticks |
| Gravity | 0.4 px/tick² |
| Max fall speed | 8 px/tick |
| Half size | 8 |
| Tile | 16 |
| Spawn offset | 24 px forward, 8 px up from her body centre |

### 5.2 Shot state

- `phase` (0–3);
- `t`, the tick counter: incremented **after** each step, and set to −1 on a phase change so the next step sees 0;
- `aux`, the ticks already spent standing;
- `x, y`, the block's **centre**;
- `vy`;
- `dir`, the facing at cast time.

### 5.3 Phase 0: forming

- On `t == 0`, the block is placed in front of her and snapped to the grid (formulas below). If the owner is unavailable, the shot's own spawn position is used.
- Show animation 4 (the flash).
- At `t >= 14`: go to phase 1 with `vy = 0` and `aux = 0`.

```
x = centre.x + dir*24;   y = centre.y - 8
x = floor(x/16)*16 + 8          // snap the column to the 16 px tile grid
```

Snapping the column is what makes blocks stack cleanly and fill exactly one tile column.

### 5.4 Phase 1: falling

Show animation 0.

```
vy = min(vy + 0.4, 8)
repeat ceil(vy) times, 1 px at a time, until landed:
    if another LANDED block is directly below:   y = its top - 8; landed
    elif Floor(x, y + 9):                       landed (on the stage)
    else:                                       y += 1
if landed or t >= 240:  phase 2, t = aux - 1, vy = 0
```

**"Another landed block directly below"** is defined as follows:

- the other block's centre x is within 16 px;
- the probe `y + 9` lies between its top (`other.y − 8`) and that top + 16.

This test uses the module's own host-side list of blocks (a map keyed by module object, behind a mutex). That list is the fastest and exact source.

**`Floor(x, y)`** is `823C2D80(floor(x), floor(y), 0, 0) != 0`. That function is the stage's floor push-out.

- With flag 0 it also counts one-way ledges.
- It returns a negative push (−1 on a floor's top row) when the point is inside floor.
- It takes four arguments, so r5 and r6 must be 0: leftover registers crashed it.
- Always check that the stage map `[0x8291D918]` is non-null before calling it.

**Why blocks land exactly on a cell.** The probe is one pixel below the bottom edge, so the block stops with its bottom flush on the floor's top. Floor tops are multiples of 16, and stacked tops are too, so **every landed block occupies exactly one 16×16 tile cell**. §6 relies on this.

**Leaving the stage.** Cells outside the stage grid read as solid (see §6.1), so a block that falls off the map's bottom stops there. The 240-tick limit is only a safety net.

### 5.5 Phase 2: standing

Show animation 0.

1. If neither another landed block nor `Floor(x, y + 9)` holds it up, the support has crumbled. Set `aux = t` and go back to phase 1 (`t = −1`, `vy = 0`). The block falls again and keeps the stay time it had already used.
2. At `t >= 150`, go to phase 3.
3. Otherwise it stays.

Because `t` resumes from `aux` (via `t = aux − 1`), a block that re-falls and lands again only stays for the rest of its 150 ticks.

### 5.6 Phase 3: crumbling

Show animation 1. At `t >= 14` the shot ends.

### 5.7 Every tick: publishing the block

At the end of every tick, the block updates its two records:

- **The module's own list:** `{x, y, landed}`, erased when the shot ends.
- **The shared table (§7):**
  - while the block is **landed**, it puts or refreshes its entry with left `x − 8`, right `x + 8`, top `y − 8`, and the current time;
  - in every other case (forming, falling, crumbling, ended), it removes the entry.

The block is therefore solid from the tick it lands until the tick it starts crumbling or falling again.

### 5.8 Timing and damage

**Total life:** about 15 ticks of flash, plus the fall, plus 150 ticks standing, plus 15 ticks crumbling. That is roughly 3 seconds.

**Damage:**

- The block's hitbox is frame 0's (−8, −8, 16, 16), so the box is live whenever animation 0 shows, in phases 1 and 2.
- The flash and crumble frames carry no box, except crumble's first frame, which is frame 0.
- Hit timing and re-hits follow the engine's normal rules for shots. No custom code is involved.
- Falling onto an enemy hits it (seen in test). Whether a landed block keeps hitting an enemy standing in it was not tested separately.

## 6. Making blocks solid for everyone

### 6.1 The function that answers every terrain question

`823C31D8(map r3, x r4, y r5)` returns the **tile attribute byte** at a world point:

**The cell lookup**

- `cell(v) = v >= 0 ? v >> 4 : −((15 − v) >> 4)`, which is floor division by 16.
- The grid's width and height are u16 values at `[map+16] +4 / +6`.

**The main grid**

- The main grid is u16 cells at `[map+20]`. The low byte is the attribute; the high byte is a room number.
- `0x03` means solid and `0x01` means a one-way ledge.
- If the grid pointer is null, or the cell is outside the grid, the result is **0x03 (solid)**.

**The overlay layer**

- The overlay is a byte per cell at `[map+24]`.
- If the overlay exists and its cell is non-zero, that byte **replaces** the attribute.

**Who calls it**

Every terrain query in the game ends up here:

- the floor push-out 823C2D80;
- the wall queries 823C2468 and 823C2720;
- the ceiling query 823C29C8;
- the player's own ground checks (functions at 824xxxxx call 823C31D8 directly as well as 823C2D80);
- enemy and item physics.

### 6.2 The override (`shanoa_glyph_bridge.cpp`)

```cpp
REX_EXTERN(sub_823C31D8) {
  x = r4, y = r5;                      // save the arguments before the call clobbers them
  __imp__sub_823C31D8(ctx, base);      // the stage's own answer first
  if ((r3 & 0xFF) != 0) return;        // stage says something: keep it
  if (some fresh table entry's cell == (cell(x), cell(y)))
      r3 = 0x03;                       // a landed block fills this empty cell: solid
}
```

**The cell test.** An entry's cell is the cell holding its centre, `((left+right)/2, top+8)`. This is exact because landed blocks always fill one whole cell (§5.4).

**What the override changes, and what it doesn't**

- It only changes **empty** cells. A block can never weaken real terrain, and stage attributes such as ledges stay as they are.
- Every walker then uses the game's own push-out, landing, wall and head-bump rules on blocks, exactly as on stage tiles.
- The same holds for the blocks themselves: `Floor` inside the module also sees other blocks, which is harmless because the module checks its own list first.

**Same-shard calls.** The recompiler emits calls inside the **same generated shard** (shard 16 holds 823C31D8, 823C2D80 and others) as direct C calls, and those bypass a `REX_EXTERN` override.

- `CMakeLists.txt` therefore rewrites `sub_823C31D8(ctx, base);` in that shard into `REX_CALL_INDIRECT_FUNC(0x823C31D8);`.
- There are six such calls. Without the rewrite, the floor push-out would never see the blocks.

**Performance.** The function is called many times per tick. The override adds a scan of up to 64 entries, but only when the stage answer is 0 (empty air). This has been fine in play.

**Why the first version failed (test 3).** Overriding only the floor push-out 823C2D80 pushed Shanoa up when she was inside a block. Her own ground logic reads the attribute directly, though, so she never "landed": she slid off tops and got stuck between stacked blocks. Answering at the attribute level fixed this for every walker at once.

## 7. The shared block table

**Why it exists.** The block's position lives in the shot module, a separate host DLL, but the override lives in the exe. Shot modules cannot link to exe code, so they share a small table in **guest memory**.

**Allocation and lookup**

- The exe allocates the table on the first call to the override, using `REX_KERNEL_MEMORY()->SystemHeapAlloc(bytes + 15)`, 16-byte aligned.
- It publishes the guest address as 8 hex digits in the process environment variable **`HARMONY_CUBUS_TABLE`**, using `SetEnvironmentVariableA`.
- The module reads it with `GetEnvironmentVariableA`, not `getenv`, whose CRT copy is a snapshot. It validates the table before use and caches the address.
- Both kernel32 functions are declared by hand, because `windows.h` macros clash with the game's code names.

**Layout** (big-endian, as all guest memory):

```
+0   u32  magic 0x43554255 ("CUBU")
+4   u32  entry count (64)
+8   u32  unused (was a measured floor-push value; nothing reads it now)
+12  u32  0
+16  64 entries x 20 bytes:
     +0   u32   owner: the Cubus shot's module object (0 = free)
     +4   f32   left x
     +8   f32   right x
     +12  f32   top y
     +16  u32   time stamp, ms (one steady clock shared by the exe and the modules)
```

**Valid table.** The address is ≥ 0x10000 and 4-aligned, the magic matches, and the count is 64.

**Put** (the module, every tick while landed):

- If the owner already has an entry, refresh it.
- Otherwise, take the first entry that is free or stale (more than 250 ms old).
- If the table is full, the block is not solid; it is still drawn.

**Remove.** Zero the owner field of this owner's entry.

**Read** (the exe): skip entries whose owner is 0 or that are more than **250 ms** old. Staleness is what cleans up after a shot that disappears without crumbling, for example on a stage change.

**Known edge case.** The freshness check uses wall-clock milliseconds, not game ticks. After a pause longer than 250 ms, there can be one tick where a walker's physics runs before the block's update refreshes its entry. No problem was seen in play. A reimplementation should prefer a game frame counter here.

## 8. Multiplayer

**Each machine runs its own copy.** A cast reaches the other players as a spawn event (8244CA98 → 8246C4B0), so each machine runs its own copy of the Cubus shot. Each copy computes the same snapped position from the owner's position on that machine. Each machine fills its own table, and its own override answers its own terrain queries.

**Why that is enough.** In HoD, every machine simulates its own player. So the local player always stands on the local copy of the blocks, and remote players are placed from snapshots. Nothing about the blocks needs to be sent over the network.

**Possible divergence.** A remote copy can disagree by one column if the owner's position differs across a 16 px boundary between machines. The grid snap keeps this rare.

**Status.** Confirmed working locally. Online play is **not tested**.

## 9. Reimplementing without an exe hook

The Mod Loader v8 glyph pack left Cubus out. Its behaviour (Lua) API cannot create standable terrain, and the solid-tile override is new native exe code. There are two routes.

### 9.1 A proxy hook from the tools developer

The tools developer could give the loader a generic "extra solid cells" query: a host-side hook on 823C31D8 that does exactly §6.2. Scripts would then add and remove cells. This is the most direct port of what works now.

### 9.2 The native overlay layer (hook-free, unverified)

The game already makes terrain at runtime through the overlay byte layer at `map+24`. It has its own accessors, which work on the current stage map `[0x8291D918]`:

| Function | Purpose |
|---|---|
| `823C21A8(x r3, y r4, value r5)` | Sets the overlay byte of the cell holding (x, y). Does nothing if the overlay is absent or the cell is outside the grid. |
| `823C2230(x r3, y r4)` | Returns that byte, or 0. |

Native stage objects already write **3 (solid)** and **0 (clear)** through 823C21A8: `8237BA10`, `82380448`, `82383C18` (fills a rectangle of cells with 3), `82383E90` (clears with 0) and `823B3540`. These look like the game's own moving and breakable terrain.

The Cubus version of this route:

- **On landing:** call `823C21A8(x, y, 3)` at the block's centre, but only if both `823C2230(x, y)` and `823C31D8` return 0 there. Remember that you set the cell.
- **On falling again, crumbling, or ending for any reason:** call `823C21A8(x, y, 0)`, and only for a cell you set.

Since 823C31D8 already reads the overlay, every walker would see the block with **no hook at all**.

Risks to check first:

- **Is the overlay always there?** It is unknown whether every stage allocates the overlay. The setter silently does nothing when `[map+24]` is null.
- **Stuck cells.** A shot destroyed without passing through our end path would leave a permanently solid cell. Every way the shot can end must clear the cell, including the 600-tick "never linked" path and stage exit. A stage exit frees the map anyway.
- **Native objects sharing a cell.** A native object might write the same cell. Clearing only cells you set, and only when they still hold 3, avoids most conflicts.
- **What the loader can call.** The loader's behaviour API would still need a way to call 823C21A8/823C2230, or an equivalent "set tile" primitive.

## 10. Test history

| Test | Result |
|---|---|
| 1 | Forms, falls, crumbles; not standable. Re-fall on lost support requested and added. |
| 2 | Stacking and collapse confirmed. First standing attempt: an 823C2D80 (floor push) override. |
| 3 | Shanoa pushed up inside blocks but never landed, and got stuck in stacks. Changed to the 823C31D8 attribute override. |
| 3 result | Standing confirmed. |
| 4 | "Cubus looks good now." |
| 8 | Solid for every walker through the shared attribute lookup (the multiplayer requirement). |

Log tag: `[cubus]`. It logs the table address, each landing, each lost support, and the first 30 walker queries answered "solid" (queries off the block's centre column).
