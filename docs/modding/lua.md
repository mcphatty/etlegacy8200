# Server-side Lua

API reference: <https://etlegacy-lua-docs.readthedocs.io/en/latest/> (the docs
are labeled "2.76", partly stale). The source of truth is
`src/game/g_lua.c` (`etlib[]` function table, field tables, `G_LuaHook_*`).
LuaLS type definitions: `misc/luals-definitions/`. Example scripts:
<https://github.com/etlegacy/etlegacy-lua-scripts>.

## Facts

- Lua runs **only in qagame** (server). There is no client-side Lua.
  Bundled Lua 5.4 (`FEATURE_LUA`), optional LuaJIT (`FEATURE_LUAJIT`).
- The API follows ETPub/ETPro (`et.*` namespace), so many community scripts
  work.
- Cvars: `lua_modules` (space-separated, load order) and `lua_allowedModules`
  (SHA1 allow-list). Changing them unloads the modules until the next
  `map_restart`.
- Commands: `lua_status`, `lua_restart`, `lua_api`.
- Modules reload on every map change or `map_restart`. Persist state through
  cvars, files (`et.trap_FS_*`) or SQLite (`require "luasql.sqlite3"`).
- Search path: `package.path` is built from `fs_homepath`/`fs_basepath` plus
  **`fs_game`** (`<base>/<fs_game>/?.lua;<base>/<fs_game>/lualibs/?.lua`).
  It follows our mod name automatically. The online docs show `./legacy/...`,
  which is only the default.
- Ship Lua scripts as loose files in the server's mod dir (as upstream does
  with `luascripts/`). They are server-only and must not end up in the client
  pk3.

## What Lua can do

Callbacks: `et_InitGame`, `et_ShutdownGame`, `et_RunFrame`, `et_Quit`,
`et_ClientConnect` (return a string to reject), `et_ClientDisconnect`,
`et_ClientBegin`, `et_ClientUserinfoChanged`, `et_ClientSpawn`,
`et_ClientCommand` / `et_ConsoleCommand` (return 1 = handled),
`et_UpgradeSkill` / `et_SetPlayerSkill` (return -1 = abort), `et_Print`,
`et_Obituary`, `et_Damage` (return 1 = cancel this damage; the docs online wrongly say notify-only, see `G_Damage` in `g_combat.c`), `et_WeaponFire` /
`et_FixedMGFire` / `et_MountedMGFire` / `et_AAGunFire` (return 1 = block),
`et_SpawnEntitiesFromString`, `et_Revive`, `et_Chat` (can rewrite or block),
`et_IPCReceive`.

Functions (selection): `et.gentity_get/set` (entity, client, `ps.*`, `sess.*`
fields), `et.G_Damage`, `et.AddWeaponToPlayer` / `RemoveWeaponFromPlayer`,
XP (`et.G_XP_Set`, `G_AddSkillPoints`, `G_ResetXP`), entities
(`et.G_CreateEntity`, `G_DeleteEntity`, `G_TempEntity`, `G_AddEvent`,
`trap_Trace`, `G_HistoricalTrace`), `et.trap_SendServerCommand`,
configstrings, cvars, `et.G_ShaderRemap`, `et.G_SetGlobalFog`, sounds, IPC
between modules.

## Lua vs C: where to implement a gameplay change

| Change | Lua | C (qagame) | C (bg, so qagame + cgame) |
|---|---|---|---|
| Admin commands, chat filters, connect checks, announcements | ✔ | | |
| Give or remove weapons/ammo/health at events, custom XP rules | ✔ | | |
| Spawn or remove map entities, shader remaps, fog | ✔ | | |
| Block firing under conditions | ✔ | | |
| Change damage numbers | ~ (cancel in `et_Damage`, then apply your own `et.G_Damage`: hacky) | ✔ `G_Damage`, `weaponTable` | ✔ if predicted |
| Movement, speed, jump, prone, sprint | ✗ | | ✔ `bg_pmove.c` |
| Weapon fire rate, spread, clip, reload | ✗ | | ✔ `weaponTable`, pmove |
| New weapons, classes, HUD, menus, effects | ✗ | ✔ | ✔ + cgame/ui |

Rule of thumb: anything a **server admin** may want to tweak belongs in a cvar
or Lua hook. **Core mod gameplay** belongs in C, shared via `bg_*` when the
client predicts it.

## Writing new hooks

If the mod adds gameplay events that admins should script, add a
`G_LuaHook_X` in `g_lua.c` (mirror an existing hook such as
`G_LuaHook_Revive`), call it from game code, add it to
`misc/luals-definitions`, and document it in our docs.

Known doc error: the online "SK constants" table is wrong. The correct values
(`bg_public.h`) are BATTLE_SENSE 0, EXPLOSIVES_AND_CONSTRUCTION 1, FIRST_AID 2,
SIGNALS 3, LIGHT_WEAPONS 4, HEAVY_WEAPONS 5, MILITARY_INTELLIGENCE_AND_SCOPED_WEAPONS 6.
