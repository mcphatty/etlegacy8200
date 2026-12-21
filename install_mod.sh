#!/usr/bin/env bash
# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Copies the built mod from <build-dir>/<MODNAME>/ into the test client
# (client/<MODNAME>/, set up by setup_client.sh).
# See docs/modding/running-and-testing.md.
#
# Usage: ./install_mod.sh [build-dir]
#   build-dir  default: ./build (as used by easybuild.sh)
# The mod name is read from CMakeLists.txt (MODNAME), the env var MODNAME overrides it.

set -euo pipefail

ROOT=$(cd -- "$(dirname -- "$0")" && pwd)
CLIENT_DIR="${CLIENT_DIR:-$ROOT/client}"
BUILD_DIR="${1:-$ROOT/build}"

info() { echo ":: $*"; }
die() { echo "ERROR: $*" >&2; exit 1; }

case "${1:-}" in
    -h | --help)
        sed -n '6,12p' "$0" | sed 's/^# \{0,1\}//'
        exit 0
        ;;
esac

MODNAME="${MODNAME:-$(sed -n 's/^set(MODNAME "\([^"]*\)".*/\1/p' "$ROOT/CMakeLists.txt")}"
[ -n "$MODNAME" ] || die "MODNAME not found in CMakeLists.txt"

[ -x "$CLIENT_DIR/etl.x86_64" ] || die "no client in $CLIENT_DIR, run ./setup_client.sh first"

src="$BUILD_DIR/$MODNAME"
dst="$CLIENT_DIR/$MODNAME"

shopt -s nullglob
pk3s=("$src/$MODNAME"_*.pk3)
[ ${#pk3s[@]} -eq 1 ] || die "expected exactly one ${MODNAME}_*.pk3 in $src, found ${#pk3s[@]} (build the mod first)"
[ -f "$src/qagame.mp.x86_64.so" ] || die "$src/qagame.mp.x86_64.so missing (64-bit Linux mod build needed)"

mkdir -p "$dst"

# remove the previous mod version, then copy: pk3 (client part) + server libs (loose)
rm -f "$dst/$MODNAME"_*.pk3 "$dst"/qagame.mp.*.so "$dst"/tvgame.mp.*.so
cp "${pk3s[0]}" "$src/qagame.mp.x86_64.so" "$dst/"
[ -f "$src/tvgame.mp.x86_64.so" ] && cp "$src/tvgame.mp.x86_64.so" "$dst/"

# cgame/ui extracted from an older pk3 (the client re-extracts them from the new one)
rm -f "$CLIENT_DIR"/home/"$MODNAME"/cgame.mp.*.so "$CLIENT_DIR"/home/"$MODNAME"/ui.mp.*.so
rm -f "$CLIENT_DIR"/home-server/"$MODNAME"/cgame.mp.*.so "$CLIENT_DIR"/home-server/"$MODNAME"/ui.mp.*.so

info "installed $(basename "${pk3s[0]}") and the server libs into $dst"
info "start: client/run.sh +set fs_game $MODNAME +set developer 1 +devmap oasis"
