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
