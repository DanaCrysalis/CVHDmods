"""CotM enemies v5: on the last version HoD Tools shipped (v4).

    python -I cotm_enemies_v5.py    write hodmods/cotm-enemies/ and pack hodmods/out/cotm-enemies.hodmod

- The Cerberus soul, the Lightning Orb and the Skeleton Bomber soul step 60 times a second at any frame rate (v4
  stepped them once a frame: half speed at 30 fps, double at 120).
- The bomber and the small worms turn on the game's own wall contacts, and a small worm's end is the body's death
  spray, as in the native mod (the engine had none of these when v4 was written).
- Comments that said the engine lacked things it now has. Same ids, uuids, items, kit, art and stats as v4.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402

LUA = "files/behaviour/cotm/"
EDITS = {
    "common.lua": [
        ("""-- line where the engine allows it; what it doesn't yet is in README.md "Engine gaps".
""", """-- line where the engine allows it.
"""),
        ("""-- Sprites (plan part E, not built yet): these calls run once the engine has them; until then the enemies move, hit
-- and fire as the compiled ones but show their templates' frames (README.md, gap E1-E3). The names and keys are the
-- ones this proof asks part E for.
""", """-- Sprites: on an engine without these calls the enemies still move and hit, but show their templates' frames.
"""),
        ("-- The boss fight's start (the stand-in's +62 = 1: the boss music), gap F1\n",
         "-- The boss fight's start (the stand-in's +62 = 1: the boss music)\n"),
        ("-- Puppet shots (cotm_puppet_shot.h)",
         """-- One of the game's own contact fields (a signed push-out, 0 = none): true / false, nil when it can't be read
function COTM.contact(c)
  if c == nil then return nil end
  return c ~= 0 and c ~= false
end

-- Puppet shots (cotm_puppet_shot.h)"""),
    ],
    "sbomb.lua": [
        ("the wall probe (gap F2: the floor walker's own contacts +0x260 / +0x264)", "the wall probe (only where the wall contacts can't be read)"),
        ("""local function wall_ahead(e, v)
""", """local function wall_ahead(e, v)
  local c
  if v.dir < 0 then c = e.wall_left else c = e.wall_right end
  local touch = COTM.contact(c)
  if touch ~= nil then return touch end
"""),
    ],
    "pworm.lua": [
        ("-- (the wall probe for a turn: gap S2, the body's own wall contacts)",
         "-- (the wall probe, only where the wall contacts can't be read)"),
        ("""  if sv.age > W.life then   -- crawls off (the compiled one: the body's death spray; here its end, gap S3)
    hod.shot_end(s)
    return
  end
""", """  local state = s.state   -- (the falling body's: 0 falling, 1 on the floor, 2 and up its death)
  if state and state >= 2 then   -- (dying: the body's own update ends it)
    COTM.shot_sprite(s, {anim = W.death_anim, flip = not sv.left, shown = true, hide_layers = true})
    return
  end
  if sv.age > W.life then   -- crawls off: the body's death spray
    hod.shot_end(s, "die")
    return
  end
"""),
        ("""  if hod.wall(s.x + dir * W.wall_ahead, s.y - W.wall_up) then   -- turns at walls
""", """  local c
  if sv.left then c = s.wall_left else c = s.wall_right end
  local touch = COTM.contact(c)
  if touch == nil then touch = hod.wall(s.x + dir * W.wall_ahead, s.y - W.wall_up) == true end
  if touch and (state or 1) == 1 then   -- turns at walls
"""),
        ("""  -- (the compiled one picks the frames by the body's state, 0 falling / 1 on the floor: gap S2; its fall speed here)
  COTM.shot_sprite(s, {anim = math.abs(vy) > 1 and W.fall_anim or W.crawl_anim, flip""",
         """  local falling = math.abs(vy) > 1
  if state then falling = state == 0 end
  COTM.shot_sprite(s, {anim = falling and W.fall_anim or W.crawl_anim, flip"""),
    ],
    "cerbs.lua": [
        ("Legion's death follows (README.md gap B1: the compiled boss runs it alongside)",
         "Legion's death runs alongside"),
    ],
    "souls.lua": [
        ("""-- (cerbs_soul.cpp, cerbs_spell.cpp) and sbomb_soul.cpp, same numbers, same order of decisions; one tick per think
-- frame, as the compiled updates step.
""", """-- (cerbs_soul.cpp, cerbs_spell.cpp) and sbomb_soul.cpp, same numbers, same order of decisions; 60 ticks a second at any
-- frame rate (v5; the compiled updates and v4 stepped once a frame).
"""),
        ("-- Differences by choice (README.md): random", "-- Differences by choice: random"),
        # the orb
        ("""local function orb(line)
  return function(s, dt)
    local o = s.owner
    if o and COTM.kind(o) == "cerbs" then return COTM.follow(s, dt) end   -- Cerberus's own orb or bolt: his row
    local v = hod.vars(s)
    if not v.started then orb_start(s, v) end   -- a cast: the orb (a piece's state is set when it is made)
    v.t = v.t + 1
""", """-- One tick of an orb or a bolt piece -> what to draw, or nil when it ends
local function orb_tick(s, v, line)
    v.t = v.t + 1
"""),
        ("      if v.t >= SOULS.piece_ticks then return finish(s, ORB.blank) end\n",
         "      if v.t >= SOULS.piece_ticks then return nil end\n"),
        ("      if v.t >= SOULS.fade_ticks then return finish(s, ORB.blank) end\n",
         "      if v.t >= SOULS.fade_ticks then return nil end\n"),
        ("""    move_to(s, v.x, v.y, dt)
    draw(s, anim, flip)
  end
end
""", """    return anim, flip
end
local function orb(line)
  return function(s, dt)
    local o = s.owner
    if o and COTM.kind(o) == "cerbs" then return COTM.follow(s, dt) end   -- Cerberus's own orb or bolt: his row
    local v = hod.vars(s)
    if v.gone then return finish(s, ORB.blank) end
    if not v.started then orb_start(s, v) end   -- a cast: the orb (a piece's state is set when it is made)
    for _ = 1, COTM.ticks(v, dt) do
      v.anim, v.flip = orb_tick(s, v, line)
      if not v.anim then
        v.gone = true
        return finish(s, ORB.blank)
      end
    end
    move_to(s, v.x, v.y, dt)
    draw(s, v.anim or (v.bolt and ORB.bolt + v.order[1] or ORB.small), v.flip)
  end
end
"""),
        # the bomb
        ("""local function bomb(s, dt)
  local v = hod.vars(s)
  if not v.started then   -- lobbed""", """local function bomb_tick(s, v)
  v.t = v.t + 1
  if not v.blast then
    local hit = (s.struck or 0) ~= v.struck or (s.ends or 0) ~= v.ends
    v.x, v.y = v.x + v.vx, v.y + v.vy
    v.vy = v.vy + SOULS.bomb_gravity
    local d = SOULS.bomb_probe
    local ahead = v.vx >= 0 and d or -d
    if hit or terrain(v.x, v.y + d) or terrain(v.x + ahead, v.y) or terrain(v.x, v.y - d) then
      v.blast, v.t = true, 0
    elseif v.t >= SOULS.bomb_flight_ticks then
      return true
    end
  elseif v.t >= SOULS.bomb_blast_ticks then
    return true
  end
  return false
end
local function bomb(s, dt)
  local v = hod.vars(s)
  if v.gone then return finish(s, BOMB.blank) end
  if not v.started then   -- lobbed"""),
        ("""    hod.shot_keep(s, true)
  end
  v.t = v.t + 1
  local ended = false
  if not v.blast then
    local hit = (s.struck or 0) ~= v.struck or (s.ends or 0) ~= v.ends
    v.x, v.y = v.x + v.vx, v.y + v.vy
    v.vy = v.vy + SOULS.bomb_gravity
    local d = SOULS.bomb_probe
    local ahead = v.vx >= 0 and d or -d
    if hit or terrain(v.x, v.y + d) or terrain(v.x + ahead, v.y) or terrain(v.x, v.y - d) then
      v.blast, v.t = true, 0
    elseif v.t >= SOULS.bomb_flight_ticks then
      ended = true
    end
  elseif v.t >= SOULS.bomb_blast_ticks then
    ended = true
  end
  if ended then return finish(s, BOMB.blank) end
""", """    hod.shot_keep(s, true)
  end
  for _ = 1, COTM.ticks(v, dt) do
    if bomb_tick(s, v) then
      v.gone = true
      return finish(s, BOMB.blank)
    end
  end
"""),
    ],
}

if __name__ == "__main__":
    m, files, d = dropin.unpack_fresh("cotm-enemies")
    assert m["version"] == 4
    m["version"] = 5
    m["made_with"] = {"tool": "cotm_enemies_v5.py (update)", "version": "5"}
    for name, edits in EDITS.items():
        t = files[LUA + name].decode("utf-8")
        assert "\r" not in t
        for old, new in edits:
            t = dropin.replace_once(t, old, new, name)
        if name == "souls.lua":   # (the moved orb body: one level less deep)
            a, b = t.index("local function orb_tick("), t.index("local function orb(line)")
            body = t[a:b].split("\n")
            t = t[:a] + "\n".join(x[2:] if x.startswith("    ") else x for x in body) + t[b:]
        files[LUA + name] = t.encode("utf-8")
    dropin.write_work(d, m, files)
    sys.exit(dropin.main(["pack", "cotm-enemies"]))
