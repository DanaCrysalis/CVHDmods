# Rusty: technical notes

Character 13, package 23 (content id `000000000000000000000000000000525500001758`), built on Julius. State as of 2026-12-01.

## Character

- Whip weapon 0xA4 (item 0xD7, permission mask 0x1000, sprite 0xE0 = `p_wpe0`), row cloned from the base `weaponset.dat` row 0x7B. Def text ids 0x5C06/07/08 (full name "Rustea Sprincul", bio, short "Rusty"); whip text groups 0/1.
- Julius is ID 4, package 11. `dllJulius` base 0x832D0000, image 0x80000, rebased to 0x83750000 (+0x480000). The ID function 832E16D8 is patched to `li r3,13`. Hard-coded paths patched: `p_wpa9` -> `p_wpe0`, `p_juli` -> `rusty/p_rusty`, `VX(J)_JULIUS` -> `VX(J)_RUSTY`. The whip sprite loads from the base `assets/data/opd/weapon/wp`, so the install copies `p_wpe0` there.
- Vtable 832D2E40: entry 3 frame wrapper (-> 83761238), 153 motion-table callback (-> 83761308), 13 set position, 265 ability, 269 grab. Motion table -> 0x837522B8 (268 × 8). Motions: 6 -> slot 30 taunt, 187 -> 14 whip, 193-196 -> 34-37, 75/76 -> 38/39, 232/258 -> 43, 259/260 -> 44/45, 252 -> 26 hold-Up loop.
- Player fields: +532 Magnes point (-1 none), +0x248 motion, +0x250 facing, +88 stats (HP +4, MP +8, boots +388), +564 frame time, +0x60 -> +12 input (Up 4, attack 0x20|0x40, RB 0x100).
- Body sprite: Julius's 49 animations at 48 px (her height), hitboxes kept; extra slots 49 twirl, 50 pose, 51-59 the hasted whip copies, 60 blank. `p_wpa9` = 9 clips × 15 steps; frames 0/1 are chain links drawn by code (hers: a 4×4 solid square), clip frames from 2; her `p_wpe0` has 18 clips (9-17 hasted, 18 the hasted clip 31). Arm-turn pseudo frames rotate only her arm for diagonals. Slide = frame 77 turned 24°. Body scale "option D" (`--match shanoa --slim 0.845`).
- Def (`player_rusty.def`, cloned from Julius's): collection mode 2 (mastery levels) at +0x8C, count +0x8D, item IDs from +0x90 (six slots). Hers: count 4, items 0x623-0x626, so the whip's ATK (8245D178: base + (max − base) × collection / total) and hit level (8244D4E8 via 824702F0: level 2 at 20, level 3 when complete) follow her sub-weapons' mastery.

## The haste (Time Slow)

HoD makes an attack faster by playing a **shorter animation**, never by scaling a clock (as Nathan's Mercury whip rewrites the motion table). An animation's length is the sum of its step ticks: Julius's whip body steps are 3,3,2,2,2,2,1,1,1,4,4,6 = 31 ticks.

- `rusty.py` builds a hasted copy of every whip body slot (`FAST_SLOT`: 14 -> 51, 16 -> 52, 18 -> 53, 34-39 -> 54-59; 31 ticks -> 19) and of every whip clip (`FAST_CLIP`: 0-8 -> 9-17, 31 -> 18), ticks divided by `HASTE_SCALE` 1.6, at least 1 per step; body and strand scale together so the strand stays in her hand.
- `rusty_voice.cpp` rebuilds her per-player motion table copy at owner +0x74 from the module's original (`MotionTable`), swapping each whip slot for its fast copy, when the haste starts or ends.
- The strand (`p_wpe0`) clip is chosen inside the shared weapon code, so the body swap alone desynced it. Nathan's DSS solved the same problem for his whip geometry: the shared calls 824699B8 (animation start) and 82469D18 (collision query) are scoped (`WeaponScope`: component +72 -> weapon entity, a whip when weapon +0x88 == 0x91 and +0x8C == 1 -> owner +0x2C -> player component) and inside that scope the clip lookups 823D31C8 and 823D4098 remap the clip. Those overrides live in `nathan_dss_damage.cpp`; with the rusty section they also set her as the whip player (`rusty_haste_guest.h SetWhipPlayer / HastedRusty`) and add 9 to the clip while her haste runs (`FastWhipClip`).
- Her movement: `rusty_time_scale.cpp` scales the frame time her player tick 82446AD8 receives by 1.6.

Ruled out for the whip by measurement (do not retry): component frame time +564; the player tick's f1 at 1.6× (her motion timer scaled, the whip still took 31 frames); the playback rate +32 of the body animation object at entity +44. 823D3330 advances that object with the global frame seconds, never her scaled ones.

## Player time and animation

- Frame seconds reach a player in one place: 82446AD8(player entity, f1). It hands f1 to 82453680, 8244DF80, 824495E8, 8244F410, 8244E798, 8244FFF8 and to the component's frame-time setter (vtable slot 7: `stfs f1,564(r3)`). 82447D40 is the entity's other per-frame pass.
- Component vtable slots (`dllRusty` 83752E40): 3 update, 7 frame time, 10/11 float setters (+708, +712), 97 `stb r4,4`, 99 `stw r4,28`, 153 motion table. Fields: +0x01C whip frame index, +0x020 whip clip step, +0x234 the frame's seconds, +0x238 time in the current motion, +0x248 motion, +484 and +504..+524 six countdowns.
- Animation objects: +12 sprite data, +32 rate, +28 loop flag, +104 clock, +20 derived step, +168/+172/+176/+180 step tables. 823D3330(obj, index, .., mode, f1) advances a free-running clock (`+104 += +32 * f1`, wrapped on the summed step delays). 823D2DF8(obj, index, time) returns the step at that time; 823D4098(obj, index) returns a clip's last frame.
- Module info block (category / ID / attack) at template 0x842119DC / E0 / EC. `dllRusty.dll` file offset = VA − 0x83750000 + 0x1000.

## Sub-weapons

- Items 0x623-0x626, SWPN DLC rows 20-23 (`subweaponset_dlc23.dat`). Row of 70 bytes: element +0x08, **ATK min +0x0E, ATK max +0x10, MP cost +0x14**, icon +0x1A, permission mask +0x22, name/description groups +0x26/+0x2A (text groups 13/14). Read this way HoD's own twelve rows are e.g. 4-24 MP 6, 8-64 MP 12. Rows: Chappy 8-40 MP 12, Time Slow 0-0 MP 50, Mind Slasher 14-56 MP 30, Shadow Dance 0-0 MP 70. The native MP charge applies, Astral Ring included.
- Base SWPN rows 0-5 lose bit 0x1000 (Julius's sub-weapons are not hers). Save slots: B, Up+B, Right+B, Down+B.
- Modules `dllshotSubRusty{Wing,Hour,Bomb,Shld}` at 0x85D00000 / 85D80000 / 85E00000 / 85E80000, made from the R. Zombie soul module like the glyph pack's. Next free shot slot 0x85F00000; module names at most 23 characters.
- Mastery for the two buffs: once a second (`kMasteryEveryTicks` 60) both modules call the native awarder 8245D008(owner handle, category 5, row 21 / 23), as Arma Custos does for a buff with no hits. Only on the owner's machine (owner +0x930 == 1).
- Haste and shield state are published per player / entity (`HARMONY_RUSTY_HASTE_<player>`, `HARMONY_RUSTY_SHIELD_<entity>`) and read by the exe.
- Shadow Dance afterimages use the silhouette sprite `rshld`, which mirrors her body; `kSlots` in `rusty_shield_module.cpp` and `SHIELD_SLOTS` in `rusty_subweapons.py` must equal her body's animation count (60).
- Icons: package 23 ships `icon23_*.dds` merged from the highest other package; rerun `rusty.py package` after icon changes elsewhere.

## Audio and disk formats

- 16 kHz, 4-bit linear, high nibble first. GAMES 0 Mind Slasher, 1 Shadow Dance, 2 Time Slow, 3 death; CLEAR 0 "Yatta!"; the owl is silent. Bank `SE_RUSTY`, loaded by `rusty_audio_guest.h`. `rusty_audio.py listen` writes every clip as WAV with an HTML page.
- HDI = 4096-byte header, FAT12 at 0x9400; files are `LZ\x1A` + u32 size LZSS (zero window, start 0xFEE); TBL = u16 count, pad, 12-byte entries (x, y, segment, offset, w, h) -> 1bpp mask + 4 planes; `*.RGB` = 16 × RGB4. PAGE1: strands 0-5 right, 6-11 mirrored, 12-16 up; owl 17-28.

## Build order after a change

Module constants: `rusty_subweapons.py module`, `codegen --all` (plain `codegen` skips modules already generated and keeps the old constants), `build`. Exe: `rebuild_recomp.py ON POISONWORM`, then `poison_worm.py install-exe` (game closed). Then `rusty.py package` and `rusty.py install`.

## Why native, not a .hodmod (2026-12-01)

The HoD Tools' behaviour API already has equivalents for most of her C++ (`hod.motion_map`, `hod.weapon_clip`, `hod.add_mastery`, `hod.modifier{stat="speed"}`, `hod.mute_native_voice`). The blockers: there is no Julius host template and a mod cannot bring its own; a `.hodmod` ships no guest DLL and nothing exe-side; seat 13 is Nathan's in the tools; and the loader has no PC-98 disk-image resource source. A Julius host template and an HDI resource source would turn a rewrite into a port.
