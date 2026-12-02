#pragma once
// Rusty's Hourglass haste (user, 2026-11-27: the Hourglass speeds her up instead of slowing
// enemies). Shared between the Hourglass shot module (rusty_hourglass_module.cpp, writer) and
// the exe's time scale on her player entity (rusty_time_scale.cpp, reader), which are separate
// host modules: like the Shanoa glyph tables (shanoa_glyph_guest.h) the link is a process
// environment variable.
//
//   HARMONY_RUSTY_HASTE_<player component, 8 hex digits> = steady-clock ms of the last refresh
//
// The Hourglass shot refreshes it every frame while it lives; the haste holds while the value is
// younger than kFreshMs, so it ends by itself when the shot ends (or vanishes on a stage change).
// Player component = player object +0x924, the same value as the speed readers' state +4.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "shanoa_glyph_guest.h"

namespace harmony::rusty_haste {
constexpr uint32_t kFreshMs = 300;

inline void VarName(char (&out)[40], uint32_t player) { std::snprintf(out, sizeof out, "HARMONY_RUSTY_HASTE_%08X", player); }
inline void Refresh(uint32_t player) {
  char name[40];
  VarName(name, player);
  harmony::shanoa_guest::Publish(name, harmony::hurt_record::NowMs());
}
inline bool Active(uint32_t player) {
  if (!player) return false;
  char name[40];
  VarName(name, player);
  const uint32_t t = harmony::shanoa_guest::Published(name);
  return t && harmony::hurt_record::NowMs() - t < kFreshMs;
}

// Rusty's Shield (sub-weapon 23): HARMONY_RUSTY_SHIELD_<player entity, 8 hex> = ms of the last
// refresh, written every frame by the Shield shot (rusty_shield_module.cpp). The exe's player-hit
// transaction (8244BF10; the kRusty handler in rusty_time_scale.cpp) drops damage to that entity while it is fresh.
inline void ShieldName(char (&out)[40], uint32_t owner) { std::snprintf(out, sizeof out, "HARMONY_RUSTY_SHIELD_%08X", owner); }
inline void ShieldRefresh(uint32_t owner) {
  char name[40];
  ShieldName(name, owner);
  harmony::shanoa_guest::Publish(name, harmony::hurt_record::NowMs());
}
inline bool Shielded(uint32_t owner) {
  if (!owner) return false;
  char name[40];
  ShieldName(name, owner);
  const uint32_t t = harmony::shanoa_guest::Published(name);
  return t && harmony::hurt_record::NowMs() - t < kFreshMs;
}
// UNUSED since 2026-11-29, kept as the way back. Her non-damaging sub-weapons (Hourglass 21,
// Shadow Dance 23) were cast for free, because the game charges the row's MP only for the ones it
// sees as damaging, and their modules charged it themselves. That ignored the Astral Ring and let
// the cast animation play with too little MP (user), so both modules' attack attributes are 0x22
// now (rusty_subweapons.py) and the game charges them. MP is the player's stats (component +88)
// +8, a float. False = too little MP.
inline bool ChargeMp(uint8_t* base, uint32_t owner, float cost) {
  auto R = [&](uint32_t a) { return rex::memory::load_and_swap<uint32_t>(base + a); };
  const uint32_t comp = owner ? R(owner + 0x924) : 0, stats = comp ? R(comp + 88) : 0;
  if (!stats) return false;
  uint32_t v = R(stats + 8); float mp; std::memcpy(&mp, &v, 4);
  if (!(mp >= cost)) return false;
  mp -= cost; std::memcpy(&v, &mp, 4);
  rex::memory::store_and_swap<uint32_t>(base + stats + 8, v);
  return true;
}
}  // namespace harmony::rusty_haste

// ---- her whip strand under the haste ----------------------------------------------------------
// Her body slots are repointed by her own module (src/rusty_voice.cpp MotionTable), but the whip
// strand (p_wpe0) is a separate sprite animating alongside her, and its clip is chosen inside
// Julius's module. Nathan's DSS already had this exact problem for his own whip geometry and
// solved it the way HoD allows: the shared weapon calls 824699B8 (animation start) and 82469D18
// (collision query) are scoped, and the clip lookups 823D31C8 and 823D4098 inside that scope get
// the clip remapped (nathan_dss_damage.cpp WeaponScope / WeaponClip). Those four overrides live
// there, so this only holds the Rusty half: the scope tells us her whip is the one being animated
// and FastWhipClip picks her hasted copy. rusty.py builds clips 0-8 normal, 9-17 hasted.
//
// Only NATHAN builds carry nathan_dss_damage.cpp, and the test install is always built with it
// (rebuild_recomp.py ON POISONWORM); a NATHAN=OFF build would leave her strand at normal speed.
namespace harmony::rusty_haste {
constexpr uint32_t kRustyVtable = 0x83752E40;      // dllRusty character component vtable
constexpr uint32_t kNormalClips = 9;               // p_wpe0's own clips; 9-17 are the hasted copies

inline thread_local uint32_t g_whip_player = 0;

// Set from the weapon scope: her component when the whip being animated is a hasted Rusty's.
inline uint32_t WhipPlayer() { return g_whip_player; }
inline uint32_t SetWhipPlayer(uint32_t player) {
  const uint32_t previous = g_whip_player;
  g_whip_player = player;
  return previous;
}

// Her component if this player is a hasted Rusty, else 0. `player` is a character component.
inline uint32_t HastedRusty(uint8_t* base, uint32_t player) {
  if (!player) return 0;
  if (rex::memory::load_and_swap<uint32_t>(base + player) != kRustyVtable) return 0;
  return Active(player) ? player : 0;
}

// Her strand's clip under the haste, or the clip unchanged.
inline uint32_t FastWhipClip(uint32_t clip) {
  return (g_whip_player && clip < kNormalClips) ? clip + kNormalClips : clip;
}
}  // namespace harmony::rusty_haste

// ---- mastery for her two buff sub-weapons -----------------------------------------------------
// Chappy and Mind Slasher earn mastery natively, because they hit things. The Hourglass and the
// Shield make no attack box, so nothing ever awarded them any and they sat at level 1 forever -
// which also froze the Hourglass's 8s + 0.5/level and the Shield's 4s + 0.3/level (user,
// 2026-12-01: "have Hourglass and Shadow Dance get 1 XP per second while they're active (and
// mastery rings boost)"). The native awarder is called instead of counting anything ourselves, so
// the game's own rate and the Master Ring both apply:
//
//   8245D008(owner handle, category, index)   category 5 = sub-weapons (the level getter
//                                             823CA6D8 uses the same categories)
//
// Arma Custos does the same for a buff with no hits (arma_custos.cpp, category 3 for a glyph).
// Only the local player's copy awards: mastery is per save, and a remote machine would double it.
namespace harmony::rusty_haste {
constexpr uint32_t kSubweaponCategory = 5;         // 823CA6D8 category of sub-weapons
constexpr uint32_t kAddMastery = 0x8245D008;       // (owner handle, category, index)
constexpr int kMasteryEveryTicks = 60;             // one point a second, as the user asked

// `owner` is the owner's HANDLE (Shot::owner), `index` the sub-weapon's global row (20-23).
inline void AddMastery(const PPCContext& ctx, uint8_t* base, uint32_t owner, uint32_t index) {
  if (!owner) return;
  PPCContext award = ctx;
  award.r3.u64 = owner;
  award.r4.u64 = kSubweaponCategory;
  award.r5.u64 = index;
  rex::runtime::ResolveIndirectFunction(kAddMastery)(award, base);
}

// True on the tick a buff that has run `ticks` frames should award its next point.
inline bool MasteryDue(int ticks) { return ticks > 0 && ticks % kMasteryEveryTicks == 0; }

// The owner object's local-player flag: +0x930 == 1 on the machine that owns it.
inline bool LocalOwner(uint8_t* base, uint32_t owner_object) {
  return owner_object && rex::memory::load_and_swap<uint32_t>(base + owner_object + 0x930) == 1;
}
}  // namespace harmony::rusty_haste
