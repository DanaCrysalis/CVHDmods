# Nathan: summon area, online spin, Card Swap item (v9 and later)

**Pluto + Unicorn is done in v9** (`hodmods/tools/nathan_v9.py`): the `attack` answer is `{cancel = true, scale = 0}`
(cancel works in HoD Tools after 0.6.1; 0.6.1 ignores it and keeps your `scale = 0`), and a second, unfiltered `hurt`
handler cancels his native sub-weapons' hits through `hurt`'s new 6th argument `by`.

New engine calls in HoD Tools after 0.6.1 (generic; spec `BEHAVIOUR_API_SPEC.md`, last section). On older proxies they
do nothing and never raise:

- `hurt` gets a 6th argument `by`: the player behind the source, also for a native sub-weapon's or whip's hit.
- `hod.camera()` returns `x0, y0, x1, y1` (stage pixels, this machine's view) or nil. WASM: `camera(f64* dst) -> i32`.

## 1. Summon area (your bug notes: "the whole visible area, or at least 2x")

In the Lua v8, a summon strikes the art's particle boxes (`update_summon`, `SUMMON_ART.particles`); there is no fixed
320 x 180 box any more. If you want the summon to cover the view as well, add a strike over the camera's box inside
`update_summon`, after `power, elem` are set (no new top-level `local`: dss.lua is near Lua's 200-local limit):

```lua
local x0, y0, x1, y1
if hod.camera then x0, y0, x1, y1 = hod.camera() end
if not x0 then x0, y0, x1, y1 = p.x - 320, p.y - 180, p.x + 320, p.y + 180 end
local hw, hh = math.min(4096, (x1 - x0) / 2), math.min(4096, (y1 - y0) / 2)
summon_strike(p, (x0 + x1) / 2, (y0 + y1) / 2, hw, hh, power, elem, nil)   -- (its own repeat, 12 ticks)
```

That code runs on every visible tick of the summon (each new `now`), and for Black Dog (`a == 9`) this strike isn't
in `sm.strikes`, so it gives no heal or aura. The camera is this machine's, which is right for the owner's strikes. How strong that pulse is (and whether it
replaces the particle hits) is your balance call, so it isn't in v9.

## 2. Whip spin online

Nothing to change in the script. Built in HoD Tools after 0.6.1: the engine sends the owner's held attack to the other
machines (a small record while the button is down, refreshed every 0.5 s), and a remote copy keeps its held state while
that record is fresh, so the spin goes on there too. A lost release ends it within 1 s. Generic: every host character
with `held` rules. Needs two machines online to try.

## 3. Card Swap as an equipment item (your README's open list)

HoD Tools after 0.6.1 has a generic `"utility": 1` key on a host's `table-row` (weaponset): the row after the whip
becomes a utility row in the seat's Y slot. The tools' own last Nathan used it for Card Swap (row 0x96, item 0xC9, def
field `equip_1` = 0xC9, a one-time grant at Start). Not in v9; ask if you want the same lines.

Not tried in the game.
