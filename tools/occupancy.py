"""A turret's guns' sweep claimed as its block's cells, for the turret forges (plain Python, run inside Blender too).

The game makes a block's cells from its collision (BlockOccupancyGenerator: each 0.25 m cell a collider touches; shapes named
"occupancy..." count but aren't solid) and refuses to place a block in claimed cells. So a band of occupancy round the turning
axis, as far as the level guns reach and as high as they lie, keeps neighbouring blocks out of their way (the user: turrets'
"barrels can't clip into neighboring blocks").

The game keeps a block's cells as boxes (GeneratedBlockDataHelpers.BuildGroups, grown greedily) and at 128 or more takes a path
in its block octree that crashed removing such a block (the ship turrets' first try, a round slab: hundreds of boxes). So the
band is a few grid-aligned boxes stepping round the circle (their inner corners on it), and the forges check the count.
"""
import math

CELL = 0.25
MAX_GROUPS = 100


def _snap_out(v):
    return math.ceil(v / CELL - 1e-9) * CELL


def _snap_in(v):
    return math.floor(v / CELL + 1e-9) * CELL


def box_shape(name, lo, hi):
    """A box collider: (name, its 8 points, 12 triangles facing out)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    t = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7]
    return name, p, t


def sweep(gun_points, half, k=1.0, steps=10, margin=0.10, root=None):
    """The guns' sweep (gun_points: theirs in block space, level; the turning axis at x = y = 0): (radius, its band's bottom and
    top, the boxes' half widths (x, y)). The circle k times their reach, or with root (how far out their barrels start) halfway
    along the barrels (the user: let the barrels "clip through things half way up the barrel", for easier placing);
    the boxes no narrower than the block (half)."""
    reach = max(math.hypot(x, y) for x, y, z in gun_points)
    r = (k * reach if root is None else (root + reach) / 2) + margin
    z0 = max(0.0, _snap_in(min(z for x, y, z in gun_points) - margin))
    z1 = _snap_out(max(z for x, y, z in gun_points) + margin)
    a = [i * (math.pi / 2) / steps for i in range(steps + 1)]
    boxes = sorted({(max(half, _snap_out(r * math.cos(a[i]))), max(half, _snap_out(r * math.sin(a[i + 1])))) for i in range(steps)})
    return reach, r, z0, z1, boxes


def sweep_shapes(boxes, z0, z1):
    return [box_shape(f"occupancy_Sweep{i + 1}", (-hx, -hy, z0), (hx, hy, z1)) for i, (hx, hy) in enumerate(boxes)]


def cells_of(shapes, eps=1e-4):
    """The cells of the 0.25 m grid the convex shapes reach into (the mount faces, flat, none): as turretbase.collision_cells."""
    cells = set()
    for name, pts, tris in shapes:
        if name.startswith("Mountpoints"):
            continue
        centre = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
        planes = []
        for j in range(0, len(tris), 3):
            a, b, c = pts[tris[j]], pts[tris[j + 1]], pts[tris[j + 2]]
            u = [b[i] - a[i] for i in range(3)]
            w = [c[i] - a[i] for i in range(3)]
            n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            ln = math.sqrt(sum(v * v for v in n))
            if ln < 1e-12:
                continue
            n = [v / ln for v in n]
            d = sum(n[i] * a[i] for i in range(3))
            if sum(n[i] * centre[i] for i in range(3)) > d:
                n, d = [-v for v in n], -d
            planes.append((n, d))
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
        rng = [range(math.floor(lo[i] / CELL + eps), math.ceil(hi[i] / CELL - eps)) for i in range(3)]
        for ix in rng[0]:
            for iy in rng[1]:
                for iz in rng[2]:
                    if (ix, iy, iz) in cells:
                        continue
                    c0 = (ix * CELL, iy * CELL, iz * CELL)
                    corners = [(c0[0] + x * CELL, c0[1] + y * CELL, c0[2] + z * CELL) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
                    if any(all(n[0] * p[0] + n[1] * p[1] + n[2] * p[2] - d >= -eps for p in corners) for n, d in planes):
                        continue
                    cells.add((ix, iy, iz))
    return cells


def groups(cells):
    """How many boxes the game keeps the cells as (GeneratedBlockDataHelpers.BuildGroups: from a cell, grow each way while a
    whole face of cells is there)."""
    left = set(cells)
    count = 0
    for start in sorted(cells):
        if start not in left:
            continue
        left.discard(start)
        lo, hi = list(start), list(start)
        dirs = [(a, d) for a in range(3) for d in (1, -1)]
        while dirs:
            for a, d in list(dirs):
                n = hi[a] + 1 if d > 0 else lo[a] - 1
                b, c = (a + 1) % 3, (a + 2) % 3
                face = []
                for i in range(lo[b], hi[b] + 1):
                    for j in range(lo[c], hi[c] + 1):
                        q = [0, 0, 0]
                        q[a], q[b], q[c] = n, i, j
                        face.append(tuple(q))
                if all(q in left for q in face):
                    left.difference_update(face)
                    if d > 0:
                        hi[a] += 1
                    else:
                        lo[a] -= 1
                else:
                    dirs.remove((a, d))
        count += 1
    return count


def check(cells, what):
    """The cells' box count, or a stop if the game's octree would misbehave."""
    g = groups(cells)
    if g > MAX_GROUPS:
        raise SystemExit(f"forge: {what}'s cells make {g} boxes (the game's octree misbehaves at 128 or more): keep it under {MAX_GROUPS}")
    return g
