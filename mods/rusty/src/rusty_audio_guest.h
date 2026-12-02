#pragma once
// Rusty's sound bank SE_RUSTY (modding/tools/rusty_audio.py, from the player's own disk image), shared
// by her module (harmonyrecomp_dllRusty, which preloads it while she is in play) and her sub-weapon
// shot modules (which play its cues). They are separate host DLLs, so "already queued for this audio
// queue" is a process environment variable, as the other Rusty links (rusty_haste_guest.h).
//
// Loading is SE_FAMILIAR's (alucard_familiar.cpp EnsureFamiliarSounds): the native queue 82590680
// (path, kind 1 = .xsb / 2 = .xwb, group 0 = common), then a kick 82590878. Its token is the audio
// queue mutex at 82930B10, which changes when the audio system is rebuilt. A cue plays through
// 82239218(name, x, y, 1), the helper Nathan's voices and the Shield Rod use. Strings go on a scratch
// frame below the caller's stack, so the modules need no guest allocator.
#include <cstdint>
#include <cstring>
#include <cmath>
#include <rex/logging.h>
#include "rusty_audio.h"
#include "shanoa_glyph_guest.h"

namespace harmony::rusty_audio {
constexpr char kQueuedVar[] = "HARMONY_RUSTY_SE_QUEUE";
constexpr uint32_t kQueueToken = 0x82930B10;

inline uint32_t Load32(uint8_t* base, uint32_t a) { return rex::memory::load_and_swap<uint32_t>(base + a); }

// A scratch frame 0x400 below ctx's stack holding `text` at +0x200; returns the context to call with.
inline PPCContext Scratch(const PPCContext& ctx, uint8_t* base, const char* text, uint32_t& at) {
  PPCContext call = ctx;
  call.r1.u32 = (ctx.r1.u32 - 0x400) & ~15u;
  rex::memory::store_and_swap<uint32_t>(base + call.r1.u32, ctx.r1.u32);
  at = call.r1.u32 + 0x200;
  const size_t n = std::strlen(text);
  std::memcpy(base + at, text, n + 1);
  return call;
}

inline void EnsureBank(const PPCContext& ctx, uint8_t* base) {
  const uint32_t current = Load32(base, kQueueToken);
  if (!current) return;
  if (harmony::shanoa_guest::Published(kQueuedVar) == current) return;
  bool ok = true;
  const char* paths[] = {kBankXsb, kBankXwb};
  for (unsigned i = 0; i < 2; ++i) {
    uint32_t at;
    PPCContext load = Scratch(ctx, base, paths[i], at);
    load.r3.u64 = at; load.r4.u64 = i + 1; load.r5.u64 = 0;
    rex::runtime::ResolveIndirectFunction(0x82590680)(load, base);
    ok = ok && load.r3.u32 != 0;
  }
  PPCContext kick = ctx;
  kick.r1.u32 = (ctx.r1.u32 - 0x400) & ~15u;
  rex::memory::store_and_swap<uint32_t>(base + kick.r1.u32, ctx.r1.u32);
  kick.r3.u64 = 0;
  rex::runtime::ResolveIndirectFunction(0x82590878)(kick, base);
  // Mark it queued even when a file was refused, so a full queue is not hammered every frame; the
  // next audio-queue lifetime (a new token) tries again.
  harmony::shanoa_guest::Publish(kQueuedVar, current);
  REXLOG_INFO("[rusty audio] {} queued ({}), audio queue {:08X}", kBankXsb, ok ? "both files" : "a file was refused", current);
}

inline void Play(const PPCContext& ctx, uint8_t* base, const char* cue, float x, float y) {
  if (!std::isfinite(x) || !std::isfinite(y)) return;
  EnsureBank(ctx, base);
  uint32_t at;
  PPCContext call = Scratch(ctx, base, cue, at);
  call.r3.u64 = at; call.r4.s64 = int32_t(x); call.r5.s64 = int32_t(y); call.r6.u64 = 1;
  rex::runtime::ResolveIndirectFunction(0x82239218)(call, base);
  static int missing = 0;
  if (call.r3.s32 == -1 && missing++ < 8) REXLOG_WARN("[rusty audio] cue unavailable (bank not loaded yet?): {}", cue);
}
}  // namespace harmony::rusty_audio
