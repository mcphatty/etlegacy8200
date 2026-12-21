# External references

## Official ET: Legacy

- Source: <https://github.com/etlegacy/etlegacy> (upstream of this fork)
- Wiki: <https://github.com/etlegacy/etlegacy/wiki>. Most relevant pages:
  - Modding, Naming & Licensing Policy / AI Agent Rules & Constraints (binding, see [policy-and-identity.md](policy-and-identity.md))
  - Path-and-File-Structure, Compatible-Mods, FAQ
  - Coding-Conventions (uncrustify 0.78.1), How-to-commit-Your-Code
  - Game-Limits, Game-Entities-and-Spawns, Mapping-and-Textures
  - Weapon-files (`.weap` schema), Player-models (`.mdm/.mdx/.char/.anim`), FreeType (fonts)
  - Localization, Packaging, Changelog (the only place documenting engine extensions)
- Manual / cvar and command reference: <https://etlegacy.readthedocs.io/en/latest/>
  (cvars.html, commands.html, hudeditor.html, etltv.html). Many descriptions
  are truncated or mistyped, so verify in source.
- Lua API: <https://etlegacy-lua-docs.readthedocs.io/en/latest/> (labeled 2.76;
  partly stale, see [lua.md](lua.md) for the known errors)
- Organization repos <https://github.com/etlegacy>:
  - `etlegacy-libs`: bundled third-party libs (`libs/` submodule)
  - `etlegacy-docs`: sources of readthedocs (cvars.rst), extend for our own docs
  - `etlegacy-lua-docs`, `etlegacy-lua-scripts`: Lua API docs and examples
  - `etlegacy-assets`: list of stock assets and free replacements
  - `etlegacy-tools`: Linux asset extractor (pak0-2 from the 2.60 installer), etlist, update scripts
  - `filehashes`: pk3 SHA1 list (`fileinfo.txt`), used for download whitelisting of etmain/legacy paks only
  - `wolfadmin`: Lua admin suite
- Downloads (official binaries for testing): <https://www.etlegacy.com/download>
- Community: Discord (linked from etlegacy.com), IRC #etlegacy on libera.chat

## General id Tech 3 / ET knowledge

- Q3 shader manual (shader keywords; ET adds a few, see [assets-and-textures.md](assets-and-textures.md))
- Splash Damage / Chruker's ET scripting reference (mapscripts)
- Mapping tools: GtkRadiant/NetRadiant + q3map2 (ET game pack)
