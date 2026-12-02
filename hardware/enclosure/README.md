# Enclosure

A base and a snap-on lid for the [carrier board](../). Outer size 32 × 41.5 × 18.6 mm,
plus two screw ears on the sides and a zip-tie tab for the cable.

![closed](preview-closed.png)
![exploded](preview-exploded.png)

- **base.stl**: print as is (open side up).
- **lid.stl**: already turned upside down for printing.

> **Status: v1.0, not printed yet.** The sizes come from the KiCad 3D models (terminal 9.2 mm,
> header plastic 2.5 mm) and the M5Stack AtomS3 Lite drawing. Snap fit and the AtomS3 window may need
> a 0.1–0.2 mm tweak after the first print (`FIT` and the window margin in the script).

## What it does

- The board sits on two standoffs at the terminal end (2 × **M2 × 5 self-tapping** screws) and on two rests at the other end.
  Under the board there are 4 mm of room for the through-hole pins.
- The AtomS3's face sticks out through the lid, so the LED is visible and the face (its button) can be pressed.
- **Cable slot** in front of the screw terminal; tie the cable to the tab outside with a 2.5 mm zip tie.
- **Opening for USB-C and Grove** at the AtomS3 end, open to the top.
- The lid rests on two ledges and snaps in with a small ridge on each long side.
  To open it, lift it at the USB-C opening.
- Two ears with countersunk holes for **3 mm wood screws** under the desktop.

## Ordering

Any 3D printing service works. With **JLC3DP** you can add it to the same JLCPCB order, so it ships with the boards:

| Material | Notes | Rough price (base + lid) |
|---|---|---|
| MJF PA12 nylon | strong, matte grey/black, recommended | about $3–6 |
| SLA resin | smooth and precise, a bit brittle for the snap fit | about $1–3 |
| FDM PLA/PETG | cheapest, visible layers; fine on a home printer (0.2 mm layers, no supports needed) | about $1–2 |

## Regenerating

```
pip install manifold3d numpy matplotlib
python hardware/enclosure/make_enclosure.py
```

All sizes are parameters at the top of the script.
