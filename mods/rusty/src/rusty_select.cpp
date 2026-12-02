// Rusty (character 13): "Yatta!" when she is confirmed on Character Select (user, 2026-11-28:
// "use CLEAR 0 sound in character select screen if she is confirmed"; cue SE_RUSTY_YATTA of her
// bank SE_RUSTY, modding/tools/rusty_audio.py).
//
// 823DC320(character ID) is the select voice: IDs 1..9 look up a pair of cue IDs (English /
// Japanese) and play it by name through 82591790 -> 82591818(name, 0). IDs 10 and up (Simon,
// Fuma, the test characters) play nothing. For ID 13 this queues her bank (the native queue,
// rusty_audio_guest.h EnsureBank; a no-op once queued for this audio queue) and plays the cue
// the same way, by name and without position. The bank loads asynchronously, so the very first
// confirm after the game starts may be silent.
#include "../generated/default/harmonyrecomp_init.h"
#include "rusty_audio_guest.h"
#include "hod_hooks.h"

REX_EXTERN(__imp__sub_823DC320);

namespace {
constexpr uint32_t kRustyId = 13;
constexpr uint32_t kPlayByName = 0x82591818;
}

REX_EXTERN(sub_823DC320) {
  HOD_PASS_IF_OFF(kRusty, __imp__sub_823DC320);
  if (ctx.r3.u32 != kRustyId) { __imp__sub_823DC320(ctx, base); return; }
  harmony::rusty_audio::EnsureBank(ctx, base);
  uint32_t at;
  PPCContext call = harmony::rusty_audio::Scratch(ctx, base, harmony::rusty_audio::kYatta, at);
  call.r3.u64 = at;
  call.r4.u64 = 0;
  rex::runtime::ResolveIndirectFunction(kPlayByName)(call, base);
  static int told = 0;
  if (told++ < 4) REXLOG_INFO("[rusty select] Yatta! (play returned {:08X})", call.r3.u32);
}
