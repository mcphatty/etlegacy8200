# Running, testing and distributing

## Target engine

Players run **stock ET:L releases** (2.86.2 is the latest release as of
2026-12). This repo is upstream master, 216 commits **newer** than
v2.86.2 (`git describe`: `v2.86.2-216-g4437e19`). Consequences:
- Engine features in this tree may be missing in players' binaries. One
  example is the `trap_DemoTools_Legacy` extension.
- Mod code must only use engine features through the extension mechanism
  ([engine-interface.md](engine-interface.md)) or features that exist in 2.86.2.
- Test against an **official release binary** (<https://www.etlegacy.com/download>)
  before every release, not only against a self-built engine.

## Game data and directories

| | Linux | Windows | macOS |
|---|---|---|---|
| `fs_homepath` | `~/.etlegacy` | `%USERPROFILE%\Documents\ETLegacy` | `~/Library/Application Support/etlegacy` |
| `fs_basepath` | install dir / binary dir | install dir | app bundle |

- `etmain/pak0.pk3` (+ `pak1`, `pak2`) from ET 2.60b is required, in the
  basepath **or** the homepath, not both ("duplicate official pak").
  They are **not** part of the official ET:L archives (EULA). `setup_client.sh`
  (below) or `./easybuild.sh download` (into `~/.etlegacy/etmain`) fetch them
  from the ET:L mirror.
- `fs_homepath` must differ from `fs_basepath` (the client refuses otherwise),
  and should not be shared with vanilla ET.
- The client extracts cgame/ui to `homepath/<mod>/`. **Stale libs there** cause
  weird bugs ("Unknown event", wrong sounds) on impure/dev setups. Delete them
  when in doubt.
- Downloads for our mod go **directly** into `homepath/<mod>/`. The `dlcache`
  container only exists for `etmain`/`legacy`. A stale downloaded mod pk3
  stays active until removed.

## Which engine to test with

`MODNAME` is also compiled into a **self-built engine** (`DEFAULT_MODGAME`,
`cmake/ETLVersion.cmake`). An `etl` built with `-DMODNAME=<ours>` treats our
mod as the default mod (demo tools, translations, containers, ui fallback),
which **hides** stock behavior. So:
- Mod builds use the default `MODNAME` (`etl8200`) with `BUILD_CLIENT=OFF BUILD_SERVER=OFF`.
- If you build the engine yourself for debugging, build it in a **separate
  build dir with `-DMODNAME=legacy -DBUILD_MOD=OFF`** (engine only), or use
  the official binaries (`setup_client.sh`).

## Dev loop (Linux): test client in `client/`

Two scripts in the repo root handle the local test setup (Linux x86_64 only):

| Script | What it does |
|---|---|
| `./setup_client.sh [--accept-eula] [--force]` | Installs the **newest official ET:L release** into `client/` (gitignored). It finds the newest `etlegacy-v*-x86_64.tar.gz` on <https://www.etlegacy.com/download>, verifies the SHA-256 listed there, and unpacks it. It downloads `pak0-2.pk3` from the ET:L mirror only after the ET EULA is accepted (prompt or `--accept-eula`). It writes the launchers `client/run.sh` (client, homepath `client/home/`) and `client/run_server.sh` (dedicated server, homepath `client/home-server/`), so `~/.etlegacy` stays untouched. Run it again to update to a newer ET:L release: it skips the download if the version (`client/.etl_version`) is current, unless `--force` is given. |
| `./install_mod.sh [build-dir]` | Copies `<MODNAME>_<version>.pk3`, `qagame.mp.x86_64.so` and `tvgame.mp.x86_64.so` from `build/<MODNAME>/` (default `./build`, as used by `easybuild.sh`) into `client/<MODNAME>/`. It removes the previous mod version and stale extracted cgame/ui from the homepaths. `MODNAME` comes from `CMakeLists.txt`. |

```sh
./setup_client.sh                       # once (and for ET:L updates)
./easybuild.sh build -64 -mod -ninja    # build the mod, see building.md
./install_mod.sh                        # after every build
# listen server (quick, but bypasses pure checks)
client/run.sh +set fs_game etl8200 +set developer 1 +devmap oasis
# dedicated server + client (realistic: pure checks, downloads)
client/run_server.sh +set fs_game etl8200 +set sv_pure 1 +set g_gametype 2 +map oasis
client/run.sh +set fs_game etl8200 +connect localhost
```

Quick check that client detection works: the main menu shows a **"DEVELOPMENT
BUILD"** banner. The mod only adds it when it recognizes an ET:L client and
was built after a release tag. In the console, `/mod_version` shows our
version.

Notes:
- The mod built on this dev machine needs glibc 2.43. That works here, but
  for other machines use the Docker build ([building.md](building.md)).
- Only the 64-bit Linux mod is used. 32-bit or Windows tests need their own
  client.

- Release builds of the client always (re)extract cgame/ui from the pk3. Rebuild
  the pk3 (the default target does) and restart the client.
- Debug engine builds (`ETLEGACY_DEBUG`) load loose libs from basepath first.
  This is handy with a debugger.
- qagame is never extracted from a pk3. It must be a loose file in
  `<basepath|homepath>/<mod>/`.
- **Pure checks are bypassed on a listen server** (`com_sv_running`). Test
  downloads, purity and multi-platform pk3s with a separate `etlded` and a
  client with a clean homepath.
- Useful: `developer 1`, `logfile 2` (writes `etconsole.log`), `fs_debug 1`,
  `path` and `which <file>` (search path / file origin), `csinfo`,
  `entitylist`, `cg_showmiss 1` (prediction errors), `r_debugShader 1`.
- Bots: copy the Omni-bot data (`INSTALL_OMNIBOT`, or from an ET:L install,
  `legacy/omni-bot`) into `<mod>/omni-bot` and set `omnibot_enable 1`
  (`omnibot_path` defaults to `<MODNAME>/omni-bot`).

## Testing matrix before a release

- [ ] Linux 64-bit client on a Linux server (pure)
- [ ] Windows 64-bit and 32-bit client, using the merged multi-platform pk3
- [ ] Fresh client downloads everything (UDP and HTTP `sv_wwwBaseURL`)
- [ ] Official stock ET:L binary, latest release
- [ ] Server browser shows the server for 64-bit clients (`g_oss`, `platforms.manifest`)
- [ ] Vanilla 2.60b client, if supported (decision pending)
- [ ] Demo recording/playback, ETTV (tvgame) if used
- [ ] Omni-bot game, if bots are supported

## Server installation layout (what we ship)

```
<basepath>/
  etmain/  pak0-2.pk3 (admin supplies), server cfgs, maps
  <modname>/
    <modname>_<ver>.pk3          # etmain content + cgame/ui for all platforms + platforms.manifest
    [<texturepack>.pk3]          # only if mandatory (option B in assets-and-textures.md)
    qagame.mp.x86_64.so | qagame_mp_x64.dll | ...   (server OS only, loose)
    tvgame.*                     # if ETTV is used
    omni-bot/  luascripts/  lualibs/  GeoIP.dat  description.txt   (optional)
```

Start: `etlded +set fs_game <modname> +exec server.cfg +map <map>`.
Clients switch `fs_game` automatically when they connect.

HTTP downloads: `sv_wwwDownload 1`, `sv_wwwBaseURL "https://host/path"`. The
web root must mirror `<modname>/<file>.pk3` (and `etmain/` for maps).
Optional: `sv_wwwDlDisconnected 1`.

## Server config essentials

`g_gametype` 2 objective, 3 stopwatch, 4 campaign, 5 LMS, 6 map vote.
Rotation: `etmain/objectivecycle.cfg` / `campaigncycle.cfg` / `lmscycle.cfg`.
Map voting: `mapvotecycle.cfg`, `g_mapVoteFlags`. Match configs:
`etmain/configs/*.config` (`g_customConfig`). Per-map configs: `g_mapConfigs`.
Full cvar reference: <https://etlegacy.readthedocs.io/en/latest/cvars.html>.
