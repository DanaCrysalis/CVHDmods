// Rusty's Shield ("Shadow Dance", sub-weapon 23, module dllshotSubRustyShld at 0x85E80000;
// user, 2026-11-28): she cannot be hurt for a while. Made by modding/tools/rusty_subweapons.py
// from the R. Zombie soul module (category 1 = sub-weapon, ID 23), driven by the Shanoa glyph shot
// engine (shanoa_glyph_shot.h). No boxes: it deals no damage.
//
// While it lives the shot keeps HARMONY_RUSTY_SHIELD_<her entity> fresh (rusty_haste_guest.h);
// the exe's player-hit transaction 8244BF10 (hub chain, rusty_time_scale.cpp ShieldIncoming) then drops every incoming hit
// before HP loss, knockback and statuses. Healing still gets through. It lasts kBaseSeconds plus
// kPerLevel a mastery level.
//
// The look is the original's (user's capture, 2026-11-28): flat blue afterimages trailing her.
// The sprite rshld is her own body sprite with flat palettes (rusty_subweapons.shadow_sprite:
// animations 0-59 = her slots, 60 blank; palette 0 light, 1 dark). The cast (role 0) records her
// every tick (feet, facing, animation slot) and draws the pose she had kNearDelay ticks ago in
// light blue; a child shot (role 1) draws the pose of kFarDelay ticks ago in dark blue. Her slot is
// her motion ID (player component +0x248) through her module's motion table (0x83751DD0, 8 bytes
// a motion: slot, mode); facing is component +0x250 (1 = left). Both blink for the last
// kBlinkTicks.
#include "../generated/dllshotsubrustyshld/harmonyrecomp_init.h"
#include "shanoa_glyph_shot.h"
#include "rusty_haste_guest.h"
#include "rusty_audio_guest.h"
#include <deque>

REX_EXTERN(__imp__sub_85E91D38);
REX_EXTERN(__imp__sub_85E92038);

namespace rusty_shield {
namespace {
using namespace shanoa_glyph;
constexpr uint32_t kSlots = 60;                      // her slots: 49 Julius's + twirl + pose +
                                                     // the 9 hasted whip copies (rusty.py FAST_SLOT)
constexpr Glyph kGlyph{1, 23, "shield", kSlots};
constexpr uint32_t kMotionTable = 0x837522B8, kMotionCount = 0x110;     // Julius's table, rebased (rusty.py MOTION_TABLE)
constexpr float kBaseSeconds = 4.0f, kPerLevel = 0.3f;
// MP: the row's 70 (rusty_subweapons.py), charged by the game - its attack attributes are 0x22
// like Mind Slasher's since 2026-11-29, so the Astral Ring discount applies and a cast with too
// little MP never starts.
constexpr int kBlinkTicks = 60, kNearDelay = 5, kFarDelay = 11;
constexpr float kBehindPlayers = 14000.0f;           // players draw at 15000 + index

struct Pose { float x, y; uint32_t slot; bool left; };
std::mutex g_trail_lock;
std::unordered_map<uint32_t, std::deque<Pose>> g_trails;   // her entity -> newest pose first

bool Sample(uint8_t* base, uint32_t owner, const Shot& s, Pose& p) {
  float fx, fy;
  if (!OwnerFeet(base, s, fx, fy)) return false;
  const uint32_t comp = Read(base, owner + 0x924);
  if (!comp) return false;
  const uint32_t motion = Read(base, comp + 0x248);
  uint32_t slot = motion < kMotionCount ? Read(base, kMotionTable + motion * 8) : 0;
  if (slot >= kSlots) slot = 0;
  p = {fx, fy, slot, Read(base, comp + 0x250) == 1};
  return true;
}

void Step(PPCContext& ctx, uint8_t* base, const Glyph&, uint32_t o, Shot& s, Look& look, float) {
  const uint32_t owner = OwnerObject(base, s);
  if (!IsPlayer(base, owner)) { s.ended = true; return; }
  const bool cast = s.role == 0;
  if (s.phase == 0) {
    s.phase = 1;
    if (cast) {
      s.aux = int((kBaseSeconds + kPerLevel * s.level) * 60.0f);
      float fx = s.x, fy = s.y;
      OwnerFeet(base, s, fx, fy);
      harmony::rusty_audio::Play(ctx, base, harmony::rusty_audio::kShield, fx, fy - 24.0f);
      std::lock_guard hold(g_trail_lock);
      g_trails[owner].clear();
      if (g_logged.fetch_add(1) < 60)
        REXLOG_INFO("[shield] {:08X} cast by {:08X} (level {}): invincible for {} ticks", o, owner, s.level, s.aux);
    }
  }
  if (cast) {
    harmony::rusty_haste::ShieldRefresh(owner);
    // One native mastery point a second while it runs, so a buff that hits nothing still levels
    // (rusty_haste_guest.h: the game's rate and the Master Ring are the native call's own doing).
    if (harmony::rusty_haste::MasteryDue(s.t) && harmony::rusty_haste::LocalOwner(base, owner))
      harmony::rusty_haste::AddMastery(ctx, base, s.owner, kGlyph.id);
    Pose now;
    if (Sample(base, owner, s, now)) {
      std::lock_guard hold(g_trail_lock);
      auto& trail = g_trails[owner];
      trail.push_front(now);
      while (trail.size() > kFarDelay + 1) trail.pop_back();
    }
    if (s.t == 1) {
      Shot child; child.role = 1; child.x = s.x; child.y = s.y; child.dir = s.dir; child.aux = s.aux;
      Spawn(ctx, base, kGlyph, s, child);
    }
  }
  Pose then{};
  bool have = false;
  {
    std::lock_guard hold(g_trail_lock);
    auto it = g_trails.find(owner);
    const size_t delay = cast ? kNearDelay : kFarDelay;
    if (it != g_trails.end() && it->second.size() > delay) { then = it->second[delay]; have = true; }
  }
  if (have) { s.x = then.x; s.y = then.y; }
  look.anim = have ? then.slot : kGlyph.blank;
  look.mirrored = have && then.left;
  look.palette = cast ? 0 : 1;
  look.depth = kBehindPlayers - (cast ? 0.0f : 10.0f);
  look.visible = have && (s.aux - s.t > kBlinkTicks || (s.t / 4) % 2 == 0);
  if (s.t >= s.aux) {
    s.ended = true;
    if (cast) {
      std::lock_guard hold(g_trail_lock);
      g_trails.erase(owner);
    }
    if (g_logged.fetch_add(1) < 60) REXLOG_INFO("[shield] {:08X} (role {}) over", o, s.role);
  }
}
}  // namespace
}  // namespace rusty_shield

REX_EXTERN(sub_85E91D38) { shanoa_glyph::Update(ctx, base, rusty_shield::kGlyph, __imp__sub_85E91D38, rusty_shield::Step); }
REX_EXTERN(sub_85E92038) { shanoa_glyph::EndRequest(ctx, base, __imp__sub_85E92038); }
