"""Enclosure for the MITTZON AtomS3 carrier board: a base and a snap-on lid.

  pip install manifold3d numpy matplotlib
  python hardware/enclosure/make_enclosure.py

Writes base.stl, lid.stl and preview PNGs next to this file. All sizes in mm.
Cavity coordinates: x along the board width, y along its length (y = 0 is the
terminal end, y max is the AtomS3 USB-C / Grove end), z up from the bottom.
"""
import os
import struct

import numpy as np
from manifold3d import Manifold

HERE = os.path.dirname(os.path.abspath(__file__))

# --- board (from hardware/make_board.py and the KiCad 3D models) ------------
PCB_W, PCB_L, PCB_T = 28.0, 37.5, 1.6
GAP = 0.4                       # PCB to wall, each side
HOLES = [(2.6, 2.6), (25.4, 2.6)]          # M2 holes, board coordinates
ATOM = (2.0, 12.0, 24.0)                    # AtomS3 x, y, size on the board
TERM_X = (6.46, 21.54)                      # terminal body, board x
TERM_H = 9.2                                # terminal height above the PCB
HEADER_H = 2.5                              # pin header plastic
ATOM_H = 9.5                                # AtomS3 Lite thickness

# --- enclosure ---------------------------------------------------------------
WALL, FLOOR, LID_T = 1.6, 1.6, 1.6
STANDOFF = 4.0                  # room for the through-hole pins under the board
IN_W, IN_L = PCB_W + 2 * GAP, PCB_L + 2 * GAP
Z_PCB = FLOOR + STANDOFF                        # PCB bottom
Z_TERM_TOP = Z_PCB + PCB_T + TERM_H             # 16.4
Z_LID = Z_TERM_TOP + 0.6                        # lid underside
TOP = Z_LID + LID_T                             # wall top = lid top
Z_ATOM = Z_PCB + PCB_T + HEADER_H               # AtomS3 bottom (pins fully in)
FIT = 0.15                                      # lid to wall clearance


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(x, y, z0, z1, r, n=48):
    return Manifold.cylinder(z1 - z0, r, r, n).translate([x, y, z0])


def bx(x):  # board -> cavity coordinates
    return x + GAP


# Base ------------------------------------------------------------------------
base = box(-WALL, -WALL, 0, IN_W + WALL, IN_L + WALL, TOP) - box(0, 0, FLOOR, IN_W, IN_L, TOP + 1)

# standoffs with M2 self-tapping holes at the terminal end
for hx, hy in HOLES:
    base += cyl(bx(hx), bx(hy), FLOOR - 0.01, Z_PCB, 2.3)
    base -= cyl(bx(hx), bx(hy), FLOOR + 0.6, Z_PCB + 1, 0.85)
# rests at the AtomS3 end (no screws there)
for rx in (0, IN_W - 3.0):
    base += box(rx, IN_L - 3.0, FLOOR - 0.01, rx + 3.0, IN_L, Z_PCB)

# lid ledges along the long walls
for x0 in (0, IN_W - 0.8):
    base += box(x0, 1.0, Z_LID - 1.0, x0 + 0.8, IN_L - 1.0, Z_LID)

# snap grooves in the long walls (match the lid ridges)
Z_SNAP = Z_LID + LID_T / 2
for x in (0, IN_W):
    base -= Manifold.cylinder(26, 0.45, 0.45, 24).rotate([-90, 0, 0]).translate([x, 6, Z_SNAP])

# cable slot to the terminal (terminal end wall)
base -= box(bx(TERM_X[0]) + 0.9, -WALL - 1, Z_PCB + PCB_T + 0.4, bx(TERM_X[1]) - 0.9, 0.5, Z_PCB + PCB_T + 6.8)
# USB-C / Grove opening (AtomS3 end wall), open to the top
ax = bx(ATOM[0]) + ATOM[2] / 2
base -= box(ax - 7.0, IN_L - 0.5, Z_ATOM + 0.8, ax + 7.0, IN_L + WALL + 1, TOP + 1)

# mounting ears on the long sides (3 mm wood screws), centred on the length
EAR_T = 2.5
for side in (-1, 1):
    x0 = -WALL - 8.0 if side < 0 else IN_W + WALL
    ear = box(x0, IN_L / 2 - 6, 0, x0 + 8.0, IN_L / 2 + 6, EAR_T)
    hx = x0 + 4.0
    ear -= cyl(hx, IN_L / 2, -1, EAR_T + 1, 1.75)
    ear -= Manifold.cylinder(1.5, 1.75, 3.4, 48).translate([hx, IN_L / 2, EAR_T - 1.5])   # countersink
    base += ear

# zip-tie tab for the cable at the terminal end
tab = box(bx(TERM_X[0]), -WALL - 9.0, 0, bx(TERM_X[1]), -WALL + 0.01, 2.0)
for tx in (bx(TERM_X[0]) + 3.0, bx(TERM_X[1]) - 3.0):
    tab -= box(tx - 0.9, -WALL - 6.5, -1, tx + 0.9, -WALL - 2.5, 3)
base += tab

# Lid -------------------------------------------------------------------------
lid = box(FIT, FIT, Z_LID, IN_W - FIT, IN_L - FIT, TOP)
# window for the AtomS3 (face stays visible, the whole face is its button)
a0x, a0y = bx(ATOM[0]) - 0.5, bx(ATOM[1]) - 0.5
lid -= box(a0x, a0y, Z_LID - 1, a0x + ATOM[2] + 1.0, a0y + ATOM[2] + 1.0, TOP + 1)
lid -= box(ax - 7.0, IN_L - 3.0, Z_LID - 1, ax + 7.0, IN_L + 1, TOP + 1)
# snap ridges on the long edges
for x in (FIT, IN_W - FIT):
    lid += Manifold.cylinder(24, 0.35, 0.35, 24).rotate([-90, 0, 0]).translate([x, 7, Z_SNAP])
# 'MITTZON' is not embossed: keep the lid simple to print; label it if you like.


# Output ------------------------------------------------------------------------
def write_stl(m, path):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    t = np.asarray(mesh.tri_verts)
    with open(path, "wb") as f:
        f.write(b"MITTZON AtomS3 enclosure".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        for a, b, c in t:
            p0, p1, p2 = v[a], v[b], v[c]
            n = np.cross(p1 - p0, p2 - p0)
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *p0, *p1, *p2, 0))
    return len(t)


# print orientation: base as is, lid upside down on its top face
lid_print = lid.rotate([180, 0, 0]).translate([0, IN_L, TOP])
for name, m in (("base", base), ("lid", lid_print)):
    assert m.status().name == "NoError", m.status()
    n = write_stl(m, os.path.join(HERE, f"{name}.stl"))
    bb = m.bounding_box()
    print(f"{name}.stl  {n} triangles  bbox {[round(x, 2) for x in bb]}  volume {m.volume() / 1000:.1f} cm3")

print(f"outer {IN_W + 2 * WALL:.1f} x {IN_L + 2 * WALL:.1f} x {TOP:.1f} mm (without ears / tab)")
print(f"PCB bottom z={Z_PCB}, terminal top z={Z_TERM_TOP:.1f}, lid {Z_LID:.1f}-{TOP:.1f}, "
      f"AtomS3 {Z_ATOM:.1f}-{Z_ATOM + ATOM_H:.1f} (sticks out {Z_ATOM + ATOM_H - TOP:.1f} mm)")


# Preview ---------------------------------------------------------------------
def preview(parts, path, elev=28, azim=-58, size=900):
    """Tiny orthographic z-buffer renderer (numpy only) -> PNG via matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    e, a = np.radians(elev), np.radians(azim)
    cam = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])   # towards viewer
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.cross(cam, right)
    light = cam * 0.6 + up * 0.5 + right * 0.3
    light /= np.linalg.norm(light)
    tris_all, cols_all = [], []
    for m, color in parts:
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3]
        tris = v[np.asarray(mesh.tri_verts)]
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        shade = 0.35 + 0.65 * np.abs(n @ light)
        cols_all.append(np.clip(np.array(matplotlib.colors.to_rgb(color))[None] * shade[:, None], 0, 1))
        tris_all.append(tris)
    tris, cols = np.vstack(tris_all), np.vstack(cols_all)
    P = np.stack([tris @ right, tris @ up, tris @ cam], -1)      # screen x, y, depth
    mn, mx = P[..., :2].reshape(-1, 2).min(0), P[..., :2].reshape(-1, 2).max(0)
    scale = (size * 0.9) / (mx - mn).max()
    P[..., :2] = (P[..., :2] - (mn + mx) / 2) * scale + size / 2
    P[..., 1] = size - P[..., 1]
    img = np.ones((size, size, 3))
    zbuf = np.full((size, size), -np.inf)
    for (p0, p1, p2), c in zip(P, cols):
        x0, x1 = int(max(min(p0[0], p1[0], p2[0]), 0)), int(min(max(p0[0], p1[0], p2[0]) + 1, size))
        y0, y1 = int(max(min(p0[1], p1[1], p2[1]), 0)), int(min(max(p0[1], p1[1], p2[1]) + 1, size))
        if x1 <= x0 or y1 <= y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        d = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
        if abs(d) < 1e-9:
            continue
        w0 = ((p1[1] - p2[1]) * (xs - p2[0]) + (p2[0] - p1[0]) * (ys - p2[1])) / d
        w1 = ((p2[1] - p0[1]) * (xs - p2[0]) + (p0[0] - p2[0]) * (ys - p2[1])) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        z = w0 * p0[2] + w1 * p1[2] + w2 * p2[2]
        sub = zbuf[y0:y1, x0:x1]
        upd = inside & (z > sub)
        sub[upd] = z[upd]
        img[y0:y1, x0:x1][upd] = c
    plt.imsave(path, img)


pcb = box(GAP, GAP, Z_PCB, GAP + PCB_W, GAP + PCB_L, Z_PCB + PCB_T)
term = box(bx(TERM_X[0]), bx(0.46), Z_PCB + PCB_T, bx(TERM_X[1]), bx(9.15), Z_TERM_TOP)
atom = box(bx(ATOM[0]), bx(ATOM[1]), Z_ATOM, bx(ATOM[0]) + ATOM[2], bx(ATOM[1]) + ATOM[2], Z_ATOM + ATOM_H)
preview([(base, "#9aa0a8"), (pcb, "#2e7d32"), (term, "#43c06b"), (atom, "#e8e8e8"),
         (lid.translate([0, 0, 16]), "#5c6bc0")], os.path.join(HERE, "preview-exploded.png"))
preview([(base, "#9aa0a8"), (lid, "#5c6bc0"), (atom, "#e8e8e8"), (pcb, "#2e7d32"), (term, "#43c06b")],
        os.path.join(HERE, "preview-closed.png"), elev=30, azim=-120)
preview([(base, "#9aa0a8"), (lid, "#5c6bc0"), (atom, "#e8e8e8"), (pcb, "#2e7d32"), (term, "#43c06b")],
        os.path.join(HERE, "preview-terminal-end.png"), elev=20, azim=-75)
print("previews written")
