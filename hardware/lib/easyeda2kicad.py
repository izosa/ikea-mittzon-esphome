"""Convert JLCPCB/LCSC EasyEDA footprints into KiCad footprints (pads, holes, silkscreen).

Using the very footprint JLCPCB places from keeps origins and rotations identical,
so the CPL file needs no rotation corrections.

  python easyeda2kicad.py C2934560 C2765186 ...    # fetch JSON into easyeda/ and write jlc.pretty/
The JSON files are cached in easyeda/ so the board can be regenerated offline.
"""
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "easyeda")
PRETTY = os.path.join(HERE, "jlc.pretty")
U = 0.254  # EasyEDA unit (10 mil) in mm


def fetch(lcsc):
    path = os.path.join(CACHE, f"{lcsc}.json")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        url = f"https://easyeda.com/api/products/{lcsc}/components?version=6.4.19.5"
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
        if not data.get("success"):
            raise RuntimeError(f"{lcsc}: {data}")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
    with open(path, encoding="utf-8") as f:
        return json.load(f)["result"]


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") or "0"


def convert(lcsc):
    res = fetch(lcsc)
    pk = res["packageDetail"]
    name = f"{lcsc}_{pk['title']}".replace("/", "_").replace(" ", "_").replace("(", "").replace(")", "")
    head = pk["dataStr"]["head"]
    ox, oy = float(head["x"]), float(head["y"])

    def mm(x, y):
        return (float(x) - ox) * U, (float(y) - oy) * U

    pads, lines, xs, ys = [], [], [], []
    smd = True
    for s in pk["dataStr"]["shape"]:
        p = s.split("~")
        if p[0] == "PAD":
            shape, x, y, w, h, layer, num = p[1], p[2], p[3], float(p[4]) * U, float(p[5]) * U, p[6], p[8]
            hole_r = float(p[9] or 0) * U
            rot = float(p[11] or 0)
            hole_len = float(p[13] or 0) * U if len(p) > 13 else 0
            px, py = mm(x, y)
            xs += [px - w / 2, px + w / 2]
            ys += [py - h / 2, py + h / 2]
            if layer == "11":
                smd = False
                if hole_len > 2 * hole_r + 1e-3:
                    # slot along the pad's long axis
                    dx, dy = (2 * hole_r, hole_len) if h >= w else (hole_len, 2 * hole_r)
                    drill = f"(drill oval {f(dx)} {f(dy)})"
                else:
                    drill = f"(drill {f(2 * hole_r)})"
                kshape = {"RECT": "rect", "OVAL": "oval", "ELLIPSE": "circle"}.get(shape, "roundrect")
                if kshape == "circle" and abs(w - h) > 1e-3:
                    kshape = "oval"
                pads.append(f'  (pad "{num}" thru_hole {kshape} (at {f(px)} {f(py)} {f(-rot)}) (size {f(w)} {f(h)}) '
                            f'{drill} (layers "*.Cu" "*.Mask"))')
            elif layer in ("1", "2"):
                side = "F" if layer == "1" else "B"
                if shape == "POLYGON":
                    raise NotImplementedError(f"{lcsc}: polygon pad {num}")
                kshape = {"RECT": "rect", "OVAL": "oval", "ELLIPSE": "circle"}.get(shape, "rect")
                pads.append(f'  (pad "{num}" smd {kshape} (at {f(px)} {f(py)} {f(-rot)}) (size {f(w)} {f(h)}) '
                            f'(layers "{side}.Cu" "{side}.Paste" "{side}.Mask"))')
        elif p[0] == "HOLE":
            px, py = mm(p[1], p[2])
            d = 2 * float(p[3]) * U
            pads.append(f'  (pad "" np_thru_hole circle (at {f(px)} {f(py)}) (size {f(d)} {f(d)}) (drill {f(d)}) '
                        f'(layers "*.Cu" "*.Mask"))')
            xs += [px - d / 2, px + d / 2]
            ys += [py - d / 2, py + d / 2]
        elif p[0] == "TRACK" and p[2] == "3":
            pts = [float(v) for v in p[4].split()]
            xy = [mm(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)]
            for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
                lines.append(f'  (fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
                             f'(stroke (width 0.12) (type solid)) (layer "F.SilkS"))')
                xs += [x1, x2]
                ys += [y1, y2]
    m = 0.25
    x0, x1, y0, y1 = min(xs) - m, max(xs) + m, min(ys) - m, max(ys) + m
    crt = (f'  (fp_rect (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) '
           f'(stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))')
    attr = "smd" if smd else "through_hole"
    text = "\n".join([
        f'(footprint "{name}"',
        f'  (version 20240108) (generator "easyeda2kicad-mittzon")',
        '  (layer "F.Cu")',
        f'  (descr "LCSC {lcsc} {res["title"]}, converted from the JLCPCB EasyEDA library")',
        f'  (attr {attr})',
        f'  (property "Reference" "REF**" (at 0 {f(y0 - 1)} 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.15))))',
        f'  (property "Value" "{name}" (at 0 {f(y1 + 1)} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        *lines, crt, *pads, ")", ""])
    os.makedirs(PRETTY, exist_ok=True)
    with open(os.path.join(PRETTY, name + ".kicad_mod"), "w", encoding="utf-8") as fh:
        fh.write(text)
    return name


if __name__ == "__main__":
    for c in sys.argv[1:]:
        print(c, convert(c))
