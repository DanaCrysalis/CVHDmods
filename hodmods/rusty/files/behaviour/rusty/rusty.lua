-- Rusty (Rustea Sprincul, C-Lab's Rusty for the PC-98) on the Julius character host. By Dana (danacrysalis),
-- CVHDmods. Her whip is Julius's own (host:julius keeps it native: the up and diagonal whips, the hold and the Magnes
-- swing); her body art and sounds are made on the player's PC from their own Rusty disk image. This script is her
-- four sub-weapons (the mod's own SWPN rows, item slots), written after HoD Tools' contrib example
-- contrib/hod-tools/rusty-subweapons/main.lua and her compiled CVHDmods modules (mods/rusty):
--   Chappy        an owl that flies out, seeks the nearest enemy and strikes it (PAGE1's owl frames)
--   Hourglass     Time Slow: faster steps and a faster whip for 8 s + 0.5 s a level (hod.modifier speed and
--                 attack_speed: the engine scales the body and the whip sprite's rates together, so the strand stays
--                 in her hand), mastery once a second
--   Mind Slasher  eight star discs spiral out from her (PAGE2's star), each hits an enemy once
--   Shadow Dance  her shadows dance with her and nothing hurts her for 4 s + 0.3 s a level (a hurt answer cancels
--                 the hit; the shadows are her body drawn from hod.body_history), mastery once a second
-- Every cast is answered "handled" (hod.claim_skill): the game plays her throw pose and takes the row's MP, the
-- script makes the effect at the throw frame (cast_fire, on every machine). Hits and mastery: her own machine only.
-- Needs a HoD proxy after 0.6.1 (cast_fire, the hurt answer's cancel, attack_speed, body_history).
local S = hod.data("settings")
local IT = hod.data("items")
local NAME = "rusty"
local BY_CHARACTER = {filter = {character = NAME}}
local SUB_BASE = 0x60F
local SPR = hod.sprite(S.sprite)
local abs, floor, min, max, sin, cos, pi = math.abs, math.floor, math.min, math.max, math.sin, math.cos, math.pi

local function index_of(name)
  local it = IT[name]
  assert(it and it.id, "items: " .. name .. " missing")
  return it.id - SUB_BASE
end
local CHAPPY, HOURGLASS, SLASHER, SHADOW =
  index_of("chappy"), index_of("hourglass"), index_of("mind-slasher"), index_of("shadow-dance")
for _, i in ipairs({CHAPPY, HOURGLASS, SLASHER, SHADOW}) do
  hod.claim_skill{kind = "subweapon", index = i, result = "handled"}
end

local F = S.frames   -- (frame numbers of p_rsw.opd, the recipe's output order)
local SND = S.sounds
local function sound(cue, x, y) if cue and x and y then hod.sound(cue, x, y) end end
local function dt_of(dt) return (type(dt) == "number" and dt > 0 and dt <= 0.1) and dt or 1 / 60 end
local function power_of(p, index, level, fallback)
  local v = hod.skill_power(p, "subweapon", index, level)
  v = (type(v) == "number" and v == v) and floor(abs(v)) or fallback
  return max(1, v)
end

-- ---- per-player state -------------------------------------------------------------------------------------------
local owls, discs, buffs = {}, {}, {}
local function list(t, p) local l = t[p] if not l then l = {} t[p] = l end return l end

-- ---- Chappy ------------------------------------------------------------------------------------------------------
local OW = S.chappy
hod.on("cast_fire", function(p, kind, index, level, x, y, dir)
  local l = list(owls, p)
  if #l >= OW.max_live then return end
  l[#l + 1] = {x = x, y = y + OW.rise, dir = dir, vx = dir * OW.speed, vy = 0, level = level, age = 0}
  sound(SND.chappy, x, y)
end, {filter = {kind = "subweapon", index = CHAPPY}})

local function update_owls(p, dt, mine)
  local l = owls[p]
  if not l or #l == 0 then return end
  local keep = {}
  for _, a in ipairs(l) do
    a.age = a.age + dt
    if a.strike and hod.strike_touched(a.strike) and not a.counted then
      a.counted = true
      if mine then hod.add_mastery(p, "subweapon", CHAPPY, 1) end
    end
    if a.age < OW.seconds then
      local e, ex, ey = nil, nil, nil
      if a.age >= OW.seek_after then e, ex, ey = hod.nearest_enemy(a.x, a.y, OW.seek_range) end
      if e and ex and ey then   -- steer: turn the velocity toward the enemy, keep the speed
        local dx, dy = ex - a.x, ey - a.y
        local d = math.sqrt(dx * dx + dy * dy)
        if d > 1 then
          local tx, ty = dx / d * OW.speed, dy / d * OW.speed
          local k = min(1, OW.turn * dt)
          a.vx, a.vy = a.vx + (tx - a.vx) * k, a.vy + (ty - a.vy) * k
        end
        a.swoop = true
      end
      a.x, a.y = a.x + a.vx * dt, a.y + a.vy * dt
      if a.vx ~= 0 then a.dir = a.vx < 0 and -1 or 1 end
      if mine then
        a.power = a.power or power_of(p, CHAPPY, a.level, OW.power)
        a.strike = hod.strike{owner = p, x = a.x, y = a.y, hw = OW.half, hh = OW.half, power = a.power,
                              life = .05, key = 0, ["repeat"] = OW.repeat_seconds}
      end
      local f
      if a.swoop then f = F.owl_swoop[floor(a.age * 60 / OW.ticks) % #F.owl_swoop + 1]
      else f = F.owl_flap[floor(a.age * 60 / OW.ticks) % #F.owl_flap + 1] end
      hod.draw(SPR, f, a.x, a.y, {flip = a.dir < 0, scale_x = OW.scale, scale_y = OW.scale})
      keep[#keep + 1] = a
    end
  end
  owls[p] = keep
end

-- ---- Mind Slasher ------------------------------------------------------------------------------------------------
local MS = S.mind_slasher
hod.on("cast_fire", function(p, kind, index, level, x, y, dir)
  local l = list(discs, p)
  if #l >= MS.max_live then return end
  l[#l + 1] = {x = p.x or x, y = p.y or y, dir = dir, level = level, ticks = 0}
  sound(SND.mind_slasher, x, y)
end, {filter = {kind = "subweapon", index = SLASHER}})

local function update_discs(p, dt, mine)
  local l = discs[p]
  if not l or #l == 0 then return end
  local keep = {}
  local life = MS.steps * MS.step_ticks
  for _, a in ipairs(l) do
    a.ticks = a.ticks + dt * 60
    if a.ticks < life then
      local step = a.ticks / MS.step_ticks
      local r = MS.r0 + MS.dr * step
      if mine and not a.power then a.power = power_of(p, SLASHER, a.level, MS.power) end
      for k = 0, MS.discs - 1 do
        local ang = k * 2 * pi / MS.discs + MS.spin * step * a.dir
        local dx, dy = a.x + cos(ang) * r, a.y + sin(ang) * r
        if mine then
          local last = a["t" .. k]   -- (the last frame's strike of this disc: touched means it hit)
          if last and not a.counted and hod.strike_touched(last) then
            a.counted = true         -- (mastery once a cast, as the game gives its own sub-weapons per hit)
            hod.add_mastery(p, "subweapon", SLASHER, 1)
          end
          a["t" .. k] = hod.strike{owner = p, x = dx, y = dy, hw = MS.half, hh = MS.half, power = a.power,
                                   life = .05, key = k, ["repeat"] = life / 60}
        end
        hod.draw(SPR, F.star, dx, dy, {angle = ang * 2, scale_x = MS.scale, scale_y = MS.scale})
      end
      keep[#keep + 1] = a
    end
  end
  discs[p] = keep
end

-- ---- Hourglass (Time Slow) and Shadow Dance: buffs -------------------------------------------------------------
local HG, SD = S.hourglass, S.shadow_dance
local function buff_of(p) return list(buffs, p) end
local function end_haste(b)
  if b.speed then hod.withdraw(b.speed) end
  if b.attack then hod.withdraw(b.attack) end
  b.speed, b.attack, b.haste = nil, nil, nil
end

hod.on("cast_fire", function(p, kind, index, level, x, y, dir)
  local b = buff_of(p)
  end_haste(b)
  b.haste = HG.seconds + HG.per_level * (level or 0)
  b.haste_tick = 0
  b.speed = hod.modifier{player = p, stat = "speed", scale = HG.speed_scale}
  b.attack = hod.modifier{player = p, stat = "attack_speed", scale = HG.attack_scale}
  sound(SND.hourglass, x, y)
end, {filter = {kind = "subweapon", index = HOURGLASS}})

hod.on("cast_fire", function(p, kind, index, level, x, y, dir)
  local b = buff_of(p)
  b.shadow = SD.seconds + SD.per_level * (level or 0)
  b.shadow_tick = 0
  sound(SND.shadow_dance, x, y)
end, {filter = {kind = "subweapon", index = SHADOW}})

hod.on("hurt", function(target, source, amount, elements, status)
  local b = buffs[target]
  if b and b.shadow and b.shadow > 0 then return {cancel = true} end
end, BY_CHARACTER)

local function update_buffs(p, dt, mine)
  local b = buffs[p]
  if not b then return end
  if b.haste then
    b.haste = b.haste - dt
    b.haste_tick = b.haste_tick + dt
    if b.haste_tick >= 1 then
      b.haste_tick = b.haste_tick - 1
      if mine then hod.add_mastery(p, "subweapon", HOURGLASS, 1) end
    end
    if b.haste <= 0 then end_haste(b)
    elseif b.haste > HG.blink_seconds or floor(b.haste * 8) % 2 == 0 then
      local x, y = p.x, p.y
      if x and y then hod.draw(SPR, F.hourglass, x, y - HG.icon_up, {scale_x = HG.icon_scale, scale_y = HG.icon_scale}) end
    end
  end
  if b.shadow then
    b.shadow = b.shadow - dt
    b.shadow_tick = b.shadow_tick + dt
    if b.shadow_tick >= 1 then
      b.shadow_tick = b.shadow_tick - 1
      if mine then hod.add_mastery(p, "subweapon", SHADOW, 1) end
    end
    if b.shadow <= 0 then b.shadow = nil
    else
      local sprite = hod.body_sprite(p)
      if sprite then
        for i, n in ipairs(SD.echo_updates) do
          local hx, hy, hf, hface = hod.body_history(p, n)
          if hf and hf >= 0 and hx and hy then
            hod.draw(sprite, hf, hx, hy, {flip = hface == -1, opacity = SD.echo_opacity[i] or .2,
                                          tint = SD.echo_tint, relative = "before_body"})
          end
        end
      end
    end
  end
end

-- ---- her updates (every machine draws; her own machine hits and earns mastery) -----------------------------------
hod.on("after_update", function(p, dt)
  dt = dt_of(dt)
  local mine = p.is_local == true
  update_owls(p, dt, mine)
  update_discs(p, dt, mine)
  update_buffs(p, dt, mine)
end, BY_CHARACTER)

-- her death cry (the template's death state)
hod.on("state_enter", function(p, state)
  if state == S.death_state then sound(SND.death, p.x, p.y) end
end, BY_CHARACTER)

local function reset()
  for _, b in pairs(buffs) do end_haste(b) end
  owls, discs, buffs = {}, {}, {}
end
hod.on("stage_start", reset)
hod.on("stage_end", reset)
