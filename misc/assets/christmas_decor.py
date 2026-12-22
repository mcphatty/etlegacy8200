#!/usr/bin/env python3
# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Generates the christmas tree for the flag poles, the bauble grenades, the
# snowball (rifle grenades), the gifts thrown by explosions, the lights of the
# supply cabinets and command posts, and the hud icons for present and candy cane
# (models, textures and icons in etmain/models/etl8200/, used by
# src/cgame/cg_christmas.c, shaders in etmain/scripts/etl8200.shader). Own
# work, no stock assets. The outputs are committed, rerun this script after
# changing it:
#
#   python3 misc/assets/christmas_decor.py

import math
import os
import random
import struct

from christmas_weapons import RIBBON, box, snowflake, transform, two_sided_strip, write_texture
from santa_hat import MODEL_PATH, OUT_DIR, Mesh, add, cross, dot, grid, mul, norm, sub, write_md3

TREE = MODEL_PATH + "/tree.tga"
GOLD = MODEL_PATH + "/gold.tga"
SNOW = MODEL_PATH + "/snow.tga"
LIGHTS = ("models/etl8200/lights_a", "models/etl8200/lights_b")  # blinking shaders
BAUBLES = {"allied": "bauble_blue.tga", "axis": "bauble_red.tga", "neutral": "gold.tga"}  # on the trees, by owner
GIFTS = {"green": (24, 120, 48), "blue": (30, 70, 170), "gold": (226, 172, 44)}

# tree around the pole of models/multiplayer/flagpole/flagpole.md3 (z up, pole radius ~1.5 above its base, z 0..150).
# Slim and waist high: players can walk and shoot through it, so it must not hide anybody
TREE_TIERS = ((5.0, 24.0, 15.0), (15.0, 33.0, 12.5), (25.0, 42.0, 9.5), (34.0, 52.0, 6.5))  # bottom z, top z, radius
TREE_POINTS = 11               # branches per tier
POLE_RADIUS = 1.6
POLE_LIGHTS = (50.0, 146.0, 10, 7)  # string of lights above the tree: bottom z, top z, turns, bulbs per turn
STAR_Z = 153.0

# (scale, rotation rows, translation) from the thrown stock grenades to the third person and first person models
PINEAPPLE_3RD = (1.0, ((-0.9593, -0.0010, 0.2825), (0.0010, -1.0, -0.0002), (0.2825, 0.0001, 0.9593)),
                 (1.229, -0.009, -0.076))
PINEAPPLE_VIEW = (1.5167, ((-0.0232, 0.9554, -0.2944), (-0.9766, 0.0414, 0.2113), (0.2140, 0.2924, 0.9320)),
                  (1.095, 1.311, -0.784))
GRENADE_3RD = (1.0, ((0.9755, -0.1312, 0.1768), (0.1234, 0.9909, 0.0544), (-0.1824, -0.0313, 0.9827)),
               (0.462, 0.164, -0.076))
GRENADE_VIEW = (1.4903, ((0.9931, 0.1142, -0.0275), (-0.0947, 0.9169, 0.3877), (0.0695, -0.3824, 0.9214)),
                (1.296, -0.125, 1.508))


def sphere(mesh, center, radius, rows=6, cols=8):
    def pns(r, c):
        lat, lon = math.pi * r / rows - math.pi / 2, 2 * math.pi * c / cols
        d = (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))
        return add(center, mul(d, radius)), d, (c / cols, 1.0 - r / rows)

    grid(mesh, rows, cols, pns)


def tree_radius(z):
    """radius of the tree outline at height z"""
    return max([r * (top - z) / (top - bottom) for bottom, top, r in TREE_TIERS if bottom <= z <= top] or [0.0])


def build_tree():
    mesh = Mesh("branches", TREE)
    seg = TREE_POINTS * 2
    for tier, (bottom, top, radius) in enumerate(TREE_TIERS):
        twist = tier * 0.31
        for side in (1.0, -1.0):   # outside, and the dark underside
            rings = []
            for r, t in enumerate((0.0, 0.5, 1.0)):
                ring = []
                for i in range(seg + 1):
                    a = 2 * math.pi * i / seg + twist
                    tip = i % 2 == 0
                    # the branch tips stick out and hang down, the gaps between them are cut in
                    size = POLE_RADIUS * 0.8 + (radius - POLE_RADIUS) * t * (1.0 if tip else 1.0 - 0.32 * t)
                    z = top + (bottom - top) * t + (0.0 if tip else 2.6 * t * t)
                    out = (math.cos(a), math.sin(a), 0.0)
                    normal = add(mul(out, 0.8), (0.0, 0.0, 0.6)) if side > 0 else add(mul(out, -0.3), (0.0, 0.0, -1.0))
                    v = t * 0.98 if side > 0 else 0.25 * t
                    ring.append(mesh.vert(add(mul(out, size), (0.0, 0.0, z)), normal, (i / seg * 4.0, v)))
                rings.append(ring)
            for r in range(2):
                for i in range(seg):
                    mesh.quad(rings[r][i], rings[r][i + 1], rings[r + 1][i + 1], rings[r + 1][i])
    return mesh


def build_garland():
    mesh = Mesh("garland", GOLD)
    rows = []
    steps = 80
    for i in range(steps + 1):
        t = i / steps
        a = 2 * math.pi * 4.2 * t
        z = 8.5 + 38.0 * t + 0.8 * math.sin(a * 5.0)
        out = (math.cos(a), math.sin(a), 0.0)
        center = add(mul(out, tree_radius(z) * 0.9 + 0.7), (0.0, 0.0, z))
        rows.append((add(center, (0.0, 0.0, -0.45)), add(center, (0.0, 0.0, 0.45)), out, t * 20.0))
    two_sided_strip(mesh, rows)

    # five pointed star on top of the pole, visible from all sides: two crossed thick stars
    for turn in (0.0, math.pi / 2):
        ax, ay = math.cos(turn), math.sin(turn)
        for side in (1.0, -1.0):
            face = (-ay * side, ax * side, 0.0)
            middle = mesh.vert(add((0.0, 0.0, STAR_Z), mul(face, 1.2)), face, (0.5, 0.5))
            ring = []
            for i in range(11):
                a = math.pi / 2 + i * math.pi / 5
                r = 7.0 if i % 2 == 0 else 2.9
                p = (ax * r * math.cos(a), ay * r * math.cos(a), STAR_Z + r * math.sin(a))
                ring.append(mesh.vert(p, face, (0.5 + 0.4 * math.cos(a), 0.5 + 0.4 * math.sin(a))))
            for i in range(10):
                mesh.tri(middle, ring[i], ring[i + 1])
    return mesh


def build_tree_baubles(team):
    mesh = Mesh("baubles", MODEL_PATH + "/" + BAUBLES[team])
    for tier, (bottom, _, radius) in enumerate(TREE_TIERS):
        count = 6 - tier
        for i in range(count):
            # hang from branch tips
            tip = round(i * TREE_POINTS / count)
            a = 2 * math.pi * tip / TREE_POINTS + tier * 0.31
            sphere(mesh, (math.cos(a) * radius * 0.95, math.sin(a) * radius * 0.95, bottom - 1.3), 1.7)
    return mesh


def bulb(mesh, center, color, size):
    """octahedron, colors are the four columns of lights.tga"""
    st = ((color + 0.5) / 4.0, 0.5)
    corners = [add(center, mul(d, size)) for d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0))]
    for i in range(4):
        for z in (1.5, -1.5):
            pts = (corners[i], corners[(i + 1) % 4], add(center, (0.0, 0.0, z * size)))
            normal = norm(sub(mul(add(add(pts[0], pts[1]), pts[2]), 1.0 / 3.0), center))
            mesh.tri(*(mesh.vert(p, normal, st) for p in pts))


def build_tree_lights():
    meshes = [Mesh("lights%d" % i, shader) for i, shader in enumerate(LIGHTS)]
    for i in range(26):
        t = (i + 0.5) / 26
        a = 2 * math.pi * 5.0 * t + 1.0
        z = 7.0 + 41.0 * t
        r = tree_radius(z) * 0.93 + 0.4
        bulb(meshes[i % 2], (math.cos(a) * r, math.sin(a) * r, z), (i // 2) % 4, 0.6)
    return meshes


def build_pole_lights(meshes):
    """winds a string of lights around the pole, the bulbs are added to the two blinking meshes"""
    wire = Mesh("wire", TREE)
    bottom, top, turns, per_turn = POLE_LIGHTS

    def point(t, radius):
        a = 2 * math.pi * turns * t
        return (math.cos(a) * radius, math.sin(a) * radius, bottom + (top - bottom) * t)

    rows = []
    steps = turns * 12
    for i in range(steps + 1):
        p = point(i / steps, POLE_RADIUS + 0.2)
        rows.append((add(p, (0.0, 0.0, -0.25)), add(p, (0.0, 0.0, 0.25)), norm((p[0], p[1], 0.0)), 0.2))
    two_sided_strip(wire, rows)
    count = turns * per_turn
    for i in range(count):
        bulb(meshes[i % 2], point((i + 0.5) / count, POLE_RADIUS + 0.9), (i // 2) % 4, 1.1)
    return [wire] + meshes


def build_cabinet_lights():
    """string of lights on models/mapobjects/supplystands/stand_*.md3 (x -8..8 front/back, y -18..18, z 0..57.6)"""
    wire = Mesh("wire", TREE)
    meshes = [Mesh("lights%d" % i, shader) for i, shader in enumerate(LIGHTS)]
    n = 0
    for x in (CABINET_X, -CABINET_X):
        # up one post, three bows along the top, down the other post
        path = [(x, -CABINET_Y, z) for z in (12.0, 20.0, 28.0, 36.0, 44.0, 52.0)]
        for i in range(13):
            t = i / 12
            path.append((x, -CABINET_Y + 2 * CABINET_Y * t, CABINET_Z - 4.0 * abs(math.sin(3 * math.pi * t))))
        path += [(x, CABINET_Y, z) for z in (52.0, 44.0, 36.0, 28.0, 20.0, 12.0)]
        front = (math.copysign(1.0, x), 0.0, 0.0)
        rows = []
        for i, p in enumerate(path):
            along = norm(sub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)]))
            side = (0.0, -along[2] * 0.18, along[1] * 0.18)
            rows.append((sub(p, side), add(p, side), front, 0.2))
            bulb(meshes[n % 2], add(p, mul(front, 0.4)), (n // 2) % 4, 0.7)
            n += 1
        two_sided_strip(wire, rows)
    return [wire] + meshes


def build_compost_lights():
    """string of lights on models/mapobjects/radios_sd/compost*opened.md3

    Front is -y: box x -28..28, y -12..12.5, z 0..69, the open doors reach from its front corners back to
    x +-44.5, y 11.5. The team signs on the doors (z 45..65) stay free."""
    wire = Mesh("wire", TREE)
    meshes = [Mesh("lights%d" % i, shader) for i, shader in enumerate(LIGHTS)]
    front = (0.0, -1.0, 0.0)
    door = norm((23.5, -16.5, 0.0))     # faces to the front and outwards
    corner, edge = (28.0, -12.6), (44.6, 10.8)

    def bows(a, b, count, steps, sag, normal):
        for i in range(steps):
            t = i / steps
            yield ((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                    COMPOST_Z - sag * abs(math.sin(count * math.pi * t))), normal)

    # right half: down the outer edge of the door; the left half is mirrored
    down = [((edge[0], edge[1], z), door) for z in (COMPOST_Z, 62.0, 55.0, 48.0, 41.0, 34.0, 27.0, 20.0, 13.0, 6.0)]
    right = list(bows(corner, edge, 1, 5, 2.5, door)) + down
    left = [((-p[0], p[1], p[2]), (-n[0], n[1], n[2])) for p, n in reversed(right)]
    path = left[:-1] + list(bows((-corner[0], corner[1]), corner, 4, 20, 5.0, front)) + right

    rows = []
    for i, (p, normal) in enumerate(path):
        along = norm(sub(path[min(i + 1, len(path) - 1)][0], path[max(i - 1, 0)][0]))
        side = mul(norm(cross(along, normal)), 0.2)
        rows.append((sub(p, side), add(p, side), normal, 0.2))
        bulb(meshes[i % 2], add(p, mul(normal, 0.5)), (i // 2) % 4, 0.9)
    two_sided_strip(wire, rows)
    return [wire] + meshes


SNOWBALL_RADIUS = 3.2
# (scale, center) on the rifle muzzles, at the place of the stock grenades (_3rd: seen by others)
SNOWBALL_MUZZLE = {"m7": (1.05, (2.8, 0.6, 0.3)), "gpg40": (1.1, (3.7, 0.0, 0.0)),
                   "m7_3rd": (0.9, (6.6, -0.2, -0.2)), "gpg40_3rd": (1.4, (14.0, 0.0, 0.0))}
SNOWBALL_DENTS = ((1.0, 0.4, 0.3), (-0.6, 0.9, -0.2), (-0.7, -0.5, 0.7), (0.3, -1.0, -0.4), (0.2, 0.3, -1.0))

CABINET_X = 8.6
CABINET_Y = 18.6
CABINET_Z = 58.2
COMPOST_Z = 68.8


def build_bauble(center, radius, texture):
    """z up: ball, gold cap and hanger"""
    ball = Mesh("ball", MODEL_PATH + "/" + texture)
    sphere(ball, center, radius, 10, 14)
    cap = Mesh("cap", GOLD)
    top = radius * 0.94

    def pns(r, c):
        a = 2 * math.pi * c / 10
        out = (math.cos(a), math.sin(a), 0.0)
        size, z, normal = ((0.32, 0.0, out), (0.32, 0.26, out), (0.0, 0.30, (0.0, 0.0, 1.0)))[r]
        return add(center, add(mul(out, size * radius), (0.0, 0.0, top + z * radius))), normal, (c / 10, r / 2)

    grid(cap, 2, 10, pns)
    rows = []
    for i in range(9):
        a = 2 * math.pi * i / 8
        out = (math.sin(a), 0.0, -math.cos(a))
        p = add(center, add((0.0, 0.0, top + 0.48 * radius), mul(out, 0.22 * radius)))
        rows.append((add(p, (0.0, -0.06 * radius, 0.0)), add(p, (0.0, 0.06 * radius, 0.0)), out, i / 8))
    two_sided_strip(cap, rows)
    return [ball, cap]


def snowball_radius(d):
    """hand pressed: round with some soft dents, d = direction"""
    x, y, z = d
    waves = math.sin(3.1 * x + 1.7 * y + 0.4) * math.sin(2.6 * y - 1.9 * z + 1.1) + 0.7 * math.sin(4.3 * z + 2.2 * x + 2.0)
    dents = sum(math.exp(-(1.0 - dot(d, norm(n))) * 14.0) for n in SNOWBALL_DENTS)
    return SNOWBALL_RADIUS * (1.0 + 0.022 * waves - 0.10 * dents)


def build_snowball():
    mesh = Mesh("snowball", SNOW)
    rows, cols = 14, 20

    def surface(lat, lon):
        d = (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))
        return mul(d, snowball_radius(d))

    def pns(r, c):
        lat, lon = math.pi * r / rows - math.pi / 2, 2 * math.pi * (c % cols) / cols
        if r in (0, rows):
            return surface(lat, 0.0), (0.0, 0.0, math.copysign(1.0, lat)), (c / cols, r / rows)
        e = 0.02
        normal = norm(cross(sub(surface(lat, lon + e), surface(lat, lon - e)),
                            sub(surface(lat + e, lon), surface(lat - e, lon))))
        return surface(lat, lon), normal, (c / cols, r / rows)

    grid(mesh, rows, cols, pns)
    return [mesh]


def build_launcher():
    """slim tube with a cup for the snowball, replaces the caged launcher of the M1 Garand (first person)

    The stock one looks like a grenade from behind and hides the snowball. Uses the stock texture by name."""
    mesh = Mesh("launcher", "models/multiplayer/m1_garand/s_grenadelauncher.tga")
    profile = ((0.2, 0.0), (0.2, 0.85), (12.8, 0.85), (14.6, 1.5), (14.6, 1.25), (13.6, 0.0))   # x, radius

    def pns(r, c):
        a = 2 * math.pi * c / 12
        x, radius = profile[r]
        before, after = profile[max(r - 1, 0)], profile[min(r + 1, len(profile) - 1)]
        along = norm((after[0] - before[0], after[1] - before[1], 0.0))
        out = (0.0, math.cos(a), math.sin(a))
        normal = add((-along[1], 0.0, 0.0), mul(out, along[0]))
        return add((x, 0.25, -0.65), mul(out, radius)), normal, (0.24 + 0.7 * x / 15, 0.64 + 0.34 * c / 12)

    grid(mesh, len(profile) - 1, 12, pns)
    return [mesh]


def build_gift(color):
    """small box with ribbon and two loops, centered so that it tumbles nicely"""
    s = 2.6
    paper = Mesh("paper", MODEL_PATH + "/gift_%s.tga" % color)
    box(paper, (-s, -s, -s * 0.85), (s, s, s * 0.85), 2 * s)
    ribbon = Mesh("ribbon", RIBBON)
    o = 0.07
    box(ribbon, (-0.6, -s - o, -s * 0.85 - o), (0.6, s + o, s * 0.85 + o), 4.0)
    box(ribbon, (-s - o, -0.6, -s * 0.85 - o), (s + o, 0.6, s * 0.85 + o), 4.0)
    for sign in (1.0, -1.0):
        rows = []
        for i in range(9):
            phi = 2 * math.pi * i / 8
            along = 1.2 * (1.0 - math.cos(phi))
            center = (sign * along, 0.0, s * 0.85 + 0.2 + 0.45 * along - 0.8 * math.sin(phi) * (along / 2.4))
            rows.append((add(center, (0.0, -0.6, 0.0)), add(center, (0.0, 0.6, 0.0)),
                         norm((-sign * math.cos(phi), 0.0, -math.sin(phi) + 0.01)), i / 4))
        two_sided_strip(ribbon, rows)
    return [paper, ribbon]


# textures, all functions get pixels from the top left
def tree_color(x, y):
    # y 0 = at the pole, 128 = branch tips: needles getting lighter, snow on the tips
    needle = 0.5 + 0.5 * math.sin(x * 2 * math.pi * 16 / 128 + 2.2 * math.sin(y * 0.35))
    t = y / 128
    base = tuple(c * (0.55 + 0.45 * t) * (0.7 + 0.3 * needle) for c in (34, 104, 48))
    snow = max(0.0, min(1.0, (t - 0.80 - 0.10 * math.sin(x * 2 * math.pi * 5 / 128)) * 9.0))
    return tuple(b + (238 - b) * snow for b in base)


def snow_color(x, y):
    """packed snow: white with soft bluish hollows and fine grain, tiles horizontally"""
    u, v = x * 2 * math.pi / 128, y * 2 * math.pi / 128
    soft = math.sin(3 * u + 1.6 * math.sin(2 * v)) * math.sin(4 * v + 1.3 * math.sin(2 * u + 1.0))
    fine = math.sin(11 * u + 2.0 * math.sin(5 * v)) * math.sin(13 * v + 2.0 * math.sin(4 * u))
    shade = max(0.0, min(1.0, 0.30 - 0.45 * soft - 0.18 * fine))
    return tuple(a + (b - a) * shade for a, b in zip((244, 247, 252), (176, 194, 222)))


def gold_color(x, y):
    shine = 0.5 + 0.5 * math.sin((x + y) * 2 * math.pi * 2 / 32)
    return tuple(c * (0.8 + 0.2 * shine) for c in (246, 196, 70))


def bauble_color(base):
    def color(x, y):
        # white band with snowflakes around the equator, a highlight above it
        if abs(y - 64) > 25 and abs(y - 64) < 28:
            return (244, 214, 120)
        for i in range(4):
            if snowflake(x, y, 16 + 32 * i, 64, 11, 1.5):
                return (246, 246, 246)
        light = 1.0 + 0.45 * math.exp(-((y - 30) / 14) ** 2)
        return tuple(min(255, c * light) for c in base)
    return color


def gift_color(base):
    def color(x, y):
        # white dots
        if math.hypot((x % 16) - 8, (y % 16) - 8) < 2.6:
            return (246, 246, 246)
        return base
    return color


def light_color(x, _):
    return ((255, 50, 40), (60, 240, 80), (255, 200, 60), (80, 140, 255))[min(3, int(x / 4))]


def icon_present(x, y):
    """None = transparent, otherwise brightness 0..1; x, y 0..64"""
    for sign in (1.0, -1.0):       # bow
        u, v = (x - 32 - sign * 9) / 9.0, (y - 13 - sign * (x - 32) * -0.25) / 5.5
        r = math.hypot(u, v)
        if r < 1.0:
            return 0.55 if r < 0.5 else 1.0
    if 28 < x < 36 and 10 < y < 18:
        return 0.8
    if 6 < x < 58 and 18 < y < 29:  # lid
        return 0.6 if 28 < x < 36 else 1.0
    if 9 < x < 55 and 29 <= y < 60:
        if y < 31:
            return 0.45
        return 0.6 if 28 < x < 36 or 41 < y < 48 else 0.95
    return None


def icon_candy(x, y):
    # stem and hook, position along the cane for the stripes
    if y > 21 and abs(x - 41) < 6 and y < 60:
        s = y - 21 + (x - 41) * 0.8
    elif y <= 21 and abs(math.hypot(x - 28, y - 21) - 13) < 6:
        a = math.atan2(21 - y, x - 28)
        s = -a * 13 + (math.hypot(x - 28, y - 21) - 13) * 0.8
    elif 21 < y < 28 and abs(x - 15) < 6 or math.hypot(x - 15, y - 28) < 6:
        s = -13 * math.pi - (y - 21) + (15 - x) * 0.8
    else:
        return None
    return 1.0 if s % 12 < 7 else 0.4


def write_icon(name, shape, selected):
    """64x64 with alpha in the style of the stock icons: white with dark outline, selected: dark with white outline"""
    size, sub, border = 64, 4, 1.7
    n = size * sub
    values = [[shape((x + 0.5) / sub, (y + 0.5) / sub) for x in range(n)] for y in range(n)]
    reach = int(border * sub)
    offsets = [(dx, dy) for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)
               if dx * dx + dy * dy <= reach * reach]
    edge = 1.0 if selected else 0.12
    data = bytearray()
    for py in reversed(range(size)):
        for px in range(size):
            total = alpha = 0.0
            for y in range(py * sub, (py + 1) * sub):
                for x in range(px * sub, (px + 1) * sub):
                    v = values[y][x]
                    if v is not None:
                        total += 0.42 * v - 0.1 if selected else v
                        alpha += 1
                    elif any(0 <= x + dx < n and 0 <= y + dy < n and values[y + dy][x + dx] is not None
                             for dx, dy in offsets):
                        total += edge
                        alpha += 1
            c = int(255 * total / alpha) if alpha else int(255 * edge)
            data += bytes((c, c, c, int(255 * alpha / sub ** 2)))
    with open(os.path.join(OUT_DIR, name), "wb") as f:
        f.write(struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, size, size, 32, 8) + bytes(data))


def main():
    models = {
        "snowball.md3": build_snowball(),
        "cabinet_lights.md3": build_cabinet_lights(),
        "compost_lights.md3": build_compost_lights(),
        "launcher_m7.md3": build_launcher(),
    }
    for team in ("neutral", "allied", "axis"):
        models["tree_%s.md3" % team] = [build_tree(), build_garland(), build_tree_baubles(team)] \
            + build_pole_lights(build_tree_lights())
    for rifle, (scale, center) in SNOWBALL_MUZZLE.items():
        models["snowball_%s.md3" % rifle] = transform(build_snowball(), scale, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), center)
    for color in GIFTS:
        models["gift_%s.md3" % color] = build_gift(color)
    # the stick grenade is held at the handle, its bauble sits a bit above the middle
    for team, center, third, view in (("allied", (0.6, -0.15, 0.0), PINEAPPLE_3RD, PINEAPPLE_VIEW),
                                      ("axis", (0.1, -0.2, 1.5), GRENADE_3RD, GRENADE_VIEW)):
        bauble = build_bauble(center, 2.7, "bauble_green.tga")
        models["grenade_%s.md3" % team] = bauble
        models["grenade_%s_3rd.md3" % team] = transform(bauble, *third)
        models["grenade_%s_view.md3" % team] = transform(bauble, *view)
    for name, meshes in models.items():
        mins, maxs = write_md3(os.path.join(OUT_DIR, name), [meshes], name)
        print("%-24s %4d tris, bounds %s .. %s" % (name, sum(len(m.tris) for m in meshes),
                                                   tuple(round(c, 1) for c in mins), tuple(round(c, 1) for c in maxs)))

    write_texture("tree.tga", 128, tree_color, 6, 8230)
    write_texture("gold.tga", 32, gold_color, 4, 8231)
    write_texture("snow.tga", 128, snow_color, 7, 8232)
    write_texture("bauble_blue.tga", 128, bauble_color((30, 74, 176)), 0, 8233)
    write_texture("bauble_red.tga", 128, bauble_color((184, 18, 28)), 0, 8234)
    write_texture("bauble_green.tga", 128, bauble_color((20, 116, 48)), 0, 8237)
    write_texture("lights.tga", 16, light_color, 0, 8235)
    for color, base in GIFTS.items():
        write_texture("gift_%s.tga" % color, 32, gift_color(base), 3, 8236)
    for name, shape in (("icon_present", icon_present), ("icon_candy", icon_candy)):
        write_icon(name + ".tga", shape, False)
        write_icon(name + "_select.tga", shape, True)


if __name__ == "__main__":
    main()
