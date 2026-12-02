// Rusty (character 13, harmonyrecomp_dllRusty = JULIUS's module rebased to 0x83750000; user,
// 2026-11-28: "use Julius as a base"). His up/diagonal whips, Magnes whip swing and hold-Up pose are
// native; this file only adds what the PC-98 game has and he does not:
//
//  * her death sound (SE_RUSTY_DEATH, GAMES.PPS 3 of her disk): the per-frame update watches HP
//    (stats = player +88, HP stats +4) and plays it once on the transition to 0;
//  * the Hourglass haste on her whip (user, 2026-12-01: "Nathan has a DSS ability that makes his
//    whip attack far faster, shouldn't this be the method to follow?"). It is - HoD makes an
//    attack faster by playing a SHORTER animation, not by scaling a clock, and an animation's
//    length is the sum of its step ticks: Julius's whip body steps are 3,3,2,2,2,2,1,1,1,4,4,6 =
//    31 ticks, which is exactly the 31 frames her whip measured, hasted or not. Nathan's Mercury
//    whip repoints motions 187-192 at other slots every frame (nathan_dss_guest.h Animations,
//    kMercurySlots); this does the same. rusty.py builds a copy of every whip body slot with its
//    ticks divided by 1.6 (14 -> 51, 16 -> 52, 18 -> 53, 34-39 -> 54-59, 31 ticks -> 19) and a
//    matching copy of every whip clip, and the motion table is rewritten each frame so any motion
//    that points at a whip slot points at its fast copy while the haste lasts. Her movement is
//    scaled separately, in the exe (src/rusty_time_scale.cpp);
//  * her sound bank SE_RUSTY is queued (rusty_audio_guest.h EnsureBank);
//  * no held, free-swinging whip (user: "not a part of her kit"): Julius dangles his whip while the
//    attack button stays held after a whip, and he grabs a Magnes point only from that hold (his
//    grab check 832E1748 copies the point from +532). So the held attack button is hidden from his
//    update unless it was just pressed or a Magnes point is in reach (+532 != -1): the whip still
//    fires on the press, holding near a point still grabs, and elsewhere the dangle never starts;
//  * the hold-Up pose and victory twirl (user: "after holding up for a while, have her do her level
//    end victory twirl and say Yatta!"; the Yatta! as the spin ends). Julius's own hold-Up state
//    loops motion 252 (Charlotte's state 33 shape); her copy of the motion table points 252 at her
//    pose (slot 50, KIME 0). After kTwirlHold ticks of only Up she does the twirl (motion 221 =
//    slot 49, KIME 0-16) and SE_RUSTY_YATTA plays when the spin ends; the motion is set after each
//    native update while Up stays held.
//
// Hooks (Julius's addresses + 0x480000): vtable entry 3 = the per-frame update wrapper 83761238
// (Julius 832E1238, r3 = player component), and the motion-table callback 83761308 (Julius
// 832E1308: copies his table into the per-player copy at r4 = owner+0x74).
#include "../generated/dllrusty/harmonyrecomp_init.h"
#include "rusty_audio_guest.h"
#include "rusty_haste_guest.h"
#include <atomic>
#include <cstring>
#include <mutex>

REX_EXTERN(__imp__sub_83761238);
REX_EXTERN(__imp__sub_83761308);

namespace {
uint32_t Read(uint8_t* base, uint32_t a) { return rex::memory::load_and_swap<uint32_t>(base + a); }
void Write(uint8_t* base, uint32_t a, uint32_t v) { rex::memory::store_and_swap<uint32_t>(base + a, v); }
float LoadF(uint8_t* base, uint32_t a) { const uint32_t v = Read(base, a); float f; std::memcpy(&f, &v, 4); return f; }

constexpr uint32_t kMotionTable = 0x837522B8, kMotions = 268;   // Julius 832D22B8 (rusty.py MOTION_TABLE)
constexpr uint32_t kUpButton = 4, kAttack = 0x20 | 0x40;
constexpr uint32_t kHoldPoseMotion = 252;                       // Julius's hold-Up pose loop
constexpr uint32_t kTwirlMotion = 221, kTwirlSlot = 49;         // rusty.py TWIRL_SLOT
constexpr uint32_t kPoseMotion = 222, kPoseSlot = 50;           // rusty.py POSE_SLOT
constexpr uint32_t kWaitMotion = 2;
constexpr int kTwirlHold = 300, kTwirlSpin = 16 * 5;            // 5 s, as Charlotte's; 16 frames x 5 ticks

// Whip body slot -> its hasted copy (rusty.py FAST_SLOT: the same pictures, ticks / 1.6).
constexpr uint32_t kFastFrom[] = {14, 16, 18, 34, 35, 36, 37, 38, 39};
constexpr uint32_t kFastTo[]   = {51, 52, 53, 54, 55, 56, 57, 58, 59};

uint32_t FastSlot(uint32_t slot) {
  for (size_t i = 0; i < sizeof kFastFrom / sizeof *kFastFrom; ++i)
    if (kFastFrom[i] == slot) return kFastTo[i];
  return slot;
}

struct Seen { uint32_t player = 0, owner = 0, table = 0; float hp = 0; bool ready = false, hasted = false; int up_ticks = 0, twirl = -1; };
constexpr int kPlayers = 8;
Seen g_seen[kPlayers];
std::mutex g_lock;
std::atomic<int> g_logged{0};

Seen& Slot(uint32_t player) {
  for (auto& s : g_seen) if (s.player == player) return s;
  for (auto& s : g_seen) if (!s.player) { s = Seen{}; s.player = player; return s; }
  static int next = 0;
  Seen& s = g_seen[next++ % kPlayers]; s = Seen{}; s.player = player; return s;
}

// Her per-player copy of the motion table at owner +0x74. Rebuilt from the module's immutable
// original every time, so the haste can be taken off again: her added animations always, and
// while hasted every whip slot swapped for its fast copy.
void MotionTable(uint8_t* base, uint32_t table, bool hasted) {
  for (uint32_t motion = 0; motion < kMotions; ++motion) {
    uint32_t slot = Read(base, kMotionTable + motion * 8);
    if (hasted) slot = FastSlot(slot);
    Write(base, table + motion * 8, slot);
  }
  Write(base, table + kTwirlMotion * 8, kTwirlSlot);            // her added animations
  Write(base, table + kPoseMotion * 8, kPoseSlot);
  Write(base, table + kHoldPoseMotion * 8, kPoseSlot);          // his hold-Up loop shows her pose
}

bool Standing(uint8_t* base, uint32_t motion) {
  return motion == kTwirlMotion || motion == kPoseMotion || motion == kHoldPoseMotion ||
         (motion < kMotions && Read(base, kMotionTable + motion * 8) == 0);
}

}  // namespace

REX_EXTERN(sub_83761308) {
  const uint32_t player = ctx.r3.u32, table = ctx.r4.u32;
  __imp__sub_83761308(ctx, base);
  if (!player || table < 0x74) return;
  const uint32_t owner = table - 0x74;
  const bool entity = (Read(base, owner + 8) & 2) && Read(base, owner + 0x924) == player;
  MotionTable(base, table, harmony::rusty_haste::Active(player));
  static std::atomic<int> told{0};
  if (told.fetch_add(1) < 4)
    REXLOG_INFO("[rusty] player {:08X}: motion table copy {:08X}{}", player, table, entity ? "" : " (owner not at table-0x74)");
  std::lock_guard<std::mutex> hold(g_lock);
  Seen& s = Slot(player);
  s.table = table;
  if (entity) s.owner = owner;
}

REX_EXTERN(sub_83761238) {
  const uint32_t player = ctx.r3.u32;
  PPCContext keep = ctx;
  harmony::rusty_audio::EnsureBank(ctx, base);                  // SE_RUSTY, once per audio queue
  uint32_t input = 0, held = 0;
  if (player) {
    const uint32_t standing = Read(base, player + 0x60);
    input = standing ? Read(base, standing + 12) : 0;
    if (input) {
      held = Read(base, input);
      const uint32_t pressed = Read(base, input + 4);
      const uint32_t m = Read(base, player + 0x248);
      const bool hanging = m == 232 || (m >= 258 && m <= 260);    // his swing motions (hang, out, back)
      const bool point = hanging || Read(base, player + 532) != 0xFFFFFFFFu;
      if ((held & kAttack) && !(pressed & kAttack) && !point) Write(base, input, held & ~kAttack);
      else input = 0;                                 // nothing hidden, nothing to restore
    }
  }
  // The whip's speed is which animation plays, so the table is re-pointed the moment the haste
  // starts or ends (rewriting all 268 entries every frame would be waste).
  {
    const bool hasted = harmony::rusty_haste::Active(player);
    uint32_t table = 0;
    {
      std::lock_guard<std::mutex> hold(g_lock);
      Seen& s = Slot(player);
      if (s.table && s.hasted != hasted) { table = s.table; s.hasted = hasted; }
    }
    if (table) {
      MotionTable(base, table, hasted);
      if (g_logged.fetch_add(1) < 8)
        REXLOG_INFO("[rusty] player {:08X}: whip slots {} (haste {})", player,
                    hasted ? "-> fast copies" : "back to normal", hasted ? 1 : 0);
    }
  }
  __imp__sub_83761238(ctx, base);
  if (input) Write(base, input, held);
  if (!player) return;
  uint32_t owner = 0; int up_ticks = 0, twirl = -1;
  {
    std::lock_guard<std::mutex> hold(g_lock);
    Seen& s = Slot(player); owner = s.owner; up_ticks = s.up_ticks; twirl = s.twirl;
  }
  if (owner) {
    const uint32_t standing = Read(base, player + 0x60);
    const uint32_t input = standing ? Read(base, standing + 12) : 0;
    const uint32_t held = input ? Read(base, input) : 0;
    const uint32_t motion = Read(base, player + 0x248);
    const bool only_up = (held & 0xFFFF) == kUpButton;
    if (!only_up || !Standing(base, motion)) {
      if (twirl >= 0) Write(base, player + 0x248, kWaitMotion);
      twirl = -1; up_ticks = 0;
    } else {
      ++up_ticks;
      if (twirl < 0) {
        twirl = 0;
        if (g_logged.fetch_add(1) < 40) REXLOG_INFO("[rusty] player {:08X}: hold-Up pose (motion was {})", player, motion);
      }
      if (twirl == 0 && up_ticks >= kTwirlHold) {
        twirl = 1;
        if (g_logged.fetch_add(1) < 40) REXLOG_INFO("[rusty] player {:08X}: victory twirl", player);
      }
      if (twirl == 1 && up_ticks == kTwirlHold + kTwirlSpin) {
        const float x = LoadF(base, owner + 0x8EC), y = LoadF(base, owner + 0x8F0);
        harmony::rusty_audio::Play(keep, base, harmony::rusty_audio::kYatta, x, y - 24.0f);
      }
      Write(base, player + 0x248, twirl == 1 ? kTwirlMotion : kPoseMotion);
    }
    std::lock_guard<std::mutex> hold(g_lock);
    Seen& s = Slot(player); s.up_ticks = up_ticks; s.twirl = twirl;
  }
  const uint32_t stats = Read(base, player + 88);
  if (!stats) return;
  const float hp = LoadF(base, stats + 4);
  bool died = false;
  {
    std::lock_guard<std::mutex> hold(g_lock);
    Seen& s = Slot(player);
    died = s.ready && s.hp > 0 && hp <= 0;
    s.hp = hp; s.ready = true;
  }
  if (!died) return;
  const float x = owner ? LoadF(base, owner + 0x8EC) : 0, y = owner ? LoadF(base, owner + 0x8F0) : 0;
  harmony::rusty_audio::Play(keep, base, harmony::rusty_audio::kDeath, x, y - 24.0f);
  if (g_logged.fetch_add(1) < 40) REXLOG_INFO("[rusty voice] player {:08X} died at ({:.0f}, {:.0f})", player, x, y);
}
