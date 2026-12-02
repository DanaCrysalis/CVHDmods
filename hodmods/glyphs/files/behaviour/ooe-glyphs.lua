-- Four Order of Ecclesia glyphs for Shanoa on the behaviour API (glyphs mod version 8, drop-in): the weapons Arcus,
-- Ascia and Scutum and the spell Umbra. A port of Dana's test-build shot modules (CVHDmods, test rounds 1-7,
-- docs/shanoa_glyphs_port/src/shanoa_glyph_*_module.cpp) to scripts: the movement, timings and terrain rules are
-- the same, in 60 Hz ticks; the damage and blocking go through the engine (hod.strike, hod.clear_enemy_shots).
--   * Each glyph's row is claimed ("handled": the game makes no object). Its cast starts it on every machine that
--     sees it (the looks); only the caster's machine strikes.
--   * Weapon damage is the game's own skill power for the weapon row (WEPN ATK pair over glyph mastery + STR, as
--     82533878 gives category-10 shots); Umbra's is the glyph's spell power (power + INT).
--   * Art: OoE's own sprites from the player's ROM, 1:1 (frame k = OoE frame k), drawn with hod.draw; turned and
--     stretched frames (the axe's spin, Umbra's ribbon) are drawn as one quad over the frame's rectangle.
--   * Scutum: while its weapon slot's button is held (at least min_ticks), the shield is up over her head and enemy
--     shots that reach it end (hod.clear_enemy_shots). It deals no damage. Other machines follow a "scutum" message.
local S = hod.data("ooe-glyphs")
local IT = hod.data("items")
local CU = S.centre_up or 24
local A, X, SC, U = S.arcus, S.ascia, S.scutum, S.umbra
-- Each glyph is optional: the mod may ship without some (v8 ships without the three weapons until the Mod Loader can
-- patch Shanoa's weapon gate). A missing one gets no claim, no art and a filter index no item has.
local HAVE, IDX = {}, {}
for _, k in ipairs({"arcus", "ascia", "scutum", "umbra"}) do
  local it = IT[k]
  if it ~= nil then
    assert(math.type(it.index) == "integer" and math.type(it.cast) == "integer", "items: " .. k .. " (index, cast)")
    hod.claim_skill{kind = it.cast, index = it.index}
    HAVE[k] = true
  end
  IDX[k] = it and it.index or 65535
end

local ART = {
  arcus = HAVE.arcus and hod.sprite("data/opd/skill/arx/p_arx00.opd") or nil,
  ascia = HAVE.ascia and hod.sprite("data/opd/skill/asx/p_asx00.opd") or nil,
  spark = HAVE.ascia and hod.sprite("data/opd/skill/asx/p_asx01.opd") or nil,
  scutum = HAVE.scutum and hod.sprite("data/opd/skill/scx/p_scx00.opd") or nil,
  umbra = HAVE.umbra and hod.sprite("data/opd/skill/umx/p_umx00.opd") or nil,
}
-- OoE rap03 animation 0 (sparkle, draw, release): {frame, ticks}; 64 ticks, the string goes at 53 (frame 10)
local BOW = {{12, 2}, {13, 3}, {14, 2}, {15, 2}, {16, 2}, {1, 2}, {2, 3}, {3, 3}, {4, 3}, {5, 3}, {6, 4}, {7, 4},
             {8, 3}, {9, 17}, {10, 1}, {11, 2}, {10, 3}, {11, 5}}
local UMBRA_FLY = {0, 1, 2, 3, 2, 1}      -- OoE ram08 animation 0, 4 ticks a frame
local UMBRA_SWIRL = 4
local SCUTUM_FRAME, ARROW_FRAME, AXE_FRAME = 0, 0, 0
local PI = math.pi
local ANGLE = 2 * PI / 65536             -- one OoE angle unit
local BTN = {[0] = 0x20, [1] = 0x40}     -- weapon slots 0 / 1 in the held-button mask

local VALID_ELEMENT = {}
if type(hod.elements) == "table" then for _, v in pairs(hod.elements) do VALID_ELEMENT[v] = true end end
local function element(bits) return VALID_ELEMENT[bits] and bits or nil end
local EL = {arcus = element(4), ascia = element(1), umbra = element(128)}

local players = {}     -- [p] = {acc, shots = {}, scutum = shield or nil}
local remote_up = {}   -- [p] = Scutum up on the owner's machine (the "scutum" message)

local function state(p)
  local s = players[p]
  if not s then
    s = {acc = 0, shots = {}}
    players[p] = s
  end
  return s
end
local function dir_of(p) return p.facing == -1 and -1 or 1 end
local function finite(v) return type(v) == "number" and v == v and v > -1e9 and v < 1e9 end
local function solid(x, y) return hod.wall(x, y) == true or (hod.floor_push(x, y) or 0) ~= 0 end
local function wrap(a)
  while a > PI do a = a - 2 * PI end
  while a < -PI do a = a + 2 * PI end
  return a
end
local function add(p, shot)
  local s = state(p)
  if #s.shots < 16 then s.shots[#s.shots + 1] = shot end
end

local warned = {}
local function power_of(p, kind, index, level, key)
  if not p.is_local then return nil end
  local v = hod.skill_power(p, kind, index, level)
  if not finite(v) or v <= 0 then
    v = (kind == "weapon" and finite(p.weapon_atk) and p.weapon_atk > 0) and p.weapon_atk or 1
    if not warned[key] then
      warned[key] = true
      hod.log("warn", "ooe-glyphs: " .. key .. ": the game's skill power could not be read, using " .. v)
    end
  end
  return math.min(v, 1e6)
end

-- a frame turned by `angle` (radians, y down), stretched along its x by `stretch`, mirrored first when flip
local function draw_turned(spr, frame, x, y, angle, flip, stretch, opacity)
  local rx, ry, rw, rh = hod.frame_rect(spr, frame)
  if not rx then   -- (not drawn yet: once, invisible, which teaches the engine its rectangle; as Refectio's plume)
    hod.draw(spr, frame, x, y, {opacity = 0})
    return
  end
  local c, s = math.cos(angle), math.sin(angle)
  local tint = math.floor(255 * hod.clamp(opacity or 1, 0, 1) + 0.5) << 24 | 0xFFFFFF
  local corners = {{rx, ry, 0, 0}, {rx + rw, ry, 1, 0}, {rx + rw, ry + rh, 1, 1}, {rx, ry + rh, 0, 1}}
  local verts = {}
  for i = 1, 4 do
    local q = corners[i]
    local lx, ly = q[1] * (stretch or 1), q[2]
    if flip then lx = -lx end
    verts[i] = {x + c * lx - s * ly, y + s * lx + c * ly, q[3], q[4], tint}
  end
  hod.draw_quads{source = {spr, frame}, verts = verts}
end

-- ---- Arcus: the bow plays where she attacked; at the release it looses the arrow ----------------------------------
hod.on("cast", function(p, kind, index, level)
  if not p.alive or not finite(p.x) then return "handled" end
  local d = dir_of(p)
  add(p, {k = "bow", t = 0, dir = d, x = p.x + d * A.hand_forward, y = p.y - CU + A.hand_down,
          power = power_of(p, "weapon", index, level, "arcus")})
  return "handled"
end, {filter = {kind = "weapon", index = IDX.arcus}})

local function step_bow(p, s, q)
  q.t = q.t + 1
  if q.t == A.release_tick then
    add(p, {k = "arrow", t = 0, dir = q.dir, x = q.x - q.dir * A.nock_back, y = q.y, power = q.power})
  end
  return q.t < A.bow_ticks
end
local function bow_frame(t)
  local at = 0
  for _, st in ipairs(BOW) do
    at = at + st[2]
    if t < at then return st[1] end
  end
  return BOW[#BOW][1]
end
local function step_arrow(p, s, q)
  q.t = q.t + 1
  q.x = q.x + q.dir * A.arrow_speed
  local boxes = hod.enemy_boxes{x = q.x, y = q.y, hw = A.hit_hw, hh = A.hit_hh}
  local box = boxes and boxes[1]
  if box then
    if p.is_local and q.power then
      hod.strike{owner = p, x = q.x, y = q.y, hw = A.hit_hw, hh = A.hit_hh, power = q.power, elements = EL.arcus,
                 life = 0.12, target = box.enemy}
    end
    return false   -- (it ends on its first enemy)
  end
  return not solid(q.x + q.dir * 8, q.y) and q.t < A.arrow_ticks
end

-- ---- Ascia: a high lob, spinning, through enemies; terrain clangs it off and it fades ------------------------------
hod.on("cast", function(p, kind, index, level)
  if not p.alive or not finite(p.x) then return "handled" end
  local d = dir_of(p)
  add(p, {k = "axe", t = 0, dir = d, x = p.x + d * X.hand_forward, y = p.y - CU - X.hand_up, vx = d * X.throw_x,
          vy = X.throw_y, rot = 0, fading = false, power = power_of(p, "weapon", index, level, "ascia")})
  return "handled"
end, {filter = {kind = "weapon", index = IDX.ascia}})

local function spark(p, x, y, d) add(p, {k = "spark", t = 0, dir = d, x = x, y = y}) end
local function step_axe(p, s, q)
  q.t = q.t + 1
  if q.fading then   -- hopped off terrain: no hits, flickers out
    if not solid(q.x + q.vx, q.y) then q.x = q.x + q.vx else q.vx = 0 end
    if not solid(q.x, q.y + q.vy) then q.y = q.y + q.vy else q.vy = 0 end
    q.vy = q.vy + X.gravity * 2
    q.rot = q.rot + q.dir * X.spin * 0.5
    return q.t < X.fade_ticks
  end
  local nx, ny = q.x + q.vx, q.y + q.vy
  if q.t > 2 then
    local side, vertical = solid(nx, q.y), solid(q.x, ny)
    if side or vertical or solid(nx, ny) then
      if vertical and q.vy > 0 then        -- floor: hop
        spark(p, q.x, q.y + 8, q.dir)
        q.vy, q.vx = X.floor_hop, q.vx * X.slide
      elseif vertical then                 -- ceiling: drop
        spark(p, q.x, q.y - 8, q.dir)
        q.vy, q.vx = X.ceiling_drop, q.vx * X.slide
      else                                 -- wall: fall back a little
        spark(p, q.x + (q.vx > 0 and 8 or -8), q.y, q.dir)
        q.vx, q.vy = q.vx * X.wall_back, math.max(q.vy, 0)
      end
      q.fading, q.t = true, 0
      return true
    end
  end
  q.x, q.y = nx, ny
  q.vy = q.vy + X.gravity
  q.rot = q.rot + q.dir * X.spin
  if p.is_local and q.power then   -- (each enemy once a repeat window: the classic axe passes through)
    hod.strike{owner = p, x = q.x, y = q.y, hw = X.hit_half, hh = X.hit_half, power = q.power, elements = EL.ascia,
               life = 1 / 30, key = 1, ["repeat"] = X.repeat_seconds}
  end
  return q.t < X.ticks
end
local function step_spark(p, s, q)
  q.t = q.t + 1
  return q.t < 4 * X.spark_step
end

-- ---- Scutum: up while its slot's button is held ------------------------------------------------------------------
local function scutum_slot(p)
  local held, found = p.held or 0, nil
  for k = 0, 1 do
    if hod.get(p, "equip." .. k) == IT.scutum.id and (found == nil or held & BTN[k] ~= 0) then found = k end
  end
  return found
end
hod.on("cast", function(p, kind, index, level)
  if not p.alive then return "handled" end
  local s = state(p)
  if s.scutum then s.scutum.t = 0 else s.scutum = {t = 0, sent = nil, resend = 0} end
  return "handled"
end, {filter = {kind = "weapon", index = IDX.scutum}})
hod.net.on("scutum", function(sender, value)
  if sender and not sender.is_local then remote_up[sender] = value == 1 end
end)
local function step_scutum(p, s, sh, dt)
  sh.t = sh.t + 1
  local up
  if p.is_local then
    local slot = scutum_slot(p)
    up = slot ~= nil and (p.held or 0) & BTN[slot] ~= 0
  else
    up = remote_up[p] == true
  end
  local keep = sh.t < SC.max_ticks and (up or sh.t < SC.min_ticks)
  if p.is_local then
    local want = keep and 1 or 0
    sh.resend = sh.resend - 1 / 60
    if want ~= sh.sent or (keep and sh.resend <= 0) then
      if hod.net.send(p, "scutum", want) then sh.sent, sh.resend = want, SC.resend_seconds end
    end
    if keep then hod.clear_enemy_shots(p, SC.block_radius, dir_of(p) * SC.forward, SC.block_dy) end
  end
  return keep
end

-- ---- Umbra: OoE's soul (020755C0): brakes and curls up, then zooms at the nearest enemy ---------------------------
hod.on("cast", function(p, kind, index, level)
  if not p.alive or not finite(p.x) then return "handled" end
  local d = dir_of(p)
  local x, y = p.x + d * U.hand_forward, p.y - CU
  local ax, ay = x + d * U.ahead, y
  local e, ex, ey = hod.nearest_enemy(x, y, U.seek_range)
  add(p, {k = "soul", t = 0, zoom = false, summoning = true, dir = d, x = x, y = y, heading = d > 0 and 0 or PI,
          speed = 3.0 * U.speed_scale, rate = 0, rate_top = false, ax = ax, ay = ay,
          tx = e and ex or ax, ty = (e and ey or ay) - U.raise, hx = {}, hy = {},
          power = power_of(p, "glyph", index, level, "umbra")})
  return "handled"
end, {filter = {kind = "glyph", index = IDX.umbra}})

local function step_soul(p, s, q)
  q.t = q.t + 1
  if q.summoning then
    if q.t >= U.summon_ticks then q.summoning, q.t = false, 0 end
    return true
  end
  local scale = U.speed_scale
  if not q.zoom then                       -- OoE phase 0: brake, turn faster
    q.speed = q.speed * 0.96
    if q.speed < 0.5 * scale then
      q.rate, q.zoom = q.rate / 16, true
      local e, ex, ey = hod.nearest_enemy(q.x, q.y, U.seek_range)
      q.tx, q.ty = e and ex or q.ax, e and ey or q.ay
    end
    q.rate = q.rate + 0x10 * ANGLE
  else                                     -- phase 1: zoom to the point
    if not q.rate_top then
      q.rate = q.rate + 0x10 * ANGLE
      if q.rate > 0x555 * ANGLE then q.rate_top = true end
    else
      q.rate = q.rate * 0.98
    end
    if q.speed < 5.0 * scale then q.speed = q.speed * 1.08 end
  end
  local want = math.atan(q.ty - q.y, q.tx - q.x)
  q.heading = wrap(q.heading + hod.clamp(wrap(want - q.heading), -q.rate, q.rate))
  q.x, q.y = q.x + math.cos(q.heading) * q.speed, q.y + math.sin(q.heading) * q.speed
  table.insert(q.hx, 1, q.x)
  table.insert(q.hy, 1, q.y)
  if #q.hx > 64 then q.hx[65], q.hy[65] = nil, nil end
  if p.is_local and q.power then   -- (passes through: each enemy once a repeat window while it touches)
    hod.strike{owner = p, x = q.x, y = q.y, hw = U.hit_hw, hh = U.hit_hh, power = q.power, elements = EL.umbra,
               life = 1 / 30, key = 2, ["repeat"] = U.repeat_seconds}
  end
  local cx, cy = p.x or q.x, (p.y or q.y) - CU
  return q.t < U.max_ticks and math.sqrt((q.x - cx) ^ 2 + (q.y - cy) ^ 2) <= U.leave_range
end

-- ---- every frame of a player: their glyphs step in 60 Hz ticks, then draw ----------------------------------------
local STEP = {bow = step_bow, arrow = step_arrow, axe = step_axe, spark = step_spark, soul = step_soul}

local function draw(p, s)
  for _, q in ipairs(s.shots) do
    local flip = q.dir < 0
    if q.k == "bow" and hod.sprite_ready(ART.arcus) then
      hod.draw(ART.arcus, bow_frame(q.t), q.x, q.y, {flip = flip})
    elseif q.k == "arrow" and hod.sprite_ready(ART.arcus) then
      hod.draw(ART.arcus, ARROW_FRAME, q.x, q.y, {flip = flip})
    elseif q.k == "axe" and hod.sprite_ready(ART.ascia) then
      if not q.fading or (q.t // 2) % 2 == 0 then draw_turned(ART.ascia, AXE_FRAME, q.x, q.y, q.rot, flip) end
    elseif q.k == "spark" and hod.sprite_ready(ART.spark) then
      hod.draw(ART.spark, math.min(3, q.t // X.spark_step), q.x, q.y, {flip = flip, blend = "add"})
    elseif q.k == "soul" and hod.sprite_ready(ART.umbra) then
      if q.summoning then
        hod.draw(ART.umbra, UMBRA_SWIRL, q.x, q.y, {flip = flip})
      else
        local n = #q.hx
        local back = math.min(n, U.trail_back + 1)
        local dx, dy = q.x - (q.hx[back] or q.x), q.y - (q.hy[back] or q.y)
        local len = math.sqrt(dx * dx + dy * dy)
        local along = len > 0.5 and math.atan(dy, dx) or q.heading
        local stretch = hod.clamp(0.7 + 0.3 * len / U.art_trail, 0.6, 1.6)
        draw_turned(ART.umbra, UMBRA_FLY[(q.t // 4) % 6 + 1], q.x, q.y, along, false, stretch)
      end
    end
  end
  local sh = s.scutum
  if sh and hod.sprite_ready(ART.scutum) and finite(p.x) then
    local d = dir_of(p)
    hod.draw(ART.scutum, SCUTUM_FRAME, p.x + d * SC.forward, p.y + SC.dy, {flip = d < 0})
  end
end

hod.on("frame", function(p, dt)
  local s = players[p]
  if not s then return end
  if not p.alive then
    players[p] = nil
    return
  end
  if dt > 0 and dt < 0.25 then
    s.acc = math.min(s.acc + dt * 60, 4)
    while s.acc >= 1 do
      s.acc = s.acc - 1
      local keep = {}
      for _, q in ipairs(s.shots) do
        if STEP[q.k](p, s, q) then keep[#keep + 1] = q end
      end
      s.shots = keep
      if s.scutum and not step_scutum(p, s, s.scutum) then s.scutum = nil end
    end
  end
  draw(p, s)
  if #s.shots == 0 and not s.scutum then players[p] = nil end
end, {filter = {player = true}})

hod.on("stage_end", function() players, remote_up = {}, {} end)
