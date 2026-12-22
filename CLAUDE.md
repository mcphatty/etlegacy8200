# CLAUDE.md

Fork of **ET: Legacy** (full engine + `legacy` mod source, upstream master after
v2.86.2) that we are turning into our own **gameplay mod (cmod) plus a texture
pack** for Wolfenstein: Enemy Territory. Players keep the **stock ET:L engine**.
We only ship mod libraries (qagame/cgame/ui/tvgame) and pk3s.

Detailed docs: **[docs/modding/README.md](docs/modding/README.md)**. Read
`overview.md` first, then whatever the task touches.

## Hard rules

1. **The mod name must not be `legacy`.** The version scheme must be our own
   (not `ET Legacy v2.x`), and branding must be ours with "Based on ET: Legacy"
   attribution (upstream policy, enforced by master-server delisting). See
   `docs/modding/policy-and-identity.md`.
2. **GPLv3.** Never remove or alter existing license headers. New source files
   get the GPLv3 header (copy it from an existing file). No GPL-incompatible
   dependencies.
3. **Never commit or ship original ET assets** (`pak0-2.pk3` content or
   derivatives). They are under the ET EULA.
4. **Engine code is not ours to ship.** Changes in `src/client`, `src/server`,
   `src/qcommon` (except the shared `q_shared.*`/`q_math.c`), `src/renderer*`,
   `src/sys` have no effect for players. Mod code lives in `src/game`,
   `src/cgame`, `src/ui`, `src/tvgame` and `etmain/`.
5. **Frozen ABI and network format.** Do not change `playerState_t`,
   `entityState_t`, `usercmd_t`, other `ETL_260B_NOEDIT` structs, the
   `*_public.h` trap and export enums, the first members of
   `gentity_t`/`gclient_t`, or `bg_public.h` symbols the engine uses (`CS_PLAYERS`,
   `STAT_PLAYER_CLASS`, ...). Respect the bit budgets (`ps.weapon` 7 bits, so
   ≤64 weapons; events < 256; stats are 16-bit). See
   `docs/modding/engine-interface.md`.
6. **Shared `bg_*` code runs on server and client (prediction).** Anything the
   client predicts (movement, weapon timing, ammo, spread) goes in `bg_*`, and
   server-only tunables must reach the client via configstring/`CS_MODINFO`.
7. **Engine features only through extensions** (`trap_GetValue`,
   `src/qcommon/vm_ext.h`), always with a fallback. Players run the release
   (2.86.2), not this tree.

## Build (verified 2026-12-21/22)

```sh
# development: mod only, Linux 64-bit native (≈1 min); outputs in build/etl8200/ (etl8200_<ver>.pk3 + libs)
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug -DCROSS_COMPILE32=OFF \
  -DBUILD_CLIENT=OFF -DBUILD_SERVER=OFF -DBUILD_MOD=ON -DINSTALL_EXTRA=OFF
cmake --build build
# release: Linux x86_64 + i386 and Windows x64 + x86 in one Docker container,
# merged multi-platform pk3 + server packages in dist/ (≈90 s with cached images)
misc/build-mod-release.sh
```

- Native builds on the dev machine need glibc 2.43, so they are for local
  testing only. Distributable binaries come from `misc/build-mod-release.sh`
  (glibc 2.28, Windows DLLs without MinGW runtime dependencies). mingw-w64 and
  32-bit libs are not installed locally and there is no sudo, so everything
  else goes through Docker (docs/modding/building.md).
- Mod name: working title **`etl8200`** (final name still open). It is set in
  three places that must stay in sync: `MODNAME`/`MODURL` in `CMakeLists.txt`,
  the defaults in `easybuild.sh` (`MODNAME=${MODNAME:-etl8200}`), and
  `SET modname=` in `easybuild.bat`. Never `legacy`.
- Mod version: `MODVERSION "0.1.0"` in `CMakeLists.txt` (pk3 name
  `etl8200_0.1.0.pk3`, `mod_version` cvar). It is separate from the ET:L
  version (`ETLEGACY_VERSION`), which stays the engine/API level for
  compatibility checks.
- **The build needs the upstream git tags** for the ET:L version
  (`git describe` → `v2.86.2-216-g...`). They are pushed to `origin`
  (2026-12-21), so normal clones get them. Shallow clones (`--depth`) or
  `--no-tags` do not. After each upstream release, fetch and push the new tags
  again (sync workflow). Without tags cmake silently falls back to
  `2.86-dirty`, which breaks ET:L client detection in cgame/ui (see
  docs/modding/building.md).
- **Our changes outside the mod dirs:** `vendor/luasql/ls_sqlite3.c` (LuaSQL
  2.8.1 empty-result fix, see building.md). Keep it on upstream merges.
- **Syncing with upstream:** locally via `git fetch upstream --tags` +
  `git merge` (never GitHub's "Sync fork" button, which drops tags; never
  rebase `master`). See "Sync workflow" in docs/modding/overview.md.
- A self-built engine with `MODNAME=<ours>` treats our mod as the default mod
  and hides stock behavior. Test with official binaries or an engine built with
  `MODNAME=legacy`.
- **Local test client:** `./setup_client.sh` installs the newest official ET:L
  release into `client/` (gitignored). Paks need `--accept-eula`, which is the
  user's decision, never pass it on your own. `./install_mod.sh` copies
  `build/etl8200/` into it after each build. Start with
  `client/run.sh +set fs_game etl8200 +devmap oasis` (own homepath `client/home/`).
  See docs/modding/running-and-testing.md.
- There are no unit tests. Verification means: no **new** compiler warnings on
  the Linux and MinGW cross builds, plus in-game testing
  (docs/modding/running-and-testing.md). Baseline: the Linux Debug build with
  GCC 15 has 3 pre-existing upstream warnings (`cg_info.c` unused
  `color_button_hover`, `cg_hud_editor.c` unused `hudEditorCompDropdown`,
  bundled `sqlite3.c`). In `misc/build-mod-release.sh`: lnx64, win64 and win32
  have 0 warnings, lnx32 has 4 linker warnings (`DT_TEXTREL`, bundled SQLite).

## Code style

- Mod code is **C90** (`C_STANDARD 90`, effectively gnu90, so `//` comments
  are fine): declarations at the top of blocks (`-Wdeclaration-after-statement`),
  no implicit function declarations (error). The engine is C99.
- Follow the **upstream ET:L style** (tabs, Allman braces, `uncrustify.cfg`,
  uncrustify 0.78.1 via `python3 misc/autoformat.py`, Doxygen `@brief` blocks
  on functions, `qboolean`, `G_Printf`/`CG_Printf`/`Com_Printf`). It keeps
  upstream merges cheap. This overrides the personal C++ style in the global
  CLAUDE.md for C files. That style only applies to new C++ code (the only C++
  is the Omni-bot bridge `src/game/etbot/`).
- Keep the diff against upstream small and localized. Prefer new files and
  narrow hooks over rewriting upstream functions.
- Commit message prefix by area, as upstream does: `game:`, `cgame:`, `ui:`,
  `mod:`, `tvgame:`, `assets:`, `build:`, `docs:`. Commit only when asked.

## Where things are

| Task | Start at |
|---|---|
| Weapon stats | `weaponTable[]`, `modTable[]` in `src/game/bg_misc.c`; visuals in `etmain/weapons/*.weap` |
| Classes / loadouts | `src/game/bg_classes.c` |
| Movement | `src/game/bg_pmove.c` |
| Damage / hit detection | `src/game/g_combat.c`, `g_antilag.c` |
| Server cvars | `gameCvarTable[]` in `src/game/g_cvars.c` (+ `g_cvars.h`) |
| Client commands / votes | `aCommandInfo[]` `g_cmds_ext.c`, `aVoteInfo[]` `g_vote.c` |
| HUD | `src/cgame/cg_draw_hud.c`, `etmain/ui/huds.hud` |
| Menus | `etmain/ui/*.menu`, `src/ui/ui_main.c` |
| Lua hooks | `src/game/g_lua.c` |
| Mod pk3 build | `cmake/ETLBuildMod.cmake` (packs `etmain/` + cgame/ui) |
| Mod identity | `MODNAME`/`MODURL` in `CMakeLists.txt`, checklist in policy-and-identity.md |
| Server package files | `misc/etl8200/` (server/mod configs, description.txt); extras (Omni-bot, WolfAdmin, GeoIP) are downloaded by `misc/build-mod-release.sh` |
| Server setup guide | `docs/modding/running-and-testing.md` ("Setting up a server") |

## Keep the docs current

When you learn something non-obvious (a gotcha, a verified command, a decision
by the user), update the matching file in `docs/modding/`. Record decisions in
the "Open decisions" table in `docs/modding/overview.md`. Mark unverified
claims as such.
