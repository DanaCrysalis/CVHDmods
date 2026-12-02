// Rusty's Wing (sub-weapon 20, module dllshotSubRustyWing at 0x85D00000; user, 2026-11-27).
// Made by modding/tools/rusty_subweapons.py from the R. Zombie soul module (category 1 =
// sub-weapon, ID 20), driven by the Shanoa glyph shot engine (shanoa_glyph_shot.h). Art from the
// player's own disk image (PAGE1, facing right; mirrored when flying left): animation 0 flap
// (17-20), 1 swoop (25), 2 wings spread (26-27, no box), 3 blank. The flap and swoop frames carry
// a body box, so every strike is the game's own sub-weapon hit (SWPN row 20 ATK, slash).
//
// Flight (first pass, my numbers): it spreads its wings at her hand for kAppearTicks, then hunts:
// it steers (limited acceleration, so it banks and circles) toward the nearest enemy hurt box
// within kSeekRange (hurt_record_guest.h via NearestHurt), swooping when close. After each
// strike it flies on through for kPassTicks before picking a target again. With no enemy it
// cruises just ahead of and above her. After MaxPasses strikes or kHuntTicks it flies up and away.
#include "../generated/dllshotsubrustywing/harmonyrecomp_init.h"
#include "shanoa_glyph_shot.h"
// The Owl has no sound in the original (user, 2026-11-28).

REX_EXTERN(__imp__sub_85D11D38);
REX_EXTERN(__imp__sub_85D12038);

namespace rusty_wing {
namespace {
using namespace shanoa_glyph;
constexpr Glyph kGlyph{1, 20, "wing", 3};
constexpr uint32_t kFlapAnim = 0, kSwoopAnim = 1, kSpreadAnim = 2;
constexpr int kAppearTicks = 12, kHuntTicks = 300, kLeaveTicks = 90, kPassTicks = 24;
constexpr float kSpeed = 3.6f, kAccel = 0.35f;       // px a frame
constexpr float kSeekRange = 260.0f, kSwoopRange = 56.0f, kLeaveRange = 520.0f;
constexpr float kHandForward = 14.0f, kHandUp = 10.0f;
constexpr float kCruiseAhead = 70.0f, kCruiseUp = 36.0f;
int MaxPasses(int level) { return 3 + level / 3; }

struct Flight { float vx = 0, vy = 0; int wait = 0, passes = 0; };
std::mutex g_flight_lock;
std::unordered_map<uint32_t, Flight> g_flights;     // module object -> flight

void Steer(Flight& f, float tx, float ty, float x, float y, float speed) {
  float dx = tx - x, dy = ty - y;
  const float d = std::sqrt(dx * dx + dy * dy);
  if (d > 0.5f) { dx = dx / d * speed; dy = dy / d * speed; } else { dx = f.vx; dy = f.vy; }
  float ax = dx - f.vx, ay = dy - f.vy;
  const float a = std::sqrt(ax * ax + ay * ay);
  if (a > kAccel) { ax = ax / a * kAccel; ay = ay / a * kAccel; }
  f.vx += ax; f.vy += ay;
  const float v = std::sqrt(f.vx * f.vx + f.vy * f.vy);
  if (v > speed) { f.vx = f.vx / v * speed; f.vy = f.vy / v * speed; }
}

void Step(PPCContext& ctx, uint8_t* base, const Glyph&, uint32_t o, Shot& s, Look& look, float) {
  Flight f;
  {
    std::lock_guard lock(g_flight_lock);
    auto it = g_flights.find(o);
    if (it != g_flights.end() && !(s.phase == 0 && s.t == 0)) f = it->second;
  }
  float cx = s.x, cy = s.y;
  const bool owner = OwnerCentre(base, s, cx, cy);
  if (s.phase == 0) {                                   // wings spread at her hand
    if (s.t == 0) {
      if (owner) { s.x = cx + s.dir * kHandForward; s.y = cy - kHandUp; }
      f.vx = s.dir * 1.0f; f.vy = -0.6f;
      if (g_logged.fetch_add(1) < 60)
        REXLOG_INFO("[wing] {:08X} at ({:.0f}, {:.0f}) facing {:.0f}, level {}{}", o, s.x, s.y, s.dir, s.level,
                    HurtTable(base) ? "" : " (no hurt-box table yet)");
    }
    s.x += f.vx * 0.5f; s.y += f.vy * 0.5f;
    look.anim = kSpreadAnim;
    look.mirrored = false;                              // front-on
    if (s.t >= kAppearTicks) { s.phase = 1; s.t = -1; }
  } else if (s.phase == 1) {                            // hunt
    Enemy e;
    if (f.wait > 0) --f.wait;
    else {
      e = NearestHurt(base, s.x, s.y, kSeekRange, s.target);
      s.target = e.handle;
      float tx, ty;
      if (e.handle) { tx = e.x; ty = e.y; }
      else { tx = cx + s.dir * kCruiseAhead; ty = cy - kCruiseUp; }
      Steer(f, tx, ty, s.x, s.y, kSpeed);
    }
    s.x += f.vx; s.y += f.vy;
    if (Struck(base, o, s)) {
      ++f.passes; f.wait = kPassTicks;
      if (g_logged.fetch_add(1) < 60) REXLOG_INFO("[wing] {:08X} strike {} at ({:.0f}, {:.0f})", o, f.passes, s.x, s.y);
    }
    const bool close = e.handle && std::hypot(e.x - s.x, e.y - s.y) < kSwoopRange;
    look.anim = close || f.wait > kPassTicks / 2 ? kSwoopAnim : kFlapAnim;
    look.mirrored = f.vx < 0;
    if (f.passes >= MaxPasses(s.level) || s.t >= kHuntTicks) {
      s.phase = 2; s.t = -1;
      f.vx = (f.vx < 0 ? -1.0f : 1.0f) * 2.6f; f.vy = -2.6f;
    }
  } else {                                              // away and up
    s.x += f.vx; s.y += f.vy;
    look.anim = kFlapAnim;
    look.mirrored = f.vx < 0;
    if (s.t >= kLeaveTicks) s.ended = true;
  }
  if (owner && std::hypot(s.x - cx, s.y - cy) > kLeaveRange) s.ended = true;
  std::lock_guard lock(g_flight_lock);
  if (s.ended) g_flights.erase(o); else g_flights[o] = f;
}
}  // namespace
}  // namespace rusty_wing

REX_EXTERN(sub_85D11D38) { shanoa_glyph::Update(ctx, base, rusty_wing::kGlyph, __imp__sub_85D11D38, rusty_wing::Step); }
REX_EXTERN(sub_85D12038) { shanoa_glyph::EndRequest(ctx, base, __imp__sub_85D12038); }
