// Rusty's Time Slow / Hourglass haste (sub-weapon 21; user, 2026-11-27: "it speeds her up
// instead of slowing enemies"), plus a probe for what times her whip.
//
// What works: the frame's seconds. They reach a player in one place, the player entity's
// per-frame tick 82446AD8(entity, f1 = seconds), which hands f1 to everything below it
// including the character component's frame-time setter (component vtable slot 7, Julius
// 832E42C8 -> 837642C8 = the store to +564). Scaling f1 by kTimeScale moves her 1.6x and the
// user confirmed the walking and the jump.
//
// What does not: her whip and her casts keep their normal speed, through two tries.
//  * Scaling the component's frame time (+564) on its own, and scaling f1 above: no effect on
//    them, so nothing they do is measured in seconds.
//  * Scaling the playback rate (+32) of the animation object at entity +44: the log shows the
//    write landing (rate 1.000 -> 1.600) and still nothing moved. That object is the WHIP's
//    clip set, not her body: 82446AD8 asks 8244A250 for a clip index 0-8 (p_wpe0's nine clips:
//    standing, crouching, jump, up, diagonal up, jump up, jump diagonal up, jump diagonal down,
//    jump down), calls 823D4098(entity+44, clip) for that clip's last frame and stores it at
//    component +28. So the clip is positioned by hand, not played off its own clock.
//
// Her ANIMATIONS are not scaled here. Everything that measures time was ruled out: the
// component frame time +564 and the player tick's f1 at 1.6x both scale her motion timer (+0x234
// read 0.027 instead of 0.0166, +0x238 reached 0.806s instead of 0.500s) and the whip still took
// 31 frames, its clip step +0x020 and frame index +0x01C landing on the same frame numbers
// (logs 127, 128). The reason is in rusty.py: her whip body slot keeps Julius's 12 steps of
// 3,3,2,2,2,2,1,1,1,4,4,6 ticks, which sum to exactly 31. An animation's length IS its step
// ticks, counted in frames, so no clock can shorten it.
//
// HoD's own way to make an attack faster is to play a different, shorter animation, which is how
// Nathan's Mercury whip works (nathan_dss_guest.h Animations rewrites the motion table every
// frame so motions 187-192 point at kMercurySlots instead of his normal whip slots). Rusty's
// haste follows that: rusty.py builds fast copies of her whip slots and clips and
// src/rusty_voice.cpp repoints her motion table at them while the Hourglass lasts.
//
// Do NOT scan her entity or component for pointers. A tight guard found nothing (it rejected even
// her animation object's own sprite) and a wide one crashed the game on stage load - 0xC0000005
// reading guest 0x38610050, an integer field that passed the range check but was not mapped. Only
// follow addresses the engine hands over.
// Only her entity is touched, and the haste only while the Hourglass keeps
// HARMONY_RUSTY_HASTE_<player> fresh (rusty_haste_guest.h): the player component at entity
// +0x924 must be hers, which its vtable says (dllRusty 83752E40 = Julius's 832D2E40 +
// 0x480000). The Hourglass shot is its own entity and is not scaled, so its 8 s + 0.5/level
// still runs in real time.
#include "../generated/default/harmonyrecomp_init.h"
#include "rusty_haste_guest.h"
#include "hod_hooks.h"
#include <rex/logging.h>
#include <rex/memory/utils.h>
#include <atomic>
#include <bit>
#include <cstdio>
#include <mutex>

REX_EXTERN(__imp__sub_82446AD8);

namespace {
constexpr uint32_t kComponent = 0x924;             // player entity -> her character component
constexpr uint32_t kMotion = 0x248;                // component -> current motion
constexpr uint32_t kStats = 88;                    // component -> stats (MP at +8)
constexpr uint32_t kWhipMotion = 187;              // Julius's standing whip (rusty.py: -> slot 14)
using harmony::rusty_haste::kRustyVtable;          // dllRusty character component vtable
constexpr float kTimeScale = 1.6f;                 // her old boots boost (+60) was 1.6x walking

// Probe: the whip-length lines and her own advance lines are kept, they are a handful per whip
// and they are how the haste is checked. Set false to silence them.
constexpr bool kProbe = true;
constexpr uint32_t kWatch = 0x400;                 // component bytes watched, from +0
constexpr int kMaxFrames = 60;                     // a whip is ~45 frames unhasted
constexpr int kPlainWhips = 2, kHasteWhips = 3;    // whips reported without / with the haste
constexpr uint32_t kElapsed = 0x238, kFrameTime = 0x234;
constexpr uint32_t kAnimObject = 44;               // player entity -> her body animation object

uint32_t Read(uint8_t* base, uint32_t a) { return rex::memory::load_and_swap<uint32_t>(base + a); }
float LoadF(uint8_t* base, uint32_t a) { return std::bit_cast<float>(Read(base, a)); }

// Her character component, or 0 when this entity is not Rusty.
uint32_t RustyComponent(uint8_t* base, uint32_t entity) {
  if (!entity) return 0;
  const uint32_t comp = Read(base, entity + kComponent);
  if (!comp || Read(base, comp) != kRustyVtable) return 0;
  return comp;
}

struct Probe {
  uint32_t comp = 0;
  uint32_t last[kWatch / 4]{};
  bool primed = false;
  uint32_t motion = 0;
  int left = 0, frame = 0, plain = 0, haste = 0;
  bool scanned = false;
  bool in_haste = false;
  float mp = -1;
};
constexpr int kPlayers = 8;
Probe g_probe[kPlayers];
std::mutex g_lock;

std::atomic<int> g_mp_lines{0};
Probe& Slot(uint32_t comp) {
  for (auto& p : g_probe) if (p.comp == comp) return p;
  for (auto& p : g_probe) if (!p.comp) { p = Probe{}; p.comp = comp; return p; }
  static int next = 0;
  Probe& p = g_probe[next++ % kPlayers]; p = Probe{}; p.comp = comp; return p;
}

void Watch(uint8_t* base, uint32_t entity, uint32_t comp, bool hasted) {
  std::lock_guard<std::mutex> hold(g_lock);
  Probe& p = Slot(comp);

  // MP: only real spends and refills, never the 0.1-per-frame regen that filled the last log.
  const uint32_t stats = Read(base, comp + kStats);
  if (stats) {
    const float mp = LoadF(base, stats + 8);
    if (p.mp >= 0 && (mp < p.mp - 0.9f || mp > p.mp + 4.0f) && g_mp_lines.fetch_add(1) < 100)
      REXLOG_INFO("[rusty probe] MP {:.1f} -> {:.1f} ({:+.1f}, motion {}, haste {})",
                  p.mp, mp, mp - p.mp, Read(base, comp + kMotion), hasted ? 1 : 0);
    p.mp = mp;
  }

  if (!p.scanned) {
    p.scanned = true;
    REXLOG_INFO("[rusty probe] entity {:08X} comp {:08X} body anim {:08X}", entity, comp,
                Read(base, entity + kAnimObject));
  }

  const uint32_t motion = Read(base, comp + kMotion);
  const bool started = motion == kWhipMotion && p.motion != kWhipMotion;
  if (started && (hasted ? p.haste < kHasteWhips : p.plain < kPlainWhips)) {
    ++(hasted ? p.haste : p.plain);
    p.left = kMaxFrames;
    p.frame = 0;
    p.in_haste = hasted;
    REXLOG_INFO("[rusty probe] whip starts, haste {} (whip {} of that kind)",
                hasted ? 1 : 0, hasted ? p.haste : p.plain);
  }
  // The whip is over when the motion leaves it: that frame count IS the whip's speed.
  if (p.left > 0 && p.frame > 0 && motion != kWhipMotion) {
    REXLOG_INFO("[rusty probe] whip ENDS after {} frames, {:.3f}s elapsed, haste {}",
                p.frame, LoadF(base, comp + kElapsed), p.in_haste ? 1 : 0);
    p.left = 0;
  }
  p.motion = motion;

  char line[1024];
  int n = 0;
  for (uint32_t off = 0; off < kWatch; off += 4) {
    const uint32_t v = Read(base, comp + off);
    uint32_t& was = p.last[off / 4];
    if (p.primed && p.left > 0 && v != was && n < int(sizeof line) - 48)
      n += std::snprintf(line + n, sizeof line - n, " +%03X:%08X->%08X", off, was, v);
    was = v;
  }
  p.primed = true;
  if (p.left > 0) {
    line[n] = 0;
    REXLOG_INFO("[rusty probe] f{:02d} m{} dt{:.4f} t{:.3f}{}", p.frame++, motion,
                LoadF(base, comp + kFrameTime), LoadF(base, comp + kElapsed), n ? line : "");
    --p.left;
  }
}

}  // namespace

REX_EXTERN(sub_82446AD8) {
  HOD_PASS_IF_OFF(kRusty, __imp__sub_82446AD8);
  const uint32_t entity = ctx.r3.u32;
  const uint32_t comp = RustyComponent(base, entity);
  if (!comp) { __imp__sub_82446AD8(ctx, base); return; }
  const bool hasted = harmony::rusty_haste::Active(comp);
  if (kProbe) Watch(base, entity, comp, hasted);
  if (!hasted) { __imp__sub_82446AD8(ctx, base); return; }
  const double seconds = ctx.f1.f64;
  static std::atomic<int> told{0};
  if (told.fetch_add(1) < 3)
    REXLOG_INFO("[rusty haste] player {:08X}: frame {:.4f}s -> {:.4f}s", comp, seconds, seconds * kTimeScale);
  ctx.f1.f64 = seconds * double(kTimeScale);
  __imp__sub_82446AD8(ctx, base);
}

// The Shield sub-weapon's invincibility (rusty_shield_module.cpp publishes it; rusty_haste_guest.h
// Shielded): the outermost handler of the 8244BF10 incoming-damage chain cancels the hit.
namespace {
void ShieldIncoming(PPCContext& ctx, uint8_t* base, const hod::Next& next) {
  if (harmony::rusty_haste::Shielded(ctx.r3.u32)) { ctx.r3.s64 = -1; return; }
  next(ctx, base);
}
}  // namespace
HOD_HOOK(kIncomingDamage, kRusty, 5, ShieldIncoming);
