"""A small two-layer grid router for KiCad boards (pcbnew + numpy only).

Good enough for small boards with a few dozen connections: A* on a 0.1 mm grid,
8 directions, vias between F.Cu and B.Cu, per-net track widths, keepout areas.
Every result must still pass KiCad's own DRC.
"""
import heapq
import math

import numpy as np
import pcbnew

F, B = 0, 1
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)
SQ2 = math.sqrt(2)


class Router:
    def __init__(self, board, origin, size, grid=0.1, clearance=0.2, edge=0.35,
                 via_d=0.6, via_drill=0.3, via_cost=12.0, keepouts=()):
        self.board = board
        self.ox, self.oy = origin
        self.w_mm, self.h_mm = size
        self.g = grid
        self.cl = clearance
        self.edge = edge
        self.via_d, self.via_drill, self.via_cost = via_d, via_drill, via_cost
        self.nx, self.ny = int(round(self.w_mm / grid)), int(round(self.h_mm / grid))
        # raw copper: 0 = free, >0 = net code, -1 = no copper allowed at all (holes, keepouts)
        self.cu = np.zeros((2, self.ny, self.nx), dtype=np.int32)
        self.nosmdvia = np.zeros((self.ny, self.nx), dtype=bool)
        self.plated = np.zeros((self.ny, self.nx), dtype=np.int32)
        self.keep = np.zeros((2, self.ny, self.nx), dtype=bool)
        for (x0, y0, x1, y1, layers) in keepouts:
            for ly in layers:
                self.keep[ly, self._iy(y0):self._iy(y1) + 1, self._ix(x0):self._ix(x1) + 1] = True
        self._pads()
        self.tracks = []    # (net, layer, x1, y1, x2, y2, width)
        self.vias = []      # (net, x, y)

    # --- coordinates ------------------------------------------------------
    def _ix(self, x):
        return int(round(x / self.g))

    def _iy(self, y):
        return int(round(y / self.g))

    def _mm(self, v):
        return pcbnew.ToMM(v)

    # --- rasterising -----------------------------------------------------
    def _disc(self, r):
        n = int(math.ceil(r / self.g))
        yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
        return (xx * xx + yy * yy) * self.g * self.g <= r * r + 1e-9, n

    def _paint_rect(self, arr, x0, y0, x1, y1, val):
        ix0, iy0 = max(self._ix(x0), 0), max(self._iy(y0), 0)
        ix1, iy1 = min(self._ix(x1), self.nx - 1), min(self._iy(y1), self.ny - 1)
        if ix1 >= ix0 and iy1 >= iy0:
            arr[iy0:iy1 + 1, ix0:ix1 + 1] = val

    def _paint_disc(self, arr, x, y, r, val):
        m, n = self._disc(r)
        cx, cy = self._ix(x), self._iy(y)
        for dy in range(-n, n + 1):
            yy = cy + dy
            if 0 <= yy < self.ny:
                row = m[dy + n]
                x0, x1 = max(cx - n, 0), min(cx + n, self.nx - 1)
                seg = row[x0 - (cx - n): x1 - (cx - n) + 1]
                arr[yy, x0:x1 + 1][seg] = val

    def _paint_seg(self, arr, x1, y1, x2, y2, r, val):
        L = math.hypot(x2 - x1, y2 - y1)
        steps = max(int(L / (self.g * 0.5)), 1)
        for i in range(steps + 1):
            t = i / steps
            self._paint_disc(arr, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, val)

    def _pads(self):
        self.pad_cells = {}   # net -> list of (layer, iy, ix) sets per pad
        self.pad_list = []
        for fp in self.board.GetFootprints():
            for p in fp.Pads():
                bb = p.GetBoundingBox()
                x0, y0 = self._mm(bb.GetLeft()) - self.ox, self._mm(bb.GetTop()) - self.oy
                x1, y1 = self._mm(bb.GetRight()) - self.ox, self._mm(bb.GetBottom()) - self.oy
                net = p.GetNetCode()
                attr = p.GetAttribute()
                if attr == pcbnew.PAD_ATTRIB_NPTH:
                    d = self._mm(p.GetDrillSize().x)
                    c = p.GetPosition()
                    for ly in (F, B):
                        self._paint_disc(self.cu[ly], self._mm(c.x) - self.ox, self._mm(c.y) - self.oy, d / 2, -1)
                    continue
                layers = [ly for ly, kl in zip((F, B), LAYERS) if p.IsOnLayer(kl)]
                val = net if net > 0 else -1
                # paint the real pad shape (HitTest), not its bounding box: a box would let a
                # track "connect" in a corner of a round/oval pad that has no copper
                ix0, iy0 = max(self._ix(x0), 0), max(self._iy(y0), 0)
                ix1, iy1 = min(self._ix(x1), self.nx - 1), min(self._iy(y1), self.ny - 1)
                shape = np.zeros((iy1 - iy0 + 1, ix1 - ix0 + 1), dtype=bool)
                for iy in range(iy0, iy1 + 1):
                    for ix in range(ix0, ix1 + 1):
                        pt = pcbnew.VECTOR2I(pcbnew.FromMM(self.ox + ix * self.g), pcbnew.FromMM(self.oy + iy * self.g))
                        shape[iy - iy0, ix - ix0] = p.HitTest(pt)
                for ly in layers:
                    self.cu[ly, iy0:iy1 + 1, ix0:ix1 + 1][shape] = val
                if attr == pcbnew.PAD_ATTRIB_PTH and net > 0:
                    self.plated[iy0:iy1 + 1, ix0:ix1 + 1][shape] = net
                if attr == pcbnew.PAD_ATTRIB_SMD:
                    self._paint_rect(self.nosmdvia, x0 - 0.15, y0 - 0.15, x1 + 0.15, y1 + 0.15, True)
                if net > 0:
                    c = p.GetPosition()
                    self.pad_list.append((net, layers, self._mm(c.x) - self.ox, self._mm(c.y) - self.oy,
                                          (x0, y0, x1, y1), fp.GetReference() + "." + p.GetNumber()))

    # --- masks -------------------------------------------------------------
    def _dilate(self, mask, r):
        m, n = self._disc(r)
        out = np.zeros_like(mask)
        H, W = mask.shape
        for dy in range(-n, n + 1):
            for dx in range(-n, n + 1):
                if not m[dy + n, dx + n]:
                    continue
                ys0, ys1 = max(0, -dy), min(H, H - dy)
                xs0, xs1 = max(0, -dx), min(W, W - dx)
                out[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] |= mask[ys0:ys1, xs0:xs1]
        return out

    def _free(self, net, w):
        """Cells where a track centre of width w for net may go, per layer; and where a via may go."""
        free = []
        e = int(math.ceil((self.edge + w / 2) / self.g))
        for ly in (F, B):
            foreign = (self.cu[ly] != 0) & (self.cu[ly] != net)
            blocked = self._dilate(foreign, self.cl + w / 2 + self.g / 2) | self.keep[ly]
            blocked[:e, :] = blocked[-e:, :] = True
            blocked[:, :e] = blocked[:, -e:] = True
            free.append(~blocked)
        r = self.via_d / 2
        fv = ((self.cu[F] != 0) & (self.cu[F] != net)) | ((self.cu[B] != 0) & (self.cu[B] != net))
        vblock = self._dilate(fv, self.cl + r + self.g / 2) | self._dilate(self.nosmdvia, r) | self.keep[F] | self.keep[B]
        ev = int(math.ceil((self.edge + r) / self.g))
        vblock[:ev, :] = vblock[-ev:, :] = True
        vblock[:, :ev] = vblock[:, -ev:] = True
        return free, ~vblock

    # --- hand-routed copper -------------------------------------------------
    def add_via(self, net, x, y):
        self.vias.append((net, x, y))
        self._paint_disc(self.cu[F], x, y, self.via_d / 2, net)
        self._paint_disc(self.cu[B], x, y, self.via_d / 2, net)
        self._paint_disc(self.plated, x, y, self.via_d / 2, net)

    def add_track(self, net, layer, pts, w):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.tracks.append((net, layer, x1, y1, x2, y2, w))
            self._paint_seg(self.cu[layer], x1, y1, x2, y2, w / 2, net)

    def _components(self, net):
        own = [(self.cu[ly] == net) for ly in (F, B)]
        cells = set()
        for ly in (F, B):
            ys, xs = np.nonzero(own[ly])
            cells.update(zip([ly] * len(ys), ys.tolist(), xs.tolist()))
        comp, cid = {}, 0
        for c in cells:
            if c in comp:
                continue
            stack = [c]
            comp[c] = cid
            while stack:
                ly, iy, ix = stack.pop()
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        n = (ly, iy + dy, ix + dx)
                        if n in cells and n not in comp:
                            comp[n] = cid
                            stack.append(n)
                if self.plated[iy, ix] == net:
                    n = (1 - ly, iy, ix)
                    if n in cells and n not in comp:
                        comp[n] = cid
                        stack.append(n)
            cid += 1
        return comp

    # --- routing -----------------------------------------------------------
    def _cells_of_pad(self, pad, free):
        net, layers, x, y, (x0, y0, x1, y1), _ = pad
        cells = []
        for ly in layers:
            for iy in range(max(self._iy(y0), 0), min(self._iy(y1), self.ny - 1) + 1):
                for ix in range(max(self._ix(x0), 0), min(self._ix(x1), self.nx - 1) + 1):
                    if free[ly][iy, ix] and self.cu[ly][iy, ix] == net:
                        cells.append((ly, iy, ix))
        if not cells:   # pad centre even if the inflated edge blocks it
            for ly in layers:
                cells.append((ly, self._iy(y), self._ix(x)))
        return cells

    def route_net(self, net, w, order_hint=None):
        pads = [p for p in self.pad_list if p[0] == net]
        if len(pads) < 2:
            return True
        free, vfree = self._free(net, w)
        own = [(self.cu[ly] == net) for ly in (F, B)]
        free = [free[ly] | own[ly] for ly in (F, B)]
        comp = self._components(net)
        groups = {}
        for p in pads:
            ly = p[1][0]
            cid = comp.get((ly, self._iy(p[3]), self._ix(p[2])))
            groups.setdefault(cid if cid is not None else ("pad", p[5]), []).append(p)
        cells_of = {}
        for c, cid in comp.items():
            cells_of.setdefault(cid, set()).add(c)
        keys = list(groups)
        def gcells(k):
            if isinstance(k, tuple):
                return set(self._cells_of_pad(groups[k][0], free))
            return set(cells_of[k])
        tree = gcells(keys[0])
        todo = keys[1:]
        ok = True
        while todo:
            tx = np.array([[c[2], c[1]] for c in tree]) * self.g
            best = min(todo, key=lambda k: min(np.min(np.hypot(tx[:, 0] - p[2], tx[:, 1] - p[3])) for p in groups[k]))
            todo.remove(best)
            src = list(gcells(best))
            path = self._astar(src, tree, free, vfree)
            if path is None:
                print(f"  ! could not route {groups[best][0][5]} (net {self.board.FindNet(net).GetNetname()})")
                ok = False
                continue
            self._commit(net, w, path)
            tree |= set(path) | set(src)
        return ok

    def _astar(self, src, targets, free, vfree):
        tset = set(targets)
        tpts = np.array([[c[2], c[1]] for c in targets], dtype=float)
        # heuristic towards the nearest of a sample of target cells
        samp = tpts[:: max(1, len(tpts) // 200)]

        def h(iy, ix):
            return float(np.min(np.maximum(np.abs(samp[:, 0] - ix), np.abs(samp[:, 1] - iy))))

        openq, g, came = [], {}, {}
        for c in src:
            g[c] = 0.0
            heapq.heappush(openq, (h(c[1], c[2]), 0.0, c))
            came[c] = None
        nx, ny = self.nx, self.ny
        moves = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                 (-1, -1, SQ2), (1, -1, SQ2), (-1, 1, SQ2), (1, 1, SQ2)]
        n_exp = 0
        while openq:
            f, gc, c = heapq.heappop(openq)
            if gc > g.get(c, 1e18):
                continue
            if c in tset:
                path = []
                while c is not None:
                    path.append(c)
                    c = came[c]
                return path[::-1]
            n_exp += 1
            if n_exp > 900000:
                return None
            ly, iy, ix = c
            prev = came[c]
            for dx, dy, cost in moves:
                jx, jy = ix + dx, iy + dy
                if not (0 <= jx < nx and 0 <= jy < ny) or not free[ly][jy, jx]:
                    continue
                if dx and dy and not (free[ly][iy, jx] and free[ly][jy, ix]):
                    continue
                step = cost
                if prev is not None and prev[0] == ly and (iy - prev[1], ix - prev[2]) != (dy, dx):
                    step += 0.3      # bend penalty -> straighter tracks
                n = (ly, jy, jx)
                ng = gc + step
                if ng < g.get(n, 1e18):
                    g[n] = ng
                    came[n] = c
                    heapq.heappush(openq, (ng + h(jy, jx), ng, n))
            if vfree[iy, ix]:
                n = (1 - ly, iy, ix)
                if free[1 - ly][iy, ix]:
                    ng = gc + self.via_cost
                    if ng < g.get(n, 1e18):
                        g[n] = ng
                        came[n] = c
                        heapq.heappush(openq, (ng + h(iy, ix), ng, n))
        return None

    def _commit(self, net, w, path):
        # split into runs per layer, simplify collinear points
        runs, cur = [], [path[0]]
        for c in path[1:]:
            if c[0] != cur[-1][0]:
                runs.append(cur)
                x, y = c[2] * self.g, c[1] * self.g
                self.add_via(net, x, y)
                cur = [c]
            else:
                cur.append(c)
        runs.append(cur)
        for run in runs:
            pts = [run[0]]
            for a, b in zip(run[1:], run[2:]):
                p = pts[-1]
                if (a[1] - p[1]) * (b[2] - a[2]) != (b[1] - a[1]) * (a[2] - p[2]):
                    pts.append(a)
            if len(run) > 1:
                pts.append(run[-1])
            ly = run[0][0]
            for a, b in zip(pts, pts[1:]):
                x1, y1, x2, y2 = a[2] * self.g, a[1] * self.g, b[2] * self.g, b[1] * self.g
                self.tracks.append((net, ly, x1, y1, x2, y2, w))
                self._paint_seg(self.cu[ly], x1, y1, x2, y2, w / 2, net)

    # --- output ------------------------------------------------------------
    def apply(self):
        for net, ly, x1, y1, x2, y2, w in self.tracks:
            if (x1, y1) == (x2, y2):
                continue
            t = pcbnew.PCB_TRACK(self.board)
            t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(self.ox + x1), pcbnew.FromMM(self.oy + y1)))
            t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(self.ox + x2), pcbnew.FromMM(self.oy + y2)))
            t.SetWidth(pcbnew.FromMM(w))
            t.SetLayer(LAYERS[ly])
            t.SetNetCode(net)
            self.board.Add(t)
        for net, x, y in self.vias:
            v = pcbnew.PCB_VIA(self.board)
            v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(self.ox + x), pcbnew.FromMM(self.oy + y)))
            v.SetWidth(pcbnew.FromMM(self.via_d))
            v.SetDrill(pcbnew.FromMM(self.via_drill))
            v.SetNetCode(net)
            self.board.Add(v)
