# Adding CotM enemies to HoD: technical reference

What was learned adding three Circle of the Moon enemies to Harmony of Despair (HarmonyRecomp, TU2 exe):

- the **Poison Worm** (CotM 50);
- **Cerberus** (CotM 68, a boss);
- the **Skeleton Bomber** (CotM 7).

It also covers their Soma souls, Charlotte's **Lightning Orb** spell, the Monster Compendium and the packaging. It was written 2026-11-23 from `POISON_WORM_NOTES.md` (the dated build-by-build log), the specs in `modding/research/` and the source.

Everything here lives in one chapter DLC: **package 10**, chapter 14 "The Moonlight Within" (the Catacombs), installed only in the test copy `HoD Test - Poison Worm`. Since 2026-11-24 the build root is the test copy itself (`<test copy>`, with `modding\` and `.setup\` inside it), and Arma Custos lives in the Shanoa glyph pack (package 20); package 10 keeps only its boss-chest drop and text index 1. All addresses are guest addresses: HoD's are `0x82…`, module copies `0x85…`/`0x89…`/`0x8B…`, CotM's `0x08…` in the user's USA ROM.

Contents:
1. [What was built](#1-what-was-built)
2. [How HoD runs a DLC enemy](#2-how-hod-runs-a-dlc-enemy)
3. [Making a new module](#3-making-a-new-module)
4. [Enemy module internals](#4-enemy-module-internals)
5. [Shots: requests, registry, wrappers, puppets](#5-shots-requests-registry-wrappers-puppets)
6. [The three enemies](#6-the-three-enemies)
7. [Souls](#7-souls)
8. [Charlotte's spells: learning by guarding](#8-charlottes-spells-learning-by-guarding)
9. [The Monster Compendium](#9-the-monster-compendium)
10. [Stage, text and item data](#10-stage-text-and-item-data)
11. [Sound](#11-sound)
12. [Reading CotM](#12-reading-cotm)
13. [Testing and debugging](#13-testing-and-debugging)
14. [Pitfalls, in the order they bit](#14-pitfalls-in-the-order-they-bit)
15. [Status and open items](#15-status-and-open-items)
16. [Reference tables](#16-reference-tables)

---

## 1. What was built

| Piece | Module(s) | Base | Template | Status |
| --- | --- | --- | --- | --- |
| Poison Worm (mass, small worms, death debris) | `DLL_Cm050`, `dllshotCm050w` | `0x89380000`, `0x85780000` | 8-bit Bat `DLL_FCbat`; Legion body shot | works |
| Poison Worm soul (116) | `dllshotSoulCm050` | `0x85700000` | 8-bit R. Zombie soul | throw + crawl work; worm count by level not done |
| Cerberus (boss, replaces Legion) | `DLL_Cm068`, `dllshotCm068` | `0x8BF00000`, `0x85800000` | Legion `DLL_Region`; Legion body shot | works, with sounds |
| Cerberus soul (117) | `dllshotSoulCm068` | `0x85880000` | R. Zombie soul | works |
| Lightning Orb, Charlotte (learning 26) | `dllshotLearnCm068` | `0x85900000` | R. Zombie soul | works (learn + cast) |
| Skeleton Bomber | `DLL_Cm007`, `dllshotCm007` | `0x89400000`, `0x85980000` | 8-bit Bat; Legion body shot | works (turns to face before a throw) |
| Skeleton Bomber soul (118) | `dllshotSoulCm007` | `0x85A00000` | R. Zombie soul | flies and explodes on terrain; explode-on-enemy fix untested |

Placement in chapter 14: the designer's Moldy Corpses (`matan0`) became worms, the boss `DLL_Region` became Cerberus, and every Nova Skeleton (`YA_SK7`, 25 per set file) became a bomber.

The package also carries Shanoa's Arma Custos glyph, added by another session. The Compendium has framework rows for all 20 Catacombs enemies without a HoD equivalent.

The only exe change in the test build is the test-install user-data isolation. There are no gameplay exe hooks: every enemy, soul and spell is its own module plus DLC data. The exe is rebuilt only because its module registry is compiled in (section 3).

---

## 2. How HoD runs a DLC enemy

- **Spawn `8224C478(name, x, y, …)`:** a name starting `DLL_` loads `<package device>:\dll\enemy\<name>.dll` through the generic DLL enemy `82250B78`. Every other name goes to a fixed, code-defined `{name, ctor}` table (`0x821DDC40`, 56 entries). A brand-new identity therefore needs either an exe hook (the first worm prototype) or a module (the DLC way). Modules won.
- **The row:** the spawned enemy's EnemyParam row is found by the same name (manager `[0x8291D8F4]`, maps `+0x2C` index → row, `+0x38` name hash → index), from base `EnemyParam.dat` and every DLC's `data/enemy/EnemyParam<pkg>.dat`. A DLC with a `data/enemy` folder gets flag 4 and has that file loaded.
- **Spawn cap:** spawn refuses more than 200 live enemies (`cmplwi 0xC8` on the manager list `+0x14..+0x18`). Stage loading ignores it, so chapter 14 sits at 223, but spawns during play are refused. The small worms became **shots** for this reason (section 5).
- **Host code:** HarmonyRecomp has each guest module recompiled to `harmonyrecomp_<name>.dll` ahead of time. It finds them by **guest path** (`module_registry.cpp`, e.g. `dll/enemy/dll_cm050.dll`), not by package, so a module can move between packages without an exe change.
- **The module is a real Xbox 360 PPC DLL** loaded from the package. The recompiled host code reads its data (strings, vtables, constants) from the loaded guest image. So data-only patches to the package's DLL (strings, words) need no codegen, while code changes go into C++ overrides.

---

## 3. Making a new module

There is no compiler for Xbox code, so every new enemy, soul or spell starts as a **copy of an existing module**, with C++ replacing behaviour.

1. **Rebase** (`modding/tools/xexrebase.py <template> <out> <base> <name.dll>`): fixes code `lis` pairs, data pointers, imports, the export table and the module name. A new name must fit the template's name field: `dllshotLearningCm068.dll` did not fit `dllshotSoulFCzombi.dll`'s slot (assertion in xexrebase), hence `dllshotLearnCm068`.
2. **Patch data in place** with the same or shorter lengths:
   - `xexpatchstr.patch(path, old, new)` for strings (sprite paths, names, sound bank names);
   - `xexpatchword.patch(path, addr, old, new)` for instruction or data words (shot IDs, attributes, vtable slots).
3. **List it** in `.setup/package/src/harmonyrecomp_manifest.local.toml` (`guest_path`, `file_path` = a copy under `assets/dlc/<content id>/dll/...`, `out_directory_path`).
4. **Codegen:** `rexglue codegen <manifest> --target <name>` with `REX_XEX_APPLY_PATCHES=true`. **`--target` truncates `generated/default/dll_targets.cmake` and `module_registry.cpp` to that one module.** The tools back both up and merge, keeping the old order (it keeps every other module's function-table address) and appending the new one.
5. **C++:** `.setup/package/src/src/<name>.cpp`, added to the target in `CMakeLists.txt` under `HARMONYRECOMP_POISONWORM`. Override a guest function with `REX_EXTERN(sub_XXXXXXXX) { … }` and call the original through `REX_EXTERN(__imp__sub_XXXXXXXX)`. Overrides reached through a vtable or export need no call-site rewrite.
6. **Build** the target (`poison_worm_module.build_target`). If the registry changed, **rebuild the exe** (`rebuild_recomp.py ON POISONWORM`, then `poison_worm.py install-exe`): without it the game crashes with "function not in function table".
7. **Calling the exe from a module:** guest indirect calls outside the module fall back to `rex::runtime::ResolveIndirectFunction`. Use `REX_CALL_INDIRECT_FUNC(fn)` on a copied `PPCContext`, with a fresh stack frame (`r1` lowered and the back-chain stored), setting **every** argument register the callee reads (section 14).

**Address slots:** modules are 0x80000 apart.
- 8-bit enemies run `0x88080000`–`0x89380000`; our enemy modules start after them.
- Shot modules sit at `0x83800000`–`0x856FFFFF`; ours start at `0x85700000`.
- The DLC bosses share `0x8BF00000` (one boss per stage).
- A copy's addresses are the template's plus a fixed delta: the bomber is "the worm + 0x80000" (update `0x893917E8` → `0x894117E8`, allocator globals `0x893B14A4` → `0x894314A4`).
- Next free: enemy `0x89480000`, shot `0x85D00000` (`0x85A80000`–`0x85C80000` are the Shanoa glyph pack's five glyph shots, 2026-11-24).

Tools: `poison_worm_module.py` (shared helpers), `poison_worm_shot.py`, `poison_worm_soul.py`, `cerberus_module.py`, `cerberus_shot.py`, `cerberus_soul.py`, `skeleton_bomber.py`, `skeleton_bomber_soul.py`. Each has `module`, `codegen` and `build`; `catacombs_dlc.py build|install` packs and installs everything.

---

## 4. Enemy module internals

Two template families were used: the **8-bit Bat** (`DLL_FCbat`, ordinary enemies) and **Legion** (`DLL_Region`, a DLC boss).

### Common base class (module object)

| Field | Meaning |
| --- | --- |
| `+0x9C`/`+0xA0` | target player position (written by the game) |
| `+0xA4`/`+0xA8` | own position |
| `+0xAC`/`+0xB0` | velocity, **px/s**, applied by the exe (confirmed: 7.5 px/s moved 7.5 px a second) |
| `+0xFC` list | sound cues (section 11) |
| `+0x1C8` list | shot requests (section 5): `+0x1CC` begin, `+0x1D0` end, `+0x1D4` capacity |
| `+0x1DC` | body contact attack attributes (vtable `+0x220`); OR `0x4000` for poison |
| `+0x1E0`, `+0x1F0` | values Legion copies into requests (`+0x1F0` = attack) |
| `+0x2B8` | main sprite request |
| `+0x2C8` | the exe enemy object (Legion: its 31 sprite layers at `+0x84 k`) |

Module globals hold the **game allocator/free** pointers, set by the game at load (Legion `0x8BF31564`/`68`, worm `0x893B14A4`/`A8`, bomber `0x894314A4`/`A8`; r3 = size or pointer).

### 8-bit Bat template (worm, bomber)

- **Factory and vtable:** factory = export 1 (worm `0x893913F0`), vtable `0x89381D90`, object `0x44EC` bytes.
- **Slots:**
  - slot 1 = a **shared empty `blr`** (`0x893917E0`), also used by other vtables and the module startup table (r3 = 0 there). Override it only for objects the factory just made, or Chapter 1 crashes.
  - slot 2 = spawn setup (`0x893915A0`); slot 7 = per-frame update (`0x893917E8`, f1 = frame time).
  - slots 31/32 = the game's hit and death callbacks, which set `+0x44D2` (hit) and `+0x44D3` (dying).
- **State:** `+0x44C0` (0 hang, 1 fly, … 4 dying). A non-lethal hit in state 0 flies the Bat (animation 1); both our modules **absorb `+0x44D2`** to keep their own behaviour.
- **Floor walking ("GiveGravity",** copied from the 8-bit Skeleton's slot 2): `+0x229` = 1, bytes `+0x268..+0x26B` = 1, floats `+0x23C..+0x254` = 12, 0, −34, −8, −14, 8, −14, terrain mask `+0x44A0` = `0x24012` (every 8-bit floor walker sets it; flyers 0), sprite `+0x66` = 1.
  - **The exe adds no gravity:** the module sets `+0xB0` itself (600 px/s², capped).
  - **Contacts** the exe writes: `+0x258` floor, `+0x25C` ceiling, `+0x260`/`+0x264` left/right wall.
  - The foot point `+0x4410`/`+0x4414` = position + 8, so **floor walkers rest 8 px above the floor**; sprites are drawn 8 px lower to compensate.
- **Animation switch** (sprite request `+0x2B8`; it took many tries):
  - Write `+0x00` = animation (u32), `+0x54` = 0.0, `+0x2B` = 1, `+0x28` = 0, `+0x1C` = 1 (apply) and **`+0x10` = 1.0 (playback speed)**, once per change. Speed 0 freezes on one frame; re-sending every frame restarts frame 0.
  - The exe advances `+0x04` ticks and `+0x08` frame. `+0x30` = 2 mirrors (faces right for left-facing art).
- **Death:** state 4 hides the sprite, sets `+0xAD` (the game's death effect) and waits for `+0xAC`. Both enemies run their own CotM death first, then hand over to it.

### Legion template (Cerberus)

- **Vtable** `0x8BF01E60`, 309 slots: 1 preload `0x8BF11A18`, 2 setup `0x8BF11B08`, 3 draw setup `0x8BF12090`, 6/83 online sync (bosses only), 7 update `0x8BF12548`, 31/32 hit/death (`0x8BF13798`/`0x8BF13810`), 103 voice bank name.
- **Layers:** Legion draws **31 sprite layers** on the exe object (`+0x2C8`, 0x84 apart: core + 30 corpses).
  - On these layers `+0x00` is a **frame number**, not an animation (a calibration video proved it), so Cerberus is animated frame by frame in C++.
  - Layers 1–30 must be hidden (`+0x29` = 0, also in slot 3).
  - Other layer fields: `+0x1C` apply, `+0x30` mirrored (u32), `+0x38`/`+0x3C` scale, `+0x48`/`+0x4C` offset, `+0x50` rotation (radians), `+0x5C` palette (u16).
- **Death:** Legion's hit handler `0x8BF12D78` breaks corpse groups (flying copies drawn with the parent's sprite = "many Cerberuses") until mask `+0x44C4` = `0x1FF`, then runs the core death `0x8BF12F98`, which ends the fight and gives the boss chest. Setting `+0x44C4 |= 0x1FF` around slot 32 skips the corpses and keeps the chest. Legion's update keeps running underneath for the chapter-clear path.
- **Leftovers:** Legion's leftover requests are stripped from `+0x1C8` during the death.

---

## 5. Shots: requests, registry, wrappers, puppets

### Requests (enemy → shot)

An enemy appends **60-byte requests** to `+0x1C8` (grown with the module allocator). The generic DLL enemy update `82252BB0` fires them every frame and clears the list.

| Offset | Meaning |
| --- | --- |
| `+0x00`/`+0x04` | position |
| `+0x10` | category (11 = enemy shot; 0 = soul; 8 = Charlotte spell) |
| `+0x14` | shot ID |
| `+0x18` | facing word: free for module use (it reaches the shot, see below) |
| `+0x24` | power (Legion: `[+0x1F0]` × factor) |
| `+0x28` | attack attributes (`0x40000000` enemy side; `0x100` fire, `0x400` lightning, `0x4000` poison) |
| `+0x2C` | `[+0x1E0]` |
| `+0x30` | path byte: 0 = registry path (`82486AB0` + allocate `0x1CC` + `8248DB90`), 1 = skill factory |
| `+0x34`, `+0x38` | 65.536 × 18; `[[+0x2C8] +0x18]` |

**Preload:** slot 1 queues one request per shot type (read at build time by `82250F78` → `8248A690(category, ID)`). Cerberus preloads both its puppet shot and the Lightning Orb shot.

### The registry and info block

Every DLC shot module declares itself through its **info block** (object vtable `+0x60`, a tiny function writing a struct). The registry `82486AB0(category, ID)` is a linear list of 424-byte records (index → `+0x16C` of the shot):

| Info `+` | Meaning | Example |
| --- | --- | --- |
| `0x00` | category | 0 soul, 8 learning spell, 11 enemy shot |
| `0x04` | shot ID | soul index, learning index, any 32-bit ID for enemy shots |
| `0x08` | attack attributes | `0x42` strike (R. Zombie), `0x4000010A` (8-bit fireball) |
| `0x14` | **learnable** byte | 1 for Death's soul shot and Deathscythe |
| `0x18` | learning index | 25 = Deathscythe |
| `0x1C` | name pointer | |

Patch these with `xexpatchword` (`li` instructions): R. Zombie's block is at `0x842119D0`, its ID at `0x842119E0`, attributes at `0x842119EC`, category/learnable register at `0x842119DC`.

### Two objects per shot: wrapper and module object

| Object | Fields |
| --- | --- |
| **Wrapper** (exe, 0x1CC bytes, base ctor `82481D60`, init `8248DB90`/`8248E1C8`; a hit-record class) | `+0x04` handle, `+0x08` flags (`0x08` player-owned, `0x10` enemy-owned, from the owner's flags), `+0xA4` owner handle, `+0xB8`/`+0xBC` what its last contact struck, `+0x118` learnable item, `+0x16C` registry index, `+0x170` the request's `+0x18`, `+0x180` the module object, `+0x1C8` registry record |
| **Module object** (`r3` in module code) | `+0x5C`/`+0x60` position, `+0x64`/`+0x68` velocity px/s, `+0x204` level, `+0x21C` request `+0x18` (Legion body shot), `+0x258` sprite request, `+0x264` layer list, `+0x298` wrapper handle (slot 305 setter), class-specific state after |

- **Handle → object:** `[0x8291D9F0] +172` → 16-byte entries `{handle, object}` at `(handle << 4) & 0xFFFF0` (bounds `+0xAC..+0xB0`).
- **Never write wrapper fields on the module object:** writing `+0x118` there corrupted it and crashed.
- **The R. Zombie soul class does not keep `+0x298`** (always `FFFFFFFF` in its update). Our soul and spell code therefore finds the wrapper by scanning the handle table for the entry whose `+0x180` is the module object, then caches it.
- **Setup calls update early:** a module's setup (slot 4) runs its update once **before** the wrapper is linked. Code that needs the wrapper waits a frame, with a 60-frame give-up that hands the shot back to the template.

### Puppets

For projectiles with CotM behaviour, the **enemy simulates them** and the shot only follows. Used by Cerberus's beam, orbs, bolts and explosions, and by the bomber's bombs.

- **The table:** the enemy allocates a 32-row table in guest memory. Each row is 32 bytes: x, y, animation (`0xFFFFFFFF` = remove), flags (bit 0 mirrored), rotation, x scale, y scale.
- **Firing:** each shot is fired with request `+0x18` = `table | row`.
- **The shot module** is Legion's falling body (`dllshotRegionHuman`) copy. Every frame it sets velocity = (row − position) / dt and writes its sprite request `+0x258`: `+0x00` animation, `+0x1C` apply, `+0x29` shown, `+0x30` mirror, `+0x50`/`+0x38`/`+0x3C` rotation/scale. It hides extra layers. On remove it sets state 4 and lets the template destroy it.
- **Hit boxes come from the sprite frame shown**, so harmless frames carry no boxes and damaging ones do.
- **Shot sprites take animation numbers** (unlike Legion's body layers). The shot sheets are padded to 128 animations because Legion's body shot asks for up to `0x76`.
- **Legion's body shot rests 16 px above floors** (the worm's shot sprite shifts frames 16 px down).

### The skill factory

`82487EF8(kind, ID, owner handle, &xy, facing, 0, level, 0)` **returns a handle**, not an object. It is what Soma's own cast uses (`824501D0`: kind 0, soul index, player `+4`, position, facing from vtable `+648`, level − 1). Kinds over their base ranges (souls past base, learning past 22) go to the registry path. The Lightning Orb's bolt pieces are extra shots of the same module made this way, owned by the caster.

---

## 6. The three enemies

### Poison Worm (CotM 50) — `DLL_Cm050`

- **CotM:** parent actor `0x160`, child `0x161`, stats HP 120 / ATK 30 / attack flags `0x46` (element 6 poison + status `0x40`).
- **Hanging mass:**
  - It creeps along the ceiling at 0.125 px/tick within ±32 px of home, re-aiming every 2–4 s.
  - It releases small worms in bursts of 4 (20–40 ticks apart, then a 210-tick pause) while the player is below, within 96 px across and 156 px down. At most 12 are alive.
- **Small worms** are **enemy shots** (`dllshotCm050w`), not enemies, because of the 200 cap.
  - They fall, land, crawl at 9.375 px/s, turn at walls, last 20 s and poison on touch (attributes `| 0x4000`).
  - Debris chunks and explosions are the same shot module, marked through request `+0x18` (2/3 chunk, 4 explosion).
- **Poison:** the module's body flags `+0x1DC | 0x4000`. On the player side `0x4000` = poison and `0x2000` = curse, the opposite of Nathan's enemy-side table.
- **Death:** in place; every 6 ticks a CotM explosion (effects sheet `0x084548A4`, palette `0x08453F00`) and a chunk, for 60 ticks; then the Bat's death puff.
- **Placement:** at the designer's Moldy Corpses, moved up to the ceiling underside straight above (`.hit2`, same room).
- **Stats:** HP 22, attack 4, poison immune (Compendium eye icon).

### Cerberus (CotM 68) — `DLL_Cm068`

- **Spec:** `research/cerberus/CERBERUS_SPEC.md`: actors `0x174`–`0x17E`.
- **Art:** the body is a streamed sheet (`0x083C72AC` parts, `0x083C782C` tiles), composed with the head turned to 31 beam angles plus walk, rear, crouch, leap and lowered poses. The projectiles are enemy 68's own sprite row.
- **AI (60 ticks/s):** sleep, then walk/leap loop, then an attack pick:
  - **laser:** jump to the second ledge, a solid stretched beam (one rotated shot plus 25 invisible hit pieces) sweeping from below to about 45° up, head easing with the beam;
  - **lightning orbs:** they rise, sway and rain bolt columns that reach the floor.
- **Constraints the user set:** no jumps while on ledges; the bolts reach the ground; the beam has no seams.
- **Palettes per attack:** white for the laser, pink for the orbs.
- **Orbs and bolts are Lightning Orb shots** (category 8 ID 26, the spell module itself), so Charlotte can learn them (section 8). They follow their rows through wrapper `+0x170`. The beam, flash and explosions stay `dllshotCm068` puppets.
- **Death:** rears up, flashes, two explosions every 4 ticks until 420, flickers from 330, gone at 450; the corpse-break skip keeps the boss chest.
- **Sounds:** own voice bank (section 11).
- **Stats:** HP 1200, attack 20, score 3000; soul (6, 117) at rate 0, given by the boss chest.

### Skeleton Bomber (CotM 7) — `DLL_Cm007`

- **Spec:** `research/skeleton_bomber/SKELETON_BOMBER_SPEC.md`: actor `0xC6` (with `0xC7` a variant), bomb `0xC8`.
- **Walk:** 0.25 px/tick. The turn timer restarts at 30–40 ticks when it was heading toward the player within 48 px or away while farther, else 10–15; walls turn it.
- **Throw:**
  - **Trigger:** every 150–210 ticks, with the player within 136 px across and 112 px up/down; otherwise the timer is quartered.
  - **Release:** the throw lasts 15 + 6 + 15 ticks, and the bomb leaves at the third frame, 14 px ahead and 24 px up from the feet.
  - **Bomb speed:** across, `min(dx, 160) / 136` px/tick; up, 2 px/tick plus `3 (dx + dy) / 496` when the player is above.
  - **HoD change (user):** the bomber turns to face the player when a throw starts. CotM keeps its walking direction and drops the bomb behind it when facing away.
- **Bomb:** gravity `0x16C1` / 65536 px/tick². It explodes on floor, wall or ceiling (fire `0x4000010A`), using CotM's growing explosion boxes (16 × 16, then 24 × 24, then none). In HoD it does not burst on touching the player, only on terrain.
- **Death:** bone-scatter animation (32 ticks), then the Bat's death.
- **Placement:** every `YA_SK7` record renamed `DLL_Cm007`.
- **Stats:** HP 4, attack 5; soul (6, 118) at 40/1000.

---

## 7. Souls

### Data

- **Table:** `data/item/soulset_dlc<pkg>.dat` = `"SOUL"`, version 1, row count, **first global index**, 0, then **60-byte rows** at file `+20`. Rows are placed by global index, so DLC load order does not matter.
- **Row fields:**

| Row `+` | Meaning |
| --- | --- |
| `0x00`, `0x04` | name / description index in the package's text groups 13 / 14 |
| `0x08` | character mask (Soma 1) |
| `0x0C` | type (1 = bullet) |
| `0x0E` | effect selector (26 = DLC shot module) |
| `0x10` | power (s16) |
| `0x12` | element (slash 1, strike 2, pierce 4, fire 8, ice 0x10, lightning 0x20, holy 0x40, dark 0x80) |
| `0x2A` | **MP, shown and spent** (`+0x2E` is not it) |
| `0x30` | icon cell (`0x15` bullet) |

- **Items:** soul item = `0x673 + index`. Global indexes: base 0–52, DLC 53–89, Nathan 90–110, familiars 111–115, ours 116–118.
- **Getting them:**
  - an enemy row's `+0x24` = (6, index) with rate `+0x2C` (per mille; the Compendium shows it);
  - or, for bosses, rate 0 and a boss chest entry (official DLC bosses do this);
  - the chest roll filters by character, so only Soma receives souls.

### Modules

All three are copies of the 8-bit **R. Zombie soul** (`dllshotSoulFCzombi`, vtable 356 slots; slot 4 setup, 9 update `0x84211D38`, 16 "end now"). Their info blocks are patched to (0, index), with the attributes for the element.

| Class field | Meaning |
| --- | --- |
| `+0x318` | state (1 airborne with 640 px/s² gravity, 2 walk, 3–5 end and destroy) |
| `+0x320` / `+0x32C` | lifetime timer and limit (limit 3 + 0.25 × level s; level = `+0x204`) |
| `+0x324` | direction (±1.0) |
| `+0x328` / `+0x329` | end flags (slot 16) |

- **Taking over:** override slot 9. While the shot is ours, never run the template's update (so hits do not end it). To end it, push `+0x320` past `+0x32C` and let the template's update destroy it, drawing a blank frame.
- **Poison Worm soul (116):** worm thrown from the hand (90 / −210 px/s), then the template's own floor walk at 24 px/s; lifetime 8 + 0.5 × level s; poison `0x2042`.
- **Cerberus soul (117):**
  - the orb starts at the hand, rises 6 px/tick up to 112 px (stopping 12 px under a ceiling), swells, then sways and rains bolt columns every 12 ticks for 90 + 10 × level ticks;
  - each bolt piece is another shot from the skill factory, so it pierces (each piece hits once) and goes down to the first floor (up to 12 × 32 px);
  - power 40 per piece, 24 MP, lightning.
- **Skeleton Bomber soul (118):**
  - one bomb lobbed (3 forward, 2.5 up, CotM gravity) that explodes in the CotM blast on the first enemy or terrain;
  - power 90, 12 MP, fire.
  - Slot 16 is **not** called on hits. The bomb instead watches its wrapper's `+0xB8`/`+0xBC`, which the contact callback `82484918` writes when the shot strikes something. That fix is untested.

---

## 8. Charlotte's spells: learning by guarding

- **Table:** `data/item/learningset_dlc<pkg>.dat` = `"LERN"`, 1, count, first index, 0, then **58-byte rows** at `+20`. The fields are the glyph row's, 4 bytes earlier:

| Row `+` | Meaning |
| --- | --- |
| `0x00`, `0x04` | name / description text index |
| `0x0C` | element (as souls) |
| `0x1C` / `0x1E` | power at level 1 / max |
| `0x24` | MP |
| `0x2A` | character mask (Charlotte `0x40`) |
| `0x2E` | icon |
| `0x34` | cast motion |
| `0x38` | rarity |

- **Indexes and items:** learning item = `0x745 + index` (category 8). Base 0–22; 8-bit DLC 23 R. Fireball (from Fishmen), 24 R. Summon Skeleton, 25 R. Deathscythe (from 8-bit Death); ours 26 Lightning Orb.
- **How she learns:** when a shot hits Charlotte's **guard volume** (flag `0x10`), `8244B258` → `8244B838` resolves the attacking shot's wrapper and checks flags `& 0x18`. If wrapper **`+0x118`** holds a category 8 item, it checks the owner (`82452CD0`) and permission (`823CA1E8`) and adds the item (`82459050`).
  - The shot init `8248DB90` fills `+0x118` from the info block (learnable byte, index).
  - **Only spell or soul modules fired by enemies are caught by her guard.** 8-bit Fishmen fire `dllshotFCfireball` (category 8, ID 23), and 8-bit Death fires his own soul shot (category 0, ID 78, learnable index 25).
  - Cerberus's first orbs, Legion-body puppets with `+0x118` set by hand, passed straight through her guard.
- **Lightning Orb:**
  - `dllshotLearnCm068`, category 8, ID 26. The patched category register also fills the learnable byte, so it is learnable as itself, like Deathscythe.
  - Behaviour is shared with the Cerberus soul (`src/cerberus_orb_spell.h`). A shot owned by an enemy (wrapper flags `0x10`) with a table marker in wrapper `+0x170` is Cerberus's orb or bolt and follows its row; anything else is a cast.
  - Power 8/40, 24 MP, lightning. **Confirmed in game:** learned by guarding, cast works.

---

## 9. The Monster Compendium

- **Row fields (EnemyParam, 96 bytes):**

| Row `+` | Meaning |
| --- | --- |
| `0x00` | enemy key |
| `0x04` | HP (× difficulty × player scaling) |
| `0x0C` | attack |
| `0x10` | defense |
| `0x18` | score |
| `0x1C` / `0x20` | items (category, index) |
| `0x24` | soul |
| `0x2A` | name index (text group 9; descriptions group 10) |
| `0x2C` | soul rate |
| `0x30`–`0x3E` | slash, strike, pierce, fire, ice, lightning, holy, dark (s16; negative weak, positive resists) |
| `0x40` / `0x42` / `0x44` | poison / curse / stone |
| `0x46` / `0x48` | item rates |
| `0x4C` | 1 = listed |
| `0x4E` | the number shown (No.) |
| `0x50` | name (`DLL_…` = module) |

  The page's icons, left to right: strike, slash, pierce, fire, ice, lightning, stone, holy, dark, poison (eye), curse (skull).
- **Keys:**
  - The DLC loader (`8224D464`) keys each row as **`0x38 + (package − 1) × 10 + row`**.
  - The key orders the list and indexes the save's kill counters, at `savedata.dat` `0x3700 + 4 × key` (u32), **below 256 only**. A row with a key of 256 or more is listed but its kills are never counted (package 23 gave the worm key 276).
  - Keys run on across packages: the 8-bit pack (04, 23 rows) fills 86–108, through 05 and 06.
  - Safe enemy packages are **09 and 10**. Package 10 holds keys 146–165 (19 Catacombs rows plus the worm), spilling into 11's block, which the official Julius pack never uses.
- **Numbers:** the highest number seen raises the list's length at load (`+0x290`), so new numbers need no exe change. Official numbers end at 92 (Fuma); the Catacombs rows are 93–112 (worm 93, bomber 95).
- **Pictures:** `data/enemy/dictionary/enemy_<key>.dds`, 384 × 272 DXT1 in Xbox byte order, transparent background. The CotM idle frame is drawn at up to 3× nearest-neighbour; Cerberus's is composed from his body, head and tail.
- **Rows without code are enough** for an entry: the loader maps every DLC row name to its package (`+0x5C`). A module is only needed once the enemy is placed.
- **Drops** must show in the Compendium (`+0x1C`/`+0x20`/`+0x24` with rates), at most two items per enemy.

---

## 10. Stage, text and item data

- **Chapter package:**
  - **Source:** the designer's `.hodchapter` (zip: `manifest.json`, `package/…`, `package.header`, `editor/level.hodlevel.zip`).
  - **Renumbering:** `catacombs_dlc.py` renumbers it from the editor's package 31 to 10. That covers the file names (`stageNN_*`, `mapNN_*`, `bgmNN_def`, `bwall`/`ewallNN_*`, `textresNN_*`, `000info/packageNN.dat`), the dds paths inside both `.arc` files, the def names, the wall gimmicks' picture pack, and the text IDs (`(package × 4) << 24 | 0x0C << 16 | index`: chapter name `0x280C0000`).
  - **Chapter number:** `stageNN_def.dat +0x20` = 14.
  - **Content ID:** `000000000000000000000000000000435400000A58` (tag "CT"). DLC file names over 42 characters break edits, hence `InstalledName`.
- **Set files** (`stage10_00_set.dat`, `_set_hard.dat`; `SSD*`):
  - **Enemy block:** header `+0x0C` offset, `+0x1C` count; 32-byte records: u32 param, u16 x in **half-pixels** (world x = x / 2), u16 y, char[24] name. Gimmick records (chests, walls) use world pixels.
  - **Gimmicks:** u16 params size, u16 x, u16 y, char[26] name, params.
  - **`treasureBox` params:** `+32` type (4 = boss chest), `+40` rank pair, then 8-byte `(u16 category, u16 index, u32 weight)` entries. The roll keeps only items the local character may use.
- **Terrain `.hit2`:** `*HT*`, u16 width, u16 height (cells), u32 data offset, then big-endian u16 cells of 16 px (high byte room, low byte collision: `0x03` solid).
- **Runtime terrain queries** (x, y as ints; **r5 = r6 = 0**):

| Address | Query |
| --- | --- |
| `823C2D80` | floor push (negative = px up out of a floor or one-way ledge) |
| `823C29C8` | ceiling |
| `823C2468`, `823C2720` | walls |

  Guard with `[0x8291D918]` (a stage is loaded).
- **Text** (`textresNN_<lang>.txrc`, six languages):
  - **Groups:** 9/10 enemy names and descriptions, 12 chapter/music names, 13/14 skill names and descriptions, shared by souls, spells and glyphs. Package 10's groups 13/14 hold: 0 Poison Worm, 1 Arma Custos, 2 Cerberus, 3 Lightning Orb, 4 Skeleton Bomber.
  - **Line break:** a literal backslash-n.
  - **Japanese:** kana only (kanji coverage of the font unchecked).
- **Item categories** (`821D4878` bases):

| Category | First item |
| --- | --- |
| 3 weapon | `0x33` |
| 4 guard | `0x227` |
| 5 subweapon | `0x60F` |
| 6 soul | `0x673` |
| 7 dark magic | `0x73B` |
| 8 Charlotte spell | `0x745` |
| 9 glyph | `0x80D` |
| 13 use item | `0x911` |

---

## 11. Sound

- **Banks:** official DLC enemies ship `data/sound/VX_ENEMY_<X>.xsb/.xwb` plus a `VXJ_` twin. The game asks the module for the bank through **vtable slot 103**, which returns the name pointer (Legion returns 0). Cerberus's slot 103 points at a Legion function the boss never runs, overridden to return the patched-in string `VX_ENEMY_CERBERUS` (the old PDB path at `0x8BF02D4C`).
- **Playing a cue:** append a 12-byte `{cue name ptr, x, y}` to module `+0xFC` (`+0x100` begin / `+0x104` end / `+0x108` capacity; cue name strings allocated once in guest memory).
- **Building the bank** (`cerberus_audio.py`):
  - **Audio:** cues rendered from the ROM's own sound sequences with agbplay (`research\agbplay-windows\agbplay\agbplay-cli.exe`), mono 22050 Hz PCM16, one shared gain to −1 dBFS.
  - **Volume:** the XACT volume byte follows FAudio's curve (80 = −14 dB, 110 = −8.6 dB, 180 = 0 dB); 110 after "a bit quiet".
  - **Size:** the sound heap is 16 MB and silently drops banks that don't fit.
- **Cerberus's CotM sound IDs:** howl `0x163`, leap `0x164`, growl `0x165`, laser `0x166` (`0xB3 << 1`), land `0x167`, flare `0x169`, death `0x186`. The bare `0xB3` at death is a game flag (`08007E24`), not a sound.
- **Not done:** the bomber's explosion (`0x18A`).

---

## 12. Reading CotM

- **ROM:** the user's own USA ROM only (SHA-1 checked); nothing from it is shipped. `nathan_paths.cotm_rom()`; disassembly with capstone in thumb mode with skip-data on (literal pools stop it otherwise).
- **Actors:** table `0x0866C788 + 4 × (type − 0x174)` (= `0x0866C1B8 + 4 × type`). A top function installs a state table at `+0x14` and dispatches on state bytes `+0x18 + depth` (depth `+0x22`).
- **Helpers** (`research/cerberus/helpers.md`):

| Address | Helper |
| --- | --- |
| `08011368` | set animation step |
| `08011EE8` | move with gravity |
| `08005E80` | play sound |
| `0805FAEC` | spawn actor |
| `08014848` | effects |
| `080057F8` / `08005820` | random |
| `08013B5C` | hit-stun check |

- **Enemy data** (per enemy index *i*):

| Table | Address | Contents |
| --- | --- | --- |
| stats | `0x080CB2B8 + 20 i` | HP, ATK, DEF, EXP, drops |
| attack | `0x080CBDD0 + 40 i` | flags and power per attack |
| graphics | `0x080CDAA8 + 16 i` | palette, BIOS-LZ77 4bpp tiles |
| sprite | `0x080CD400 + 12 i` | script, parts |

- **Sprite format:** parts are 8-byte OAM-like records (x, y, tile | bank << 12, flags: bit 0 ends a frame, 0x10/0x20 flips, shape/size); scripts are (u16 ticks, u16 frame) steps, `0x8000` ending an animation.
  - **Script frames are part indices**, and code starts animations by **step index** into the flat script (bomber: 0 walk, 5 throw, 9 bomb, 14 explosion, 27 death).
  - Units: speeds are 16.16 px/tick, so `0x4000` = 0.25 px/tick (×60 for HoD's px/s).
- **Art pipeline:** `cotm_sprites.py` (generic decode, pictures), `poison_worm_art.py`, `cerberus_art.py` and `skeleton_bomber_art.py` (HoD `.opd`/`.col`/`.csr` from a template sprite's headers, 128 × 128 4bpp pages, one part per frame bounding box, hit boxes per frame).
- **Attack flags** (`cotm_enemies.json`): low nibble = element, `0x40` = status, `0x10` = knockback. The enemy manifest lists all 112 enemies with actors, placements and planning switches.

---

## 13. Testing and debugging

- **Test copy only:** `HoD Test - Poison Worm`, own `userdata\`, netplay off. Worm builds force the user data next to the exe however they're launched. Never launch or close the game from tools; build, install, ask the user to test.
- **Test items go straight into the save:** `savedata.dat` (0x3B00 bytes, no checksum), inventory byte at **`0x3E8 + item ID`** = copies << 4 | flags (3 = owned and seen). Back up first. `cerberus_soul.py grant` and `skeleton_bomber_soul.py grant` do this. Don't add test items to chests.
- **Logs:** `logs/harmonyrecomp_NNN.log`, with tags `[pworm]`, `[cerb]`, `[cerb-soul]`, `[cerb-spell]`, `[bomber]`, `[bomb-soul]`. The useful lines are created, firing, state changes, and the first N of anything frequent.
- **Crash reports** (`crash_*.txt`) give host RVAs. To map them to guest functions, read each host DLL's `ReXModule_Register` code: `mov edx, <guest address>` followed by `lea r8, [rip + <host function>]` pairs. Sort the host addresses and take the nearest start below the RVA.
- **Throwaway guest-memory probes** (a read-only script against the running game) settled the animation fields.

---

## 14. Pitfalls, in the order they bit

1. **Codegen `--target` truncates the shared target and registry files:** always merge.
2. **Exe not rebuilt after a new module:** "function not in function table".
3. **Shared empty functions:** the Bat's slot 1 `blr` is used by other vtables and the startup table, so overrides must know their object.
4. **The 200-enemy spawn cap:** use shots instead of spawned enemies.
5. **Animation requests:** speed `+0x10` = 1.0 and send once; Legion's layers take frame numbers, not animations.
6. **Floor walkers rest 8 px up; Legion's body shot 16 px up:** shift the art.
7. **Player-side status bits** differ from the enemy-side table (`0x4000` poison, `0x2000` curse).
8. **Compendium key ≥ 256 never counts kills:** choose the package number by key range.
9. **31 Legion layers:** hide 1–30, or fragments stay; facing at `+0x30` is a u32.
10. **Legion's death breaks corpses** into copies; skip with `+0x44C4 |= 0x1FF`.
11. **Wrapper vs module object:** `+0x118`, `+0xA4`, `+0x04` are wrapper fields.
12. **Terrain queries take four arguments:** leftover r5/r6 crashed `823C29C8` → `823C2720` (write to guest `0x471`).
13. **Setup runs the update before the wrapper link exists;** the R. Zombie class never keeps `+0x298`.
14. **Copied 8-bit modules still named `DLL_FCcommon/p_FCcommon.opd`:** the game looked the 8-bit DLC's shared effects sheet up in our package first and reused the failure, so Charlotte's R. Fireball lost its sprite in every chapter. Every 8-bit copy now redirects that path (`poison_worm_module.FC_COMMON`).
15. **Her guard only catches enemy-fired spell or soul modules,** not plain enemy shots.
16. **Soul slot 16 is not a hit callback;** use wrapper `+0xB8`/`+0xBC`.
17. **Module name length is fixed by the template.**

---

## 15. Status and open items

- **Confirmed in game:**
  - **Worm:** all behaviour, poison, death debris and explosions, the Compendium entry.
  - **Cerberus:** all visuals, AI, attacks, death with chest, sounds.
  - **Charlotte's Lightning Orb:** learn and cast.
  - **Cerberus soul.**
  - **Skeleton Bomber:** behaviour and art; face-before-throw build untested.
  - **R. Fireball fixed.**
- **Untested:** the bomb soul's explode-on-enemy fix.
- **Not done:**
  - the bomber's explosion sound;
  - CotM's small death puffs for the bomber;
  - bombs bursting on the player;
  - the worm soul's 1/2/3 worms by level;
  - real drop rates and elements for the Catacombs rows;
  - AI for the other 16 Catacombs enemies.
- **Online co-op is unverified for all of it.** Damage applies on the owner's machine as natively, but the module AIs use their own random numbers and simulate projectiles locally, so two machines may disagree. A proper fix would follow HoD's native enemy sync or the spawn-event pattern from Shield Rod/Nathan (`NATHAN_LESSONS_FROM_SHIELD_ROD.md`).
- **Making package 10 build as a normal self-contained DLC** (C++ carried in the package's source) is possible and deferred.

---

## 16. Reference tables

### Modules (package 10)

| Module | Base | Overrides (guest) | Source |
| --- | --- | --- | --- |
| `DLL_Cm050` | `0x89380000` | factory `893913F0`, slot 1 `893917E0`, slot 2 `893915A0`, slot 7 `893917E8` | `poison_worm_module.cpp` |
| `dllshotCm050w` | `0x85780000` | setup `85791AB8`, update `85791D40` | `poison_worm_shot_module.cpp` |
| `dllshotSoulCm050` | `0x85700000` | update `85711D38` | `poison_worm_soul_module.cpp` |
| `DLL_Cm068` | `0x8BF00000` | slot 1 `8BF11A18`, 2 `8BF11B08`, 3 `8BF12090`, 7 `8BF12548`, 31 `8BF13798`, 32 `8BF13810`, 103 → `8BF13F90` | `cerberus_module.cpp` |
| `dllshotCm068` | `0x85800000` | setup `85811AB8`, update `85811D40` | `cerberus_shot_module.cpp` |
| `dllshotSoulCm068` | `0x85880000` | update `85891D38` | `cerberus_soul_module.cpp` + `cerberus_orb_spell.h` |
| `dllshotLearnCm068` | `0x85900000` | update `85911D38` | `cerberus_spell_module.cpp` + `cerberus_orb_spell.h` |
| `DLL_Cm007` | `0x89400000` | factory `894113F0`, slot 1 `894117E0`, slot 2 `894115A0`, slot 7 `894117E8` | `skeleton_bomber_module.cpp` |
| `dllshotCm007` | `0x85980000` | setup `85991AB8`, update `85991D40` | `skeleton_bomber_shot_module.cpp` |
| `dllshotSoulCm007` | `0x85A00000` | update `85A11D38`, slot 16 `85A12038` | `skeleton_bomber_soul_module.cpp` |

### IDs

| Thing | Value |
| --- | --- |
| Enemy shot IDs (category 11) | worm `0x4050`, Cerberus `0x4068`, bomber `0x4007` |
| Souls (category 6) | 116 Poison Worm (`0x6E7`), 117 Cerberus (`0x6E8`), 118 Skeleton Bomber (`0x6E9`) |
| Charlotte spell (category 8) | 26 Lightning Orb (`0x75F`) |
| Compendium (package 10) | keys 146–165, No. 93–112: worm row 0 (key 146, No. 93), bomber row 2 (148, No. 95), Cerberus row 14 (160, No. 107); the rest in CotM index order |
| Package | 10, chapter 14, content ID tag "CT" |
