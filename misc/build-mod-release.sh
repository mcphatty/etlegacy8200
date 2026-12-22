#!/usr/bin/env bash
# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Builds the mod for Linux x86_64 + i386 and Windows x64 + x86 in one Docker
# container, merges all client libraries into one pk3 and packages the result
# into dist/. See docs/modding/building.md.
#
# Usage: misc/build-mod-release.sh
#
# Output (dist/):
#   <mod>_<version>.pk3                   client part, cgame/ui of all platforms + platforms.manifest
#   <mod>-<version>-linux-server.tar.gz   <mod>/ with the pk3 + qagame/tvgame for Linux
#   <mod>-<version>-windows-server.zip    <mod>/ with the pk3 + qagame/tvgame for Windows
#   SHA256SUMS
# Both server packages also contain the server/mod configs and description.txt
# (misc/etl8200/), COPYING.txt, a README.txt and the extras of the official
# packages, downloaded from mirror.etlegacy.com: Omni-bot (per OS), WolfAdmin
# (Lua admin suite) and GeoIP.dat.
#
# Intermediate builds go to build-release/ (gitignored). Every run is a clean build.

set -euo pipefail

ROOT=$(cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

info() { echo ":: $*"; }
die() { echo "ERROR: $*" >&2; exit 1; }

MODNAME=$(sed -n 's/^set(MODNAME "\([^"]*\)".*/\1/p' CMakeLists.txt)
MODVERSION=$(sed -n 's/^set(MODVERSION "\([^"]*\)".*/\1/p' CMakeLists.txt)
[ -n "$MODNAME" ] && [ -n "$MODVERSION" ] || die "MODNAME/MODVERSION not found in CMakeLists.txt"

BUILD_ROOT="$ROOT/build-release"
DIST="$ROOT/dist"

#
# host side: provide the images, then run this script inside the container
#
if [ "${1:-}" != "--in-container" ]; then
    case "${1:-}" in
        "") ;;
        -h | --help)
            sed -n '6,19p' "$0" | sed 's/^# \{0,1\}//'
            exit 0
            ;;
        *) die "unknown option: $1 (see --help)" ;;
    esac

    command -v docker >/dev/null || die "docker is required"

    # without the ET: Legacy tags the ET: Legacy version falls back to "2.86-dirty" (breaks client detection)
    git describe --abbrev=0 >/dev/null 2>&1 || die "no ET: Legacy git tags, see docs/modding/building.md (git fetch upstream --tags)"
    [ -z "$(git status --porcelain --untracked-files=no)" ] || info "warning: uncommitted changes are part of this build"

    # upstream Linux build image (pulled from Docker Hub or built locally by docker-ci.sh)
    base_blob=$(git hash-object misc/docker/build.Dockerfile)
    base_image="etlegacy/lnx-build:${base_blob:0:12}"
    if ! docker image inspect "$base_image" >/dev/null 2>&1; then
        info "providing base image $base_image"
        misc/docker-ci.sh run lnx-build true
    fi

    # our image = base image + MinGW, tagged by the content of both Dockerfiles
    mod_blob=$(cat misc/docker/build.Dockerfile misc/docker/mod-build.Dockerfile | git hash-object --stdin)
    mod_image="etl8200/mod-build:${mod_blob:0:12}"
    if ! docker image inspect "$mod_image" >/dev/null 2>&1; then
        info "building image $mod_image"
        docker build misc/docker --file misc/docker/mod-build.Dockerfile \
            --build-arg "BASE_IMAGE=$base_image" --tag "$mod_image"
    fi

    info "building $MODNAME $MODVERSION in $mod_image"
    exec docker run --rm \
        --user "$(id -u):$(id -g)" --env HOME=/tmp \
        --volume "$ROOT:$ROOT" --workdir "$ROOT" \
        "$mod_image" misc/build-mod-release.sh --in-container
fi

#
# container side: build, merge, package
#
rm -rf "$BUILD_ROOT" "$DIST"
mkdir -p "$BUILD_ROOT" "$DIST"

common_args=(
    -G Ninja
    -DCMAKE_BUILD_TYPE=Release
    -DBUILD_CLIENT=OFF -DBUILD_SERVER=OFF -DBUILD_MOD=ON
    -DINSTALL_EXTRA=OFF
)

# build_target <name> <cmake args...>
build_target() {
    local name=$1
    shift
    info "building $name"
    cmake -S "$ROOT" -B "$BUILD_ROOT/$name" "${common_args[@]}" "$@" >"$BUILD_ROOT/$name.cmake.log" 2>&1 ||
        die "configure of $name failed, see $BUILD_ROOT/$name.cmake.log"
    cmake --build "$BUILD_ROOT/$name" >"$BUILD_ROOT/$name.build.log" 2>&1 ||
        die "build of $name failed, see $BUILD_ROOT/$name.build.log"
    info "$name done ($(grep -c 'warning:' "$BUILD_ROOT/$name.build.log" || true) warnings)"
}

# Linux 64 bit builds the base pk3 (etmain content + its own cgame/ui).
# INSTALL_EXTRA downloads the server extras from mirror.etlegacy.com at configure time
# (cmake/ETLInstall{OmniBot,GeoIP,WolfAdmin}.cmake): Omni-bot, GeoIP.dat, WolfAdmin.
# They are used for both server packages: the Omni-bot archive contains the bot libraries
# of all platforms (Linux, Windows, macOS), the Windows archive is identical.
build_target lnx64 -DCROSS_COMPILE32=OFF -DBUILD_MOD_PK3=ON -DINSTALL_EXTRA=ON
build_target lnx32 -DCROSS_COMPILE32=ON -DBUILD_MOD_PK3=OFF
# Windows: -static so the DLLs need no MinGW runtime DLLs (libwinpthread-1.dll), mod libs are MODULE targets
build_target win64 -DCROSS_COMPILE32=OFF -DBUILD_MOD_PK3=OFF -DFORCE_OMNIBOT=ON \
    -DCMAKE_MODULE_LINKER_FLAGS=-static \
    -DCMAKE_TOOLCHAIN_FILE="$ROOT/cmake/Toolchain-cross-mingw-x64-linux.cmake"
build_target win32 -DCROSS_COMPILE32=OFF -DBUILD_MOD_PK3=OFF -DFORCE_OMNIBOT=ON \
    -DCMAKE_MODULE_LINKER_FLAGS=-static \
    -DCMAKE_TOOLCHAIN_FILE="$ROOT/cmake/Toolchain-cross-mingw-linux.cmake"

lnx64="$BUILD_ROOT/lnx64/$MODNAME"
lnx32="$BUILD_ROOT/lnx32/$MODNAME"
win64="$BUILD_ROOT/win64/$MODNAME"
win32="$BUILD_ROOT/win32/$MODNAME"
pk3_name="${MODNAME}_${MODVERSION}.pk3"

client_libs=(
    "$lnx32/cgame.mp.i386.so" "$lnx32/ui.mp.i386.so"
    "$win64/cgame_mp_x64.dll" "$win64/ui_mp_x64.dll"
    "$win32/cgame_mp_x86.dll" "$win32/ui_mp_x86.dll"
)
linux_server_libs=(
    "$lnx64/qagame.mp.x86_64.so" "$lnx64/tvgame.mp.x86_64.so"
    "$lnx32/qagame.mp.i386.so" "$lnx32/tvgame.mp.i386.so"
)
windows_server_libs=(
    "$win64/qagame_mp_x64.dll" "$win64/tvgame_mp_x64.dll"
    "$win32/qagame_mp_x86.dll" "$win32/tvgame_mp_x86.dll"
)
for f in "$lnx64/$pk3_name" "${client_libs[@]}" "${linux_server_libs[@]}" "${windows_server_libs[@]}"; do
    [ -f "$f" ] || die "missing build output: $f"
done

# server extras (downloaded by INSTALL_EXTRA) and our server files (misc/etl8200/)
common_extras=("$lnx64/GeoIP.dat" "$lnx64/luascripts" "$lnx64/lualibs" "$lnx64/omni-bot")
mapfile -t wolfadmin_configs < <(find "$lnx64" -maxdepth 1 -name '*.toml' | sort)
server_files=("$ROOT/misc/etl8200/etl8200_server.cfg" "$ROOT/misc/etl8200/etl8200.cfg"
    "$ROOT/misc/etl8200/description.txt" "$ROOT/COPYING.txt")
for f in "${common_extras[@]}" "$lnx64/luascripts/wolfadmin/main.lua" "$lnx64/omni-bot/omnibot_et.x86_64.so" \
    "$lnx64/omni-bot/omnibot_et_x64.dll" "${server_files[@]}"; do
    [ -e "$f" ] || die "missing server extra: $f (download from mirror.etlegacy.com failed?)"
done
[ ${#wolfadmin_configs[@]} -gt 0 ] || die "missing WolfAdmin configs (*.toml) in $lnx64"

# Windows DLLs must not depend on MinGW runtime DLLs (libwinpthread-1.dll, libgcc_s_*.dll, libstdc++-6.dll):
# players and server admins do not have them, the DLL would fail to load
for f in "$win64"/*.dll "$win32"/*.dll; do
    case "$f" in
        "$win64"/*) objdump_bin=x86_64-w64-mingw32-objdump ;;
        *) objdump_bin=i686-w64-mingw32-objdump ;;
    esac
    runtime_deps=$("$objdump_bin" -p "$f" | sed -n 's/^[[:space:]]*DLL Name: //p' | grep -i '^lib' || true)
    [ -z "$runtime_deps" ] || die "$(basename "$f") depends on MinGW runtime DLLs: $runtime_deps"
done

# merge: all client libraries + platforms.manifest into the Linux 64 bit pk3
# (platforms.manifest -> g_oss serverinfo, without it 64 bit clients do not see the server in the browser)
info "merging $pk3_name"
cp "$lnx64/$pk3_name" "$DIST/$pk3_name"
echo "lnx_x86_64 lnx_x86 win_x86_64 win_x86" >"$BUILD_ROOT/platforms.manifest"
zip -q -j "$DIST/$pk3_name" "$BUILD_ROOT/platforms.manifest" "${client_libs[@]}"

for f in platforms.manifest cgame.mp.x86_64.so ui.mp.x86_64.so cgame.mp.i386.so ui.mp.i386.so \
    cgame_mp_x64.dll ui_mp_x64.dll cgame_mp_x86.dll ui_mp_x86.dll; do
    unzip -l "$DIST/$pk3_name" "$f" >/dev/null || die "$f missing in merged $pk3_name"
done

# README.txt of a server package: install hints, source, third-party components
write_readme() {
    local os=$1 start_cmd
    case "$os" in
        linux) start_cmd="./etlded.x86_64 +set fs_game $MODNAME +exec ${MODNAME}_server.cfg" ;;
        windows) start_cmd="etlded +set fs_game $MODNAME +exec ${MODNAME}_server.cfg  (the etlded .exe of the ET: Legacy installation)" ;;
    esac
    cat <<EOF
$MODNAME $MODVERSION - server package ($os), based on ET: Legacy

Requires the official ET: Legacy (2.86.2 or newer) and pak0.pk3, pak1.pk3,
pak2.pk3 in etmain/.

Install: unpack into the ET: Legacy folder (next to etmain/ and legacy/).
Config:  edit $MODNAME/${MODNAME}_server.cfg (hostname, passwords, map rotation)
         and $MODNAME/$MODNAME.cfg (mod settings).
Start (from the ET: Legacy folder):
         $start_cmd

Contents of $MODNAME/:
  ${pk3_name}             client part, downloaded by players (Linux + Windows, 32 + 64 bit)
  qagame*, tvgame*                 server game libraries
  ${MODNAME}_server.cfg, $MODNAME.cfg   server and mod config samples
  description.txt                  text for the mods menu

Third-party components, as shipped with the official ET: Legacy packages
(downloaded from mirror.etlegacy.com):
  omni-bot/                        Omni-bot, computer controlled players (see omni-bot/README.txt)
  luascripts/wolfadmin/, lualibs/, *.toml
                                   WolfAdmin server administration (Lua) by Timo Smit,
                                   GNU GPL v3 (luascripts/wolfadmin/COPYING.txt),
                                   modified to recognize this mod (luascripts/wolfadmin/MODIFIED.txt)
  GeoIP.dat                        country flags; includes GeoLite2 data created by MaxMind,
                                   https://www.maxmind.com

License: GNU GPL v3 or later with the Wolfenstein: ET additional terms, see
COPYING.txt. Source code: $(sed -n 's/^set(MODURL "\([^"]*\)".*/\1/p' "$ROOT/CMakeLists.txt")
EOF
}

# WolfAdmin takes its ET: Legacy code paths (database setup, pm, say, stats, shuffle, ...) only for
# fs_game "legacy". Our mod is legacy based, so the packaged copy compares against our mod name instead.
# The download in the build dir stays unmodified. GPLv3 requires a notice of the change: MODIFIED.txt.
patch_wolfadmin() {
    local dir=$1
    local files
    mapfile -t files < <(grep -rlE '[=~]= "legacy"' --include='*.lua' "$dir" || true)
    [ ${#files[@]} -gt 0 ] || die "WolfAdmin: no fs_game \"legacy\" checks found in $dir (WolfAdmin changed?)"
    sed -i -E "s/([=~]= )\"legacy\"/\1\"$MODNAME\"/g" "${files[@]}"
    ! grep -rqE '[=~]= "legacy"' --include='*.lua' "$dir" || die "WolfAdmin: patching the fs_game checks failed"
    cat >"$dir/MODIFIED.txt" <<EOF
Modified for $MODNAME by misc/build-mod-release.sh ($(date -u +%Y-%m-%d)):
the fs_game checks against "legacy" (== "legacy", ~= "legacy") compare against
"$MODNAME" instead, so WolfAdmin uses its ET: Legacy code paths with this mod.
Changed files:
$(printf '  %s\n' "${files[@]#"$dir"/}")
Original: WolfAdmin 1.2.1 by Timo Smit, https://dev.timosmit.com/wolfadmin/
(as distributed on mirror.etlegacy.com). License: GNU GPL v3, see COPYING.txt.
EOF
}

# server packages: <mod>/ dir with the pk3 and the server libs of one OS, plus configs and extras
package_server() {
    local os=$1
    shift
    local stage="$BUILD_ROOT/package-$os"
    rm -rf "$stage"
    mkdir -p "$stage/$MODNAME"
    cp "$DIST/$pk3_name" "$@" "${server_files[@]}" "${wolfadmin_configs[@]}" "$stage/$MODNAME/"
    cp -r "${common_extras[@]}" "$stage/$MODNAME/"
    patch_wolfadmin "$stage/$MODNAME/luascripts/wolfadmin"
    write_readme "$os" >"$stage/$MODNAME/README.txt"
    case "$os" in
        linux) tar -C "$stage" -czf "$DIST/$MODNAME-$MODVERSION-linux-server.tar.gz" "$MODNAME" ;;
        windows) (cd "$stage" && zip -q -r "$DIST/$MODNAME-$MODVERSION-windows-server.zip" "$MODNAME") ;;
    esac
}

info "packaging server files"
package_server linux "${linux_server_libs[@]}"
package_server windows "${windows_server_libs[@]}"

(cd "$DIST" && sha256sum -- * >SHA256SUMS)

echo
info "done, $MODNAME $MODVERSION in $DIST:"
ls -l "$DIST"
