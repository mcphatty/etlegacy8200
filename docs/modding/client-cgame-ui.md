# Client side: cgame and ui

## cgame (`src/cgame`)

| Area | Where |
|---|---|
| Init: extensions, cvars, gamestate, configstrings, media | `CG_Init` (`cg_main.c`), `CG_SetupExtensions`, `CG_RegisterCvars` |
| Media handles (`cgs.media`, type `cgMedia_t`) | `CG_RegisterGraphics`, `CG_RegisterSounds` (`cg_main.c`), struct in `cg_local.h` |
| Frame | `CG_DrawActiveFrame` (`cg_view.c`), then `CG_DrawActive` and `CG_Draw2D` (`cg_draw.c`), then `CG_DrawActiveHud` (`cg_draw_hud.c`) |
| Snapshots / prediction | `cg_snapshot.c`, `cg_predict.c` (`CG_PredictPlayerState`), `cg_playerstate.c` |
| Server commands / configstrings | `cg_servercmds.c` (`CG_ServerCommand`, `CG_ConfigStringModified`, `CG_ParseServerinfo`, `CG_ParseModInfo`) |
| Events | `cg_event.c` (`CG_EntityEvent`) |
| Entities | `cg_ents.c` (`CG_AddCEntity`), players `cg_players.c`, characters `cg_character.c` + `bg_character.c`, animation scripts `bg_animation.c` |
| Weapons | `cg_weapons.c`, `.weap` parser `cg_weapon_io.c` |
| Effects | `cg_effects.c`, `cg_localents.c`, `cg_particles.c` (`particles/particles.cfg`), `cg_marks.c`, `cg_trails.c`, `cg_flamethrower.c`, `cg_atmospheric.c` (weather), `cg_polybus.c` |
| HUD | registry `hudComponentFields[]` (`cg_draw_hud.c`), layout JSON `ui/huds.hud`, load/save `cg_hud_io.c`, editor `cg_hud_editor.c` (`edithud`/F7), popups `cg_popupmessages.c`, icon feed `cg_hud_iconfeed.c` |
| Panels | scoreboard `cg_scoreboard.c`, limbo (class/weapon select) `cg_limbopanel.c`, debriefing `cg_debriefing.c`, command map `cg_commandmap.c`, loading screen `cg_loadpanel.c`, fireteams `cg_fireteams.c`, shoutcaster `cg_shoutcastoverlay.c`, multiview `cg_multiview.c`, demo viewer `cg_edv.c` |
| Client console commands | `commands[]` (`cg_consolecmds.c`) |
| Cvars | `cvarTable[]` (`cg_cvars.c`) plus `extern` in `cg_local.h` |

**Add a HUD element:**
1. Add a field to the HUD struct in `cg_local.h`.
2. Add an `HUDF()` row to `hudComponentFields[]` with its draw function.
3. Add a default in `CG_Hud_Setup` and in `etmain/ui/huds.hud`.
4. If the HUD file version changes, check the versioning in `cg_hud_io.c`.

**vanilla vs ET:L client paths:** code guarded by `cg.etLegacyClient` (and
`IS_FUNC_SUPPORTED(...)`) is only used on ET:L clients. Keep the `else`
branches working if 2.60b clients stay supported.

## ui (`src/ui`, menus in `etmain/ui`)

- `UI_Init` (`ui_main.c`) loads `ui/menus.txt`. Every menu is a `.menu` script
  (`etmain/ui/*.menu`) that includes `ui/menudef.h` (owner-draw IDs, flags) and
  `ui/menumacros.h` (widget macros `MULTI`, `SLIDER`, `YESNO`, `CHECKBOX`,
  `EDITFIELD`, ...).
- The menu engine (`ui_shared.c`, `ui_parse.c`, `ui_script.c`, `ui_menu.c`,
  `ui_menuitem.c`) is compiled into **both** ui and cgame. In-game menus such
  as the limbo panel are cgame-side.
- `uiScript <name>` handlers live in `UI_RunMenuScript` (`ui_main.c`).
  Owner-draws: `UI_OwnerDraw`, with IDs in `menudef.h`.
- Global preprocessor defines available in menus: `ETLEGACY` (ET:L client),
  `NON_RELEASE_BUILD`, `OLD_CLIENT`, `ANDROID` (`ui_main.c`).

**Add a menu:**
1. Create `etmain/ui/foo.menu`.
2. Add `loadMenu { "ui/foo.menu" }` to `etmain/ui/menus.txt`.
3. Open it with `open foo` from a button action.

A cvar widget only needs the cvar name.

Server browser: `ui_main.c` filters servers by the `game` key (substring
`legacy`, our mod name must be added) and by `g_oss` platform bits
([building.md](building.md)).

## Translations

- `_()` marks strings for extraction. `__()` translates at runtime
  (`CG_TranslateString` / `UI_TranslateString`, which call `I18N_TranslateMod`
  compiled into the mod).
- Catalogs: `etmain/locale/mod/*.po` (mod strings, template
  `etlegacy_mod.pot`) and `etmain/locale/client/*.po` (engine strings).
  Tooling: `misc/i18n-sync-pot-files.py`.
- Mod translation is active only when `fs_game == MODNAME` (compile time), so
  it follows the rename automatically.

## Assets the client code expects

Everything referenced in `CG_RegisterGraphics`/`CG_RegisterSounds`,
`.weap` files, `.char` files, `particles/`, `ui/` and `gfx/` must exist in
our pk3 or in the stock paks. A missing asset shows the default shader (grey
or black-and-white checker) or no sound. Check with `developer 1`, which logs
the missing file.
