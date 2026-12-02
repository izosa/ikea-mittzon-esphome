"""Generates docs/wiring.svg and docs/rj12-crimp.svg.

Run: python tools/make_diagrams.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs"
GREEN, BLUE, ORANGE = "#2a9d3f", "#1d4fd6", "#f28c00"
DIM = ' fill="#9fb3dd"'


def wire(x1, y, x2, color, striped=False, w=9):
    """A horizontal wire; striped = white wire with a colour tracer."""
    s = f'<path d="M{x1},{y} L{x2},{y}" stroke="{color}" stroke-width="{w}" fill="none"/>'
    if striped:
        s += "".join(f'<rect x="{x}" y="{y - w / 2}" width="10" height="{w}" fill="#fff"/>'
                     for x in range(x1 + 12, x2 - 10, 24))
        s += (f'<path d="M{x1},{y - w / 2} L{x2},{y - w / 2} M{x1},{y + w / 2} L{x2},{y + w / 2}"'
              ' stroke="#777" stroke-width="1"/>')
    return s


def text_lines(x, y, lines, step=24, size=14):
    out = []
    for line in lines:
        indent = 16 if line.startswith("  ") else 0
        out.append(f'<text x="{x + indent}" y="{y}" font-size="{size}" fill="#222">{line.strip()}</text>')
        y += step
    return "".join(out)


def wiring():
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 900" width="1200" height="900"'
         ' font-family="Segoe UI, Arial, sans-serif">',
         '<rect width="1200" height="900" fill="#fff"/>',
         '<text x="30" y="40" font-size="24" font-weight="700" fill="#111">'
         'IKEA MITTZON: control box port F → level shifter → ESP32</text>',
         '<text x="30" y="64" font-size="13" fill="#555">Jiecang JCB36NE2A4-230, port "F" (RJ12 6P6C), '
         '5 V UART at 9600 baud. Wire colours are an example: a CAT5 cable crimped to RJ12 (see rj12-crimp.svg).</text>',
         '<text x="40" y="130" font-size="17" font-weight="700" fill="#111">Port F (RJ12 6P6C)</text>',
         '<text x="40" y="150" font-size="12" fill="#555">pin · function (striped = white/colour wire)</text>',
         '<rect x="30" y="170" width="16" height="285" rx="6" fill="#c9b99a"/>']
    rows = [(200, GREEN, True, "3 · box TX, 5 V idle (height reports)"),
            (260, BLUE, True, "5 · box RX, 5 V idle (commands)"),
            (320, BLUE, False, "4 · +5 V"),
            (380, ORANGE, False, "2 · GND")]
    for y, c, st, t in rows:
        o.append(wire(46, y, 478, c, st))
        o.append(f'<text x="60" y="{y - 12}" font-size="13" font-weight="700" fill="#222">{t}</text>')
    o.append(wire(46, 412, 120, ORANGE, True, 7) + '<rect x="120" y="405" width="22" height="14" rx="3" fill="#333"/>')
    o.append(wire(46, 440, 120, GREEN, False, 7) + '<rect x="120" y="433" width="22" height="14" rx="3" fill="#333"/>')
    o.append('<text x="152" y="417" font-size="12" fill="#999">1 · +3.3 V: not used, insulate</text>')
    o.append('<text x="152" y="445" font-size="12" fill="#999">6 · not connected: insulate</text>')

    # level shifter module, drawn like the common blue 4-channel BSS138 board
    o.append('<rect x="470" y="150" width="260" height="410" rx="6" fill="#1f4fa8" stroke="#123270" stroke-width="3"/>'
             '<text x="600" y="545" font-size="15" fill="#e8eefc" text-anchor="middle">Level Converter</text>'
             '<text x="600" y="172" font-size="11" fill="#c8d4f0" text-anchor="middle">BSS138 × 4, bidirectional</text>')
    o.append('<g stroke="#c8d4f0" stroke-width="1.5" stroke-dasharray="6 5">'
             + "".join(f'<path d="M540,{y} L660,{y}"/>' for y in (230, 290, 350, 410, 470)) + '</g>')
    o.append('<g fill="#d9b44a" stroke="#7a5f10" stroke-width="2">'
             + "".join(f'<circle cx="{x}" cy="{y}" r="9"/>' for x in (490, 710) for y in range(200, 501, 60))
             + '</g>')
    for side, x, anchor in (("HV", 508, "start"), ("LV", 692, "end")):
        names = [f"{side}1", f"{side}2", side, "GND", f"{side}3", f"{side}4"]
        o.append(f'<g font-size="15" font-weight="700" fill="#fff" text-anchor="{anchor}">'
                 + "".join(f'<text x="{x}" y="{205 + i * 60}"{DIM if i > 3 else ""}>{n}</text>'
                           for i, n in enumerate(names))
                 + '</g>')
    o.append('<text x="600" y="455" font-size="11" fill="#c8d4f0" text-anchor="middle">unused</text>'
             '<text x="480" y="585" font-size="13" fill="#555">5 V side (box)</text>'
             '<text x="720" y="585" font-size="13" fill="#555" text-anchor="end">3.3 V side (ESP)</text>')

    # ESP side
    o.append('<g fill="none" stroke-width="6">'
             '<path d="M719,200 L900,200" stroke="#2a9d3f"/><path d="M719,260 L900,260" stroke="#1d6fd6"/>'
             '<path d="M719,320 L900,320" stroke="#e0a000"/><path d="M719,380 L900,380" stroke="#111"/></g>')
    o.append('<g font-size="12" fill="#555"><text x="735" y="190">height →</text><text x="735" y="250">← commands</text>'
             '<text x="735" y="310">3.3 V</text><text x="735" y="370">GND</text></g>')
    o.append('<rect x="900" y="150" width="270" height="300" rx="10" fill="#f7f7f9" stroke="#333" stroke-width="2"/>'
             '<text x="1035" y="125" font-size="17" font-weight="700" fill="#111" text-anchor="middle">ESP32</text>'
             '<text x="915" y="176" font-size="12" font-weight="700" fill="#555">function</text>'
             '<text x="1010" y="176" font-size="12" font-weight="700" fill="#555">AtomS3 Lite</text>'
             '<text x="1100" y="176" font-size="12" font-weight="700" fill="#555">C3 Mini</text>')
    for y, f, a, c in ((205, "UART RX", "G5", "GPIO4"), (265, "UART TX", "G6", "GPIO5"),
                       (325, "3V3", "3V3", "3V3"), (385, "GND", "G", "GND")):
        o.append(f'<g font-size="14" fill="#222"><text x="915" y="{y}">{f}</text>'
                 f'<text x="1010" y="{y}" font-weight="700">{a}</text>'
                 f'<text x="1100" y="{y}" font-weight="700">{c}</text></g>')
    o.append('<text x="915" y="420" font-size="12" fill="#555">AtomS3 Lite is the tested board.</text>'
             '<text x="915" y="438" font-size="12" fill="#555">Other boards: set rx_pin / tx_pin.</text>')

    # notes
    o.append('<g transform="translate(30,620)">'
             '<rect width="560" height="250" rx="10" fill="#f3faf4" stroke="#2a9d3f" stroke-width="2"/>'
             '<text x="20" y="30" font-size="16" font-weight="700" fill="#1b6e2c">Order of work</text>'
             + text_lines(20, 58, [
                 "1. Unplug the desk from mains while wiring.",
                 "2. Measure port F first (black probe on pin 2).",
                 "3. Wire GND, 5 V → HV, pin 3 → HV1, LV1 → RX only.",
                 "4. Flash mittzon-listen.yaml over USB and move the desk",
                 "  with the handset: the log shows F2 F2 01 03 ... 7E.",
                 "5. Add pin 5 → HV2, LV2 → TX, flash mittzon-desk.yaml.",
                 "6. Optional: power the ESP from port F (5 V pin);",
                 "  from then on update over Wi-Fi (OTA) only.",
             ], step=23)
             + '</g>')
    o.append('<g transform="translate(610,620)">'
             '<rect width="560" height="250" rx="10" fill="#fff4f0" stroke="#d62828" stroke-width="2"/>'
             '<text x="20" y="30" font-size="16" font-weight="700" fill="#b00000">Warnings</text>'
             + text_lines(20, 58, [
                 "• No cable wire goes directly to an ESP pin.",
                 "• +5 V only to HV (and the ESP 5V pin), never to LV / 3V3.",
                 "• Powered from the box? Do not plug in USB at the same",
                 "  time: two 5 V sources would back-feed each other.",
                 "• More than 6 V on a pin means motor supply: stop.",
                 "• Both GND pins of the module are common; wire both.",
                 "• Boxes vary by batch. Measure before you connect.",
             ], step=23)
             + '</g>')
    o.append('</svg>')
    (OUT / "wiring.svg").write_text("\n".join(o), encoding="utf-8")


def crimp():
    cols = [(ORANGE, True, "white-orange"), (ORANGE, False, "orange"), (GREEN, True, "white-green"),
            (BLUE, False, "blue"), (BLUE, True, "white-blue"), (GREEN, False, "green")]
    roles = ["+3.3 V (unused)", "GND", "box TX", "+5 V", "box RX", "not connected"]
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 720" width="1100" height="720"'
         ' font-family="Segoe UI, Arial, sans-serif">',
         '<rect width="1100" height="720" fill="#fff"/>',
         '<text x="30" y="40" font-size="24" font-weight="700" fill="#111">RJ12 6P6C plug from a CAT5 / FTP cable</text>',
         '<text x="30" y="64" font-size="13" fill="#555">Any 6-wire cable works. Six of the eight CAT5 wires are used; '
         'cut off the brown pair, the foil and the drain wire.</text>',
         '<text x="30" y="108" font-size="15" fill="#333">Gold contacts facing you, clip at the back, cable down: '
         'pin 1 is on the left.</text>',
         '<rect x="60" y="150" width="460" height="260" rx="10" fill="#eef3f7" stroke="#333" stroke-width="3"/>']
    for i, (c, st, _) in enumerate(cols):
        x = 100 + i * 70
        o.append(f'<text x="{x + 17}" y="142" font-size="18" font-weight="700" text-anchor="middle">{i + 1}</text>')
        o.append(f'<rect x="{x}" y="160" width="34" height="50" fill="#d9b44a" stroke="#7a5f10"/>')
        if st:
            o.append(f'<rect x="{x + 5}" y="215" width="24" height="280" fill="#fff" stroke="#999"/>'
                     f'<rect x="{x + 13}" y="215" width="8" height="280" fill="{c}"/>')
        else:
            o.append(f'<rect x="{x + 5}" y="215" width="24" height="280" fill="{c}"/>')
    o.append('<rect x="90" y="495" width="400" height="60" rx="8" fill="#444"/>'
             '<text x="290" y="532" font-size="14" fill="#fff" text-anchor="middle">heat-shrink (strain relief)</text>')
    o.append('<rect x="580" y="150" width="490" height="300" rx="10" fill="#f6f6f8" stroke="#333" stroke-width="2"/>'
             '<text x="600" y="180" font-size="15" font-weight="700">pin · wire · function on port F</text>')
    for i, (c, st, name) in enumerate(cols):
        y = 215 + i * 40
        o.append(f'<text x="600" y="{y + 5}" font-size="15">{i + 1}</text>')
        o.append(wire(625, y, 690, c, st, 12))
        o.append(f'<text x="705" y="{y + 5}" font-size="15">{name}</text>'
                 f'<text x="850" y="{y + 5}" font-size="15" font-weight="700">{roles[i]}</text>')
    o.append('<g transform="translate(30,590)">'
             '<rect width="1040" height="110" rx="10" fill="#fff4f0" stroke="#d62828" stroke-width="2"/>'
             + text_lines(20, 32, [
                 "1. Use a 6P6C plug (6 contacts). A 6P4C / RJ11 plug leaves out pins 1 and 6.",
                 "2. Continuity-test every wire end to end, and check that no two wires short (mind the foil and drain).",
                 "3. Plugged into the box, measure each pin against pin 2 before connecting any electronics.",
             ], step=26)
             + '</g>')
    o.append('</svg>')
    (OUT / "rj12-crimp.svg").write_text("\n".join(o), encoding="utf-8")


if __name__ == "__main__":
    wiring()
    crimp()
