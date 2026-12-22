# Assets and the texture pack

Read first: `docs/assets.md` (2.60b-safe TGA/WAV/pk3 formats) and
`docs/replacing-stock-shaders.md` (both upstream, in this repo).

## Legal

- `etmain/pak0.pk3`, `pak1.pk3`, `pak2.pk3` (ET 2.60b) are under the ET EULA.
  **Never** put their content (or derivatives such as upscaled or recoloured
  stock textures) into our pk3s or the git repo.
- The texture pack must consist of our own or properly licensed work. Record
  the provenance (author, license, source) for every asset in the pack's
  manifest. The `etlegacy-assets` repository
  (<https://github.com/etlegacy/etlegacy-assets>) lists which stock assets
  upstream has already replaced with free ones.
- GPL code and CC/other asset licenses do not mix automatically. Keep a
  per-asset license list.

## Where assets come from at runtime

Search path (`src/qcommon/files.c`, `FS_Startup`; highest priority first):

1. Loose directories: `homepath/<mod>/`, `basepath/<mod>/`,
   `homepath/etmain/`, `basepath/etmain/`. ET:L moves plain directories above
   all pk3s (`FS_ReorderLocalFoldersToTop`). On pure servers loose files are
   ignored, except `.cfg .menu .game .dat .bin`, demos, `.ttf/.otf`.
2. pk3s in `<mod>/` (home before base), each directory sorted so the name that
   sorts **last** wins. The sort folds lowercase to uppercase, so `_` (0x5F)
   sorts after `Z`, digits before letters.
3. pk3s in `etmain/` (home before base, plus the `dlcache/` container for etmain).
4. On a pure server the server's pak order replaces this order
   (`FS_ReorderPurePaks`).

`legacy/` is **not** in the search path when `fs_game=<modname>`. Our mod pk3
must contain every legacy asset it uses. The CMake pk3 build already packs the
whole `etmain/` folder of this repo for this reason.

## Image formats and the precedence trap

Loader order (`src/renderercommon/tr_common.c`, `imageLoaders[]`):
**png → tga → jpg/jpeg → pcx → bmp**. `R_LoadImage` strips the extension and
tries each format **over the whole search path** before trying the next one.

Consequences:
- A `.png` anywhere, even in a low-priority pk3, beats a `.tga`/`.jpg` with the
  same name in a higher-priority pk3.
- To override a stock `foo.tga`, ship `foo.png` (works from any pk3) or
  `foo.tga` in a higher-priority pk3. A replacement `foo.jpg` **loses** to the
  stock `foo.tga`.
- The extension written in a shader or model does not matter.
- No DDS, KTX, WebP, SVG (SVG support was removed in 2.84).

**Vanilla 2.60b clients only load TGA and JPG.** If the mod is to support 2.60b
clients at all (decision pending, see [overview.md](overview.md)), use TGA (24/32-bit,
uncompressed or RLE, bottom-left origin) and JPG. Otherwise PNG is the simplest
way to override stock textures.

Upload behavior (renderer1, `Upload32` in `src/renderer/tr_image.c`):
- Non-power-of-two images are resampled to a power of two, rounded **down** by
  default (`r_roundImagesDown 1`). **Author power-of-two textures.**
- `r_picmip` (default **1**, range 0-3) halves world textures for most players.
  Use `nopicmip` in the shader only where needed (UI, decals, fine text).
- Clamped to `GL_MAX_TEXTURE_SIZE`. Images larger than 2048 give no benefit for
  most players and make the download bigger.
- S3TC compression when `r_ext_compressed_textures 1`. Skipped for names
  containing `skies` or `weapons`, for images ≤128², and for `nocompress`
  shaders.
- No sRGB pipeline. Lighting goes through `r_mapOverBrightBits` (2) and
  `r_overBrightBits`. Check textures in-game, not in an image viewer.

Limits: `MAX_QPATH` 64 for any game path (shader, image and model names
longer than 63 chars get truncated), `MAX_DRAWIMAGES` 2048, `MAX_SHADERS`
16384, 8 stages per shader, `MAX_LIGHTMAPS` 256.

## Shaders

- renderer1 and Vulkan parse **all** `scripts/*.shader` files. There is no
  `shaderlist.txt`; the cap is 4096 files.
- Shader files are unique by **filename**: a same-named `.shader` in a
  higher-priority pk3 replaces the **whole file**. You cannot override a single
  shader inside a stock file. To change one stock shader you copy the complete
  stock file. That copies EULA content, so instead define a **new** shader name
  and point our own content at it, or remap at runtime.
- The same shader **name** in two different files: resolution is effectively
  indeterminate. Code reading suggests the file enumerated last (usually the
  lowest-priority pk3) wins. **Avoid duplicate shader names.**
- Texture-only surfaces need no shader: an implicit shader is created from the
  image name.
- Runtime replacement from game code: `trap_R_RemapShader` (cgame),
  `G_ShaderRemap` / `remapShader` server command / Lua `et.G_ShaderRemap`, and
  `trap_R_LoadDynamicShader` (cgame, shader text built at runtime).
- ET extras supported: `map16/map32/mapcomp/mapnocomp/animmapcomp`,
  `allowcompress/nocompress`, `distancecull`, `sunshader`, `skyfogvars`,
  `waterfogvars`, `fogvars`, `nofog`, `lightgridmulamb/dir`,
  `tcGen firerisenv`, `alphaGen normalzfade`, `depthfunc`,
  `nopicmip`/`nomipmaps`, `entityMergable`. Unknown keywords only warn.
  `qer_*`/`q3map_*` are ignored at runtime.
- **renderer2** (experimental, `cl_renderer opengl2`) additionally reads
  `materials/*.shader` and picks up `<name>_n` (normal) and `<name>_r`
  (specular) maps automatically. `etmain/materials/` in this repo is for
  renderer2 only. Renderer1 is the default and the target.
- The **Vulkan** renderer (new upstream, not in every stock 2.86.2 package)
  shares renderer1's shader and image code.

## Models, sounds, fonts, video

- Models: `.md3` and `.mdc` (md3 tried first for the same base name, LODs
  `_1`/`_2`), skeletal `.mdm`/`.mdx` (players, `etmain/animations`,
  `etmain/characters/*.char`). No IQM. Player model pipeline: wiki page
  "Player-models". Weapons: `etmain/weapons/*.weap` (wiki page "Weapon-files").
- Sound: WAV PCM 8/16-bit, 11025/22050/44100 Hz (22050 for streams), mono/stereo,
  and OGG Vorbis (ET:L clients only). The codec is chosen by **exact
  extension**: a request for `foo.wav` never falls back to `foo.ogg`.
- Fonts: TTF/OTF in `fonts/` via FreeType on ET:L clients (`fonts/<name>.ttf`
  first, then pre-rendered `fonts/<name>_<pt>.dat`). 2.60b clients need
  `.dat` + TGA pages (`r_saveFontData 1`).
- Video: `.roq`, plus `.ogv` via Theora on ET:L.

## The christmas vibe (`g_christmasVibe`)

One server cvar switches all christmas content (user decision 2026-12-22):
caps, snow, presents (dynamite), candy canes (landmines), baubles (grenades),
snowballs (rifle grenades), confetti and gifts in some explosions, trees and lights
at the flag poles, lights on the cabinets and command posts, and bells. Default 1,
`CVAR_ARCHIVE`, set in `misc/etl8200/etl8200.cfg`, changes are announced and
apply live. It replaced the earlier `g_christmasCaps` and `g_snow`.
- Sent to the clients as key `xv` in `CS_MODINFO` (`G_UpdateCvars`,
  `src/game/g_cvars.c`), a missing key means off. `CG_ParseModInfo` calls
  `CG_SetChristmasVibe` (`src/cgame/cg_christmas.c`), which stores
  `cgs.christmasVibe`, swaps the weapon models and icons and updates the weather.
- New christmas content should check `cgs.christmasVibe` or be switched there.
- The bloody "8200" in the main menu is mod branding and not part of it.
- Postponed by the user: snow on the ground (needs replacement textures per
  map). Decided against: changed med and ammo packs.

### Example: christmas caps instead of helmets (2026-12-22)

The first visible change of the mod, and a template for own models:
- **Model and textures are generated** by `misc/assets/santa_hat.py`
  (own work, no stock content) into `etmain/models/etl8200/`:
  - `santahat.md3` (allies, blue with white stars like the US flag) and
    `santahat_axis.md3` (axis, dark red with black crosses): same
    shape, 4 surfaces (dome, tail, fur band, pom-pom), ~2200 triangles.
    Shape (chosen 2026-12-22 from rendered options): compact santa cap,
    worn tilted back like a cap (`TILT` +10°: band higher at the front,
    forehead free; a negative value pulls it down over the eyes), the tail
    bent 45° back-left, pom-pom beside the back of the head, top at z 11.8
    (stock helmet 10.7), fur band centre z 5.8 (deep, just above the eyebrows).
    The dome follows the skull like a beanie: `DOME_HEIGHT` 4.6, ~0.8 above
    the head top (3.8 above the band centre), ellipsoid-like profile
    (`DOME_FULLNESS` 2.5, `DOME_ROUNDNESS` 2). The santa look comes from the
    tail only. Lessons:
    - A taller dome makes the head look like a conehead.
    - The tail is an open tube. If its start ring sticks out of the dome, the
      cap looks cut off at the front (seen in the hud portrait, first
      mistaken for a framing problem). `check_tail_start` in the script
      rejects such parameters. Parameters at the top of the script:
    `BAND_*`, `CONE_BASE_*`, `DOME_*`, `TAIL_*`, `ROLL`, `POMPOM_RADIUS`.
    Constraint when making it smaller: every head vertex above the fur band
    must stay inside the dome (the forehead reaches x 4.8 at z 7..8),
    otherwise the head pokes through. A lower dome therefore has to be
    fuller (`DOME_FULLNESS` ~3).
  - `santahat_blue.tga` and `santahat_axis.tga` (128x128, stars or crosses
    drawn by the script, tileable), `santahat_white.tga` (64x64), all 24 bit.
    The cone texture repeats 4 times around the circumference, so the stars
    and crosses keep their shape at the base.
  - The axis pattern uses the red of the game's axis flag (RGB ~129,0,5,
    slightly lifted) with black, white-bordered crosses (Balkenkreuz). The
    game's own eagle emblem is stock content (EULA, id/ZeniMax design) and
    is not copied. Banned symbols (swastika) are never used.
  - The shape is fitted to the in-game head (`models/players/hud/head.md3`):
    elliptical, x -3.8..4.8, y ±3.3 at forehead height, top at z 9.7. It was
    checked with offline previews (head + stock helmet + cap, rendered with
    the game's back-face culling).

  The outputs are committed. After changing the script, run it again and
  rebuild. No `.shader` file is needed: the MD3 surfaces name the TGA
  directly, and the renderer creates an implicit shader (vertex lit).
- **Code:**
  - `CG_RegisterCharacter` (`src/cgame/cg_character.c`) keeps the original
    `md3_hat` (helmet / covert ops cap) and additionally registers the cap
    in `bg_character_t.christmasCap`: the axis model if the character file
    path contains `/axis/`, otherwise the allied one.
  - `CG_ChristmasCap(character)` returns the cap while the switch is on. It
    is used where the hat is drawn: players (`cg_players.c`, the accessory
    loop, which also skips the rank badge `md3_rank`), the hat lost on
    headshots (`cg_effects.c`), and the hud/limbo head (`CG_DrawPlayerHead`,
    `cg_limbopanel.c`).
  - `CG_DrawPlayerHead` also guards against a missing rank model: an entity
    without a model is drawn as the null model axis (`MOD_BAD`).
  - The hud/limbo portrait (`CG_DrawPlayerHead`) frames only the head model
    (distance and height from its bounds), so anything above it is cut off
    at the top of the box. With a cap the camera zooms out 22% and looks 1.8
    units higher: the visible range is z -0.5..14.7 in head space, the cap
    top is at most ~12.5 over all hud head animation frames. Recompute this
    when the cap gets taller.

### Example: present and candy canes instead of dynamite and landmines

Own models (`misc/assets/christmas_weapons.py`), swapped with the stock ones by
the table in `src/cgame/cg_christmas.c`. The `.weap` files stay stock:
- **Dynamite:** three models of the same present: `present.md3` (thrown or
  planted), `present_3rd.md3` (carried by others), `present_view.md3` (own
  hand). The script derives the last two with the transforms between the stock
  models, so the present sits in the hands like the dynamite.
- **Landmine:** `candy_mine.md3` is the thrown, triggered or (skill) sensed mine.
  An armed mine is not drawn with it: teammates and spotters see the marker
  (`modModel` 0 allies / 1 axis, `CG_DrawMineMarkerFlag`), so
  `candy_marker_*.md3` replaces that too. The marker needs exactly 20 frames.
  Its flag uses the stock texture from pak0 by name, we do not ship it.
- Animations are unchanged: they come from the hand models (`handsModel`,
  `weapon.cfg`), the ticking sound and yellow light from the armed state in the code.
- Space of the world models: x up, y/z horizontal. Armed mines are drawn 8 units
  lower, the marker is not.
- Still stock: the mine in the player's hands (the first person model contains
  hand and mine in one file) and the mine carried by others.

### Example: baubles, snowballs, confetti, trees, lights and bells

Everything is client side, in `src/cgame/cg_christmas.c` with one-line hooks
(marked `// etl8200`) in the upstream files. Models, textures and hud icons come
from `misc/assets/christmas_decor.py`, the sounds from `misc/assets/jingle.py`
(synthesized, melody "Jingle Bells" of 1857, public domain), the shaders are in
`etmain/scripts/etl8200.shader`.
- In the menu: HOST > ADVANCED > MOD SETTINGS
  (`etmain/ui/hostgame_advanced_mod.menu`), the page for all switches of our
  mod. A new switch needs a line there, its default in `src/ui/ui_cvars.c`
  (otherwise the menu shows "No" until a game was started) and in
  `hostgame_advanced_default.menu`. It sets the cvar for games hosted from the
  menu; servers started with `etl8200_server.cfg` use `etl8200.cfg`.
- **Grenades** are green baubles for both teams (user decision), **rifle grenades** fly as
  snowballs that tumble forwards (`CG_ChristmasMissile`), with only the stock smoke trail. On the
  rifle muzzle they are models of their own (`snowball_m7*.md3`,
  `snowball_gpg40*.md3`): first person `modModels[0]` of both rifles and rifle
  grenades, third person `CG_ChristmasMuzzleModel`. The
  stock launcher of the M1 Garand (ring and prongs) looks like a grenade from
  behind and hides the snowball, so first person uses the slim `launcher_m7.md3`.
- **Explosions** (`CG_ChristmasExplosion`): confetti and gifts, only for
  grenades, rifle grenades and satchels (user decision 2026-12-22). Dynamite,
  airstrike, artillery, landmine, panzerfaust/bazooka, mortar and map
  explosions stay stock. Called from `CG_MissileHitWall`. The normal explosion
  stays visible. `cg_visualEffects 0` turns the extras off.
  - The normal explosion of these weapons is green, including its light:
    `explode1green` (`particles.cfg`, 23 shaders in `etl8200.shader`) tints the
    stock sprites by name, we ship no copies. `CG_RegisterChristmasMedia` copies
    the stock `impactParticle` of each weapon with these sprites and swaps it.
  - Confetti is a ring buffer of 2048 pieces, the oldest are replaced first. A
    grenade throws 70, a satchel 100, a rifle grenade 25 plus 25 snow (3 to 5
    times as many were tried, user decision: too many). Drawn with poly buffers
    like the snow, so `r_maxpolys` does not matter. Each piece costs two traces
    when thrown, none per frame.
  - Gifts are normal local entities (`LE_FRAGMENT`).
- **Trees** stand around every flag pole that uses the stock model
  `models/multiplayer/flagpole/flagpole.md3`. They are only drawn and do not block
  players or bullets. The baubles show the owner: gold nobody, red axis, blue
  allies (from `currentState.frame`, the flag animation). A string of blinking
  lights winds around the pole above the tree (part of the tree models).
- **Bells** ("Jingle Bells") ring one second after "FIGHT!" (`CG_ChristmasRoundStart`,
  called in `CG_ParseWolfinfo`) and replace the win music in the debriefing.
- **Flag taken:** a small choir sings "la la la la la, la la la laaa" (refrain of
  "Deck the Halls", traditional) at the flag (`CG_ChristmasFlagSound`, called in
  `CG_Trap`). The voices are synthesized by `misc/assets/shalala.py`. A "sha" at
  the start was tried and dropped by the user: synthesized, it only hissed.
- **Lights** blink on the health and ammo cabinets (`CG_Cabinet`) and on built
  command posts (`CG_AddCommandPostLights`, called in `CG_General`; user
  decision: only lights, no tree). A built post is recognized by its model,
  `radios_sd/compostaxisopened.md3` or `compostalliedopened.md3`: all six stock
  maps show and hide these `misc_gamemodel` entities in their map script. No
  lights while it is under construction, closed or destroyed. Custom maps with
  other command post models get no lights.
  Gotcha: command posts have a `.skin`, so a copied `refEntity_t` needs
  `customSkin = 0`, otherwise the added model shows the missing texture (orange/black).
- Testing command posts: put a copy of the map script into `mapscripts/` of
  the test homepath (`g_mapScriptDirectory`) and set the `*_built_model`
  entity to `default` in its `spawn` block (`setstate`).
- Testing: flags cannot be captured during warmup. A large stock
  explosion can be triggered from Lua: `et.G_TempEntity(origin,
  EV_MISSILE_MISS_LARGE)`. Other weapons must be fired for real, Lua cannot set
  `s.weapon` (read-only).

### Example: snowfall on every map

- The client replaces the worldspawn key `atmosphere` with its own effect
  string (`CG_UpdateWeather`, `src/cgame/cg_atmospheric.c`). No map change is
  needed, but the map must have a `maps/<map>_tracemap.tga` (sky and ground
  heights). All six stock maps have one. Custom maps without it get no snow.
- Stock weather: radar has rain, railgun has snow, the other four have none.
- Players need `cg_atmosphericEffects` > 0. Upstream default is 0, ours is 1.
  Existing profiles keep their archived value.

MD3 facts learned on the way (ET renderer1), useful for any model:
- **Head accessories** are positioned on `tag_mouth` of the head. In that
  space x is forward, y left, z up. The top of the head is at z ~10.7.
  Stock helmets span x -4.5..6.8, y -5..5, z 2..10.7.
- **Vertices** are int16 in 1/64 units.
- **Normals** are `(azimuth << 8) | polar` as bytes, each angle *256/(2π)
  (decoder in `src/renderer/tr_surface.c`).
- **Bent tubes:** rings placed perpendicular to a curved path fold over on
  the inner side of the bend when the radius is larger than the bend radius.
  That left holes at the back of the first caps (one bent tube for the whole
  cap). Tweaking the ring orientation only moved the holes. The robust
  construction builds it like a sewn cap:
  - a dome with horizontal rings (cannot fold);
  - a separate, thinner tail tube that starts inside the dome, can bend
    in any direction (rotation-minimizing frames), and carries the pom-pom.
  Thin tubes do not fold because their radius stays below the bend radius.
  Check with top and back views.
- **Visible triangles are clockwise as seen from outside.** Front faces are
  culled (`glCullFace(GL_FRONT)` for `cull front`, the default).
- Checks used during development (MD3 bounds, triangle winding against
  the stored normals) are easy to redo with a few lines of Python. The stock
  helmet passes the same winding check.

## Example: bloody "8200" in the main menu (2026-12-22)

- `misc/assets/menu_8200.py` (needs Pillow) generates
  `etmain/ui/assets/etl8200_8200.tga`: 512x256, 32 bit with alpha,
  uncompressed, bottom-left origin. Font: Liberation Sans Bold from
  `etmain/fonts` (SIL OFL), condensed like the logo lettering, plus drips,
  splatter, highlight and shadow.
- `etmain/ui/main.menu`: item `etl8200_8200` directly below the logo
  (`rect` centered, y 326, 160x80 menu units, `WINDOW_STYLE_SHADER`). No
  `.shader` needed: 2D images get an implicit shader with alpha blending,
  like the logo itself.

## Packaging options for the texture pack

| Option | Where | Download | Pure servers | Use for |
|---|---|---|---|---|
| A | `etmain/zz_<pack>.pk3` on server **and** client (identical file) | optional (not referenced, unless the server reads a non-exempt file from it) | allowed (listed in `sv_paks`) | optional HD pack |
| B | `<mod>/<pack>.pk3` | **mandatory** (every pk3 in the mod dir is referenced) | allowed | assets the mod requires |
| C | client only, not on the server | n/a | **ignored** (checksum not listed) | offline / `sv_pure 0` only |

Rules:
- Never name a pk3 `pakN.pk3` (reserved "id paks", never downloaded).
- Do not put `.bsp` or other server-loaded files in an optional pack, or it
  becomes mandatory.
- Every mod-dir pk3 counts against the 16000-char gamestate (name + checksum in
  `CS_SYSTEMINFO`). Keep names short and the count low.
- Keep large packs on HTTP download (`sv_wwwDownload 1`, `sv_wwwBaseURL`), not
  on UDP (`sv_dlRate` ~100 KB/s).
- Decide on texture-pack versioning early. A changed pk3 means a new checksum,
  so clients download it again. Put the version into the filename.

## Anti-cheat note

Transparent or bright "wallhack" textures are only prevented by `sv_pure 1`
(checksum allow-list). The engine does not validate individual textures. Do not
create textures that make players easier to see through geometry. Cheat cvars
(`r_showtris`, `r_lightmap`, `r_drawworld`, ...) are locked when `sv_cheats 0`.
Mod-side cvar enforcement is `sv_cvar`.

## Working with the stock paks during development

Look inside them with `unzip -l ~/.etlegacy/etmain/pak0.pk3`. Extract into a
directory **outside the repo** for reference only. `.gitignore` does not protect
against committing extracted stock files under `etmain/`, so double-check
`git status` before committing.
