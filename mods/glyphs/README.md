# New glyphs for Shanoa: Refectio, Arma Custos and the glyph pack

Seven Order of Ecclesia glyphs for Shanoa, all in package 20, the **Shanoa glyph pack**: Refectio and Arma Custos (exe code), and Arcus, Ascia, Scutum, Umbra and Cubus (one shot module each, test builds). The glyph rows are native data, so the glyph menu, MP cost, cast motion, permission and chest drops all work the game's own way. The native code supplies the effect, because a DLC glyph with no shot module of its own creates nothing.

Manifest: [`mod.json`](mod.json). Hooks: [`docs/HOOKS.md`](../../docs/HOOKS.md).

## Refectio (package 20)

A heal over time: 20 ticks, one per second, self only. The total comes from the game's own spell formula, the same one Charlotte's Heal uses: L1 + (Lmax − L1) × level/8, then + (P/64 + 0.25) × INT. Each tick shows the native green number and awards one mastery point, because a heal never hits an enemy. Recasting restarts the heal; it does not stack.

- **Source**: Chapter 7 (Astarte) purple chests (weight 300) and boss chest (1000), Normal and Hard. The chest roll filters by permission, so only Shanoa receives it.
- **Cast art**: only when the package is built with the player's own USA Order of Ecclesia ROM (`--ooe <rom>`). Without it Refectio draws no effect. A code-drawn stand-in was tried and rejected.
- **Online**: only the caster's machine heals; HoD syncs HP from there.

## Arma Custos (package 20; its drop is in the Catacombs package 10)

80 MP. STR rises for 60 s, by more the more HP Shanoa is missing, and by more again with Dextro and Sinestro Custos in her weapon slots. Cerberus's third head hovers above her while it lasts (OoE art, only from the player's ROM). It drops from the Catacombs boss chest (Cerberus). It adds STR separately from food buffs, so the two don't replace each other.

Since 2026-11-24 its glyph row, text and art are in package 20 with Refectio (glyph 9; a DLC glyph table holds one run of indexes: 8 Refectio, 9 Arma Custos, 10 Umbra, 11 Cubus). The **Catacombs** package keeps only its boss-chest entry and its old text index (so the souls' text indexes do not move). Its code is here and has its own runtime switch (`arma-custos`).

## The glyph pack: Arcus, Ascia, Scutum, Umbra, Cubus (package 20, test builds)

| Glyph | Kind | OoE art | What it does |
| --- | --- | --- | --- |
| Arcus | weapon 161 | rap03 | a bow at her hand; looses an arrow that flies until it hits |
| Ascia | weapon 162 | rap04 | an axe tossed in an arc, spinning; ends on terrain |
| Scutum | weapon 163 | rap09 | a shield held overhead while the attack button is held; blocks (guard slot synced online) |
| Umbra | glyph 10 | ram08 | a darkness soul that seeks enemies in lunges |
| Cubus | glyph 11 | ram10 | drops a block that stacks; blocks are solid terrain while they last |

User choices (2026-11-24): Arcus, Ascia and Scutum are Shanoa **weapons** (her two weapon slots, as HoD made Dextro and Sinestro Custos); Umbra and Cubus are spells in her glyph slots. The pack **requires the player's OoE ROM**: all art is converted 1:1 from it (`tools/ooe_glyph_art.py`); without it the shots work but are invisible.

Each glyph is a DLC row plus its own shot module: the 8-bit DLC's R. Zombie soul module rebased to its own slot from 0x85A80000 and given the glyph's category and ID. The behaviour is `src/shanoa_glyph_<key>_module.cpp` over the shared engine `src/shanoa_glyph_shot.h` (Rusty's sub-weapons use the same engine). Shanoa's own module hard-codes which weapons fire glyph shots; `shanoa_glyphs.py header` generates copies of those five checks that also accept the pack's weapons (`shanoa_weapon_glyphs.cpp`, compiled into `dllShanoa`).

Exe side (`src/shanoa_glyph_bridge.cpp`, runtime switch `shanoa-glyphs`): Cubus blocks report as solid tiles through the tile-attribute lookup 823C31D8, so players, enemies and items stand on them; Scutum's guard slot is set after the native guard start (hub chain `kGuardStart`, inside Shield Rod's handler) so PAMA carries it online. The modules and the exe share tables through published guest addresses (`core/runtime/shanoa_glyph_guest.h`).

State: built and tested in the test copy through eight rounds (see [`docs/SHANOA_GLYPHS.md`](docs/SHANOA_GLYPHS.md), [`docs/CUBUS_TECHNICAL.md`](docs/CUBUS_TECHNICAL.md)). Settings and text: `config/shanoa_glyphs.json`. [`docs/SHANOA_GLYPHS_PORT.md`](docs/SHANOA_GLYPHS_PORT.md) is the port spec written for the HoD Tools developer (2026-11-25), with a snapshot of the sources in `docs/shanoa_glyphs_port/`.

## How it hooks the game

`refectio.cpp` and `arma_custos.cpp` each register handlers for the skill factory, skill preload, player update and owner draw; Arma Custos also adds the status summary and the STR value. Before the hub, Refectio's overrides called Arma Custos and the familiars directly. Now each is independent.

## Build

```
python mods/glyphs/tools/refectio.py header                      # refectio_balance.h
python mods/glyphs/tools/arma_custos.py header                   # arma_custos_balance.h
python mods/glyphs/tools/shanoa_glyphs.py module                 # glyph pack: rebase + patch the five modules
python mods/glyphs/tools/shanoa_glyphs.py codegen
python mods/glyphs/tools/shanoa_glyphs.py header                 # shanoa_glyphs_balance.h + shanoa_weapon_glyphs.cpp (needs the OoE ROM)
python mods/glyphs/tools/shanoa_glyphs.py build                  # the five modules
python core/tools/rebuild_recomp.py ON POISONWORM                # the test exe (glyph pack included)
python mods/glyphs/tools/shanoa_glyphs.py install                # refectio.py install (package 20 with every glyph) + modules
python mods/catacombs/tools/catacombs_dlc.py build               # Arma Custos's boss-chest drop (package 10)
```

Without the glyph pack, `refectio.py install [--ooe <OoE ROM>]` and `rebuild_recomp.py ON` still build Refectio and Arma Custos. `shanoa_glyphs.py grant` puts one of each into the test save; `preview` renders the converted sprites.

`refectio.py verify` checks the installed package and chests; `refectio.py uninstall` removes both; `chests --test-weight 9000` boosts the chests for a test.
