# Nathan: Pluto + Unicorn sub-weapons and the summon area (host-Lua Nathan, v8 and later)

New engine calls in HoD Tools after 0.6.1 (generic; spec: `BEHAVIOUR_API_SPEC.md`, last section):

- An `attack` answer `{cancel = true}` now works: the hit is dropped (a whip hit does 0 damage to enemies and is
  refused on players; it still breaks breakables).
- `hurt` gets a 6th argument `by`: the player behind the source, also for a native sub-weapon's or whip's hit.
- `hod.camera()` returns `x0, y0, x1, y1` (stage pixels, this machine's view) or nil. WASM: `camera(f64* dst) -> i32`.

On older proxies these do nothing and never raise. Both snippets add no top-level `local` (your chunk is at Lua's
200-local limit).

## 1. Pluto + Unicorn: native sub-weapon hits cancelled too

Your `attack` handler's `{cancel = true}` now works as written. Native sub-weapons go through `hurt`, so add one
unfiltered handler (an enemy target never matches a character filter):

```lua
-- Pluto + Unicorn: his native sub-weapons' hits do nothing either (hurt's `by`)
hod.on("hurt", function(target, source, amount, elements, status, by)
  if not by or by == target then return end
  local v = hod.vars(by)
  local s = v and v.dss
  if s and active_pair(by, s, PLUTO, 8) then return {cancel = true} end
end)
```

Use your own Pluto + Unicorn test in place of `active_pair(by, s, PLUTO, 8)` if v8 changed it.

## 2. Summons hit the camera's view

Where the summon's box is made (the fixed 320 x 180), inside that function:

```lua
local x0, y0, x1, y1
if hod.camera then x0, y0, x1, y1 = hod.camera() end
if not x0 then x0, y0, x1, y1 = p.x - 320, p.y - 180, p.x + 320, p.y + 180 end
local cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
local hw, hh = math.min(4096, (x1 - x0) / 2), math.min(4096, (y1 - y0) / 2)
-- hod.strike{owner = p, x = cx, y = cy, hw = hw, hh = hh, ...} as before
```

The camera is this machine's, which is right for the owner's strikes. Older proxies fall back to 640 x 360 around him.

## 3. Whip spin online

Nothing to change in the script. **Now built** in HoD Tools after 0.6.1: the engine sends the owner's held attack
to the other machines (a small record while the button is down, refreshed every 0.5 s), and a remote copy keeps its
held state while that record is fresh, so the spin goes on there too. A lost release ends it within 1 s. Generic:
every host character with `held` rules. Needs two machines online to try (local co-op has no remote copy).

These touch no line of the whip fix in `../nathan-whip-fix`, so both can go in together. Not tried in the game.
