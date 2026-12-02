"""Builds the drop-in Nathan mod (version 8) from the shipped one: hodmods/nathan/ is rewritten from scratch.

    python -I nathan_v8.py          write hodmods/nathan/ and pack hodmods/out/nathan.hodmod

The decided numbers of bug_notes.txt (docs/BUG_NOTES_RESEARCH.md, user decisions 2026-11-26). Attribute order:
Salamander, Serpent, Mandragora, Golem, Cockatrice, Manticore, Griffin, Thunderbird, Unicorn, Black Dog.
  data (dss.json, settings.json)
    * damage_at_max 2.0 -> 1.5 (pair level 9 is worth x1.5 damage; healing and stat bonuses keep 2.0)
    * Uranus + Unicorn costs 50 MP (was 25), menu too
    * Pluto + Unicorn drains 20 MP a second (Final Guard's), was 5
    * Mercury + Black Dog STR 141 % -> 125 %; Mars + Black Dog x2.0 -> x1.5
    * Apollo + Black Dog no longer piercing (it sticks, below)
    * the Tackle: 1.0 x the whip's attack (was 1.75; the Lua Tackle has no pair growth already)
  code (dss.lua)
    * piercing shots (and Diana + Golem's ground wave) hit each enemy once per shot, not every 4 frames
    * Apollo + Black Dog: x1.5 (was x4), a sticking orb that hits its enemy every 0.5 s for the rest of its 4 s
    * Diana + Black Dog x1 (was x2); Jupiter + Black Dog's cloud x1 (was x2); Saturn + Black Dog's spin bonus up to
      x2.5 (was x4)
    * the held whip spin hits x0.25, Mercury + Griffin x0.63, Mercury + Thunderbird x1.0 (the x0.01 bug)
    * Pluto + Unicorn: Nathan can't whip while it is on (the input event drops the attack button), and any other hit
      of his is scaled to the minimum (0.6.1: the attack answer ignores `cancel`; `scale = 0` leaves 1 damage)
Not here (not decided yet, or not numbers): summon area, the planned DSS rework, Mars combos and hitboxes, Saturn
targeting, landing, online spin, the summon cancel.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
from hodmod_dropin import replace_once as rep  # noqa: E402

DIR = "files/behaviour/nathan_host/"
UNICORN, BLACK_DOG = 8, 9


def change_dss_json(d):
    d["damage_at_max"] = 1.5
    assert d["cost"]["uranus"][UNICORN] == 25
    d["cost"]["uranus"][UNICORN] = 50
    menu_row = 8 * 10   # pair_menu_mp rows: Mercury, Venus, Jupiter, Mars, Diana, Apollo, Neptune, Saturn, Uranus, Pluto
    assert d["pair_menu_mp"][menu_row + UNICORN] == 25
    d["pair_menu_mp"][menu_row + UNICORN] = 50
    # drain: raw / 65536 x cotm_hz x upkeep_scale MP a second; 20 MP/s = Final Guard's soul row
    assert d["drain"]["pluto"][UNICORN] == 21840
    d["drain"]["pluto"][UNICORN] = round(20 / (d["cotm_hz"] * d["upkeep_scale"]) * 65536)
    assert d["mercury_strength"][BLACK_DOG] == 1.41 and d["mars_power"][BLACK_DOG] == 2
    d["mercury_strength"][BLACK_DOG], d["mars_power"][BLACK_DOG] = 1.25, 1.5
    assert d["pass_through"]["apollo"][BLACK_DOG] is True
    d["pass_through"]["apollo"][BLACK_DOG] = False
    d["about"] += " Changed by nathan_v8.py (update version 8): the bug notes' decided numbers."
    return d


ONCE_HELPER = '''local function strike(p, x, y, hw, hh, power, elements, life)   -- NativeHit
  if not p.is_local or not (x == x and y == y) or abs(x) > 1e7 or abs(y) > 1e7 then return nil end
  local t = {owner = p, x = x, y = y, hw = max(1, hw), hh = max(1, hh), power = min(1e6, max(1, power)),
             life = min(.5, max(.02, life or .12))}
  t["repeat"] = t.life
  if elements and elements ~= 0 then t.elements = elements & 0xFFE0 end
  return hod.strike(t)
end
'''
ONCE_HELPER_NEW = ONCE_HELPER + '''-- a piercing shot hits each enemy once (bug notes, 2026-11-26): one targeted strike for each enemy under it that it
-- hasn't struck yet (enemy handles as keys, as black_dog_touched's); the last strike is the shot's, for strike_touched.
-- (A field of SHOTS, not a local: the main chunk is at Lua's 200-local limit.)
function SHOTS.strike_new_enemies(p, q, x, y, hw, hh)
  if not p.is_local or not (x == x and y == y) or abs(x) > 1e7 or abs(y) > 1e7 then return nil end
  hw, hh = min(4096, max(1, hw)), min(4096, max(1, hh))
  local boxes = hod.enemy_boxes{x = x, y = y, hw = hw, hh = hh}
  q.struck = q.struck or {}
  local last
  for _, b in ipairs(boxes or {}) do
    local e = b.enemy
    if e and not q.struck[e] then
      q.struck[e] = true
      local t = {owner = p, x = x, y = y, hw = hw, hh = hh, power = min(1e6, max(1, q.power)), life = .12, target = e}
      if q.element and q.element ~= 0 then t.elements = q.element & 0xFFE0 end
      last = hod.strike(t) or last
    end
  end
  return last
end
'''

ATTACK_OLD = '''-- the whip's own hit (E6/X4, RefreshWhip): a paid Mercury swing adds the pair's element; the held spin (motions
-- 191-192 held) of an active Griffin pair hits x.63, of a Thunderbird pair x.01 (nathan_dss_guest.h: attributes 6, 7)
hod.on("attack", function(p, hit)
  local v, s = state_of(p)
  if not active(p, s) or not alive(p) then return end
  local out
  if fire(s) then
    local e = element(s)
    if e ~= 0 then out = {add_elements = e} end
  end
  if s.hold > 0 and (s.attribute == 6 or s.attribute == 7) then
    out = out or {}
    out.scale = s.attribute == 6 and .63 or .01
  end
  return out
end, BY_CHARACTER)'''
ATTACK_NEW = '''-- the whip's own hit (E6/X4, RefreshWhip): a paid Mercury swing adds the pair's element. The held spin (motions
-- 191-192) hits x.25 (bug notes, 2026-11-26), Mercury + Griffin x.63 and Mercury + Thunderbird x1 (was x.01, a bug).
-- Pluto + Unicorn: no whip while it is on (the input handler) and other hits at the minimum (it already refuses the
-- damage he takes).
hod.on("attack", function(p, hit)
  local SPIN_SCALE, GRIFFIN_SPIN, THUNDERBIRD_SPIN = .25, .63, 1   -- (in here: the main chunk is at 200 locals)
  local v, s = state_of(p)
  if not alive(p) then return end
  local on = active(p, s)
  if on and s.action == PLUTO and s.attribute == 8 then return {scale = 0} end   -- (cancel is ignored: 1 damage)
  local out
  if on and fire(s) then
    local e = element(s)
    if e ~= 0 then out = {add_elements = e} end
  end
  local motion = hod.get(p, "motion")
  if motion == 191 or motion == 192 then
    local scale = SPIN_SCALE
    if on and s.action == MERCURY and s.attribute == 6 then scale = GRIFFIN_SPIN
    elseif on and s.action == MERCURY and s.attribute == 7 then scale = THUNDERBIRD_SPIN end
    if scale ~= 1 then
      out = out or {}
      out.scale = scale
    end
  end
  return out
end, BY_CHARACTER)'''


def change_dss_lua(t):
    t = rep(t, ONCE_HELPER, ONCE_HELPER_NEW, "strike helper")
    t = rep(t, "            q.strike = strike(p, hx, hy, hw, hh, q.power, q.element, q.period)\n",
            "            if (q.kind == SHOT or q.kind == HOMING or q.kind == GROUND) and q.flags & (DIE | STICK) == 0 then\n"
            "              q.strike = SHOTS.strike_new_enemies(p, q, hx, hy, hw, hh)   -- (piercing: each enemy once)\n"
            "            else\n"
            "              q.strike = strike(p, hx, hy, hw, hh, q.power, q.element, q.period)\n"
            "            end\n", "pool strike")
    t = rep(t, "elseif a == 9 then q.kind, q.vx, q.life, q.power, q.flags = HOMING, dir * 90, 4, power * 4, DIE end",
            "elseif a == 9 then   -- (Black Dog: x1.5, sticks to the first enemy and hits it every .5 s; was x4, piercing)\n"
            "      q.kind, q.vx, q.life, q.power, q.flags, q.period = HOMING, dir * 90, 4, power * 1.5, STICK, .5 end",
            "Apollo + Black Dog")
    t = rep(t, "magic(p, s, a == 9 and 2 or 1), element(s), a == 1 and .65 or 1.5)",
            "magic(p, s, 1), element(s), a == 1 and .65 or 1.5)   -- (Black Dog x1, was x2)", "Diana + Black Dog")
    t = rep(t, "power * (a == 9 and 2 or a == 5 and .25 or .6), element(s))",
            "power * (a == 9 and 1 or a == 5 and .25 or .6), element(s))   -- (Black Dog x1, was x2)",
            "Jupiter + Black Dog")
    t = rep(t, "shot.power = shot.power * (1 + min(3, s.hold))",
            "shot.power = shot.power * (1 + min(1.5, s.hold))   -- (up to x2.5, was x4)", "Saturn + Black Dog")
    t = rep(t, ATTACK_OLD, ATTACK_NEW, "attack handler")
    return batch2_dss_lua(t)


# ---- batch 2 (2026-12-01): summon lock, Saturn targeting, Mars phases and hit boxes -----------------------------------
# New helpers are fields of SHOTS / DRAW, never top-level locals: dss.lua's main chunk is at Lua's 200-local limit.
SATURN_TARGET = '''-- Saturn's familiars: the nearest enemy within 400 px with no terrain between it and the familiar (bug notes: they
-- flew through walls); at most 8 candidates are probed, every 8 px of the line
function SHOTS.saturn_target(x, y)
  local boxes = hod.enemy_boxes{x = x, y = y, hw = 400, hh = 400}
  local tried = 0
  for _, b in ipairs(boxes or {}) do
    if tried >= 8 then break end
    local ex, ey = (b.x0 + b.x1) * .5, (b.y0 + b.y1) * .5
    local dx, dy = ex - x, ey - y
    if b.enemy and dx * dx + dy * dy <= 400 * 400 then
      tried = tried + 1
      local steps, clear = max(1, math.ceil(sqrt(dx * dx + dy * dy) / 8)), true
      for i = 1, steps - 1 do
        if solid(x + dx * i / steps, y + dy * i / steps) then clear = false break end
      end
      if clear then return b.enemy, ex, ey end
    end
  end
end
'''
MARS_BOX = '''-- a Mars hit's box: the weapon art drawn now (its frame's bounds, as the pool's shots use), so the blow lands where
-- the hammer / blade is (bug notes: Golem hit in front while the hammer was behind); nil: the fixed box
DRAW.mars_hit_box = function(s, motion, x, y, dir)
  if not DRAW_ON or not ALL or not ALL.bounds then return nil end
  local f = mars_effect_frame(s, motion)
  if type(f) ~= "number" or f < ALL.first or f >= ALL["end"] then return nil end
  local b = ALL.bounds[f - ALL.first + 1]
  if not b or b[3] - b[1] < 2 or b[4] - b[2] < 2 then return nil end
  return x + (b[1] + b[3]) * .5 * dir, y + (b[2] + b[4]) * .5, max(1, (b[3] - b[1]) // 2), max(1, (b[4] - b[2]) // 2)
end
'''


def batch2_dss_lua(t):
    # the summon: Card Swap and an attack can't end it (bug notes: "can cancel out of a summon with a whip or cardswap")
    t = rep(t, "  if SWAP.input(p, s, held) then   -- (Card Swap",
            "  local summon_on = s.action == URANUS and s.enabled and s.cast > 0   -- (no Card Swap during a summon)\n"
            "  if not summon_on and SWAP.input(p, s, held) then   -- (Card Swap", "summon: no Card Swap")
    # Pluto + Unicorn: no whip while it is on (bug notes: "make sure Nathan can't deal damage during it"; the attack
    # answer can't cancel a hit, so the button never reaches the game)
    t = rep(t, "  if s.action == PLUTO and s.attribute == 9 and active(p, s) then h = (h & ~ATTACK) | (pr & ATTACK) end\n",
            "  if s.action == PLUTO and s.attribute == 9 and active(p, s) then h = (h & ~ATTACK) | (pr & ATTACK) end\n"
            "  if s.action == PLUTO and s.attribute == 8 and active(p, s) then h, pr = h & ~ATTACK, pr & ~ATTACK end\n",
            "Pluto + Unicorn: no whip")
    t = rep(t, "  local summon_state = s.action ~= URANUS or (state and state >= 1 and state <= 16)\n",
            "  local summon_state = s.action ~= URANUS or (state and state >= 1 and state <= 16)\n"
            "                       or (s.enabled and s.cast > 0)   -- (a summon under way isn't ended by an attack state)\n",
            "summon: no attack cancel")
    # Mars + Griffin: the slash keeps the charge it was released with (mashing restarted it mid-slash)
    t = rep(t, "    elseif s.charging then\n      s.charging = false\n",
            "    elseif s.charging then\n      s.charging, s.slash_charge = false, s.charge   -- (latched for this slash)\n",
            "Griffin: latch the charge")
    t = rep(t, "    local charge = a == 6 and 1 + min(3, s.charge) or 1",
            "    local charge = a == 6 and 1 + min(3, s.slash_charge or s.charge) or 1", "Griffin: slash power")
    t = rep(t, "    local lv = min(3, s.charge > 0 and floor(min(s.charge / .75, 3)) or 0)",
            "    local ch = s.charging and s.charge or (s.slash_charge or s.charge)\n"
            "    local lv = min(3, ch > 0 and floor(min(ch / .75, 3)) or 0)", "Griffin: slash art")
    # Mars: no hit while Griffin charges; Thunderbird's punches one press at a time; hits where the weapon art is
    t = rep(t, "    if a == 7 and stage > 0 and s.presses <= stage then return end\n"
               "    if stage >= hits or s.swing_age < (threshold + stage * (a == 7 and 14 or 7)) / HZ then return end\n",
            "    if a == 6 and s.charging then s.swing_age, s.swing_stage = 0, 0 return end   -- (no blow while charging)\n"
            "    if a == 7 then   -- (Thunderbird: the art holds after each punch until the next press is counted)\n"
            "      s.art_age = min((s.art_age or 0) + dt, (16 + (max(1, s.presses) - 1) * 14 + 8) / HZ)\n"
            "    end\n"
            "    if a == 7 and stage > 0 and s.presses <= stage then return end\n"
            "    local age = a == 7 and s.art_age or s.swing_age\n"
            "    if stage >= hits or age < (threshold + stage * (a == 7 and 14 or 7)) / HZ then return end\n",
            "Mars: charge, Thunderbird")
    t = rep(t, "    strike(p, x + dir * reach * .5, y - (mars_pose(motion) == 1 and 20 or 34), floor(reach * .5), a == 8 and 28 or 24,\n"
               "           power * charge, element(s))\n",
            "    local hx, hy, hw, hh = DRAW.mars_hit_box(s, motion, x, y, dir)   -- (the weapon art's box)\n"
            "    if not hx then\n"
            "      hx, hy, hw, hh = x + dir * reach * .5, y - (mars_pose(motion) == 1 and 20 or 34), floor(reach * .5),\n"
            "                       a == 8 and 28 or 24\n"
            "    end\n"
            "    strike(p, hx, hy, hw, hh, power * charge, element(s))\n", "Mars: hit box")
    t = rep(t, "    strike(p, p.x + dir * 20, p.y - (crouch and 25 or 40), 40, 24, melee(p, s, 1.10), 0x100)\n",
            "    local hx, hy, hw, hh = DRAW.mars_hit_box(s, motion, p.x, p.y, dir)   -- (the weapon art's box)\n"
            "    if not hx then hx, hy, hw, hh = p.x + dir * 20, p.y - (crouch and 25 or 40), 40, 24 end\n"
            "    strike(p, hx, hy, hw, hh, melee(p, s, 1.10), 0x100)\n", "Mars + Salamander: hit box")
    t = rep(t, "  if s.action == MARS or s.action == DIANA then s.swing_age, s.swing_stage = 0, 0 end",
            "  if s.action == MARS or s.action == DIANA then s.swing_age, s.swing_stage, s.art_age = 0, 0, 0 end",
            "swing start resets the art age")
    t = rep(t, "  local age, pose = s.swing_age, mars_pose(motion)\n",
            "  local age, pose = (s.attribute == 7 and s.art_age) or s.swing_age, mars_pose(motion)\n", "Mars body age")
    t = rep(t, "  local age, pose, a = s.swing_age, mars_pose(motion), s.attribute\n",
            "  local age, pose, a = (s.attribute == 7 and s.art_age) or s.swing_age, mars_pose(motion), s.attribute\n",
            "Mars effect age")
    t = rep(t, "DRAW.frame = draw_frame\n", "DRAW.frame = draw_frame\n" + MARS_BOX, "Mars box helper")
    # Saturn: Manticore's familiar flies to enemies behind him at the others' range; no targets through terrain; a
    # lunge stops at walls
    t = rep(t, "-- a projectile's own motion beyond the basic kinds (ExtendedMotion)\n",
            SATURN_TARGET + "-- a projectile's own motion beyond the basic kinds (ExtendedMotion)\n", "Saturn target helper")
    t = rep(t, "  if not on or s.action ~= SATURN or s.attribute ~= a then return false end\n"
               "  local e, tx, ty = target_near(q.x, q.y)\n",
            "  if not on or s.action ~= SATURN or s.attribute ~= a then return false end\n"
            "  local e, tx, ty = SHOTS.saturn_target(q.x, q.y)\n", "Saturn: line of sight")
    t = rep(t, "(a ~= 5 or ((tx - x) * dir < 0 and abs(tx - x) < 60 and abs(ty - y) < 60))",
            "(a ~= 5 or (tx - x) * dir < 0)", "Saturn + Manticore: range")
    t = rep(t, "    if a ~= 5 then gx, gy = tx, ty end\n", "    gx, gy = tx, ty\n", "Saturn + Manticore: lunge")
    t = rep(t, "  local blend = 1 - .94 ^ (dt * HZ)\n  q.x, q.y = q.x + (gx - q.x) * blend, q.y + (gy - q.y) * blend\n",
            "  local blend = 1 - .94 ^ (dt * HZ)\n"
            "  local nx, ny = q.x + (gx - q.x) * blend, q.y + (gy - q.y) * blend\n"
            "  if q.vx ~= 0 then   -- (a lunge stops at terrain)\n"
            "    local _, sx, sy = sweep(q.x, q.y, nx, ny, 6, 6)\n"
            "    nx, ny = sx, sy\n"
            "  end\n"
            "  q.x, q.y = nx, ny\n", "Saturn: lunge vs terrain")
    return t


LANDING = '''  if p.is_local and air(old_state) and whip_any(old_motion) and (state == 23 or state == 24 or state == 25) then
    -- (bug notes: an air whip that lands became Simon's standing whip and held him to the floor; it ends, as other
    -- characters' air attacks do)
    hod.set_state(p, IDLE)
    return
  end
'''


def change_main_lua(t):
    t = rep(t, "local function whip_swing(m) return m and m >= 187 and m <= 190 end\n",
            "local function whip_swing(m) return m and m >= 187 and m <= 190 end\n"
            "local function whip_any(m) return m and m >= 187 and m <= 192 end\n", "whip_any")
    land = "  elseif air(old_state) and ground(state) then play(p, SND.land) end\n"
    t = rep(t, land, land + LANDING, "landing")   # (after the landing sound, which still plays)
    return t


def build():
    man, files, d = dropin.unpack_fresh("nathan")
    change(man, files)
    dropin.write_work(d, man, files)
    print("nathan v8 written to", d)
    return dropin.main(["pack", "nathan"])


def change(man, files):
    """The version 8 changes, in place, on the shipped version 7 (man, files); nathan_v9.py builds on them."""
    assert man["version"] == 7, "the shipped nathan is version %s: check this builder against it" % man["version"]
    man["version"] = 8
    man["made_with"] = {"tool": "nathan_v8.py (update)", "version": "8"}
    dss = json.loads(files[DIR + "dss.json"])
    files[DIR + "dss.json"] = (json.dumps(change_dss_json(dss), indent=1) + "\n").encode()
    st = json.loads(files[DIR + "settings.json"])
    assert st["tackle"]["power"] == 1.75
    st["tackle"]["power"] = 1.0
    files[DIR + "settings.json"] = (json.dumps(st, indent=1) + "\n").encode()
    lua = files[DIR + "dss.lua"].decode("utf-8")
    files[DIR + "dss.lua"] = change_dss_lua(lua).encode("utf-8")
    files[DIR + "main.lua"] = change_main_lua(files[DIR + "main.lua"].decode("utf-8")).encode("utf-8")


if __name__ == "__main__":
    sys.exit(build())
