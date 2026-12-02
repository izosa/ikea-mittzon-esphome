# AtomS3 carrier board

A 28 × 37.5 mm two-layer board that replaces the loose level-shifter module and Dupont wires.
The M5Stack **AtomS3 Lite** plugs on top, the cable from the desk's port F goes into a screw terminal.
It uses the same pins as [mittzon-desk.yaml](../esphome/mittzon-desk.yaml) (G5 = RX, G6 = TX), so no firmware change is needed.

![top](render-top.png)

> **Status: v1.0, not built yet.** DRC is clean, but no board has been made and tested so far.
> Print [print-1to1.pdf](print-1to1.pdf) at 100 % and push the AtomS3 into the paper over the header holes
> before you order. If you build one, please open an issue with the result.

## Circuit

```
 Port F            J1 terminal                                        AtomS3 Lite
 pin 2 GND  ───────  GND ─────────────────────────────────────────────── G
 pin 4 +5V  ───────  5V ──┬── D1 B5819W ──────────────────────────────── 5V
                          ├── C1 100n to GND
                          ├── R1 10k ──┐            ┌── R2 10k ── 3V3 ── 3V3
 pin 3 box TX ─────  TX ──┼────────────┴─ D  Q1  S ─┴───────────────────── G5 (RX)
                          │                  G ─── 3V3
                          └── R3 10k ──┐            ┌── R4 10k ── 3V3
 pin 5 box RX ─────  RX ───────────────┴─ D  Q2  S ─┴───────────────────── G6 (TX)
                                             G ─── 3V3
 Q1, Q2 = BSS138 (the classic bidirectional MOSFET level shifter)
```

- **D1** feeds the AtomS3 from the desk and stops the USB 5 V from flowing back into the control box.
  With the board you *can* plug in USB while the desk is connected (unlike the loose wiring).
- The AtomS3 makes 3V3 itself; the board only uses it as the low side of the shifter.
- G7, G8, G38, G39 are not connected.

## Parts

Assembled by JLCPCB (all "basic" or "preferred" parts, so no extended-part fee):

| Ref | Part | LCSC |
|---|---|---|
| Q1, Q2 | BSS138, SOT-23 | C7420339 |
| R1–R4 | 10 kΩ 0603 | C25804 |
| C1 | 100 nF 0603 | C14663 |
| D1 | B5819W Schottky, SOD-123 | C8598 |

You solder yourself (through-hole):

| Ref | Part |
|---|---|
| J1 | 4-pin screw terminal, 3.5 mm pitch (Phoenix PT 1,5/4-3,5-H or any KF350-3.5-4P / DG350 clone) |
| J2 | 1×5 male pin header, 2.54 mm |
| J3 | 1×4 male pin header, 2.54 mm |

Two M2 holes at the top corners for mounting under the desk.

A matching 3D-printed case (base + snap lid) is in [enclosure/](enclosure/); it can be ordered at JLC3DP together with the boards.

## Ordering at JLCPCB

Files are in [mittzon-atoms3-carrier/](mittzon-atoms3-carrier/):

1. Upload `mittzon-atoms3-carrier-gerbers.zip`. Defaults are fine: 2 layers, 1.6 mm, HASL lead-free, quantity 5 (the minimum).
2. Enable **PCB Assembly**: Economic, Top side, **PCBA qty 2** (only 2 of the 5 boards get parts).
3. Upload `jlcpcb-bom.csv` and `jlcpcb-cpl.csv`.
4. In the placement preview check:
   - the **band of D1** (cathode) points **down**, towards the headers (pad 1 = cathode);
   - Q1/Q2 have the single pin (drain) **up**, towards the terminal.
   Rotate a part in the preview if it is wrong.
5. Through-hole parts are not in the BOM; solder J1–J3 yourself.

Rough total for 2 assembled boards delivered to the EU: about $25–35 including VAT; most of it is shipping and the assembly setup fee.

## Assembly

1. Solder J1 (terminal, wire openings facing the board edge).
2. Put the pin headers into the AtomS3's sockets, place the board on them, and solder. This keeps them straight.
3. Check with a multimeter: no short between 5V and GND, and between 5V and the AtomS3's 5V pin you see the diode (~0.3–0.5 V in diode mode).
4. Connect the port F wires: GND ← F2, 5V ← F4, TX ← F3, RX ← F5. The legend is printed next to the terminal and under it on the back.

## Regenerating

The board is generated from [make_board.py](make_board.py) with KiCad 10's Python:

```
"%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" hardware/make_board.py
kicad-cli pcb drc --severity-all --refill-zones hardware/mittzon-atoms3-carrier/mittzon-atoms3-carrier.kicad_pcb
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --no-x2 --use-drill-file-origin --subtract-soldermask -o gerbers/ <board>
kicad-cli pcb export drill --format excellon --drill-origin plot --excellon-units mm -o gerbers/ <board>
```

The `.kicad_pcb` file can also be opened and edited in KiCad directly.
