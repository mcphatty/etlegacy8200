#!/usr/bin/env python3
# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Generates the present that replaces the dynamite and the candy canes that
# replace the landmine (models and textures in etmain/models/etl8200/, used by
# src/cgame/cg_christmas.c). Own work, no stock assets,
# the marker flags only refer to the team textures in pak0.pk3. The outputs are
# committed, rerun this script after changing it:
#
#   python3 misc/assets/christmas_weapons.py
#
# World space of both stock models: x up (0 = ground), y and z horizontal.

import math
import os
import random

from santa_hat import MODEL_PATH, OUT_DIR, Mesh, add, cross, grid, mul, norm, sub, write_md3, write_tga

PAPER = MODEL_PATH + "/present_paper.tga"
RIBBON = MODEL_PATH + "/present_ribbon.tga"
CLOCK = MODEL_PATH + "/present_clock.tga"
CANDY = MODEL_PATH + "/candy.tga"
FLAG = "models/multiplayer/mine_marker/%s_marker.tga"  # stock texture, not shipped by us

# present, in the space of the stock models/multiplayer/dynamite/dynamite.md3
# (bounds x 0..11.9, y -4.8..5.5, z -12..10.1; clock on top at y 0.2, z -2.3)
BOX_MIN = (0.0, -4.4, -9.5)
BOX_MAX = (8.6, 5.1, 7.5)
LID_HEIGHT = 2.4
LID_OVERHANG = 0.35
RIBBON_WIDTH = 2.2
RIBBON_LIFT = 0.12            # above the paper, must be larger than the md3 precision (1/64)
RIBBON_Z = 2.3                # the ribbon across the box, the bow sits on the crossing
CLOCK_Z = -5.0
CLOCK_RADIUS = 2.9
CLOCK_HEIGHT = 1.1

# (scale, rotation rows, translation) from dynamite.md3 to the other two stock dynamite models, fitted on
# the texture coordinates they share (error < 0.02 units), so the present sits in the hands like the dynamite
TO_3RD = (0.6284, ((0.8816, -0.4333, -0.1871), (-0.4419, -0.8971, -0.0049), (-0.1658, 0.0870, -0.9823)),
          (-2.686, 4.417, 0.019))
TO_VIEW = (0.6672, ((0.8005, -0.2192, 0.5578), (-0.1457, -0.9740, -0.1736), (0.5813, 0.0577, -0.8116)),
           (-2.208, 0.281, -2.199))

# candy canes
CANE_SEG = 12
STRIPE_LENGTH = 5.0           # length of one texture repeat along the cane
MINE_RADIUS = 1.5             # an armed mine is drawn 8 units lower, the hook must stay visible
MARKER_RADIUS = 1.3
FLAG_FRAMES = 20              # fixed by CG_DrawMineMarkerFlag (20 fps loop)
FLAG_X = (9.5, 20.0)
FLAG_Z = (-6.6, 4.2)          # from the free edge to the stem
FLAG_S = (0.39, 0.97)         # part of the flag texture, keeps the M centered and undistorted


def transform(meshes, scale, rot, trans):
    def rotate(p):
        return tuple(sum(rot[i][k] * p[k] for k in range(3)) for i in range(3))

    result = []
    for m in meshes:
        copy = Mesh(m.name, m.texture)
        copy.verts = [(add(mul(rotate(p), scale), trans), rotate(n), st) for p, n, st in m.verts]
        copy.tris = m.tris
        result.append(copy)
    return result


def box(mesh, mins, maxs, repeat):
    """axis aligned box without shared vertices, texture repeats every `repeat` units"""
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side, sign in ((mins, -1.0), (maxs, 1.0)):
            normal = tuple(sign if i == axis else 0.0 for i in range(3))
            corners = []
            for cu, cv in ((mins[u], mins[v]), (maxs[u], mins[v]), (maxs[u], maxs[v]), (mins[u], maxs[v])):
                p = [0.0, 0.0, 0.0]
                p[axis], p[u], p[v] = side[axis], cu, cv
                corners.append(mesh.vert(tuple(p), normal, (cu / repeat, cv / repeat)))
            mesh.quad(*corners)


def two_sided_strip(mesh, rows):
    """rows of (left, right, normal, t), visible from both sides"""
    for sign in (1.0, -1.0):
        idx = [(mesh.vert(a, mul(n, sign), (0.0, t)), mesh.vert(b, mul(n, sign), (1.0, t))) for a, b, n, t in rows]
        for (a, b), (c, d) in zip(idx, idx[1:]):
            mesh.quad(a, b, d, c)


def build_box():
    mesh = Mesh("paper", PAPER)
    lid = BOX_MAX[0] - LID_HEIGHT
    o = LID_OVERHANG
    box(mesh, BOX_MIN, (lid, BOX_MAX[1], BOX_MAX[2]), 8.0)
    box(mesh, (lid, BOX_MIN[1] - o, BOX_MIN[2] - o), (BOX_MAX[0], BOX_MAX[1] + o, BOX_MAX[2] + o), 8.0)
    return mesh


def build_ribbon():
    mesh = Mesh("ribbon", RIBBON)
    lid = BOX_MAX[0] - LID_HEIGHT
    w = RIBBON_WIDTH / 2
    yc = (BOX_MIN[1] + BOX_MAX[1]) / 2
    # one flat band around the box and one around the lid, lengthwise and across
    for x0, x1, o in ((0.0, lid, RIBBON_LIFT), (lid - RIBBON_LIFT, BOX_MAX[0] + RIBBON_LIFT, LID_OVERHANG + RIBBON_LIFT)):
        box(mesh, (x0, yc - w, BOX_MIN[2] - o), (x1, yc + w, BOX_MAX[2] + o), 4.0)
        box(mesh, (x0, BOX_MIN[1] - o, RIBBON_Z - w), (x1, BOX_MAX[1] + o, RIBBON_Z + w), 4.0)

    # bow: loops around the knot, the inner ones steeper, and two tails on the lid
    base = (BOX_MAX[0] + RIBBON_LIFT, yc, RIBBON_Z)
    up = (1.0, 0.0, 0.0)
    loops = [(i * 60.0 + 30.0, 18.0, 4.3) for i in range(6)] + [(i * 120.0, 52.0, 3.4) for i in range(3)]
    for yaw, pitch, length in loops:
        a, b = math.radians(yaw), math.radians(pitch)
        out = (0.0, math.cos(a), math.sin(a))
        side = (0.0, -math.sin(a), math.cos(a))
        direction = add(mul(out, math.cos(b)), mul(up, math.sin(b)))
        lift = add(mul(up, math.cos(b)), mul(out, -math.sin(b)))
        rows = []
        for i in range(13):
            phi = math.pi * 2 * i / 12
            along = length * (1.0 - math.cos(phi)) / 2
            height = 1.0 * -math.sin(phi) * (along / length) ** 0.5
            center = add(add(base, (0.5, 0.0, 0.0)), add(mul(direction, along), mul(lift, height)))
            half = 0.35 + 0.75 * along / length
            normal = norm(add(mul(direction, -math.cos(phi)), mul(lift, -math.sin(phi))))
            rows.append((sub(center, mul(side, half)), add(center, mul(side, half)), normal, i / 3.0))
        two_sided_strip(mesh, rows)
    for yaw in (-25.0, 25.0):
        a = math.radians(yaw)
        out, side = (0.0, math.cos(a), math.sin(a)), (0.0, -math.sin(a), math.cos(a))
        rows = []
        for i in range(5):
            center = add(add(base, (0.15 + 0.35 * abs(math.sin(i * 1.2)), 0.0, 0.0)), mul(out, i * 1.15))
            rows.append((sub(center, mul(side, 0.8)), add(center, mul(side, 0.8)), up, i / 3.0))
        two_sided_strip(mesh, rows)

    def knot(r, c):
        lat, lon = math.pi * r / 6 - math.pi / 2, 2 * math.pi * c / 10
        d = (math.sin(lat), math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon))
        return add(add(base, (0.8, 0.0, 0.0)), mul(d, 1.0)), d, (c / 10, r / 6)

    grid(mesh, 6, 10, knot)
    return mesh


def build_clock():
    mesh = Mesh("clock", CLOCK)
    seg = 20
    yc = (BOX_MIN[1] + BOX_MAX[1]) / 2
    bottom, top = BOX_MAX[0], BOX_MAX[0] + CLOCK_HEIGHT
    center = mesh.vert((top, yc, CLOCK_Z), (1.0, 0.0, 0.0), (0.5, 0.5))
    face, upper, lower = [], [], []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        out = (0.0, math.cos(a), math.sin(a))
        rim = add((top, yc, CLOCK_Z), mul(out, CLOCK_RADIUS))
        # 12 o'clock points away from the bow (-z): upright in the first person view
        st = (0.5 + 0.495 * math.cos(a), 0.5 + 0.495 * math.sin(a))
        edge = (0.5 + 0.485 * math.cos(a), 0.5 + 0.485 * math.sin(a))
        face.append(mesh.vert(rim, (1.0, 0.0, 0.0), st))
        upper.append(mesh.vert(rim, out, st))
        lower.append(mesh.vert((bottom, rim[1], rim[2]), out, edge))
    for i in range(seg):
        mesh.tri(center, face[i], face[i + 1])
        mesh.quad(lower[i], lower[i + 1], upper[i + 1], upper[i])
    return mesh


def build_cane(bottom, bend, top_z, hook_radius, radius, tip):
    """tube in the x/z plane: stem at z = top_z from x = bottom to bend, half circle towards -z, straight tip"""
    mesh = Mesh("cane", CANDY)
    path = [((bottom + (bend - bottom) * i / 6, 0.0, top_z), (1.0, 0.0, 0.0)) for i in range(6)]
    for i in range(13):
        a = math.pi * i / 12
        path.append(((bend + hook_radius * math.sin(a), 0.0, top_z - hook_radius + hook_radius * math.cos(a)),
                     (math.cos(a), 0.0, -math.sin(a))))
    end = (bend - tip, 0.0, top_z - 2 * hook_radius)
    path.append((end, (-1.0, 0.0, 0.0)))
    # rounded tip: (offset along the end direction, radius factor, how far the normal points along the direction)
    rings = [(p, d, radius, 0.0) for p, d in path]
    for i in range(1, 5):
        a = math.pi / 2 * i / 4
        rings.append((add(end, (-radius * math.sin(a), 0.0, 0.0)), (-1.0, 0.0, 0.0), radius * math.cos(a), math.sin(a)))
    dist = [0.0]
    for prev, cur in zip(rings, rings[1:]):
        delta = sub(cur[0], prev[0])
        dist.append(dist[-1] + math.sqrt(sum(d * d for d in delta)))

    def pns(r, c):
        center, direction, size, forward = rings[r]
        a = 2 * math.pi * c / CANE_SEG
        side = cross(direction, (0.0, 1.0, 0.0))
        out = add(mul((0.0, 1.0, 0.0), math.cos(a)), mul(side, math.sin(a)))
        normal = add(mul(out, math.sqrt(1.0 - min(1.0, forward * forward))), mul(direction, forward))
        return add(center, mul(out, size)), normal, (c / CANE_SEG, dist[r] / STRIPE_LENGTH)

    grid(mesh, len(rings) - 1, CANE_SEG, pns)
    return mesh


def build_flag(frame, team):
    """flag on the stem, waves once per loop, the free edge moves most"""
    mesh = Mesh("flag", FLAG % team)
    rows, cols = 2, 10
    phase = 2 * math.pi * frame / FLAG_FRAMES

    def wave(z):
        free = (FLAG_Z[1] - z) / (FLAG_Z[1] - FLAG_Z[0])  # 0 at the stem, 1 at the free edge
        return 0.9 * free * math.sin(2 * math.pi * free - phase)

    for sign in (1.0, -1.0):
        idx = []
        for r in range(rows + 1):
            x = FLAG_X[0] + (FLAG_X[1] - FLAG_X[0]) * r / rows
            row = []
            for c in range(cols + 1):
                z = FLAG_Z[0] + (FLAG_Z[1] - FLAG_Z[0]) * c / cols
                slope = (wave(z + 0.1) - wave(z - 0.1)) / 0.2
                t = c / cols if sign > 0 else 1.0 - c / cols
                row.append(mesh.vert((x, wave(z), z), mul(norm((0.0, 1.0, -slope)), sign),
                                     (FLAG_S[0] + (FLAG_S[1] - FLAG_S[0]) * r / rows, 0.03 + 0.94 * t)))
            idx.append(row)
        for r in range(rows):
            for c in range(cols):
                mesh.quad(idx[r][c], idx[r][c + 1], idx[r + 1][c + 1], idx[r + 1][c])
    return mesh


def paint(size, color_at, sub=3):
    """supersampled image, color_at(x, y) in pixels from the top left"""
    pixels = []
    for y in range(size):
        row = []
        for x in range(size):
            samples = [color_at(x + (i + 0.5) / sub, y + (j + 0.5) / sub) for i in range(sub) for j in range(sub)]
            row.append(tuple(int(sum(s[k] for s in samples) / len(samples)) for k in range(3)))
        pixels.append(row)
    return pixels


def segment_distance(x, y, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - x0 - t * dx, y - y0 - t * dy)


def snowflake(x, y, cx, cy, radius, width):
    x, y = x - cx, y - cy
    if math.hypot(x, y) > radius + width:
        return False
    for i in range(6):
        a = math.pi / 3 * i
        # rotate the arm to the x axis: arm with two side branches
        u, v = x * math.cos(a) + y * math.sin(a), abs(-x * math.sin(a) + y * math.cos(a))
        if segment_distance(u, v, 0.0, 0.0, radius, 0.0) < width or \
           segment_distance(u, v, radius * 0.5, 0.0, radius * 0.78, radius * 0.28) < width:
            return True
    return False


def paper_color(x, y):
    # tileable: centers at (32, 32) and (96, 96), dots between them
    if snowflake(x, y, 32, 32, 23, 2.4) or snowflake(x, y, 96, 96, 23, 2.4):
        return (245, 245, 245)
    if math.hypot(x - 96, y - 32) < 5 or math.hypot(x - 32, y - 96) < 5:
        return (245, 245, 245)
    return (178, 16, 26)


def ribbon_color(x, y):
    edge = min(x, 64 - x)
    if edge < 5:
        return (150, 104, 20)
    return tuple(int(c * (0.92 + 0.08 * math.cos((x - 32) / 32 * math.pi))) for c in (240, 190, 60))


def clock_color(x, y):
    x, y = x - 64, y - 64
    r = math.hypot(x, y)
    if r > 54:
        return (196, 160, 70)
    if r > 50:
        return (60, 46, 20)
    # hands at five to twelve
    for angle, length, width in ((-30.0, 42.0, 2.4), (-2.5, 27.0, 3.6)):
        a = math.radians(angle)
        if segment_distance(x, y, 0.0, 0.0, length * math.sin(a), -length * math.cos(a)) < width:
            return (20, 20, 24)
    if r < 5:
        return (170, 20, 24)
    a = math.degrees(math.atan2(x, -y)) % 30.0
    off = r * math.radians(min(a, 30.0 - a))
    if 38 < r < 47 and off < 2.2:
        return (20, 20, 24)
    return (240, 236, 222)


def candy_color(x, y):
    # diagonal stripes, tile in both directions: a broad red one and a thin red one on white
    d = (x + y) % 64
    if d < 27 or 41 < d < 47:
        return (206, 20, 32)
    return (246, 244, 240)


def write_texture(name, size, color_at, noise, seed):
    rnd = random.Random(seed)
    pixels = [[tuple(max(0, min(255, c + n)) for c in color) for color, n in
               ((color, rnd.randint(-noise, noise)) for color in row)] for row in paint(size, color_at)]
    write_tga(os.path.join(OUT_DIR, name), pixels, size)


def main():
    present = [build_box(), build_ribbon(), build_clock()]
    mine = [build_cane(0.0, 15.0, 3.0, 3.0, MINE_RADIUS, 2.0)]
    marker = build_cane(-6.3, 24.5, 5.5, 4.4, MARKER_RADIUS, 0.6)

    models = {
        "present.md3": [present],
        "present_3rd.md3": [transform(present, *TO_3RD)],
        "present_view.md3": [transform(present, *TO_VIEW)],
        "candy_mine.md3": [mine],
    }
    for team in ("allied", "axis"):
        models["candy_marker_%s.md3" % team] = [[marker, build_flag(f, team)] for f in range(FLAG_FRAMES)]
    for name, frames in models.items():
        mins, maxs = write_md3(os.path.join(OUT_DIR, name), frames, name)
        print("%-24s %2d frames, %4d tris, bounds %s .. %s" % (
            name, len(frames), sum(len(m.tris) for m in frames[0]),
            tuple(round(c, 1) for c in mins), tuple(round(c, 1) for c in maxs)))

    write_texture("present_paper.tga", 128, paper_color, 5, 8210)
    write_texture("present_ribbon.tga", 64, ribbon_color, 5, 8211)
    write_texture("present_clock.tga", 128, clock_color, 0, 8212)
    write_texture("candy.tga", 64, candy_color, 3, 8213)


if __name__ == "__main__":
    main()
