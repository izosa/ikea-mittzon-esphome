"""Generates the MITTZON AtomS3 carrier PCB (KiCad 10) and the JLCPCB files.

Run with KiCad's Python:
  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" hardware/make_board.py

The AtomS3 Lite plugs on top (face up). Its bottom headers, seen from above:
  left column  (4): G39 G38 5V  G      (x = 4.38 mm from the Atom's left edge)
  right column (5): 3V3 G5 G6 G7 G8    (x = 19.62 mm), the 5-pin row starts one pitch higher
  G39 / G5 sit on the Atom's centre line, 12 mm from the USB/Grove edge.
(From the M5Stack AtomS3 Lite dimension drawing; rows 6 x 2.54 = 15.24 mm apart.)
"""
import os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "mittzon-atoms3-carrier")
FPLIB = os.path.join(os.path.dirname(os.path.dirname(pcbnew.__file__)), "share", "kicad", "footprints")
if not os.path.isdir(FPLIB):
    FPLIB = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "share", "kicad", "footprints")

OX, OY = 100.0, 100.0          # board origin on the sheet
W, H = 28.0, 37.5              # board size
AX, AY = 2.0, 12.0             # AtomS3 top-left corner on the board (24 x 24)
mm = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)

NETS = {}
for n in ["GND", "VBOX", "+5V_ATOM", "+3V3", "BOX_TX", "BOX_RX", "ESP_RX", "ESP_TX"]:
    ni = pcbnew.NETINFO_ITEM(board, n)
    board.Add(ni)
    NETS[n] = ni


def place(lib, name, ref, value, x, y, rot=0, pads=None, lcsc=None, side_text=False):
    fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    if lcsc:
        fp.SetField("LCSC", lcsc)
        fp.GetField("LCSC").SetVisible(False)
    for p in fp.Pads():
        if pads and p.GetNumber() in pads:
            p.SetNet(NETS[pads[p.GetNumber()]])
    fp.Reference().SetVisible(side_text)
    fp.Value().SetVisible(False)
    board.Add(fp)
    return fp


# --- connectors -------------------------------------------------------------
# Terminal: rotated 180 deg so the wire entry faces the top board edge.
# Left to right on the board: pin4 GND, pin3 +5V, pin2 TX, pin1 RX (port F pins 2, 4, 3, 5).
place("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_PT-1,5-4-3.5-H_1x04_P3.50mm_Horizontal",
      "J1", "Port F", 19.25, 5.5, 180,
      {"4": "GND", "3": "VBOX", "2": "BOX_TX", "1": "BOX_RX"}, side_text=False)
place("Connector_PinHeader_2.54mm", "PinHeader_1x05_P2.54mm_Vertical", "J2", "AtomS3 3V3-G8",
      AX + 19.62, AY + 12 - 2.54, 0, {"1": "+3V3", "2": "ESP_RX", "3": "ESP_TX"}, side_text=False)
place("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "J3", "AtomS3 G39-G",
      AX + 4.38, AY + 12, 0, {"3": "+5V_ATOM", "4": "GND"}, side_text=False)
for i, (x, y) in enumerate([(2.6, 2.6), (25.4, 2.6)]):
    place("MountingHole", "MountingHole_2.2mm_M2", f"H{i + 1}", "M2", x, y, side_text=False)

# --- level shifter (2 x BSS138) and power ----------------------------------
place("Package_TO_SOT_SMD", "SOT-23", "Q1", "BSS138", 15.75, 13.5, 90,
      {"1": "+3V3", "2": "ESP_RX", "3": "BOX_TX"}, "C7420339")
place("Package_TO_SOT_SMD", "SOT-23", "Q2", "BSS138", 19.25, 13.5, 90,
      {"1": "+3V3", "2": "ESP_TX", "3": "BOX_RX"}, "C7420339")
place("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 14.6, 10.5, 0, {"1": "VBOX", "2": "BOX_TX"}, "C25804")
place("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 18.0, 10.5, 0, {"1": "VBOX", "2": "BOX_RX"}, "C25804")
place("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 17.5, 19.5, 0, {"1": "ESP_RX", "2": "+3V3"}, "C25804")
place("Resistor_SMD", "R_0603_1608Metric", "R4", "10k", 19.25, 17.0, 0, {"1": "+3V3", "2": "ESP_TX"}, "C25804")
place("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF", 8.75, 11.8, 270, {"1": "VBOX", "2": "GND"}, "C14663")
# Schottky: box 5 V -> AtomS3 5V pin. Blocks USB 5 V from feeding the desk box.
place("Diode_SMD", "D_SOD-123", "D1", "B5819W", 6.38, 17.0, 90, {"1": "+5V_ATOM", "2": "VBOX"}, "C8598")


def pad_xy(ref, num):
    p = board.FindFootprintByReference(ref).FindPadByNumber(num)
    v = p.GetPosition()
    return round(pcbnew.ToMM(v.x) - OX, 3), round(pcbnew.ToMM(v.y) - OY, 3)


# --- tracks -----------------------------------------------------------------
def track(net, pts, w=0.3, layer=pcbnew.F_Cu):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(x1, y1))
        t.SetEnd(P(x2, y2))
        t.SetWidth(mm(w))
        t.SetLayer(layer)
        t.SetNet(NETS[net])
        board.Add(t)


def via(net, x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y))
    v.SetWidth(mm(0.6))
    v.SetDrill(mm(0.3))
    v.SetNet(NETS[net])
    board.Add(v)


B = pcbnew.B_Cu
q1g, q1s, q1d = pad_xy("Q1", "1"), pad_xy("Q1", "2"), pad_xy("Q1", "3")
q2g, q2s, q2d = pad_xy("Q2", "1"), pad_xy("Q2", "2"), pad_xy("Q2", "3")
j2 = [pad_xy("J2", str(i)) for i in range(1, 6)]
j3 = [pad_xy("J3", str(i)) for i in range(1, 5)]
d1k, d1a = pad_xy("D1", "1"), pad_xy("D1", "2")
r1 = pad_xy("R1", "1")
r3 = pad_xy("R3", "1")
c1 = pad_xy("C1", "2")

# box side
track("BOX_TX", [(15.75, 5.5), q1d])
track("BOX_RX", [(19.25, 5.5), q2d])
track("VBOX", [(12.25, 5.5), (12.25, 10.5), r1], 0.5)
track("VBOX", [(12.25, 10.5), (d1a[0], 10.5), d1a], 0.5)
via("GND", 8.75, 13.6)
track("GND", [c1, (8.75, 13.6)], 0.4)
via("VBOX", 11.0, 10.5)
track("VBOX", [(11.0, 10.5), (12.5, 9.0), (r3[0], 9.0)], 0.4, B)
via("VBOX", r3[0], 9.0)
track("VBOX", [(r3[0], 9.0), r3], 0.4)
# 5 V to the AtomS3 around the left header
track("+5V_ATOM", [d1k, (d1k[0], d1k[1] + 1.2), (4.0, d1k[1] + 2.4), (4.0, j3[2][1]), j3[2]], 0.5)
# ESP side
track("ESP_RX", [q1s, (q1s[0], j2[1][1]), j2[1]])
track("ESP_TX", [q2s, (q2s[0], 18.2)])
via("ESP_TX", q2s[0], 18.2)
track("ESP_TX", [(q2s[0], 18.2), (q2s[0], j2[2][1]), j2[2]], 0.3, B)
track("+3V3", [j2[0], (q2g[0], j2[0][1]), q2g])
via("+3V3", q2g[0], 16.0)
via("+3V3", q1g[0], 16.0)
track("+3V3", [q1g, (q1g[0], 16.0)])
track("+3V3", [(q1g[0], 16.0), (q2g[0], 16.0)], 0.3, B)

# --- outline, ground pours, silkscreen ---------------------------------------
def line(layer, x1, y1, x2, y2, w=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1))
    s.SetEnd(P(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


def rect(layer, x1, y1, x2, y2, w=0.15):
    for a, b, c, d in [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)]:
        line(layer, a, b, c, d, w)


def text(s, x, y, size=0.8, layer=pcbnew.F_SilkS, bold=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(max(0.15, size * (0.2 if bold else 0.15))))
    board.Add(t)


rect(pcbnew.Edge_Cuts, 0, 0, W, H, 0.1)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(NETS["GND"])
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]:
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)

# AtomS3 outline and orientation
for cx, cy, dx, dy in [(AX, AY, 1, 1), (AX + 24, AY, -1, 1), (AX, AY + 24, 1, -1), (AX + 24, AY + 24, -1, -1)]:
    line(pcbnew.F_SilkS, cx, cy, cx + 3 * dx, cy, 0.15)
    line(pcbnew.F_SilkS, cx, cy, cx, cy + 3 * dy, 0.15)
text("AtomS3 Lite", 14.0, 33.0, 1.0, bold=True)
text("face up", 14.0, 34.5, 0.8)
text("USB-C / Grove edge", 14.0, 36.7, 0.8)
# terminal legend (the terminal body covers the area behind the pins)
text("J1 L>R", 24.8, 4.6, 0.8)
for i, s in enumerate(["GND F2", "5V  F4", "TX  F3", "RX  F5"]):
    text(s, 24.8, 5.7 + i * 1.1, 0.8)
text("MITTZON", 3.3, 6.0, 0.8)
text("v1.0", 3.3, 7.2, 0.8)
# same labels under each terminal pin on the back
for x, s in [(8.75, "GND"), (12.25, "5V"), (15.75, "TX"), (19.25, "RX")]:
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, 8.0))
    t.SetLayer(pcbnew.B_SilkS)
    t.SetMirrored(True)
    t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    t.SetTextThickness(mm(0.15))
    board.Add(t)
# header pin names inside the outline
for (x, y), s in zip(j3, ["G39", "G38", "5V", "G"]):
    text(s, x + 3.0, y, 0.8)
for (x, y), s in zip(j2, ["3V3", "G5", "G6", "G7", "G8"]):
    text(s, x - 3.0, y, 0.8)

# Gerber / drill / placement origin: bottom-left board corner (JLCPCB uses Y up).
ds.SetAuxOrigin(P(0, H))
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "mittzon-atoms3-carrier.kicad_pcb")
pcbnew.SaveBoard(path, board)
print("saved", path)
for ref in ["Q1", "Q2", "D1", "R1", "R2", "R3", "R4", "C1"]:
    fp = board.FindFootprintByReference(ref)
    print(ref, [(p.GetNumber(), pad_xy(ref, p.GetNumber()), p.GetNetname()) for p in fp.Pads()])

# JLCPCB's reel orientation differs from KiCad's for SOT-23 (+180). Check the
# placement preview on the order page anyway, especially the diode band.
JLC_ROT = {"Q": 180}

# --- JLCPCB BOM and CPL (SMD parts only; THT parts are hand-soldered) --------
bom, cpl = {}, []
for fp in board.GetFootprints():
    lcsc = fp.GetFieldText("LCSC") if fp.HasField("LCSC") else ""
    if not lcsc:
        continue
    key = (fp.GetValue(), fp.GetFPIDAsString().split(":")[-1], lcsc)
    bom.setdefault(key, []).append(fp.GetReference())
    pos = fp.GetPosition()
    cpl.append((fp.GetReference(), round(pcbnew.ToMM(pos.x) - OX, 3), round(OY + H - pcbnew.ToMM(pos.y), 3),
                fp.GetOrientationDegrees()))
with open(os.path.join(OUT, "jlcpcb-bom.csv"), "w", newline="") as f:
    f.write("Comment,Designator,Footprint,LCSC\n")
    for (val, fpn, lcsc), refs in sorted(bom.items()):
        f.write(f'{val},"{",".join(sorted(refs))}",{fpn},{lcsc}\n')
with open(os.path.join(OUT, "jlcpcb-cpl.csv"), "w", newline="") as f:
    f.write("Designator,Mid X,Mid Y,Layer,Rotation\n")
    for ref, x, y, r in sorted(cpl):
        r += JLC_ROT.get(ref[0], 0)
        f.write(f"{ref},{x}mm,{y}mm,Top,{r % 360:g}\n")
print("bom/cpl written")
