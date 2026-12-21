# Gameplay code map (qagame + shared bg code)

Line numbers drift. Search for the **function/table name**; the numbers are
hints from 2.86.2 (Dec 2026).

## Source assembly (`cmake/ETLSources.cmake`)

- **qagame**: `src/game/*.c` (all `g_*`, `bg_*`), `q_math.c`, `q_shared.c`,
  `version.c`, sha1. Optional: Omni-bot bridge (C++), LuaSQL.
- **cgame**: `src/cgame/*`, all `src/game/bg_*.c`, the shared menu engine
  `src/ui/ui_shared.c`, `ui_parse.c`, `ui_script.c`, `ui_menu.c`,
  `ui_menuitem.c`, and `q_*`, i18n.
- **ui**: `src/ui/*`, only `bg_classes.c` + `bg_misc.c`.
- **tvgame**: `src/tvgame/*` plus a few game helpers.

Defines: `GAMEDLL` (qagame and tvgame), `CGAMEDLL`, `UIDLL`, `MODLIB` (all),
`ETLEGACY_DEBUG` (debug builds), `FEATURE_*`. In shared `bg_*` code, use
`#ifdef GAMEDLL` / `#ifdef CGAMEDLL` for side-specific parts.

## Frame flow

`vmMain` (`g_main.c`), then:
- `G_InitGame`, which runs `G_RegisterCvars`, map entities (`G_SpawnEntitiesFromString`, `spawns[]` in `g_spawn.c`), mapscripts, configstrings
- `G_RunFrame` per server frame, which runs entities and `CheckExitRules`
- `ClientThink` per usercmd, which runs `ClientThink_real` (`g_active.c`) and then `Pmove`
- `ClientConnect`/`ClientBegin`/`ClientSpawn`/`ClientDisconnect` (`g_client.c`)
- `ClientCommand` (`g_cmds.c`) and `ConsoleCommand` (`g_svcmds.c`)

## Weapons

| What | Where |
|---|---|
| Weapon enum `weapon_t` (`WP_*`, ETL additions from 48, `WP_NUM_WEAPONS` = 56, max 64) | `bg_public.h` |
| **`weaponTable[]`**: damage, spread, splash, fire delay, next shot, clip/max ammo, reload, heat, switch times, knockback, recoil, flags (type/firingMode/attributes), skill-based charge use, MOD, `weapFile` | `bg_misc.c` (~l.111 legend, ~l.158 table), struct in `bg_public.h` |
| **`modTable[]`**: per means of death: obituaries, headshot/explosive flags, skill type, XP per hit region | `bg_misc.c` (~l.248) |
| Accessors `GetWeaponTableData(w)`, `GetMODTableData(m)`, `GetSkillTableData(s)` | `bg_public.h` |
| Firing input, reload, ammo use, heat, spread (shared/predicted) | `PM_Weapon`, `PM_WeaponUseAmmo`, `PM_AdjustAimSpreadScale`, reload code in `bg_pmove.c` |
| Server fire dispatch | `FireWeapon` (`g_weapon.c`), `Bullet_Fire`, `Bullet_Fire_Extended`, `CalcMuzzlePoint` |
| Projectiles/grenades | `fire_missile`, `G_RunMissile`, `G_ExplodeMissile` (`g_missile.c`), `weapon_grenadelauncher_fire` |
| Class tools | `Weapon_Knife`, `Weapon_Medic`, `Weapon_MagicAmmo`, `Weapon_Syringe`, `Weapon_AdrenalineSyringe`, `ReviveEntity`, `Weapon_Engineer` (construct/defuse/plant) in `g_weapon.c` |
| Airstrike / artillery | `weapon_callAirStrike`, `G_AirStrikeThink`, `Weapon_Artillery`, `artillerySpotterThink` |
| Landmines | `G_LandmineArmed`, `LandMineTrigger`, `G_LandmineThink` |
| Max ammo with skills, spawn ammo | `bg_misc.c` (search `BG_MaxAmmoForWeapon`, `BG_GetMaxClip`/spawn ammo helpers) |
| Client visuals: `.weap` files (models, sounds, icons, recoil, impact effects; schema on wiki page "Weapon-files") | `etmain/weapons/*.weap`, parsed by `CG_RegisterWeaponFromWeaponFile` / `CG_ParseWeaponConfig` (`cg_weapon_io.c`) |
| Rendering/effects | `cg_weapons.c`: `CG_AddPlayerWeapon`, `CG_AddViewWeapon`, `CG_FireWeapon`, `CG_MissileHitWall`, `CG_MissileHitPlayer`, `CG_Bullet` |

**Tuning an existing weapon** (damage/spread/rate/ammo): edit `weaponTable[]`
(shared, so client prediction stays consistent). Ammo and spread are predicted,
damage is server-only. Most values need both qagame and cgame rebuilt; ship them
together.

**Adding a weapon** touches roughly:
1. `weapon_t`
2. `weaponTable[]`
3. new `MOD_*` + `modTable[]`
4. `bg_itemlist[]` entry (`bg_misc.c`) if it can be dropped or picked up
5. class loadouts in `bg_classes.c`
6. firing in `FireWeapon` (`g_weapon.c`)
7. pmove special cases (`bg_pmove.c` switches on weapon)
8. `etmain/weapons/<name>.weap` + models/sounds
9. cgame switches (`cg_weapons.c`, HUD icons, `cg_limbopanel.c` weapon cards)
10. Omni-bot mapping (`src/game/etbot/g_etbot_interface.cpp`)
11. Lua constants (`g_lua.c`)
12. stats (`g_stats.c`, `aWeaponStats`)
13. obituary strings

Grep for an existing similar `WP_` (for example `WP_MP40`, or an ETL-added one
such as `WP_MOBILE_BROWNING`) and mirror every hit. Watch the 7-bit `ps.weapon`
limit.

## Classes, skills, XP

| What | Where |
|---|---|
| Class definitions `bg_playerClasses[team][class]`: `.char` file, icons, weapon loadout per skill level, start ammo | `bg_classes.c` |
| Class ↔ skill mapping `classskill[]`, `BG_ClassSkillForClass` | `bg_classes.c` |
| Skill table + default level thresholds `skillTable` | `bg_misc.c` (~l.56) |
| Runtime thresholds: cvars `skill_soldier`, `skill_medic`, ... `skill_lightweapons` | `g_cvars.c`, `G_SetSkillLevelsByCvar` (`g_main.c`) |
| Skill gates `BG_IsSkillAvailable(skills, SK_*, SK_*_ABILITY)` | about 20 files (pmove, weapons, combat, HUD) |
| Skill enums `SK_*` (7 skills) | `bg_public.h` |
| XP gain/loss, level ups | `g_stats.c`: `G_AddSkillPoints`, `G_LoseSkillPoints`, `G_UpgradeSkill`, `G_AddKillSkillPoints` |
| XP persistence (SQLite) | `g_xpsave.c`, `g_db.c` (needs `FEATURE_XPSAVE`) |
| Skill rating | `g_skillrating.c` |
| Charge bar times (`g_*ChargeTime` cvars → `level.*ChargeTime` → `CS_CHARGETIMES` → `CG_ChargeTimesChanged`); usage in pmove via `ps.classWeaponTime` | `g_cvars.c`, `g_main.c`, `cg_servercmds.c`, `bg_pmove.c` |

`NUM_PLAYER_CLASSES` = 5. Adding a class is a big change: player model
`.char`, animations, limbo UI, `STAT_PLAYER_CLASS` semantics, Omni-bot, Lua,
scoreboard. Re-balancing existing classes is cheap.

## Movement and physics (shared, predicted)

`bg_pmove.c`, `bg_slidemove.c`: `Pmove`, `PmoveSingle`, `PM_Friction`,
`PM_Accelerate`, `PM_CmdScale`, `PM_CheckJump`, `PM_CheckProne`,
`PM_CheckDuck`, `PM_WalkMove`/`PM_AirMove`/`PM_WaterMove`/ladder, sprint and
stamina. Non-networked shared state: `pmoveExt_t`, `pmove_t`.

Tunables arriving from the server: `ps.speed` (`g_speed`), `ps.gravity`
(`g_gravity`), `pmove_fixed`/`pmove_msec` (SYSTEMINFO), `CS_MODINFO` keys `fp`,
`fpv`, `pd` (fixed physics, prone delay). **Any new tunable** must reach the
client the same way (configstring or MODINFO), never only as a server cvar.

## Damage, hit detection, death

`g_combat.c`: `G_Damage` (central: friendly fire, headshot multiplier,
knockback, Lua `et_Damage` hook which can cancel the damage), `G_RadiusDamage`, `G_DamageFalloff`,
`player_die`, `body_die`, `IsHeadShot`/`IsLegShot`/`IsArmShot` with
`G_BuildHead`/`G_BuildLeg`. Server-side skeletal hitboxes: `g_mdx.c`
(`FEATURE_SERVERMDX`). Antilag: `g_antilag.c` (`G_StoreClientPosition`,
`G_HistoricalTrace`). Damage feedback: `P_DamageFeedback` (`g_active.c`).

## Health, revive, spawning, respawn waves

- Regen and timers: `ClientTimerActions` (`g_active.c`)
- Reinforcement waves: `g_redlimbotime`/`g_bluelimbotime`, wave math in `g_active.c`, `reinforce` (`g_client.c`)
- `g_client.c`: `SelectSpawnPoint`, `limbo`, `ClientSpawn`, `SetWolfSpawnWeapons`, `AddWeaponToPlayer`
- Spawn point state: `G_UpdateSpawnPointState` (`g_team.c`)
- Revive: `ReviveEntity` (`g_weapon.c`), Lua `et_Revive`

## Items

`bg_itemlist[]` (`bg_misc.c`, `gitem_t`). `g_items.c`: `Touch_Item`,
`Pickup_Weapon`, `Pickup_Health`, `Add_Ammo`, `G_DropWeapon`, `LaunchItem`,
`G_SpawnItem`, `G_RunItem`. Dropped health/ammo packs: `g_dropHealth`/`g_dropAmmo`.

## Game types, objectives, map scripts

- `gametype_t` (`bg_public.h`): `GT_WOLF` (2), `GT_WOLF_STOPWATCH`,
  `GT_WOLF_CAMPAIGN`, `GT_WOLF_LMS`, `GT_WOLF_MAPVOTE`. Menu names live in
  `etmain/gameinfo.txt`.
- `g_main.c`: `CheckExitRules`, `CheckWolfMP`, `CalculateRanks`. Teams and
  objectives: `g_team.c`. Match/ready/warmup: `g_match.c`. Fireteams:
  `g_fireteams.c`.
- Map scripts: `g_script.c` (`gScriptActions[]`, `gScriptEvents[]`) and
  `g_script_actions.c`. Lookup: `g_mapScriptDirectory` (default `mapscripts/`)
  first, then `maps/<map>.script`. This repo's `etmain/maps/*.script` and
  `etmain/mapscripts/` override stock map scripts (fixes), and
  `maps/*.objdata` holds the limbo objective text.
- Server match configs: `etmain/configs/*.config` (`g_config.c`, `g_customConfig`).

## Commands, votes, admin

- Client commands: `aCommandInfo[]` in `g_cmds_ext.c` (name, flags, flood
  protection, handler, help), dispatched by `ClientCommand` (`g_cmds.c`) after
  the Lua hook.
- Server console: `consoleCommandTable[]` (`g_svcmds.c`).
- Votes: `aVoteInfo[]` (`g_vote.c`). A new vote also needs its `vote_allow_*`
  cvar in the list in `g_cvars.c`.
- Referee: `g_referee.c`. There is no built-in admin system; WolfAdmin (Lua) is
  installed optionally (`cmake/ETLInstallWolfAdmin.cmake`).

## Cvars

**Server (qagame):**
1. Declare `vmCvar_t g_myCvar;` in `g_cvars.c`.
2. Add `extern vmCvar_t g_myCvar;` in `g_cvars.h`.
3. Add a row to `gameCvarTable[]`: `{ &g_myCvar, "g_myCvar", "default", FLAGS, 0, trackChange, fConfigReset }`.
4. React to changes in `G_UpdateCvars` (the `else if (cv->vmCvar == &...)` chain), if needed.
5. If the client needs the value, pack it into `CS_MODINFO` (`G_UpdateModInfo` area in `g_cvars.c`) or a configstring. Do not add one more `CVAR_SERVERINFO`.

**Client:**
- cgame: `cvarTable[]` (`cg_cvars.c`) plus an `extern` in `cg_local.h`.
- ui: `ui_cvars.c`.
- `CVAR_ARCHIVE` persists to the profile config. Server-forced client cvars
  go through `sv_cvar` and `CS_SVCVAR`.

## Lua hooks (server)

`src/game/g_lua.c`. Callbacks: `et_InitGame`, `et_ShutdownGame`,
`et_RunFrame`, `et_ClientConnect`, `et_ClientDisconnect`, `et_ClientBegin`,
`et_ClientUserinfoChanged`, `et_ClientSpawn`, `et_ClientCommand`,
`et_ConsoleCommand`, `et_UpgradeSkill`, `et_SetPlayerSkill`, `et_Print`,
`et_Obituary`, `et_Revive`, `et_Damage` (return 1 cancels), `et_WeaponFire`,
`et_FixedMGFire`, `et_MountedMGFire`, `et_AAGunFire`,
`et_SpawnEntitiesFromString`, `et_Chat`, `et_IPCReceive`, `et_Quit`. The
function table is `etlib[]`, and entity/client field tables are in the same
file. See [lua.md](lua.md).

When adding gameplay hooks in C that admins may want to script, add a matching
Lua callback (the pattern: `G_LuaHook_*` in `g_lua.c`, called from game code)
and document it.

## Bots

Omni-bot bridge `src/game/etbot/g_etbot_interface.cpp` (C++, large). It maps
weapons, classes, goals and entities. **Update it whenever weapons, classes or
objective entities change**, or bots break silently. Cvars: `omnibot_enable`,
`omnibot_path`, `omnibot_flags`. The bot scripts and navigation files are an
external download (`INSTALL_OMNIBOT`).

## Debug cvars and commands

Server: `developer 1`, `g_debugDamage`, `g_debugBullets`, `g_debugHitboxes`,
`g_debugPlayerHitboxes`, `g_debugMove`, `g_debugSkills`, `g_debugConstruct`,
`g_debugAlloc`, `g_debugevents`, `g_debuganim`, `g_scriptDebug`
(+`g_scriptDebugLevel`/`Target`), commands `entitylist`, `csinfo [n]`,
`game_memory`. Cheats with `devmap`: `give`, `god`, `noclip`, `notarget`,
`nofatigue`.

Client: `cg_debugBullets`, `cg_debugPlayerHitboxes`, `cg_debugevents`,
`cg_debuganim`, `cg_debugSkills`, `cg_debugposition`, `cg_nopredict`,
`cg_showmiss` (prediction errors), `cg_lagometer`, `r_debugShader`,
`r_showtris`, commands `testgun`, `testmodel`.
