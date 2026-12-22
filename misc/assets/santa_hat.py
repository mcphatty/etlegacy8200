#!/usr/bin/env python3
# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Generates the christmas cap that replaces the player helmets (see
# CG_RegisterCharacter in src/cgame/cg_character.c): two MD3 models (allies blue
# with white stars, axis dark red with black crosses) and three TGA textures
# (patterns 128x128, fur 64x64), written to etmain/models/etl8200/. Own work, no stock
# assets. The outputs are committed, rerun this script after changing it:
#
#   python3 misc/assets/santa_hat.py
#
# Coordinates are in the tag_mouth space of the head model, like the stock
# helmets: x forward, y left, z up. Shape fitted to the head, see the comment
# at the shape constants.
#
# MD3 conventions of the ET renderer: vertices as int16 in 1/64 units, normals
# as (azimuth byte << 8) | polar byte, visible triangles are wound clockwise
# as seen from outside (front faces are culled, see GL_Cull in tr_backend.c).

import math
import os
import random
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "etmain", "models", "etl8200")
MODEL_PATH = "models/etl8200"  # game path of OUT_DIR

# shape, fitted to the in-game head (models/players/hud/head.md3 on tag_mouth): elliptical,
# x -3.8..4.8 (center ~0.5), y -3.3..3.3 at forehead height (z 6..8), top of the head at z 9.7
BAND_CENTER = (0.65, 0.0, 5.8) # center of the fur band around the head
BAND_A = 4.6                   # band ring half axis along x (front/back)
BAND_B = 3.55                  # band ring half axis along y (left/right)
BAND_TUBE = 0.6                # thickness of the band (overlaps the head a bit, so it sits tight)
TILT = math.radians(10.0)      # worn tilted back like a cap: front higher than back
ROLL = math.radians(6.0)       # a bit to the side, looks jauntier
# The cap is built like a sewn one: a dome shaped like the skull (round, about 0.8 above the head top,
# a taller dome makes the head look like a conehead) with horizontal rings (cannot fold) and an
# optional thinner tail tube that starts inside the dome, bends freely and carries the pom-pom.
# (One bent tube for everything folds on the inner side of the bend while it is still wide: holes.)
CONE_BASE_A = 5.0              # dome base half axes, just inside the band
CONE_BASE_B = 3.85
DOME_HEIGHT = 4.6              # top of the dome above BAND_CENTER (must contain the head, top at z 9.7)
DOME_LEAN = -0.2               # x offset of the dome top (negative = towards the back)
DOME_FULLNESS = 2.5            # radius profile 1 - t**DOME_FULLNESS: higher = rounder, 1 = straight cone
DOME_ROUNDNESS = 2.0           # profile (1 - t**FULLNESS)**(1/ROUNDNESS): 2 = ellipsoid, round top instead of a flat one
# tail: None, or bezier control points relative to BAND_CENTER (before tilt); it starts on the dome
# axis at TAIL_START (0..1 of the dome height), with TAIL_START_FACTOR of the dome radius there
TAIL_START = 0.5
TAIL_START_FACTOR = 0.75       # the open start ring must stay inside the dome, see check_tail_start
TAIL_PATH = ((-1.0, 1.0, 6.7), (-3.6, 3.6, 3.7))  # santa cap, tip bent 45 degrees back-left
TAIL_TIP_RADIUS = 0.35
POMPOM_RADIUS = 1.35

CONE_U_REPEAT = 4               # cone texture repeats around the circumference

# tessellation
SEG = 20     # around
RINGS = 22   # along the dome and the tail
TUBE_SEG = 8


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    length = math.sqrt(dot(a, a)) or 1.0
    return mul(a, 1.0 / length)


def tilt(p, center=None):
    """rotate around the y axis through center (back of the cap higher), then around the x axis (to the side)"""
    center = center or BAND_CENTER  # read at call time, so overriding BAND_CENTER (variants) works
    x, y, z = sub(p, center)
    c, s = math.cos(TILT), math.sin(TILT)
    x, z = x * c - z * s, x * s + z * c
    c, s = math.cos(ROLL), math.sin(ROLL)
    y, z = y * c - z * s, y * s + z * c
    return add(center, (x, y, z))


def tilt_dir(d):
    return norm(sub(tilt(add(BAND_CENTER, d)), BAND_CENTER))


class Mesh:
    def __init__(self, name, texture):
        self.name = name
        self.texture = texture
        self.verts = []   # (pos, normal, (s, t))
        self.tris = []

    def vert(self, pos, normal, st):
        self.verts.append((pos, norm(normal), st))
        return len(self.verts) - 1

    def tri(self, a, b, c):
        # wind clockwise as seen from outside: cross product must point inward
        pa, pb, pc = (self.verts[i][0] for i in (a, b, c))
        n = cross(sub(pb, pa), sub(pc, pa))
        outward = add(add(self.verts[a][1], self.verts[b][1]), self.verts[c][1])
        if dot(n, outward) > 0:
            b, c = c, b
        self.tris.append((a, b, c))

    def quad(self, a, b, c, d):
        self.tri(a, b, c)
        self.tri(a, c, d)


def grid(mesh, rows, cols, point_normal_st, wrap_cols=True):
    """vertices on a (rows+1) x (cols+1) grid, cols wrap around (seam vertex duplicated for uv)"""
    idx = [[mesh.vert(*point_normal_st(r, c)) for c in range(cols + 1)] for r in range(rows + 1)]
    for r in range(rows):
        for c in range(cols):
            mesh.quad(idx[r][c], idx[r][c + 1], idx[r + 1][c + 1], idx[r + 1][c])


def dome_axis(t):
    return add(BAND_CENTER, (DOME_LEAN * t * t, 0.0, 0.2 + DOME_HEIGHT * t))


def dome_radii(t):
    k = max(0.0, 1 - t ** DOME_FULLNESS) ** (1.0 / DOME_ROUNDNESS)
    return CONE_BASE_A * k, CONE_BASE_B * k


def build_dome():
    mesh = Mesh("dome", MODEL_PATH + "/santahat_blue.tga")
    mesh.pattern = True

    def pns(r, c):
        t = r / RINGS
        center = dome_axis(t)
        ra, rb = dome_radii(t)
        a = 2 * math.pi * c / SEG
        pos = add(center, (math.cos(a) * ra, math.sin(a) * rb, 0.0))
        # surface normal of the elliptical cone/dome: radial part plus the slope of the profile
        dt = 1e-3
        ra2, rb2 = dome_radii(min(1.0, t + dt))
        c2 = dome_axis(min(1.0, t + dt))
        p2 = add(c2, (math.cos(a) * ra2, math.sin(a) * rb2, 0.0))
        along = norm(sub(p2, pos)) if t < 1 else (0.0, 0.0, 1.0)
        around = norm((-math.sin(a) * ra, math.cos(a) * rb, 0.0))
        normal = cross(around, along)
        if dot(normal, (math.cos(a) * rb, math.sin(a) * ra, 0.0)) < 0 and t < 1:
            normal = mul(normal, -1)
        if t >= 1:
            normal = (0.0, 0.0, 1.0)
        return tilt(pos), tilt_dir(normal), (c / SEG * CONE_U_REPEAT, t * 1.6)

    grid(mesh, RINGS, SEG, pns)
    return mesh


def tail_point(t):
    p0 = sub(dome_axis(TAIL_START), BAND_CENTER)
    p1, p2 = TAIL_PATH
    q = tuple((1 - t) ** 2 * p0[i] + 2 * (1 - t) * t * p1[i] + t ** 2 * p2[i] for i in range(3))
    d = tuple(2 * (1 - t) * (p1[i] - p0[i]) + 2 * t * (p2[i] - p1[i]) for i in range(3))
    return add(BAND_CENTER, q), norm(d)


def build_tail():
    mesh = Mesh("tail", MODEL_PATH + "/santahat_blue.tga")
    mesh.pattern = True
    r0 = TAIL_START_FACTOR * min(dome_radii(TAIL_START))
    seg = 16
    # rotation minimizing frames along the path, so the tube does not twist
    frames = []
    _, t0 = tail_point(0.0)
    n = norm(cross(t0, (0.0, 1.0, 0.0))) if abs(t0[1]) < 0.9 else norm(cross(t0, (1.0, 0.0, 0.0)))
    for r in range(RINGS + 1):
        center, tangent = tail_point(r / RINGS)
        n = norm(sub(n, mul(tangent, dot(n, tangent))))
        frames.append((center, n, cross(tangent, n)))

    def pns(r, c):
        t = r / RINGS
        center, n, b = frames[r]
        radius = r0 + (TAIL_TIP_RADIUS - r0) * t ** 0.8
        a = 2 * math.pi * c / seg
        radial = add(mul(n, math.cos(a)), mul(b, math.sin(a)))
        return tilt(add(center, mul(radial, radius))), tilt_dir(radial), (c / seg * 2.0, 1.6 + t * 1.6)

    grid(mesh, RINGS, seg, pns)
    return mesh


def build_band():
    mesh = Mesh("band", MODEL_PATH + "/santahat_white.tga")

    def pns(r, c):
        a = 2 * math.pi * c / (SEG + 4)      # around the head
        b = 2 * math.pi * r / TUBE_SEG       # around the tube
        ring = (BAND_A * math.cos(a), BAND_B * math.sin(a), 0.0)
        out = norm((BAND_B * math.cos(a), BAND_A * math.sin(a), 0.0))  # ellipse normal
        radial = add(mul(out, math.cos(b)), (0.0, 0.0, math.sin(b)))
        pos = add(BAND_CENTER, add(ring, mul(radial, BAND_TUBE)))
        return tilt(pos), tilt_dir(radial), (c / (SEG + 4) * 4.0, r / TUBE_SEG)

    grid(mesh, TUBE_SEG, SEG + 4, pns)
    return mesh


def build_pompom():
    mesh = Mesh("pompom", MODEL_PATH + "/santahat_white.tga")
    center = tail_point(1.0)[0] if TAIL_PATH else dome_axis(1.0)
    rows = 8

    def pns(r, c):
        lat = math.pi * r / rows - math.pi / 2
        lon = 2 * math.pi * c / 12
        d = (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))
        return tilt(add(center, mul(d, POMPOM_RADIUS))), tilt_dir(d), (c / 12, r / rows)

    grid(mesh, rows, 12, pns)
    return mesh


def encode_normal(n):
    x, y, z = n
    polar = math.acos(max(-1.0, min(1.0, z)))
    azimuth = math.atan2(y, x)
    lng = int(round(polar * 256 / (2 * math.pi))) & 255
    lat = int(round(azimuth * 256 / (2 * math.pi))) & 255
    return (lat << 8) | lng


def write_md3(path, frames, model_name):
    """frames: one list of meshes per animation frame, only vertex positions and normals may differ between them"""
    meshes = frames[0]
    frame_data = b""
    for frame in frames:
        allpos = [v[0] for m in frame for v in m.verts]
        mins = tuple(min(p[i] for p in allpos) for i in range(3))
        maxs = tuple(max(p[i] for p in allpos) for i in range(3))
        radius = max(math.sqrt(dot(p, p)) for p in allpos)
        frame_data += struct.pack("<3f3f3ff16s", *mins, *maxs, 0.0, 0.0, 0.0, radius, b"santahat")

    surfaces = b""
    for i, m in enumerate(meshes):
        tris = b"".join(struct.pack("<3i", *t) for t in m.tris)
        shader = struct.pack("<64si", m.texture.encode(), 0)
        st = b"".join(struct.pack("<2f", *v[2]) for v in m.verts)
        xyzn = b"".join(struct.pack("<3hH", *(int(round(c * 64)) for c in v[0]), encode_normal(v[1]))
                        for frame in frames for v in frame[i].verts)
        ofs_shaders = 108
        ofs_tris = ofs_shaders + len(shader)
        ofs_st = ofs_tris + len(tris)
        ofs_xyz = ofs_st + len(st)
        ofs_end = ofs_xyz + len(xyzn)
        header = struct.pack("<4s64s10i", b"IDP3", m.name.encode(), 0, len(frames), 1, len(m.verts), len(m.tris),
                             ofs_tris, ofs_shaders, ofs_st, ofs_xyz, ofs_end)
        surfaces += header + shader + tris + st + xyzn

    ofs_frames = 108
    ofs_surfaces = ofs_frames + len(frame_data)
    ofs_end = ofs_surfaces + len(surfaces)
    header = struct.pack("<4si64s9i", b"IDP3", 15, (MODEL_PATH + "/" + model_name).encode(), 0, len(frames), 0, len(meshes), 0,
                         ofs_frames, ofs_surfaces, ofs_surfaces, ofs_end)
    with open(path, "wb") as f:
        f.write(header + frame_data + surfaces)
    return mins, maxs


def write_tga(path, pixels, size):
    """size x size 24 bit uncompressed TGA, bottom-left origin (2.60b safe, see docs/assets.md).
    pixels: rows from top to bottom of (r, g, b)"""
    data = bytearray()
    for row in reversed(pixels):
        for r, g, b in row:
            data += bytes((b, g, r))
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, size, size, 24, 0)
    with open(path, "wb") as f:
        f.write(header + bytes(data))


def cloth(size, base, noise, seed, stripes=0):
    """fabric: base color with noise and soft vertical stripes"""
    rnd = random.Random(seed)
    pixels = []
    for y in range(size):
        row = []
        for x in range(size):
            n = rnd.uniform(-noise, noise)
            if stripes:
                n += math.sin(x * 2 * math.pi * stripes / size) * noise * 0.4
            row.append(tuple(max(0, min(255, int(c + n))) for c in base))
        pixels.append(row)
    return pixels


def star_polygon(cx, cy, r_outer, r_inner, rotation=-math.pi / 2):
    return [(cx + (r_outer if i % 2 == 0 else r_inner) * math.cos(rotation + i * math.pi / 5),
             cy + (r_outer if i % 2 == 0 else r_inner) * math.sin(rotation + i * math.pi / 5)) for i in range(10)]


def inside(poly, x, y):
    result = False
    j = len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            result = not result
        j = i
    return result


def stars(pixels, size, color, radius, rows=4, cols=2, sub=4):
    """white five-pointed stars in staggered rows like the US flag, tileable, anti-aliased"""
    polys = []
    for r in range(rows):
        for c in range(cols):
            cx = (c + 0.25 + 0.5 * (r % 2)) * size / cols
            cy = (r + 0.5) * size / rows
            for dx in (-size, 0, size):  # wrap around for tiling
                polys.append(star_polygon(cx + dx, cy, radius, radius * 0.4))
    for y in range(size):
        for x in range(size):
            near = [p for p in polys if abs(p[0][0] - x) < radius * 1.2 and abs(p[0][1] + radius - y) < radius * 1.2]
            if not near:
                continue
            hits = sum(1 for sy in range(sub) for sx in range(sub)
                       if any(inside(p, x + (sx + 0.5) / sub, y + (sy + 0.5) / sub) for p in near))
            if hits:
                a = hits / (sub * sub)
                pixels[y][x] = tuple(int(pixels[y][x][i] * (1 - a) + color[i] * a) for i in range(3))
    return pixels


def crosses(pixels, size, rows=4, cols=2, half=11.0, arm=3.2, border=1.6, sub=4):
    """black crosses with a white border (Balkenkreuz) in staggered rows, tileable, anti-aliased"""
    centers = []
    for r in range(rows):
        for c in range(cols):
            cx = (c + 0.25 + 0.5 * (r % 2)) * size / cols
            cy = (r + 0.5) * size / rows
            for dx in (-size, 0, size):  # wrap around for tiling
                centers.append((cx + dx, cy))

    def in_cross(x, y, cx, cy, h, a):
        dx, dy = abs(x - cx), abs(y - cy)
        return (dx <= h and dy <= a) or (dx <= a and dy <= h)

    reach = half + border + 1
    for y in range(size):
        for x in range(size):
            near = [(cx, cy) for cx, cy in centers if abs(cx - x) < reach and abs(cy - y) < reach]
            if not near:
                continue
            white = black = 0
            for sy in range(sub):
                for sx in range(sub):
                    px, py = x + (sx + 0.5) / sub, y + (sy + 0.5) / sub
                    if any(in_cross(px, py, cx, cy, half, arm) for cx, cy in near):
                        black += 1
                    elif any(in_cross(px, py, cx, cy, half + border, arm + border) for cx, cy in near):
                        white += 1
            if white or black:
                n = sub * sub
                base = pixels[y][x]
                pixels[y][x] = tuple(int(base[i] * (n - white - black) / n + 240 * white / n + 12 * black / n) for i in range(3))
    return pixels


def check_tail_start():
    """The tail is an open tube: if its start ring sticks out of the dome, the open end is visible and
    the cap looks cut off (seen in the hud portrait)."""
    _, tangent = tail_point(0.0)
    n = norm(cross(tangent, (0.0, 1.0, 0.0))) if abs(tangent[1]) < 0.9 else norm(cross(tangent, (1.0, 0.0, 0.0)))
    b = cross(tangent, n)
    radius = TAIL_START_FACTOR * min(dome_radii(TAIL_START))
    for i in range(64):
        a = 2 * math.pi * i / 64
        ring = add(tail_point(0.0)[0], mul(add(mul(n, math.cos(a)), mul(b, math.sin(a))), radius))
        x, y, z = sub(ring, BAND_CENTER)
        t = (z - 0.2) / DOME_HEIGHT
        ra, rb = dome_radii(min(1.0, max(0.0, t)))
        if t >= 1 or math.hypot((x - DOME_LEAN * t * t) / ra, y / rb) > 0.97:
            raise SystemExit("tail start sticks out of the dome, lower TAIL_START or TAIL_START_FACTOR")


def build_meshes():
    meshes = [build_dome(), build_band(), build_pompom()]
    if TAIL_PATH:
        check_tail_start()
        meshes.insert(1, build_tail())
    return meshes


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    meshes = build_meshes()
    # allies: blue cap with white stars (US flag), axis: dark red cap with black crosses (axis flag red of the
    # game, crosses instead of the game's eagle emblem, which is stock content); same shape, only the cone texture differs
    for model, cone_texture in (("santahat.md3", "santahat_blue.tga"), ("santahat_axis.md3", "santahat_axis.tga")):
        for mesh in meshes:
            if getattr(mesh, "pattern", False):
                mesh.texture = MODEL_PATH + "/" + cone_texture
        mins, maxs = write_md3(os.path.join(OUT_DIR, model), [meshes], model)
        print("wrote %s (%d surfaces, %d verts, %d tris), bounds %s .. %s" % (
            os.path.join(OUT_DIR, model), len(meshes), sum(len(m.verts) for m in meshes),
            sum(len(m.tris) for m in meshes), tuple(round(c, 1) for c in mins), tuple(round(c, 1) for c in maxs)))
    # "old glory blue" of the US flag, slightly lighter so it reads in the game lighting
    write_tga(os.path.join(OUT_DIR, "santahat_blue.tga"),
              stars(cloth(128, (22, 52, 112), 10, seed=8203, stripes=12), 128, (245, 245, 240), radius=14), 128)
    write_tga(os.path.join(OUT_DIR, "santahat_axis.tga"),
              crosses(cloth(128, (135, 8, 12), 10, seed=8202, stripes=12), 128, half=14.0, arm=4.0, border=1.8), 128)
    write_tga(os.path.join(OUT_DIR, "santahat_white.tga"), cloth(64, (236, 234, 228), 22, seed=8201), 64)


if __name__ == "__main__":
    main()
