# Mod development docs

Developer documentation for our ET: Legacy-based gameplay mod and texture pack.
Written for developers and coding agents continuing the work. Read in this
order:

1. [overview.md](overview.md): architecture, layers, open decisions, first steps
2. [policy-and-identity.md](policy-and-identity.md): upstream rules (naming, versioning, GPL, EULA), rename checklist, engine special-casing of `legacy`
3. [building.md](building.md): Linux, Windows (cross-compile from Linux), macOS, multi-platform pk3, version-string pitfall
4. [running-and-testing.md](running-and-testing.md): game data, dev loop, which engine to test with, server layout, release test matrix
5. [engine-interface.md](engine-interface.md): ABI, frozen structs, network bit budgets, extensions, server→client data channels and recipes
6. [gameplay-code-map.md](gameplay-code-map.md): where weapons, classes, movement, damage, spawns, votes and cvars live, with recipes
7. [client-cgame-ui.md](client-cgame-ui.md): cgame (HUD, effects, prediction) and ui (menus, translations)
8. [assets-and-textures.md](assets-and-textures.md): formats, image/shader precedence, texture pack packaging, pure servers
9. [lua.md](lua.md): server Lua API and Lua vs C decisions
10. [references.md](references.md): external links

Upstream docs in this repo that still apply: `docs/assets.md` (2.60b-safe asset
formats), `docs/replacing-stock-shaders.md`, `docs/events.md`.

Status: research snapshot of 2026-12-21, against upstream master after v2.86.2.
The Linux mod build and the Windows (MinGW) cross-build were verified locally.
Runtime behavior in a real game has not been tested yet. Statements marked
"unverified" in these docs are from code reading only.
