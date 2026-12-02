// Rusty's Bomber ("Mind Slasher", sub-weapon 22, module dllshotSubRustyBomb at 0x85E00000;
// user, 2026-11-28). Made by modding/tools/rusty_subweapons.py from the R. Zombie soul module
// (category 1 = sub-weapon, ID 22), driven by the Shanoa glyph shot engine (shanoa_glyph_shot.h).
//
// Mind Slasher, as in the user's capture of the original: eight discs (her blue star disc and its
// white silhouette, alternating) burst out of her and spiral outward, turning, until off screen,
// centred on her and moving with her. The whole ring is ONE shot: its sprite (animation 0,
// rusty_subweapons.bomb_frames) has the ring at every step with an attack box on each disc, so
// the game's own hits come from the frame boxes (SWPN row 22 ATK, slash). Animation 1 is blank.
#include "../generated/dllshotsubrustybomb/harmonyrecomp_init.h"
#include "shanoa_glyph_shot.h"
#include "rusty_audio_guest.h"

REX_EXTERN(__imp__sub_85E11D38);
REX_EXTERN(__imp__sub_85E12038);

namespace rusty_bomber {
namespace {
using namespace shanoa_glyph;
constexpr Glyph kGlyph{1, 22, "bomber", 1};
constexpr uint32_t kRingAnim = 0;
constexpr int kTicks = 64 * 2;                       // rusty_subweapons.bomb_ticks()

void Step(PPCContext& ctx, uint8_t* base, const Glyph&, uint32_t o, Shot& s, Look& look, float) {
  float cx, cy;
  if (OwnerCentre(base, s, cx, cy)) { s.x = cx; s.y = cy; }
  if (s.t == 0) harmony::rusty_audio::Play(ctx, base, harmony::rusty_audio::kBomber, s.x, s.y);
  if (s.t == 0 && g_logged.fetch_add(1) < 60)
    REXLOG_INFO("[bomber] {:08X} burst at ({:.0f}, {:.0f}), level {}", o, s.x, s.y, s.level);
  if (Struck(base, o, s) && g_logged.fetch_add(1) < 60) REXLOG_INFO("[bomber] {:08X} hit at tick {}", o, s.t);
  look.anim = kRingAnim;
  look.mirrored = false;
  if (s.t >= kTicks) s.ended = true;
}
}  // namespace
}  // namespace rusty_bomber

REX_EXTERN(sub_85E11D38) { shanoa_glyph::Update(ctx, base, rusty_bomber::kGlyph, __imp__sub_85E11D38, rusty_bomber::Step); }
REX_EXTERN(sub_85E12038) { shanoa_glyph::EndRequest(ctx, base, __imp__sub_85E12038); }
