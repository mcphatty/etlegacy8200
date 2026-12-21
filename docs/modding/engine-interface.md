# Engine ↔ mod interface: what we may and may not change

The mod must run on **stock, unmodified ET:L clients and servers** (2.86.x and
later), and ideally still let vanilla 2.60b clients play. Everything in this repo
outside `src/game`, `src/cgame`, `src/ui`, `src/tvgame` (and the shared
`src/qcommon/q_shared.*`, `q_math.c` compiled into the mod) is **engine code that
players will not run**. Changing it has no effect for anyone but us, and changing
shared headers can silently break compatibility.

Marker files: `src/{game,cgame,ui,tvgame}/_MOD_CODE.txt` (mod),
`src/qcommon/_SHARED_CODE.txt` (shared), `src/db/_ENGINE_CODE.txt` etc.
(engine).

## Entry points and ABI

- Each module exports `dllEntry(syscallptr)` (stores the syscall pointer) and
  `vmMain(command, args...)` (dispatch): `g_main.c`, `cg_main.c`, `ui_main.c`,
  `tvg_main.c`. Traps are thin wrappers in `g_syscalls.c`, `cg_syscalls.c`,
  `ui_syscalls.c`, `tvg_syscalls.c`.
- ABI headers, also compiled into the engine: `src/game/g_public.h`
  (`GAME_API_VERSION 8`, `gameImport_t`, `gameExport_t`),
  `src/cgame/cg_public.h` (`CGAME_IMPORT_API_VERSION 3`), `src/ui/ui_public.h`
  (`UI_API_VERSION 4`). **Never renumber or reorder these enums.**
- qagame refuses to run on a non-ET:L server (`G_ServerCheck`, `g_main.c`).
  cgame/ui still work on vanilla 2.60b clients via the
  `cg.etLegacyClient` / `uiInfo.etLegacyClient` code paths. Test both paths.

## Engine extensions (optional features of newer engines)

Mechanism: `src/qcommon/vm_ext.h`. The engine publishes the cvar
`//trap_GetValue` (= `COM_TRAP_GETVALUE`, 700). The mod calls
`trap_GetValue(buf, size, "trap_X_Legacy")` for each extension it knows and
stores the returned trap number. Calls are guarded by `if (dll_trap_X)`, so they
degrade gracefully on older engines.
- Setup: `G_SetupExtensions` (`g_main.c`), `CG_SetupExtensions` (`cg_main.c`),
  the ui equivalent.
- Offered by the engine: server (`src/server/sv_game.c`): DemoSupport,
  SnapshotCallbackExt, SnapshotSetClientMask, CvarSetDescription. Client
  (`src/client/cl_cgame.c`): SysFlashWindow, CommandComplete, CmdBackup_Ext,
  MatchPaused, CvarSetDescription, **DemoTools**. ui (`cl_ui.c`):
  CvarSetDescription.
- A mod **cannot add** new extensions. That needs an engine change, which our
  players do not have.
- To do: our cgame must use `trap_DemoTools_Legacy` (see
  [policy-and-identity.md](policy-and-identity.md)).

## Frozen structures (marked `ETL_260B_NOEDIT` in `src/qcommon/q_shared.h`)

`vmCvar_t`, `trace_t`, `gameState_t`, **`playerState_t`**, **`usercmd_t`**,
`trajectory_t`, **`entityState_t`**, `entityShared_t`, `glyphInfo_t`/`fontInfo_t`,
`qtime_t`. Their layout and their wire encoding (`src/qcommon/msg.c`,
`entityStateFields`/`playerStateFields`, engine side) are fixed. Add **no
fields** to them. Reuse existing free slots instead.

`gentity_t`: `s` (entityState) and `r` (entityShared) must stay first
(`g_local.h`, "DO NOT MODIFY ANYTHING ABOVE THIS"). `gclient_t`: `ps` first.
Everything after that is mod-private and can change freely. The engine sees
those structs only through `trap_LocateGameData`.

## Network bit budgets (from msg.c field tables)

| Field | Bits on wire | Consequence |
|---|---|---|
| `entityState.eType` | 8 | `ET_EVENTS + EV_MAX_EVENTS` < 256 (today ≈ 62 + 133) |
| `entityState.event`, `events[]` | 10 / 8 | `EV_*` < 256 |
| `eventParm(s)` | 8 | `G_AddEvent` param 0-255 (`net_uint8_t`) |
| `entityState.weapon`, `clientNum` | 8 | |
| `entityState.eFlags`, `playerState.eFlags` | 24 | `EF_*` bits must fit 24 bits |
| `playerState.weapon` | **7** | `WP_NUM_WEAPONS` ≤ 64 (today 56, so 8 free) |
| `playerState.weaponstate` | 4 | |
| `stats[]`, `persistant[]`, `ammo[]`, `ammoclip[]`, `holdable[]` | 16 (short) | values -32768..32767 |
| `powerups[]` | 32 | |

Free slots for new per-player networked data:
- `ps.stats[]`: indices 10-15 unused (`statIndex_t`, `bg_public.h`)
- `ps.persistant[]`: `PERS_UNUSED_*` slots
- `ps.powerups[]`: check `powerup_t` for unused entries

Hard limits (`q_shared.h`): `MAX_CLIENTS 64`, `MAX_GENTITIES 1024`
(`GENTITYNUM_BITS 10`), `MAX_MODELS 256`, `MAX_SOUNDS 256`,
`MAX_CONFIGSTRINGS 1024`, `MAX_GAMESTATE_CHARS 16000`, `MAX_STATS`/
`MAX_PERSISTANT` 16, `MAX_INFO_STRING 1024`, `MAX_ENTITIES_IN_SNAPSHOT 512`.

## Symbols the engine compiles against (`bg_public.h`)

`src/server/server.h`, `src/client/client.h` and `msg.c` include
`bg_public.h`/`g_public.h`. Changing these breaks the stock engine:
`CS_WARMUP`, `CS_WOLFINFO`, `CS_PLAYERS` (and anything that shifts it: do not
grow `CS_MODELS`… `MAX_CHARACTERS` ranges), `STAT_PLAYER_CLASS`, `PERS_SCORE`,
`PERS_TEAM`, `TEAM_*`, `PMF_FOLLOW`, `PMF_DUCKED`, `PM_INTERMISSION`,
`EF_NODRAW`, `ET_PLAYER`, `ET_EBS_*`, `SVF_*`. When unsure, grep `src/server`,
`src/client`, `src/qcommon` for the symbol before changing it.

Input buttons (`BUTTON_*`/`WBUTTON_*`, `q_shared.h`) are filled by the engine's
`cl_input.c`. New player actions should be **client commands** (+bind), not
buttons.

## Prediction: `bg_*` code must be identical on both sides

`src/game/bg_*.c` is compiled into qagame **and** cgame (ui gets only
`bg_classes.c`, `bg_misc.c`). `bg_pmove.c`/`bg_slidemove.c` run on the server
(`ClientThink_real`, `g_active.c`) and on the client for prediction
(`CG_PredictPlayerState`, `cg_predict.c`). Server-only parameters reach the
client via ps fields, `CS_SYSTEMINFO` (`pmove_fixed`, `pmove_msec`), and
`CS_MODINFO`. Any gameplay value used inside pmove must be known identically on
the client, otherwise there are prediction errors (jitter). Release qagame and
cgame together. A server mismatch with the client pk3 is impossible on pure
servers, but happens on impure dev setups.

## Getting data from server to client

| Channel | Use for | Server side | Client side |
|---|---|---|---|
| Configstrings `CS_*` (`bg_public.h`) | persistent state, sent at connect and on change | `trap_SetConfigstring` | `CG_ConfigStringModified` (`cg_servercmds.c`), initial parse in `CG_Init` / `CG_SetConfigValues` |
| `CVAR_SERVERINFO` / `SYSTEMINFO` / `WOLFINFO` cvars | server settings | flag in `gameCvarTable` | `CG_ParseServerinfo`, `CG_ParseSysteminfo`, `CG_ParseWolfinfo` |
| Packed info strings `CS_MODINFO`, `CS_SERVERTOGGLES`, `CS_SVCVAR` | many small settings | `g_cvars.c`, `G_checkServerToggle` (`g_match.c`) | `CG_ParseModInfo`, `CG_ParseServerToggles`, `CG_UpdateSvCvars` |
| Server commands | one-shot messages, lists | `trap_SendServerCommand(clientNum or -1, "cmd ...")` (< ~1022 chars) | `CG_ServerCommand` (`cg_servercmds.c`), switch on `BG_StringHashValue(cmd)` |
| Events `EV_*` | effects tied to an entity / moment | `G_AddEvent` (1 byte param, ≤4 per frame per entity), `G_TempEntity` (whole entityState as params), `G_AddPredictableEvent` (pmove) | `CG_EntityEvent` (`cg_event.c`) |
| `ps.stats`/`persistant`/`powerups` free slots | per-player numbers, every snapshot | set in game code | read from `cg.snap->ps` / `cg.predictedPlayerState` |

The serverinfo string is capped at 1024 chars **in total**. Do not add many
SERVERINFO cvars; pack them into `CS_MODINFO` or a new configstring. The
gamestate (all configstrings) is capped at 16000 chars. See also
`docs/events.md`.

### Recipes

**New configstring:** free indices are 45-63 (`CS_UPGRADERANGE` = 44,
`CS_MODELS` = 64).
1. `#define CS_MYTHING 45` in `bg_public.h`.
2. Set it in `G_InitGame` and wherever it changes.
3. Add `case CS_MYTHING:` in `CG_ConfigStringModified`.
4. Parse it in `CG_Init`.

**New server → client command:**
1. Send `trap_SendServerCommand(-1, va("mycmd %i", x))`.
2. In `cg_servercmds.c`, add `#define MYCMD_HASH <value>` (hash =
   Σ tolower(c) * (i + 119), see `BG_StringHashValue`; check for collisions).
3. Add a `case` in `CG_ServerCommand`.
4. If ETTV should relay or understand it, also update `src/tvgame/tvg_cmds.c`.

**New event:**
1. Add `EV_X` before `EV_MAX_EVENTS` in `entity_event_t` and its name to
   `eventnames[]` (`bg_misc.c`, must stay in sync).
2. Emit it with `G_AddEvent`/`G_TempEntity`.
3. Handle it in `CG_EntityEvent`.

Adding events shifts numbering, so old demos play back wrong. Keep the total
< 256 - `ET_EVENTS`.

**New client → server command:** add a row to `aCommandInfo[]`
(`g_cmds_ext.c`: name, flags, flood protection, handler, help). Client-side
binds just send the command (`trap_SendClientCommand`). Server console
commands go in `consoleCommandTable[]` (`g_svcmds.c`).
