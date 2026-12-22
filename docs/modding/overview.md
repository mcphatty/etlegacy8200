# Overview: what we are building and how it fits together

Goal: a **full gameplay mod ("cmod")** for Wolfenstein: Enemy Territory on top
of ET: Legacy, plus a **texture pack**. This repo is a fork of the complete ET:L
source (engine + `legacy` mod, upstream master after v2.86.2). We change only
the **mod**. Players keep running the stock ET:L engine.

## The layers

```
┌───────────────────────────────────────────────────────────────────────────┐
│ Stock ET:L engine (etl / etlded, renderer). NOT ours, players' binaries.  │
│   src/client src/server src/qcommon src/renderer* src/sys ...             │
├───────────────────────────────────────────────────────────────────────────┤
│ Our mod = fs_game "<modname>"                                             │
│   qagame  (server game logic)       src/game  ── loose file on server     │
│   cgame   (client game/HUD/predict) src/cgame ┐                           │
│   ui      (menus)                   src/ui    ├─ inside <mod>_<ver>.pk3   │
│   bg_*    (shared, compiled into both) src/game/bg_*                      │
│   tvgame  (ETTV)                    src/tvgame ── loose file on server    │
│   data: menus, shaders, .weap, HUD, locale... etmain/ (repo) ─ in pk3     │
├───────────────────────────────────────────────────────────────────────────┤
│ Texture pack (separate pk3, see assets-and-textures.md)                   │
├───────────────────────────────────────────────────────────────────────────┤
│ Server-admin scripting: Lua (in qagame), configs                          │
├───────────────────────────────────────────────────────────────────────────┤
│ Original ET 2.60b assets etmain/pak0-2.pk3 (EULA, never redistributed)    │
└───────────────────────────────────────────────────────────────────────────┘
```

Consequences:
- Gameplay changes go into `src/game` (server, authoritative), `bg_*` (shared,
  for anything the client predicts: movement, weapon timing, ammo, spread),
  `src/cgame` (visuals, HUD, effects) and `etmain/` (data).
- Engine changes are pointless for players. Exceptions: bugfixes we want to
  upstream, or local debugging.
- Network formats, ABI structs and many limits are frozen
  ([engine-interface.md](engine-interface.md)).
- Every platform needs native libraries. The client libs of all platforms go
  into **one** pk3 ([building.md](building.md)).

## Open decisions (ask the user; record answers here)

| # | Decision | Notes |
|---|---|---|
| 1 | **Mod name** (`MODNAME`, fs_game) and URL | working title `etl8200`, URL `https://github.com/mcphatty/etlegacy8200` (set 2026-12-21, minimal rename done). Final name open. Must not be `legacy`; short, lowercase |
| 2 | **Version scheme** for the mod | decided 2026-12-21: own `MODVERSION`, start `0.1.0`, no commit hash, bumped by hand (`CMakeLists.txt`) |
| 3 | Support **vanilla 2.60b clients**? | if yes: TGA/JPG only, keep `!cg.etLegacyClient` paths, no new client features that need ET:L traps. If no: reject them (`g_guidCheck`/version check) and simplify |
| 4 | **Platforms** to ship | minimum: Linux x86_64 + i386, Windows x64 + x86. macOS needs a Mac runner |
| 5 | Texture pack **distribution** | optional (etmain, option A) vs mandatory (mod dir, option B) |
| 6 | Keep **Omni-bot** support? | every weapon/class change must update `g_etbot_interface.cpp` |
| 7 | Keep **ETTV/tvgame**? | renaming touches `src/tvgame` |
| 8 | **Upstream sync** strategy | decided: sync locally via `upstream` remote + merge (see "Sync workflow" below). Open: merge `upstream/master` regularly vs only release tags |

## Recommended first steps

1. ~~Add the `upstream` remote, fetch the tags and push them to `origin`~~
   (done 2026-12-21, [building.md](building.md)).
2. ~~Minimal rename (`etl8200`) and own `MODVERSION`~~ (done 2026-12-21).
   Still to do: the branding step (menus, loading screen, banners) per
   [policy-and-identity.md](policy-and-identity.md), including the
   "DEVELOPMENT BUILD" banner switch `MODRELEASE`
   ([building.md](building.md#etl-version-string-needs-the-upstream-git-tags)).
3. ~~Packaging script for Linux 64/32 + Windows x64/x86~~ (done 2026-12-22:
   `misc/build-mod-release.sh`, one Docker container, see
   [building.md](building.md#release-build-for-linux--windows-one-command-one-container)).
   Still to do: test the Windows DLLs in a game; optionally run the script in a
   GitHub Actions workflow (plus a macOS job).
4. Wire up `trap_DemoTools_Legacy` in `CG_SetupExtensions` (needed for demo
   tools under a non-`legacy` name).
5. Report the LuaSQL 2.8.1 empty-result bug upstream (ET:L and
   lunarmodules/luasql). Our fix is in `vendor/luasql/ls_sqlite3.c`; details in
   [building.md](building.md#release-build-for-linux--windows-one-command-one-container).
   Before a public release, clarify the licenses of Omni-bot and GeoIP.dat.
6. Gameplay work. Use cvars for tunables, `bg_*` for predicted logic, and keep
   Omni-bot and Lua in sync.

## Upstream relationship

- Upstream: <https://github.com/etlegacy/etlegacy> (`git remote add upstream
  https://github.com/etlegacy/etlegacy.git`). Their release tags look like
  `v2.86.2`.
- Keep diffs against upstream **small and localized** so merges stay cheap.
  Prefer new files (`g_<modname>_*.c`, `cg_<modname>_*.c`) and narrow hooks
  in existing files over rewriting upstream code. Keep the upstream formatting
  (uncrustify) so diffs do not explode.
- Engine bugfixes we find should go upstream as PRs; we cannot ship them to
  players ourselves. Pushing to upstream directly is not possible without
  write access there; contributions go through our repo plus a pull request.

### Sync workflow (pull in upstream changes)

Sync **locally via the `upstream` remote**, not with GitHub's "Sync fork"
button. The button only updates the branch and does **not** transfer tags. The
build needs the ET:L tags for its version string
([building.md](building.md#etl-version-string-needs-the-upstream-git-tags)).

One-time setup per clone (only needed for syncing; the existing ET:L tags
already come with a clone of `origin`):

```sh
git remote add upstream https://github.com/etlegacy/etlegacy.git
git fetch upstream --tags
```

Each sync:

```sh
git checkout master && git pull                # start from our current state
git fetch upstream --tags                      # new commits + new release tags
git merge upstream/master                      # or a release tag, e.g. git merge v2.87.0
git submodule update --init                    # upstream may move the libs/ submodule
git describe --abbrev=7                        # check: v2.x.y-N-g<hash>, not missing
```

- **Merge, do not rebase:** `master` is published, so rewriting it would break
  other clones.
- **Branch or tag** (open decision #8): `upstream/master` brings the newest
  fixes, but also engine features that players' release binaries may not have
  yet. A release tag (`v2.x.y`) matches what players run.
- **Expected conflicts** are in files we changed on purpose: `MODNAME`/`MODURL`/
  `MODVERSION` in `CMakeLists.txt`, the pk3 name in `cmake/ETLBuildMod.cmake`,
  `MODVERSION` in `cmake/ETLVersion.cmake`, the defaults in `easybuild.sh`/
  `easybuild.bat`, `mod_version` in `src/game/g_cvars.c`, the LuaSQL fix in
  `vendor/luasql/ls_sqlite3.c` (drop it once upstream has a fix), plus any
  gameplay code we touched. Keep our values. Check afterwards that `legacy` has not come
  back: `grep -n 'MODNAME\|modname=' CMakeLists.txt easybuild.sh easybuild.bat`.
- **After the merge:** do a clean mod build (see [building.md](building.md)).
  Check the pk3 name (`etl8200_<MODVERSION>.pk3`) and that cmake does not print
  "Not using source from git repo". Then push to `origin` **including the new
  tags**: `git push origin master --tags`. That way new ET:L release tags also
  reach our repo and clones of it. GitHub's sync button does not transfer them.
