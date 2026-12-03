"""MITTZON desk controller board v2: ESP32-C3-WROOM-02 + RJ12 + level shifter (KiCad 10).

Run with KiCad's Python:
  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" hardware/make_board.py

All JLCPCB-assembled parts use footprints converted from the JLCPCB/EasyEDA library
(lib/easyeda2kicad.py), so CPL positions and rotations match JLCPCB's own.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
from gridroute import Router, F, B  # noqa: E402

LIB = os.path.join(HERE, "lib", "jlc.pretty")
OUT = os.path.join(HERE, "mittzon-desk-c3")
NAME = "mittzon-desk-c3"
OX, OY = 100.0, 100.0
W, H = 40.0, 38.0
mm = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.m_TrackMinWidth = mm(0.15)
ds.m_MinClearance = mm(0.15)
ds.m_ViasMinSize = mm(0.6)
ds.m_MinThroughDrill = mm(0.3)
ds.m_CopperEdgeClearance = mm(0.3)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(mm(0.15))
nc.SetTrackWidth(mm(0.2))
nc.SetViaDiameter(mm(0.6))
nc.SetViaDrill(mm(0.3))

NETS = {}


def net(name):
    if name not in NETS:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        NETS[name] = ni
    return NETS[name]


FP_NAMES = {f[:-10].split("_", 1)[0]: f[:-10] for f in os.listdir(LIB)}


def place(lcsc, ref, value, x, y, rot, pads, assembled=True):
    fp = pcbnew.FootprintLoad(LIB, FP_NAMES[lcsc])
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    if assembled:
        fp.SetField("LCSC", lcsc)
        fp.GetField("LCSC").SetVisible(False)
    for p in fp.Pads():
        n = pads.get(p.GetNumber())
        if n:
            p.SetNet(net(n))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    board.Add(fp)
    return fp


# --- placement ----------------------------------------------------------------
# Module: antenna to the top edge. Pins 1-9 left column (3V3 EN IO4 IO5 IO6 IO7 IO8 IO9 GND),
# 10-18 right column bottom->top (IO10 RXD TXD IO18 IO19 IO3 IO2 IO1 IO0), 19 = EP (GND).
place("C2934560", "U1", "ESP32-C3-WROOM-02-N4", 29.5, 13.4, 0,
      {"1": "+3V3", "2": "EN", "3": "ESP_RX", "4": "ESP_TX", "7": "IO8", "8": "IO9", "9": "GND",
       "13": "USB_DN", "14": "USB_DP", "16": "IO2", "19": "GND"})
# RJ12 6P6C, opening on the left board edge. Straight cable: jack pin n = port F pin n.
place("C3097716", "J1", "RJ12 to port F", 15.65, 30.0, 0,
      {"2": "GND", "3": "BOX_TX", "4": "VBOX", "5": "BOX_RX"}, assembled=False)
# USB-C on the bottom edge (first flash only; also safe while the desk is connected).
place("C2765186", "J2", "USB-C", 30.0, 33.2, 0,
      {"A1B12": "GND", "B1A12": "GND", "13": "GND", "14": "GND", "A4B9": "VBUS", "B4A9": "VBUS",
       "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN"})
# power: box 5 V and USB 5 V each through a Schottky, AMS1117-3.3
place("C6186", "U2", "AMS1117-3.3", 5.0, 18.0, 0, {"1": "GND", "2": "+3V3", "3": "+5V", "4": "+3V3"})
place("C15850", "C1", "10uF", 5.0, 12.6, 0, {"1": "+5V", "2": "GND"})
place("C15850", "C2", "10uF", 12.0, 18.0, 90, {"1": "+3V3", "2": "GND"})
place("C14663", "C3", "100nF", 15.0, 18.0, 90, {"1": "+3V3", "2": "GND"})
place("C8598", "D1", "B5819W", 14.0, 21.6, 0, {"2": "VBOX", "1": "+5V"})
place("C8598", "D2", "B5819W", 21.5, 31.5, 90, {"2": "VBUS", "1": "+5V"})
# level shifter: BSS138 G=+3V3, S=ESP side, D=box side
place("C7420339", "Q1", "BSS138", 16.5, 4.5, 0, {"1": "+3V3", "2": "ESP_RX", "3": "BOX_TX"})
place("C7420339", "Q2", "BSS138", 16.5, 9.5, 0, {"1": "+3V3", "2": "ESP_TX", "3": "BOX_RX"})
place("C25804", "R2", "10k", 12.5, 4.5, 90, {"1": "ESP_RX", "2": "+3V3"})
place("C25804", "R4", "10k", 12.5, 9.5, 90, {"1": "ESP_TX", "2": "+3V3"})
place("C25804", "R3", "10k", 16.5, 13.5, 0, {"1": "VBOX", "2": "BOX_RX"})
# boot / reset and strapping
place("C25804", "R5", "10k", 8.5, 4.5, 90, {"1": "+3V3", "2": "EN"})
place("C15849", "C4", "1uF", 8.5, 8.5, 90, {"1": "EN", "2": "GND"})
place("C25804", "R6", "10k", 5.0, 4.5, 90, {"1": "+3V3", "2": "IO9"})
place("C25804", "R7", "10k", 5.0, 8.5, 90, {"1": "+3V3", "2": "IO8"})
place("C25804", "R8", "10k", 38.3, 24.6, 90, {"1": "+3V3", "2": "IO2"})
# buttons: only the diagonal pads 1 and 4 are used (always across the switch)
place("C318884", "SW1", "RESET", 33.0, 24.6, 0, {"1": "EN", "4": "GND"})
place("C318884", "SW2", "BOOT", 24.5, 24.6, 0, {"1": "IO9", "4": "GND"})
place("C23186", "R9", "5.1k", 27.0, 28.9, 180, {"1": "CC1", "2": "GND"})
place("C23186", "R10", "5.1k", 33.5, 28.9, 0, {"1": "CC2", "2": "GND"})

# --- board outline, antenna keepout ------------------------------------------
def line(layer, x1, y1, x2, y2, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1))
    s.SetEnd(P(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


for a, b, c, d in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]:
    line(pcbnew.Edge_Cuts, a, b, c, d)

ANT = (20.3, 0.0, W, 6.6)            # antenna area of the module + margin to the edge
ka = pcbnew.ZONE(board)
ka.SetIsRuleArea(True)
ka.SetDoNotAllowTracks(True)
ka.SetDoNotAllowVias(True)
ka.SetDoNotAllowZoneFills(True)
ka.SetDoNotAllowPads(False)
ka.SetDoNotAllowFootprints(False)
ka.SetLayerSet(pcbnew.LSET.AllCuMask())
ol = ka.Outline()
ol.NewOutline()
for x, y in [(ANT[0], ANT[1]), (ANT[2], ANT[1]), (ANT[2], ANT[3]), (ANT[0], ANT[3])]:
    ol.Append(mm(OX + x), mm(OY + y))
board.Add(ka)

# --- routing ---------------------------------------------------------------------
r = Router(board, (OX, OY), (W, H), grid=0.1, clearance=0.17, edge=0.4,
           keepouts=[(ANT[0], ANT[1], ANT[2], ANT[3], (F, B)),
                     (26.0, 31.4, 34.0, H, (F,))])          # under the USB-C shell, top side
# USB-C data escape by hand: the pins alternate D- D+ D- D+ (B7 A6 A7 B6), so D+ is
# joined on top behind the pads and both D- pins drop to the bottom through vias.
ux, uy = 30.0, 33.2 - 2.375          # J2 origin, pad row
DP, DN = NETS["USB_DP"].GetNetCode(), NETS["USB_DN"].GetNetCode()
r.add_track(DP, F, [(ux - 0.25, uy), (ux - 0.25, 28.6), (ux + 1.1, 28.6), (ux + 1.1, 29.75),
                    (ux + 0.75, 30.1), (ux + 0.75, uy)], 0.2)
r.add_track(DN, F, [(ux + 0.25, uy), (ux + 0.25, 30.1), (ux + 0.4, 29.95), (ux + 0.4, 29.45)], 0.2)
r.add_via(DN, ux + 0.4, 29.45)
r.add_track(DN, F, [(ux - 0.75, uy), (ux - 0.75, 27.6)], 0.2)
r.add_via(DN, ux - 0.75, 27.6)
# VBUS: both pins drop to vias right behind the row and are joined on the bottom,
# under the pad row where nothing else runs.
VB = NETS["VBUS"].GetNetCode()
for vx in (ux - 2.4, ux + 2.4):
    r.add_track(VB, F, [(vx, uy), (vx, 29.85)], 0.4)
    r.add_via(VB, vx, 29.85)
r.add_track(VB, B, [(ux - 2.4, 29.85), (ux - 1.65, 30.6), (ux + 1.65, 30.6), (ux + 2.4, 29.85)], 0.4)
# CC1/CC2 run from the pins straight back to the 5.1k resistors, past the VBUS vias
CC1, CC2 = NETS["CC1"].GetNetCode(), NETS["CC2"].GetNetCode()
r.add_track(CC1, F, [(ux - 1.25, uy), (ux - 1.25, 29.5), (ux - 1.85, 28.9), (27.75, 28.9)], 0.2)
r.add_track(CC2, F, [(ux + 1.75, uy), (ux + 1.75, 29.5), (ux + 2.35, 28.9), (32.75, 28.9)], 0.2)
ORDER = [("USB_DN", 0.2), ("USB_DP", 0.2), ("CC1", 0.2), ("CC2", 0.2), ("VBUS", 0.4),
         ("BOX_TX", 0.25), ("BOX_RX", 0.25), ("ESP_RX", 0.2), ("ESP_TX", 0.2),
         ("EN", 0.2), ("IO9", 0.2), ("IO8", 0.2), ("IO2", 0.2),
         ("VBOX", 0.4), ("+5V", 0.4), ("+3V3", 0.3), ("GND", 0.3)]
failed = []
for name, w in ORDER:
    print("routing", name)
    if not r.route_net(NETS[name].GetNetCode(), w):
        failed.append(name)
r.apply()
print("failed:", failed or "none")

# --- ground pours (not in the antenna area) ---------------------------------------
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(NETS["GND"])
    z.SetLocalClearance(mm(0.25))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]:
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)


# --- silkscreen ------------------------------------------------------------------------
def text(s, x, y, size=0.8, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.15))
    t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


text("PORT F", 2.0, 30.0, 0.8, rot=90)
text("RESET", 33.0, 21.2, 0.8)
text("BOOT", 24.5, 21.2, 0.8)
text("MITTZON desk v2", W / 2, 19.0, 0.9, pcbnew.B_SilkS)
text("github.com/izosa/ikea-mittzon-esphome", W / 2, 20.6, 0.8, pcbnew.B_SilkS)

ds.SetAuxOrigin(P(0, H))
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
# connector outlines that hang over the board edge: drop the silkscreen parts outside
for fp in board.GetFootprints():
    for g in list(fp.GraphicalItems()):
        if g.GetLayer() != pcbnew.F_SilkS:
            continue
        bb = g.GetBoundingBox()
        if (pcbnew.ToMM(bb.GetLeft()) - OX < 0.2 or pcbnew.ToMM(bb.GetRight()) - OX > W - 0.2 or
                pcbnew.ToMM(bb.GetTop()) - OY < 0.2 or pcbnew.ToMM(bb.GetBottom()) - OY > H - 0.2):
            fp.Remove(g)

os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, NAME + ".kicad_pcb")
pcbnew.SaveBoard(path, board)
print("saved", path)

# KiCad keeps the design rules and net classes in the project file, not in the board,
# so write it explicitly (JLCPCB 2-layer capabilities with some margin).
import json  # noqa: E402
with open(os.path.join(OUT, NAME + ".kicad_pro"), "w", encoding="utf-8") as f:
    json.dump({
        "board": {"design_settings": {"rules": {
            "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.6,
            "min_via_annular_width": 0.13, "min_through_hole_diameter": 0.3,
            "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.15, "min_hole_to_hole": 0.25,
            "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.15}}},
        "net_settings": {"meta": {"version": 3}, "classes": [{
            "name": "Default", "clearance": 0.15, "track_width": 0.2,
            "via_diameter": 0.6, "via_drill": 0.3, "microvia_diameter": 0.3, "microvia_drill": 0.1,
            "diff_pair_width": 0.2, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
            "wire_width": 6, "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
            "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647}]},
        "meta": {"filename": NAME + ".kicad_pro", "version": 3},
    }, f, indent=2)

# --- JLCPCB BOM and CPL -----------------------------------------------------------
bom, cpl = {}, []
for fp in board.GetFootprints():
    if not fp.HasField("LCSC"):
        continue
    lcsc = fp.GetFieldText("LCSC")
    bom.setdefault((fp.GetValue(), FP_NAMES[lcsc].split("_", 1)[1], lcsc), []).append(fp.GetReference())
    pos = fp.GetPosition()
    cpl.append((fp.GetReference(), round(pcbnew.ToMM(pos.x) - OX, 3), round(OY + H - pcbnew.ToMM(pos.y), 3),
                fp.GetOrientationDegrees()))
with open(os.path.join(OUT, "jlcpcb-bom.csv"), "w", newline="") as f:
    f.write("Comment,Designator,Footprint,LCSC\n")
    for (val, fpn, lcsc), refs in sorted(bom.items()):
        f.write(f'{val},"{",".join(sorted(refs, key=lambda s: (s[0], int(s[1:]) if s[1:].isdigit() else 0)))}",{fpn},{lcsc}\n')
with open(os.path.join(OUT, "jlcpcb-cpl.csv"), "w", newline="") as f:
    f.write("Designator,Mid X,Mid Y,Layer,Rotation\n")
    for ref, x, y, rr in sorted(cpl):
        f.write(f"{ref},{x}mm,{y}mm,Top,{rr % 360:g}\n")
print("bom/cpl written")
