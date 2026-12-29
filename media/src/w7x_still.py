"""Draw the W7-X stellarator, its plasma and part of its magnets, on white.

    python media/src/w7x_still.py SHAPES.json OUT.jpg [WIDTH LIGHTS]

SHAPES.json comes from export_w7x.py. Needs numpy, numba and Pillow, and runs on the processor in about a minute.
"""
import json, sys
from concurrent.futures import ThreadPoolExecutor

import numba as nb
import numpy as np
from PIL import Image

THREADS = 3
SS = 2                       # samples per pixel along each side
BARE = 2                     # periods left without magnets, at the front
MAGNET = (0.105, 0.085)      # half the size of a magnet's cross-section, m
PLASMA, STEEL, COPPER = (0.93, 0.27, 0.05), (0.52, 0.55, 0.58), (0.72, 0.42, 0.26)


def rot(p, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([c * p[..., 0] - s * p[..., 1], s * p[..., 0] + c * p[..., 1], p[..., 2]], -1)


def tube(grid):
    """Points on a grid closed both ways -> vertices, smooth normals, triangles."""
    du = np.roll(grid, -1, 0) - np.roll(grid, 1, 0)
    dv = np.roll(grid, -1, 1) - np.roll(grid, 1, 1)
    n = np.cross(du, dv)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    out = grid - grid.mean(1, keepdims=True)
    n *= np.sign(np.sum(n * out))
    a, b = grid.shape[:2]
    i, j = np.meshgrid(np.arange(a), np.arange(b), indexing="ij")
    q = [(i * b + j), ((i + 1) % a * b + j), ((i + 1) % a * b + (j + 1) % b), (i * b + (j + 1) % b)]
    t = np.concatenate([np.stack([q[0], q[1], q[2]], -1).reshape(-1, 3), np.stack([q[0], q[2], q[3]], -1).reshape(-1, 3)])
    return grid.reshape(-1, 3), n.reshape(-1, 3), t


def plasma(d, around=2000, across=220):
    th, ph = np.linspace(0, 2 * np.pi, across, endpoint=False), np.linspace(0, 2 * np.pi, around, endpoint=False)
    f = lambda k, x: np.where(k[:, None] >= 0, np.cos(np.abs(k)[:, None] * x), np.sin(np.abs(k)[:, None] * x))
    v = {}
    for k in "RZ":
        m, n = np.array(d["plasma"][k]["modes"]).T
        v[k] = np.einsum("k,ka,kb->ab", np.array(d["plasma"][k]["values"]), f(n * d["periods"], ph), f(m, th))
    return np.stack([v["R"] * np.cos(ph)[:, None], v["R"] * np.sin(ph)[:, None], v["Z"]], -1)


def lines(d, n=260):
    t = np.arange(n) / n * 2 * np.pi
    c = np.array(d["magnets"])                               # magnet, xyz, sin/cos, order
    k = np.arange(c.shape[-1])[:, None] * t
    return np.einsum("mxk,kt->mtx", c[:, :, 0], np.sin(k)) + np.einsum("mxk,kt->mtx", c[:, :, 1], np.cos(k))


def bar(line, sides=20):
    """A bar with rounded edges along a closed line."""
    tan = np.roll(line, -1, 0) - np.roll(line, 1, 0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    r = line - line.mean(0)
    r -= np.sum(r * tan, 1, keepdims=True) * tan
    r /= np.linalg.norm(r, axis=1, keepdims=True)
    b = np.cross(tan, r)
    a = np.arange(sides) / sides * 2 * np.pi
    c, s = (np.sign(f(a)) * np.abs(f(a)) ** 0.45 for f in (np.cos, np.sin))
    return line[:, None] + MAGNET[0] * c[None, :, None] * r[:, None] + MAGNET[1] * s[None, :, None] * b[:, None]


@nb.njit(nogil=True, fastmath=True)
def raster(x, y, d, tri, w, h, depth, which):
    """Nearest triangle in each pixel. d is larger for nearer points and linear across the picture."""
    for t in range(tri.shape[0]):
        a, b, c = tri[t]
        x0, y0, x1, y1, x2, y2 = x[a], y[a], x[b], y[b], x[c], y[c]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if area == 0:
            continue
        lo, hi = max(0, int(np.ceil(min(x0, x1, x2) - .5))), min(w - 1, int(np.floor(max(x0, x1, x2) - .5)))
        for j in range(max(0, int(np.ceil(min(y0, y1, y2) - .5))), min(h - 1, int(np.floor(max(y0, y1, y2) - .5))) + 1):
            py = j + .5
            for i in range(lo, hi + 1):
                px = i + .5
                u = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / area
                v = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / area
                if u >= 0 and v >= 0 and u + v <= 1:
                    z = u * d[a] + v * d[b] + (1 - u - v) * d[c]
                    if z > depth[j, i]:
                        depth[j, i] = z
                        which[j, i] = t


@nb.njit(nogil=True, fastmath=True)
def lit(p, n, up, side, to, scale, size, depth, weight, light, open_):
    """Add one light to every point that can see it."""
    for k in range(p.shape[0]):
        c = n[k, 0] * to[0] + n[k, 1] * to[1] + n[k, 2] * to[2]
        if c <= 0:
            continue
        x, y, z = p[k, 0] + .025 * n[k, 0], p[k, 1] + .025 * n[k, 1], p[k, 2] + .025 * n[k, 2]
        i = int((x * side[0] + y * side[1] + z * side[2]) * scale + size / 2)
        j = int((x * up[0] + y * up[1] + z * up[2]) * scale + size / 2)
        if 0 <= i < size and 0 <= j < size and depth[j, i] > x * to[0] + y * to[1] + z * to[2] + .02:
            continue
        light[k] += weight * c
        open_[k] += c


def lamps(count):
    """Directions and strengths: a white dome and one large lamp up on the left."""
    k = np.arange(count) + .5
    z, a = k / count, np.pi * (1 + 5 ** .5) * k
    dome = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], -1)
    n = count // 3
    k = np.arange(n) + .5
    r, a = .26 * np.sqrt(k / n), np.pi * (1 + 5 ** .5) * k
    aim = np.array([-.55, -.45, .95]) / np.linalg.norm([-.55, -.45, .95])
    s = np.cross(aim, [0, 0, 1.]); s /= np.linalg.norm(s)
    key = aim + r[:, None] * (np.cos(a)[:, None] * s + np.sin(a)[:, None] * np.cross(s, aim))
    key /= np.linalg.norm(key, axis=1, keepdims=True)
    return np.concatenate([dome, key]), np.concatenate([np.full(count, 1. / count), np.full(n, .55 / n)])


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def main(shapes, out, width=1800, lights=300):
    width, lights = int(width), int(lights)
    d = json.load(open(shapes))
    turn = 2 * np.pi / d["periods"]
    front = -np.pi / 2                                       # the camera looks along +y
    spin = front - BARE * turn / 2                           # the bare periods end up at the front
    parts = [(rot(plasma(d), spin), 0)]
    half = lines(d)
    edge = plasma(d, 600, 60).reshape(-1, 3)
    for flip in (1, -1):                                     # the two files have to agree on which way round the machine goes
        gap = min(np.sqrt(((edge[None] * [1, flip, 1] - m[::6, None]) ** 2).sum(-1).min()) for m in half)
        print(f"smallest gap between plasma and magnets {'as published' if flip == 1 else 'if one were mirrored'}: {gap:.2f} m")
    for p in range(BARE, d["periods"]):
        for i, m in enumerate(half):
            for line in (m, m * [1, -1, -1] @ np.eye(3)):
                a = p * turn if line is m else (p + 1) * turn
                parts.append((rot(bar(line), a + spin), 1 if i < 5 else 2))
    V, N, T, M, at = [], [], [], [], 0
    for grid, kind in parts:
        v, n, t = tube(grid)
        V.append(v); N.append(n); T.append(t + at); M.append(np.full(len(t), kind, np.uint8)); at += len(v)
    V, N, T, M = (np.concatenate(x) for x in (V, N, T, M))
    floor = V[:, 2].min() - .02
    print(f"{len(T):,} triangles, {V[:, 2].max() - floor:.1f} m tall, {np.ptp(V[:, 0]):.1f} m wide")

    # camera
    w, h = width * SS, round(width * 2 / 3) * SS
    tilt, far, target = np.radians(33), 34., np.array([0, -.25, -.15])
    ahead = np.array([0, np.cos(tilt), -np.sin(tilt)]); side = np.array([1., 0, 0]); up = np.cross(side, ahead)
    eye = target - far * ahead
    zoom = w * far / 16.4
    q = V - eye
    z = q @ ahead
    depth, which = np.zeros((h, w)), np.full((h, w), -1, np.int32)
    raster(q @ side / z * zoom + w / 2, h / 2 - q @ up / z * zoom, 1 / z, T, w, h, depth, which)

    # what each pixel sees: a point, its normal and what it's made of
    j, i = np.mgrid[0:h, 0:w]
    ray = ahead + ((i + .5 - w / 2) / zoom)[..., None] * side + ((h / 2 - j - .5) / zoom)[..., None] * up
    ray = ray.reshape(-1, 3); del i, j
    hit = which.ravel() >= 0
    dist = np.where(hit, 1 / np.maximum(depth.ravel(), 1e-9), (floor - eye[2]) / ray[:, 2])
    point = eye + ray * dist[:, None]
    normal = np.tile([0., 0, 1], (len(ray), 1))
    t = T[which.ravel()[hit]]
    a, b, c = V[t[:, 0]], V[t[:, 1]], V[t[:, 2]]
    e1, e2, ep = b - a, c - a, point[hit] - a
    d11, d12, d22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
    p1, p2 = (ep * e1).sum(1), (ep * e2).sum(1)
    det = d11 * d22 - d12 * d12
    v1, v2 = np.clip((d22 * p1 - d12 * p2) / det, 0, 1), np.clip((d11 * p2 - d12 * p1) / det, 0, 1)
    n = N[t[:, 0]] * (1 - v1 - v2)[:, None] + N[t[:, 1]] * v1[:, None] + N[t[:, 2]] * v2[:, None]
    normal[hit] = n / np.linalg.norm(n, axis=1, keepdims=True)
    kind = np.full(len(ray), 3, np.uint8); kind[hit] = M[which.ravel()[hit]]
    point, normal = point.astype(np.float32), normal.astype(np.float32)
    del a, b, c, e1, e2, ep, depth, which

    # light
    to, weight = lamps(lights)
    size, scale = 1500, 1500 / 17.6

    def shine(ks):
        light, open_ = np.zeros(len(ray), np.float32), np.zeros(len(ray), np.float32)
        dep, tid = np.empty((size, size)), np.empty((size, size), np.int32)
        for k in ks:
            s = np.cross([0, 0, 1.], to[k]); s /= np.linalg.norm(s)
            u = np.cross(to[k], s)
            dep[:] = -1e9
            raster(V @ s * scale + size / 2, V @ u * scale + size / 2, V @ to[k], T, size, size, dep, tid)
            lit(point, normal, u, s, to[k], scale, size, dep, weight[k], light, open_)
        return light, open_

    with ThreadPoolExecutor(THREADS) as pool:
        got = list(pool.map(shine, [range(s, len(to), THREADS) for s in range(THREADS)]))
    light, open_ = sum(g[0] for g in got), sum(g[1] for g in got)
    full, full_open = (weight * to[:, 2]).sum(), to[:, 2].sum()
    light /= full; open_ /= full_open

    # colour
    view = -ray / np.linalg.norm(ray, axis=1, keepdims=True)
    nv = np.clip((normal * view).sum(1), 0, 1)
    mirror = 2 * nv[:, None] * normal - view
    under = np.clip(.5 - normal[:, 2] / 2, 0, 1) * (.25 + .75 * np.clip((point[:, 2] - floor) / 2.5, 0, 1)) * .55
    room = .10 + .55 * step(.0, .55, mirror[:, 2]) + 1.1 * step(.55, .95, mirror[:, 2] * .8 - mirror[:, 0] * .45) + .38 * step(.05, .7, -mirror[:, 2])
    room *= np.clip(open_ * 1.25 + under * .5, 0, 1)
    fresnel = (1 - nv) ** 5
    img = np.ones((len(ray), 3), np.float32)
    for k, col in enumerate((PLASMA, STEEL, COPPER)):
        m = kind == k
        base = np.array(col)
        body = base * (light + under)[m, None]
        if k == 0:
            img[m] = body * .86 + base * .10 + (.04 + .5 * fresnel[m, None]) * room[m, None]
        else:
            img[m] = body * .42 + (base * .95 + (1 - base) * fresnel[m, None]) * room[m, None] * .85
    m = kind == 3
    shade = 1 - np.clip(.12 + .88 * light[m], 0, 1) ** .8
    y, x = np.divmod(np.flatnonzero(m), w)
    shade *= step(0, .14 * w, np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)))    # white at the picture's edge
    img[m] = (1 - shade)[:, None]
    img = np.where((kind != 3)[:, None], 1.02 * img / (1 + .18 * img), img)
    img = np.clip(img, 0, 1).reshape(h, w, 3).reshape(h // SS, SS, w // SS, SS, 3).mean((1, 3))
    img = np.where(img <= .0031308, 12.92 * img, 1.055 * np.maximum(img, 1e-9) ** (1 / 2.4) - .055)
    Image.fromarray((img * 255 + .5).astype(np.uint8)).save(out, quality=90, optimize=True, progressive=True)
    print(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
