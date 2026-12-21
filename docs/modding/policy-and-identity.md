# Policy, licensing and mod identity

## Upstream rules for derivative mods (binding)

Source: the ET:L wiki pages "Modding, Naming & Licensing Policy" and "AI Agent
Rules & Constraints" (created 2026-12-13, updated 2026-12-20):
<https://github.com/etlegacy/etlegacy/wiki/Modding,-Naming-&-Licensing-Policy>,
<https://github.com/etlegacy/etlegacy/wiki/AI-Agent-Rules-Constraints>.

1. **Unique mod name.** `fs_game`/`MODNAME` must not be `legacy`, by default,
   hardcoded, or otherwise.
2. **Own version scheme.** Do not reuse or spoof ET:L version strings
   (`ET Legacy v2.x.x`) in CMake, UI, or network/serverinfo.
3. **Branding.** Never present the mod as "ET: Legacy" or use its logos. Window
   titles, loading screens, console banners and UI strings show our mod's name.
   "Based on ET: Legacy" / "Powered by ET: Legacy" is encouraged.
4. **Master server.** Servers listing as `legacy` with modified code are
   contacted, then delisted after one month. A properly renamed mod is fine.
5. **GPLv3.** Anyone distributing binaries or a pk3 with game code must publish
   the complete corresponding source under GPLv3. Keep every existing copyright
   and license header. New source files (`.c .h .cpp .lua`, build scripts) get
   the GPLv3 header (copy it from an existing file and add our own copyright
   line). Add no GPL-incompatible dependencies. The id Software "additional
   terms" of the ET GPL release still apply (see `COPYING.txt`, README of
   upstream).
6. **Original game assets** (`pak0-2.pk3`) are under the ET EULA and must
   **never** be redistributed, not even modified. A texture pack may only
   contain our own or properly licensed work (see [assets-and-textures.md](assets-and-textures.md)).

Checklist before finishing any change to `CMakeLists.txt`, version code, UI
menus or server init (from the wiki agent rules):
1. fs_game is not `legacy`.
2. Version strings are distinct from ET:L releases.
3. Upstream copyright headers are intact.
4. New files carry the GPLv3 header.
5. User-facing branding is clearly ours.

## Mod name

Working title: **`etl8200`** (set 2026-12-21; the final name is still open).
Docs use `<modname>` where the name is generic. Constraints for the final name:
- lowercase, short (it appears in pk3 names, paths, serverinfo `gamename`, and
  every pk3 path counts towards the 16000-char gamestate), and no `legacy`
  prefix (see the tracker caveat below).
- `<modname>_<version>.pk3`: keep pk3 names short (<64-byte paths for 2.60b
  safety, see `docs/assets.md`).

## Rename checklist (where the identity lives)

Primary switch: `CMakeLists.txt` `MODNAME`/`MODURL`. They become the compile
defines `MODNAME`/`MODURL` (`cmake/ETLVersion.cmake`, fallback in
`src/qcommon/q_shared.h`). This automatically drives:
- the output dir and pk3 name `${MODNAME}_<ver>.pk3` (`cmake/ETLBuildMod.cmake`)
- serverinfo `gamename` (`src/game/g_cvars.c`) and `mod_url`
- the `omnibot_path` default `MODNAME "/omni-bot"`, `OMNIBOT_MODNAME`
- `<MODNAME>_axismapxp*` cvars, log prefixes, init banners, the loading panel label
- mod i18n (`I18N_TranslateMod` only runs if `fs_game == MODNAME`,
  `src/qcommon/i18n.c`)

**Done (minimal rename, 2026-12-21):** `MODNAME "etl8200"`/`MODURL` in
`CMakeLists.txt`, the defaults in `easybuild.sh` (~l.597-598), and
`SET modname=etl8200` plus the copy path `%cd%\%modname%\` in `easybuild.bat`.
These three places must stay in sync on the final rename. A mod-only build
then produces `build/etl8200/etl8200_<ver>.pk3`.

Still open (separate steps, not needed for the name itself):

| Where | What |
|---|---|
| `.github/workflows/ci.yml` | `build/legacy/...` artifact paths, `legacy_*.pk3`, `etlegacy-mod-*.zip` |
| `src/tvgame/tvg_local.h` | `MODNAME_TV "legacyTV"` |
| `src/tvgame/tvg_main.c` (~l.481) | `fs_game == "legacy"` → `level.mod = LEGACY` (gates tv commands in `tvg_cmds_ext.c`) |
| `src/ui/ui_main.c` (~l.6900-7120, 7800-7930) | server browser filters match `"legacy"` in the `game` key; MOTD text (~6710) |
| `etmain/ui/playonline.menu` | browser mod filter list |
| `src/ui/ui_loadpanel.c` | update URL |
| `etmain/ui/credits_etlegacy.menu`, `etlegacy_{github,discord,website,halloffame}.menu`, `credits_quit.menu` | ET:L branding/links. Keep credits as "based on" attribution. |
| `etmain/configs/legacy*.config` | server config names (cosmetic) |
| `misc/description.txt` | text shown in the mods menu (installed to `<mod>/`) |
| `src/cgame/cg_loadpanel.c`, `cg_main.c` (`cg_legacyVersion` cvar) | version/brand display |
| `src/game/g_cvars.c` | `mod_version` cvar (currently `ETLEGACY_VERSION`) |
| `misc/luals-definitions/`, Lua docs | mention `legacy` paths |
| `etmain/ui/menumacros.h` → `ui/version_generated.h` | version shown in menus |

Leave the engine identity alone: `PRODUCT_NAME`/`PRODUCT_LABEL`
("ET Legacy") in `q_shared.h` belong to the **engine**. The mod uses
`PRODUCT_LABEL` only to *detect* ET:L clients (`MOD_CHECK_ETLEGACY`).

### Version scheme

Two different things used the ET:L version (`ETLEGACY_VERSION` from
`cmake/ETLVersion.cmake` / `VERSION.txt`, shared with the engine via
`src/qcommon/version.c`):

1. **Mod identity**. **Done (2026-12-21):** our own `MODVERSION "0.1.0"`
   (`CMakeLists.txt`) is used for the pk3 name and the `mod_version`
   serverinfo cvar. The loading screen, menus, console banners, MOTD fallback
   and tvgame still show the ET:L version. That is part of the later branding
   step, see [building.md](building.md#versions-our-mod-version-vs-the-etl-version).
2. **ET:L client detection** (`MOD_CHECK_ETLEGACY`, `LEGACY_PATCH_CLAMP` /
   `OLD_CLIENT` in `ui_main.c`, `IS_FUNC_SUPPORTED`). These compare against
   the engine version the mod was built for. They need ET:L numbers, not ours.
   Today they break whenever `ETLEGACY_VERSION` does not start with `v2.`
   (see [building.md](building.md#etl-version-string-needs-the-upstream-git-tags)).
   These stay on ET:L numbers. Solved by fetching the upstream git tags
   (2026-12-21). The tag-independent alternative (fixed prefix
   `"ET Legacy v2."` in `MOD_CHECK_ETLEGACY`) is not done.

## How the stock engine treats a mod that is not `legacy`

The stock ET:L engine is compiled with `DEFAULT_MODGAME = "legacy"`. A renamed
mod is a "non-default mod" everywhere `IS_DEFAULT_MOD` is checked
(`src/qcommon/qcommon.h`). Verified in source:

| Engine behavior | Location | Consequence for us |
|---|---|---|
| Empty `fs_game` becomes `legacy` | `src/qcommon/files.c` (`FS_InitFilesystem`) | Players start with `+set fs_game <modname>`. Joining a server running our mod switches `fs_game` automatically. |
| Demo pause/rewind only for the default mod **or** a cgame that calls the `trap_DemoTools_Legacy` extension | `src/client/cl_cgame.c` `CL_CgameDemoToolsSupported` | Our cgame must fetch and call that extension (not wired up in `CG_SetupExtensions` yet), or demo tools are lost. |
| Tracker reads `stats[STAT_PLAYER_CLASS]` only if `gamename` starts with `legacy`, else `stats[5]` | `src/server/sv_tracker.c` | Wrong class reported to trackers (cosmetic, server-side). |
| ui load failure falls back to legacy's ui | `src/sys/sys_main.c` `Sys_LoadGameDll` | Fine (used during downloads). |
| Download container/whitelist check only for etmain/legacy | `src/qcommon/download.c` | Our pk3s are not checked. |
| Engine-side mod translations only for legacy | `files.c`, `i18n.c` | Our cgame/ui use their own catalogs. Probably irrelevant. |
| Browser hostname length 72 vs 36 | `src/client/cl_main.c` | Cosmetic. |
| Loud missing-sound errors only for default mod | `snd_mem.c` | Debugging convenience only. |
