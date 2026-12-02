// Rusty's Hourglass (sub-weapon 21, module dllshotSubRustyHour at 0x85D80000; user, 2026-11-27:
// it speeds her up instead of slowing enemies). Made by modding/tools/rusty_subweapons.py from
// the R. Zombie soul module (category 1 = sub-weapon, ID 21), driven by the Shanoa glyph shot
// engine (shanoa_glyph_shot.h). Art: her own hourglass pickup (PAGE2 8 of the player's disk
// image), animation 0; 1 is blank. No boxes: it deals no damage.
//
// While it lives the shot floats over her head and keeps HARMONY_RUSTY_HASTE_<player> fresh;
// the exe scales her player entity's frame time meanwhile (src/rusty_time_scale.cpp), so her
// walking, whip and casts all run faster. The shot is its own entity and is not scaled, so the
// duration below stays real seconds. It lasts kBaseSeconds plus
// kPerLevel a mastery level and blinks for its last kBlinkTicks.
#include "../generated/dllshotsubrustyhour/harmonyrecomp_init.h"
#include "shanoa_glyph_shot.h"
#include "rusty_haste_guest.h"
#include "rusty_audio_guest.h"

REX_EXTERN(__imp__sub_85D91D38);
REX_EXTERN(__imp__sub_85D92038);

namespace rusty_hourglass {
namespace {
using namespace shanoa_glyph;
constexpr Glyph kGlyph{1, 21, "hourglass", 1};
constexpr uint32_t kIconAnim = 0;
constexpr float kBaseSeconds = 8.0f, kPerLevel = 0.5f;
// MP: the row's 50 (rusty_subweapons.py), charged by the game. Its attack attributes are 0x22
// like Chappy's since 2026-11-29, so this is on the native sub-weapon path: the Astral Ring
// discount applies and a cast with too little MP never starts.
constexpr int kBlinkTicks = 120;
constexpr float kAboveFeet = 62.0f;                 // her head is ~46 px up; the icon ~16 px tall

void Step(PPCContext& ctx, uint8_t* base, const Glyph&, uint32_t o, Shot& s, Look& look, float) {
  const uint32_t owner = OwnerObject(base, s);
  const uint32_t player = IsPlayer(base, owner) ? Read(base, owner + 0x924) : 0;
  float fx, fy;
  if (!player || !OwnerFeet(base, s, fx, fy)) { s.ended = true; return; }
  if (s.phase == 0) {
    s.aux = int((kBaseSeconds + kPerLevel * s.level) * 60.0f);
    s.phase = 1;
    harmony::rusty_audio::Play(ctx, base, harmony::rusty_audio::kHourglass, fx, fy - 24.0f);
    if (g_logged.fetch_add(1) < 60)
      REXLOG_INFO("[hourglass] {:08X} cast by player {:08X} (level {}): haste for {} ticks", o, player, s.level, s.aux);
  }
  harmony::rusty_haste::Refresh(player);
  // One native mastery point a second while it runs, so a buff that hits nothing still levels
  // (rusty_haste_guest.h: the game's rate and the Master Ring are the native call's own doing).
  if (harmony::rusty_haste::MasteryDue(s.t) && harmony::rusty_haste::LocalOwner(base, owner))
    harmony::rusty_haste::AddMastery(ctx, base, s.owner, kGlyph.id);
  s.x = fx;
  s.y = fy - kAboveFeet + 1.5f * std::sin(s.t * 0.1f);
  look.anim = kIconAnim;
  const int left = s.aux - s.t;
  look.visible = left > kBlinkTicks || (s.t / 5) % 2 == 0;
  if (s.t >= s.aux) {
    s.ended = true;
    if (g_logged.fetch_add(1) < 60) REXLOG_INFO("[hourglass] {:08X} haste over", o);
  }
}
}  // namespace
}  // namespace rusty_hourglass

REX_EXTERN(sub_85D91D38) { shanoa_glyph::Update(ctx, base, rusty_hourglass::kGlyph, __imp__sub_85D91D38, rusty_hourglass::Step); }
REX_EXTERN(sub_85D92038) { shanoa_glyph::EndRequest(ctx, base, __imp__sub_85D92038); }
