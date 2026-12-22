# Building the mod (Linux, Windows, macOS, multi-platform pk3)

The mod consists of four native libraries plus a pk3. There are no QVMs: every
platform needs its own compiled binaries.

| Module   | Runs on | Source        | Shipped as                              |
|----------|---------|---------------|-----------------------------------------|
| `qagame` | server  | `src/game`    | loose file in `fs_basepath/<mod>/`      |
| `tvgame` | ETTV    | `src/tvgame`  | loose file in `fs_basepath/<mod>/`      |
| `cgame`  | client  | `src/cgame`   | inside `<mod>_<ver>.pk3` (all platforms)|
| `ui`     | client  | `src/ui`      | inside `<mod>_<ver>.pk3` (all platforms)|

The pk3 also contains everything under `etmain/` of this repo (menus, shaders,
weapon files, HUD, locale, ...). See `cmake/ETLBuildMod.cmake`.

## Library file names per platform

Defined by `Sys_GetDLLName()` in `src/qcommon/qcommon.h` (engine side, so these
names are fixed) and `LIB_SUFFIX`/`ARCH` in `cmake/ETLPlatform.cmake`:

| Platform        | Example                              | `platforms.manifest` token |
|-----------------|--------------------------------------|----------------------------|
| Windows 32 bit  | `cgame_mp_x86.dll`                   | `win_x86`                  |
| Windows 64 bit  | `cgame_mp_x64.dll`                   | `win_x86_64`               |
| Linux 32 bit    | `cgame.mp.i386.so`                   | `lnx_x86`                  |
| Linux 64 bit    | `cgame.mp.x86_64.so`                 | `lnx_x86_64`               |
| Linux ARM64     | `cgame.mp.aarch64.so`                | `lnx_armv8_64`             |
| macOS (fat)     | `cgame_mac` (x86_64 + arm64 in one)  | `macos_x86_64 macos_aarch64` |
| Android         | `libcgame.mp.android.<abi>.so`       | `android_aarch64` ...      |

A client loads the file matching **its own** build: a 64-bit ET:L client needs
the `x86_64`/`x64` cgame, a 32-bit client the `i386`/`x86` one. Ship both.

## Prerequisites

- `git submodule update --init` (the `libs/` submodule holds bundled Lua,
  SQLite, cJSON, ...). Already checked out in this repo.
- CMake >= 3.x, a C compiler, `ninja` (optional), `zip`.
- For the full engine (not needed for the mod): SDL/GL/X11/audio dev packages.

## Versions: our mod version vs. the ET:L version

There are two versions:

- **Mod version** `MODVERSION` (our own, currently `0.1.0`), set in
  `CMakeLists.txt` next to `MODNAME`. It is passed to the code as a compile
  define (`cmake/ETLVersion.cmake`) and used for the pk3 name
  (`etl8200_0.1.0.pk3`, `cmake/ETLBuildMod.cmake`) and the `mod_version`
  serverinfo cvar (`src/game/g_cvars.c`). Bump it by hand for releases. It is a
  plain CMake variable (not cached), so a changed value applies to existing
  build dirs.
  Still showing the ET:L version (cosmetic, later branding step): console init
  messages (`g_main.c`, `cg_main.c`, `ui_main.c`, `tvg_main.c`), the loading
  screen (`cg_loadpanel.c`), the MOTD fallback (`ui_main.c`), the menus
  (`main.menu`, `ingame_main.menu`), and tvgame's `mod_version`.
- **ET:L version** `ETLEGACY_VERSION`/`ETLEGACY_VERSION_INT`, the engine/API
  level the code targets. It is used for client detection and feature checks
  and stays ET:L's.

### ET:L version string: needs the upstream git tags

`cmake/ETLVersion.cmake` derives the ET:L version from `git describe`, so it
needs the **ET:L tags** in the clone. Since 2026-12-21 they are pushed to our
repo (`origin`), so a normal `git clone` has them. Not included: shallow
clones (`--depth`, the default of `actions/checkout`, which needs
`fetch-depth: 0`) and `--no-tags`. Check with:

```sh
git describe --abbrev=7     # expect e.g. v2.86.2-216-g4437e19
```

If it fails, fetch them from upstream:
`git remote add upstream https://github.com/etlegacy/etlegacy.git && git fetch upstream --tags`.
Alternatively export `CI_ETL_DESCRIBE`/`CI_ETL_TAG` (e.g.
`v2.86.2-216-g4437e19` / `v2.86.2`) before running cmake. New ET:L release
tags only reach `origin` when we push them (see the sync workflow in
[overview.md](overview.md#sync-workflow-pull-in-upstream-changes)).

**Without tags the build silently falls back** to `VERSION.txt`:
`ETLEGACY_VERSION = "2.86-dirty"` (cmake prints "Not using source from git
repo, using default version"). That breaks ET:L client detection.
`MOD_CHECK_ETLEGACY` in `src/qcommon/q_shared.h` compares the first 13
characters of the client's `etVersion` (`"ET Legacy v2.86.2 ..."`) with
`"ET Legacy " ETLEGACY_VERSION`. With `2.86-dirty` the `v` is missing,
`cg.etLegacyClient` stays 0, and cgame/ui treat every ET:L client as vanilla
2.60b (no extensions, no widescreen fixes, `OLD_CLIENT` menus, ...). Our own
`MODVERSION` does not affect this. Tag-independent alternative (not done):
compare against the fixed prefix `PRODUCT_LABEL " v2."` in that macro.

With tags, builds after a release tag are "development builds"
(`ETLEGACY_VERSION_INT` 286020216 → `ETLEGACY_VERSION_IS_DEVELOPMENT_BUILD`).
The menus and loading screen then show a "DEVELOPMENT BUILD" banner
(`NON_RELEASE_BUILD`). Every commit of ours on top of the tag keeps it there.
The outdated-client check (`OLD_CLIENT`, compares at patch level) is not
affected. After merging an upstream release, fetch the tags again.

**To do (before the first release, with the branding step):** tie the banner to
**our** release status instead of the ET:L commit count:
- Add a CMake switch `MODRELEASE` (default `OFF`), passed as a compile define
  like `MODVERSION`. Release builds use `-DMODRELEASE=ON`.
- Use it instead of `ETLEGACY_VERSION_IS_DEVELOPMENT_BUILD` in the two places
  that show the banner: the `NON_RELEASE_BUILD` menu define (`UI_LoadMenus`
  area, `src/ui/ui_main.c` ~l.1481) and the loading screen label
  (`src/cgame/cg_loadpanel.c` ~l.342).
- Do not use the alternative of faking the ET:L version for release builds
  (`CI_ETL_DESCRIBE=v2.86.2`). It claims "exactly 2.86.2" although the code
  contains later upstream commits.
- Until then, the banner is a useful check that ET:L client detection works.

## Linux, native (development)

Mod only, 64 bit, out of tree. Verified on this machine: it builds in about a
minute.

```sh
cmake -S . -B build -G Ninja \
  -DCMAKE_BUILD_TYPE=Debug \
  -DCROSS_COMPILE32=OFF \
  -DBUILD_CLIENT=OFF -DBUILD_SERVER=OFF -DBUILD_MOD=ON -DBUILD_MOD_PK3=ON \
  -DINSTALL_EXTRA=OFF \
  -DMODNAME=<modname> -DMODURL=<url>
cmake --build build
```

Output in `build/<modname>/`:

```
cgame.mp.x86_64.so  ui.mp.x86_64.so  qagame.mp.x86_64.so  tvgame.mp.x86_64.so
<modname>_<version>.pk3     # etmain/ + cgame + ui of THIS platform only
```

Notes:
- `MODNAME`/`MODURL` are CMake cache variables. Changing them later needs a
  fresh build dir or `-D` again.
- `CROSS_COMPILE32` defaults to **ON** on x86 hosts, so it builds 32-bit with
  `-m32`. Set it OFF for native 64-bit. A 32-bit build needs multilib
  (`gcc-multilib`).
- `easybuild.sh` is the upstream wrapper:
  `./easybuild.sh build -64 -mod -debug -ninja`. It builds in `./build`
  (gitignored) and always passes its own `MODNAME`/`MODURL` to CMake, which
  **overrides** the CMakeLists defaults. Its defaults are set to `etl8200`
  (easybuild.sh ~l.597, `MODNAME=${MODNAME:-etl8200}`). Keep them in sync with
  `CMakeLists.txt`. The env vars `MODNAME=... MODURL=...` override both.
- Debug builds (`ETLEGACY_DEBUG`) make the client load the mod libs from
  **basepath first** and only unpack from the pk3 on pure servers
  (`src/sys/sys_main.c`, `Sys_LoadGameDll`). That is convenient for iterating.
  Release builds always re-extract from the pk3 into the homepath.

## Linux, release binaries (glibc compatibility)

A `.so` built on a current distro requires that distro's glibc. Upstream builds
Linux releases inside an AlmaLinux 8 image (glibc 2.28, GCC toolset 15):
`misc/docker/build.Dockerfile`, driven by `misc/docker-ci.sh`:

```sh
misc/docker-ci.sh run lnx-build ./easybuild.sh build -64 -mod -ninja
misc/docker-ci.sh run lnx-build ./easybuild.sh build -32 -mod -ninja
```

`docker-ci.sh` only forwards selected env vars (CI, CI_ETL_*, ...) into the
container. `MODNAME` is **not** forwarded, so the easybuild default (`etl8200`)
is used. To override it, wrap the command (`sh -c 'MODNAME=... ./easybuild.sh ...'`).
Both builds use `./build`, so run them one after another and copy the outputs
out in between.

## Windows, cross-compiled from Linux (MinGW-w64)

Verified on this machine (2026-12) in an `ubuntu:24.04` container with the
`mingw-w64` package (GCC 13). Both architectures configure and build cleanly.
The DLLs import only `KERNEL32.dll` and `msvcrt.dll`: libgcc/libstdc++ are
linked statically by `cmake/ETLPlatform.cmake` (MinGW branch, release builds),
so there are no extra runtime DLLs to ship. Loading them in a real Windows
client/server has **not** been tested yet.

Toolchain files in `cmake/`:
- `Toolchain-cross-mingw-x64-linux.cmake`: `x86_64-w64-mingw32`, produces `*_mp_x64.dll`
- `Toolchain-cross-mingw-linux.cmake`: `i686-w64-mingw32`, produces `*_mp_x86.dll`

```sh
# Debian/Ubuntu host: sudo apt install mingw-w64 cmake ninja-build
for arch in x64 x86; do
  tc=cmake/Toolchain-cross-mingw-linux.cmake
  [ $arch = x64 ] && tc=cmake/Toolchain-cross-mingw-x64-linux.cmake
  cmake -S . -B build-win-$arch -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE=$tc -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_CLIENT=OFF -DBUILD_SERVER=OFF -DBUILD_MOD=ON -DBUILD_MOD_PK3=OFF \
    -DCROSS_COMPILE32=OFF -DINSTALL_EXTRA=OFF \
    -DFORCE_OMNIBOT=ON \
    -DMODNAME=<modname> -DMODURL=<url>
  cmake --build build-win-$arch
done
# -> build-win-x64/<modname>/{cgame,ui,qagame,tvgame}_mp_x64.dll
# -> build-win-x86/<modname>/{cgame,ui,qagame,tvgame}_mp_x86.dll
```

Without root, the same thing works in Docker (the repo is mounted read-only and
the build dirs go elsewhere):

```sh
docker run --rm -v "$PWD:/src:ro" -v "$OUT:/out" ubuntu:24.04 bash -c '
  apt-get update -qq && apt-get install -y -qq --no-install-recommends mingw-w64 cmake ninja-build make git ca-certificates >/dev/null &&
  cmake -S /src -B /out/build-win-x64 -G Ninja -DCMAKE_TOOLCHAIN_FILE=/src/cmake/Toolchain-cross-mingw-x64-linux.cmake \
        -DCMAKE_BUILD_TYPE=Release -DBUILD_CLIENT=OFF -DBUILD_SERVER=OFF -DBUILD_MOD=ON -DBUILD_MOD_PK3=OFF \
        -DCROSS_COMPILE32=OFF -DINSTALL_EXTRA=OFF -DFORCE_OMNIBOT=ON -DMODNAME=<modname> &&
  cmake --build /out/build-win-x64 && chown -R '"$(id -u):$(id -g)"' /out'
```

Gotchas:
- `BUILD_MOD_PK3=OFF`: only the DLLs are needed. The pk3 comes from the Linux
  build (see "Multi-platform pk3" below).
- Set `CROSS_COMPILE32=OFF` explicitly. It is meant for native Linux `-m32`
  builds and should not be combined with a toolchain file
  (`cmake/ETLCrossCompile32.cmake` header).
- `FEATURE_OMNIBOT` is **off by default on MinGW** (CMakeLists.txt:
  `"( NOT MINGW AND WIN32 ) OR FORCE_OMNIBOT OR Linux"`). With
  `-DFORCE_OMNIBOT=ON` the C++ bot interface also compiles and links statically
  (verified). Only `qagame` is affected; cgame/ui do not care.
- Bundled Lua/SQLite/cJSON are built from `libs/` and `vendor/` with the same
  toolchain automatically (`libs/CMakeLists.txt` forwards
  `CMAKE_TOOLCHAIN_FILE`).
- Upstream releases use **MSVC** (`easybuild.bat` on `windows-2022` runners), not
  MinGW. A MinGW DLL is ABI-compatible with the engine here, because the
  engine/mod interface is plain C (`dllEntry`/`vmMain` with `intptr_t`
  arguments).

## Windows, native (MSVC)

`easybuild.bat` (VS 2022 + CMake). `easybuild.bat build` builds 32-bit
(`-A Win32`), `easybuild.bat build -64` builds 64-bit (`-A x64`); add `-mod` for
the mod only. Its install step copies from `%cd%\%modname%\` into the game
folder. `SET modname=etl8200` (l.14) must match `MODNAME` in `CMakeLists.txt`.
The batch script does not pass `MODNAME` to CMake.

## macOS

`./easybuild.sh build -64 -mod --osx=10.10 --osx-arc="x86_64;arm64" -ninja`
builds a universal `cgame_mac`/`ui_mac`/`qagame_mac`. It needs a Mac or a macOS
runner (Xcode CLT plus `brew bundle`); it cannot be cross-compiled from Linux
with the existing tooling.

## Release build for Linux + Windows: one command, one container

`misc/build-mod-release.sh` builds everything that is distributed, in one
Docker container (verified 2026-12-22, about 90 s with cached images):

```sh
misc/build-mod-release.sh      # needs Docker and the ET:L git tags; result in dist/
```

| Output (`dist/`) | Content |
|---|---|
| `etl8200_<ver>.pk3` | client part for **all** clients: `etmain/` + cgame/ui for Linux x86_64 + i386 and Windows x64 + x86 + `platforms.manifest` |
| `etl8200-<ver>-linux-server.tar.gz` | `etl8200/` with the pk3 + `qagame`/`tvgame` `.so` (x86_64 + i386) + server extras (below) |
| `etl8200-<ver>-windows-server.zip` | `etl8200/` with the pk3 + `qagame`/`tvgame` `.dll` (x64 + x86) + server extras (below) |
| `SHA256SUMS` | checksums |

How it works:
- **Image** `etl8200/mod-build:<hash>` = upstream's Linux build image
  `etlegacy/lnx-build` (AlmaLinux 8, GCC toolset 15, 32 + 64 bit, **glibc
  2.28**) plus MinGW-w64 from EPEL (`misc/docker/mod-build.Dockerfile`). The
  base image comes from `misc/docker-ci.sh` (pulled from Docker Hub or built
  locally). Both are tagged by the hash of their Dockerfiles and rebuilt only
  when those change.
- **Steps in the container**:
  1. Clean builds in `build-release/` (gitignored): `lnx64` (with pk3),
     `lnx32`, `win64`, `win32`.
  2. Checks.
  3. Merge into the lnx64 pk3 (`zip -j`).
  4. Server packages.
- **Server extras** (same in both packages; package contents and server setup in
  [running-and-testing.md](running-and-testing.md#setting-up-a-server-linux)):
  - Our files from `misc/etl8200/`: `etl8200_server.cfg`, `etl8200.cfg`,
    `description.txt`. Plus `COPYING.txt` and a generated `README.txt`.
  - Downloaded by the `lnx64` build with `-DINSTALL_EXTRA=ON`
    (`cmake/ETLInstall{OmniBot,GeoIP,WolfAdmin}.cmake`, from
    `mirror.etlegacy.com`, as in the official packages; no checksum check):
    - Omni-bot: one archive with the bot libraries of all platforms; the
      Windows archive is identical.
    - WolfAdmin: `luascripts/`, `lualibs/`, `*.toml`.
    - `GeoIP.dat`.
  - WolfAdmin is **patched in the package**. It takes its ET:L code paths
    (database creation, pm, say, stats, shuffle, admin) only for
    `fs_game == "legacy"`. The script replaces these 15 comparisons in 7 files
    with our mod name and writes `luascripts/wolfadmin/MODIFIED.txt` (GPL
    change notice). It aborts if the comparisons are no longer found.
- **Checks:** all expected files exist, the merged pk3 contains all 8 client
  libraries plus the manifest, and **no Windows DLL depends on MinGW runtime
  DLLs**.
- Result of the first runs:
  - Linux libraries need at most glibc 2.28 (cgame/ui only 2.15).
  - Windows DLLs import only `KERNEL32.dll` and `msvcrt.dll`.

Gotchas found while setting it up:
- EPEL's MinGW is old (GCC 7.2) and its libstdc++ depends on winpthread.
  Without `-static` (`CMAKE_MODULE_LINKER_FLAGS=-static` plus the
  `mingw*-winpthreads-static` packages) `qagame` imports `libwinpthread-1.dll`
  and **fails to load on Windows servers**. Only qagame is affected, through the
  C++ Omni-bot bridge. The script now aborts if this comes back.
- The `lnx32` build shows 4 linker warnings (`DT_TEXTREL`) from the bundled
  SQLite (`libs/sqlite3`, upstream code, i386 only). Not fixed. If a hardened
  32-bit server refuses to load `qagame.mp.i386.so`, look here.
- Not built: macOS (needs a Mac or a macOS CI runner), Linux aarch64, Android.
- **LuaSQL bug (fixed in `vendor/luasql/ls_sqlite3.c`):**
  - **Symptom:** WolfAdmin failed on every connect (`no such table`,
    `attempt to concatenate a nil value`) and stored no players.
  - **Cause:** LuaSQL 2.8.1, which upstream bundles since after 2.86.2 (commit
    `4ff6d9383`), returns an empty table instead of `nil` from
    `cur:fetch({}, "a")` for an empty `SELECT`. `conn_execute` already steps
    once (`SQLITE_DONE`), then the first fetch reads a non-existent row.
  - **Not ours:** the bug is in LuaSQL 2.8.1 and its master too. The official
    legacy mod (2.86.2) still has the older LuaSQL and works; it will be hit
    with the next ET:L release.
  - **Fix:** on the first fetch, `!sqlite3_stmt_busy(vm)` → `finalize` (= `nil`).
  - **To do:** report or PR it upstream (ET:L and lunarmodules/luasql). Keep
    the fix when syncing with upstream until they have one.
- **Licenses of the extras** (`README.txt` names them):
  - WolfAdmin is GPLv3.
  - Omni-bot: no license file in the archive (open source, not verified).
  - `GeoIP.dat`: "GeoLite2 Country 20211019" by MaxMind. Their license
    requires attribution; redistribution terms are not verified.
  - The official ET:L packages ship the same files. **Open question before a
    public release.**
- **Tested (2026-12-22):** the Linux x86_64 server package in the local test
  client (`tar xzf dist/etl8200-<ver>-linux-server.tar.gz -C client/`).
  - A headless dedicated server (pure, oasis) loads the release qagame and
    offers the merged pk3. `mod_version` 0.1.0, `g_oss` 263 (= Linux and
    Windows, 32 + 64 bit).
  - With `developer 1` it prints the same errors and warnings as the official
    legacy mod.
  - With the packaged configs: GeoIP, Omni-bot (bots join), WolfAdmin
    (database, players) work without Lua errors (see
    [running-and-testing.md](running-and-testing.md#setting-up-a-server-linux)).
- **Not yet tested:** the Windows DLLs, the i386 libraries, the client side of
  the merged pk3, and a mixed Windows/Linux game.

## Multi-platform pk3 (how upstream does it, and how we should)

Clients on every OS must download the **same** pk3. On a pure server every
client must have the identical file (checksum), so per-OS pk3s are impossible.
Upstream (`.github/workflows/ci.yml`, jobs `desktop-mods` and `merge-mods`):

1. Build the mod on every platform (lnx64, lnx32, lnx-aarch64, osx, win, win64,
   android).
2. Take the lnx64 pk3 (etmain + Linux 64 cgame/ui).
3. Add every other platform's cgame/ui plus a `platforms.manifest` with
   `zip -j`:

```sh
echo "win_x86 win_x86_64 lnx_x86 lnx_x86_64" > platforms.manifest   # list only what you ship
zip -j <modname>_<ver>.pk3 platforms.manifest \
    build-win-x86/<modname>/cgame_mp_x86.dll  build-win-x86/<modname>/ui_mp_x86.dll \
    build-win-x64/<modname>/cgame_mp_x64.dll  build-win-x64/<modname>/ui_mp_x64.dll \
    build32/<modname>/cgame.mp.i386.so        build32/<modname>/ui.mp.i386.so
```

4. Ship `qagame`/`tvgame` for each server OS loose, next to the pk3 (the
   upstream "mod zip").

`platforms.manifest` matters. qagame parses it at start
(`G_ParsePlatformManifest`, `src/game/g_main.c`) and publishes the result as the
serverinfo cvar `g_oss`. The client server browser hides servers whose `g_oss`
lacks the client's platform (`ui_main.c`, `ui_disableOssFilter`). Without a
manifest, `g_oss` = 0 and the browser assumes `OSS_DEFAULT_SUPPORTED` = Windows
x86 + Linux x86 (`src/qcommon/q_oss.h`). **64-bit clients then do not see our
servers.** A local CMake build does not create the manifest, so the release
packaging step must.

Valid tokens (`oss_str[]`, `src/qcommon/q_oss.h`): `win_x86 win_x86_64 lnx_x86
lnx_x86_64 macos_x86_64 macos_aarch64 lnx_armv7 lnx_armv8_64 android_aarch64 android_x86
android_x86_64`.

## Useful CMake options for the mod

| Option | Default | Notes |
|---|---|---|
| `MODNAME` / `MODURL` | legacy / www.etlegacy.com | mod dir, pk3 name, `gamename`, `mod_url` |
| `BUILD_CLIENT` / `BUILD_SERVER` | ON | engine; OFF for mod-only builds |
| `BUILD_MOD`, `BUILD_CLIENT_MOD`, `BUILD_SERVER_MOD`, `BUILD_MOD_PK3` | ON | |
| `CROSS_COMPILE32` | ON on x86 | 32-bit Linux build |
| `FEATURE_LUA`, `FEATURE_LUAJIT` | ON / OFF | server Lua |
| `FEATURE_DBMS`, `FEATURE_XPSAVE`, `FEATURE_RATING`, `FEATURE_LUASQL` | ON | SQLite-backed features |
| `FEATURE_OMNIBOT` (+`FORCE_OMNIBOT`) | ON (not MinGW) | bots |
| `FEATURE_MULTIVIEW`, `FEATURE_EDV`, `FEATURE_SERVERMDX` | ON | |
| `INSTALL_EXTRA` | ON | downloads omni-bot/GeoIP/WolfAdmin at install. OFF for dev |

## Compiler rules for mod code

- Mod targets are `C_STANDARD 90`; the engine is C99. Declare variables at the
  top of a block (`-Wdeclaration-after-statement`). Implicit function
  declarations are errors.
- Linux GCC links mod modules with `--no-undefined`.
- The only C++ in the mod is the Omni-bot bridge
  (`src/game/etbot/g_etbot_interface.cpp`).
