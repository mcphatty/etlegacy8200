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

To test the **release package** instead of the dev build, unpack it over the
mod dir (it replaces the pk3 with the merged multi-platform one):
`tar xzf dist/etl8200-<ver>-linux-server.tar.gz -C client/`.

Headless server check (no window needed, e.g. for agents): load a map, print
some cvars, quit:

```sh
timeout 60 client/run_server.sh +set fs_game etl8200 +set sv_pure 1 +set developer 1 \
  +map oasis +wait 50 +mod_version +g_oss +sv_pakNames +quit </dev/null
```

Notes:
- `client/run_server.sh` starts the server in **LAN mode** (`dedicated 1`).
  `etlded`'s default `dedicated 2` sends heartbeats to the public master
  servers (`etmaster.idsoftware.com`, `master.etlegacy.com`), so even a short
  test server appears in the public server list. Pass `+set dedicated 2` only
  for an intentionally public server.
- The mod built on this dev machine needs glibc 2.43. That works here, but
  for other machines use the Docker build ([building.md](building.md)).
- Only the 64-bit Linux mod is used. 32-bit or Windows tests need their own
  client.

### How the test client and the release test were done (2026-12-22)

Reproducible procedure, as used to verify `misc/build-mod-release.sh` (Linux
x86_64 part). Repeat it after changes to the build or packaging.

**1. Test client.** `./setup_client.sh` (the user ran it once with
`--accept-eula`). What it does:
- Reads <https://www.etlegacy.com/download>. The page links files only by id
  (`/download/file/<n>`). The script asks for the headers of each id and takes
  the one whose `content-disposition` file name matches
  `etlegacy-v<ver>-x86_64.tar.gz` (2.86.2: id 785). There are no GitHub
  releases for ET:L.
- Takes the SHA-256 for that file name from the same page
  (`<dd>name · N downloads</dd> … SHA-256 … <dd>hash</dd>`), downloads the
  archive and verifies it.
- Unpacks it into `client/` (`--strip-components=1`). The archive contains
  `etl.x86_64`, `etlded.x86_64`, the renderer, the official `legacy/` mod and
  `etmain/*.cfg`, but **no pak0-2**.
- Downloads `pak0-2.pk3` from `https://mirror.etlegacy.com/etmain/` (only
  after the EULA is accepted) and checks them with `unzip -t`.
- Writes `client/run.sh` and `client/run_server.sh` with separate homepaths.

**2. Release build and static checks.** `misc/build-mod-release.sh`, then:

```sh
# Linux libs: highest glibc symbol version (expect <= 2.28) and dependencies
for f in build-release/lnx*/etl8200/*.so; do
  echo "$f $(objdump -T $f | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1)"; done
# Windows DLLs: imports (expect only KERNEL32.dll, msvcrt.dll; the script also checks this)
for f in build-release/win*/etl8200/*.dll; do
  echo "$f $(objdump -p $f | grep 'DLL Name' | awk '{print $3}' | sort -u | tr '\n' ' ')"; done
# merged pk3: integrity, 8 client libs + platforms.manifest
unzip -tq dist/etl8200_*.pk3
unzip -l dist/etl8200_*.pk3 | grep -E '\.so$|\.dll$|platforms.manifest'
```

**3. Install the release package into the test client** (replaces the dev
build, removes cgame/ui extracted from an older pk3):

```sh
rm -f client/etl8200/etl8200_*.pk3 client/etl8200/{qagame,tvgame}.mp.*.so \
      client/home/etl8200/{cgame,ui}.mp.*.so
tar xzf dist/etl8200-*-linux-server.tar.gz -C client/
```

**4. Headless server test.** The command above (pure, oasis, `developer 1`)
with the output saved to a log. Expected in the log:
- `Sys_LoadDll(./etl8200/qagame.mp.x86_64.so)... succeeded`
- `Initializing etl8200 game`
- `"mod_version" is: "0.1.0"`, `"g_oss" is: "263"` (= Windows x86 1 +
  Linux x86 2 + Linux x86_64 4 + Windows x64 256, from `platforms.manifest`)
- `"sv_pakNames" is: "etl8200/etl8200_0.1.0 etmain/pak2 …"`
- `Server Shutdown`
- **no** `heartbeat` lines (LAN mode).

**5. Comparison with the official legacy mod.** Run the same server test with
`fs_game legacy` (the mod from the official archive in `client/legacy/`). Then
compare the set of error/warning lines, ignoring entity numbers and times:

```sh
for mod in legacy etl8200; do
  timeout 60 client/run_server.sh +set fs_game $mod +set sv_pure 1 +set developer 1 \
    +set g_gametype 2 +map oasis +wait 50 +mod_version +quit </dev/null 2>&1 |
    sed 's/\x1b\[[0-9;]*m//g' | grep -E 'ERROR|WARNING|Warning' |
    sed 's/^ *[0-9]* //; s/entity [0-9]*/entity N/' | sort -u >/tmp/err-$mod.txt
done
diff /tmp/err-legacy.txt /tmp/err-etl8200.txt
```

Result on 2026-12-22: identical except `Can't find GeoIP.dat` (not packaged
by us, optional country flags) and the `g_oss` value (legacy ships more
platforms: 2015). The many `Can't find models/….tag` and `maps/oasis.ent`
messages appear for the official mod as well. They are normal for the stock
data with `developer 1`.

**6. Client side (manual, needs a window).**
`client/run.sh +set fs_game etl8200 +set developer 1 +devmap oasis`: the
client extracts cgame/ui from the merged pk3 into `client/home/etl8200/`. Check
the "DEVELOPMENT BUILD" banner and `/mod_version`. Confirmed by the user for
the dev build (2026-12-21). For the release package the client side is not
explicitly confirmed yet.

### More notes on the dev loop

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
