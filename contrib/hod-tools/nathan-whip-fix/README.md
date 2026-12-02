# Host Nathan's whip (for the host-Lua Nathan, v8 and later)

**Report (a player, 2026-12-02):** since the host-Lua Nathan (HoD Tools 0.6.0/0.6.1, Nathan v7-v9), his sprites and
animations don't match, the card effects sit above him, and his hitbox is much shorter than it looks, even with no
cards. Your compiled Nathan in this repository is right.

## Cause

1. **His whip was Simon (8-bit)'s.** The host package copied Simon's whip row unchanged (sprite ids `0xFFACABAA` =
   `p_wpaa`-`ac`, Simon's visible chain and Simon's hit clips) and copied that art into the package. Nathan's body
   frames already draw his own whip, so players see two whips, and the hit area is Simon's short one. The compiled
   Nathan's row names `0xFFF2F1F0` = `p_wpf0`-`2`: your invisible whip, whose hit clips fit his drawn whip and whose
   clips 2-32 are the card pairs' whip shapes.
2. **The card pairs' whip shapes never switch on.** `dss.lua` calls `hod.weapon_clip(p, clip, 0x91)`. 0x91 (145) is
   the compiled package's whip row; the host package's row is 0x95 (149), so the filter never matches.

## The fix (`nathan_host_whip.diff`)

The diff is against HoD Tools' own builder and its copy of `dss.lua`/`dss.json` (older than your v8), so it won't
apply to your tree as is. The changes to carry over:

- **Host weapon row:** `"sprites": 0xFFF2F1F0` on the host whip row. The `sprites` key on host table rows is new in
  HoD Tools after 0.6.1.
- **Whip files in his own package:** `p_wpf0`-`2.opd`, `c_wpf0.col` and `f_wpf0.csr` go in his package's
  `data/opd/weapon/wp/`. The game looks for a DLC row's weapon sprites in the package that holds the row.
- **No game-file copies of `p_wpf*`:** drop the new-file overlays for them. An installed package holding the same
  paths makes the Mod Loader call the mod incompatible. Also drop `hod.sprite(".../p_wpf0.opd")`: the game loads
  `p_wpf0` for the whip itself, and `palette_of "p_wpf0"` finds it.
- **`dss.json`:** new key `"whip_row": 149` (your host row; use yours if it differs).
- **`dss.lua` (around the `weapon_clip` call):** `hod.weapon_clip(p, clip, S.whip_row)`. When the value is missing or
  out of range, pass nil (any row).

## Per-frame whip hitboxes (your request 3)

Not built. The hit area is the clips inside `p_wpf0`-`2`; once the row uses them (above), your builder can write
16-24 px bands along the stroke per frame and clip (Mercury's clips 2-31 too). `dss.lua` needs no change for it.

## Not tried in the game

Check whip reach against a penned enemy, Mercury + Salamander's whip, and that only one whip is drawn.
