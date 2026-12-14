# IKEA MITTZON desk → ESPHome → Home Assistant

Control an **IKEA MITTZON** electric sit/stand desk from Home Assistant with an ESP32,
through the free port on the desk's Jiecang control box. The handset keeps working.

You get:

- live **height** in cm, and the box's min/max limits
- a **slider** (cover entity, 0–100 % of the travel range) and an **exact height** input in cm
- the four **memory presets** (M1–M4) of the box: recall them, and **save** the current height into them
- step up / step down / stop
- a **lock** switch: blocks every move and save from Home Assistant (stop and the handset still work)
- a **sitting / standing** sensor, and optional "standing today" / "sitting today" time counters
- a **status LED** on the AtomS3 Lite: green online, blue command / moving, white saved, orange no Home Assistant, red blinking no Wi-Fi, purple locked
- a [dashboard card](#dashboard-card): height gauge (drag to move), presets with today's time, stop and lock
- an example [Bubble Card](https://github.com/Clooos/Bubble-Card) pop-up
- an optional [ready-made board](hardware/) with the ESP32-C3 on it: RJ12 jack for a straight cable to port F, level shifter, USB-C (JLCPCB-ready files, about $30–40 for 2 assembled boards)

![wiring](docs/wiring.png)

## Tested hardware

| Part | Model |
|---|---|
| Desk | IKEA MITTZON sit/stand, 095.279.03 (frame 205.279.11, made 2025) |
| Control box | Jiecang **JCB36NE2A4-230** (IKEA label 205.279.11), 2 motors M1/M2 30 V 6 A |
| Handset | Jiecang JCHT35K68C-B (LED bar, no display) |
| ESP | M5Stack **AtomS3 Lite** (ESP32-S3) |
| Level shifter | 4-channel BSS138 bidirectional module (HV/LV) |

MITTZON frames have been made with different control boxes. The label of the box is
under the desk; this project is for the Jiecang one with a free port marked **F**.
Some MITTZON batches are reported to use another controller. **Measure before you wire anything.**

## Bill of materials

- ESP32 board. AtomS3 Lite is tested; an ESP32-C3 Super Mini or any other ESP32 works too (set `board`, `rx_pin`, `tx_pin`).
- BSS138 4-channel level shifter (the box uses 5 V logic, ESP32 pins are 3.3 V only).
- RJ12 **6P6C** plug and a 6-wire cable (a CAT5 cable crimped to RJ12 works: [rj12-crimp.png](docs/rj12-crimp.png)), or a ready RJ12 cable / breakout.
- Dupont wires, heat-shrink, a small case.

Instead of the ESP board, shifter module and Dupont wires you can order the [desk board](hardware/):
ESP32-C3, shifter and an RJ12 jack on one 40 × 38 mm PCB, connected with a straight RJ12 cable.
- A multimeter.

## Port F pinout

Box `F` port, RJ12 6P6C. Pin 1 is on the left with the plug's gold contacts facing you
and the clip at the back. Measured against pin 2 with the desk idle:

| Pin | Function | Idle | Goes to |
|---|---|---|---|
| 1 | +3.3 V | 3.26 V | not used |
| 2 | GND | 0 V | shifter GND (both sides), ESP GND |
| 3 | box TX (height reports) | 5 V, dips to ~4.8 V while moving | HV1 → LV1 → ESP RX |
| 4 | +5 V | 5 V | shifter HV (and optionally the ESP 5 V pin) |
| 5 | box RX (commands) | ~4.96 V | HV2 ← LV2 ← ESP TX |
| 6 | not connected | 0 V | not used |

This matches the common Jiecang RJ12 layout used by
[Rocka84/esphome_components](https://github.com/Rocka84/esphome_components).

### ESP pins

| Function | AtomS3 Lite | ESP32-C3 Super Mini |
|---|---|---|
| UART RX (from LV1) | G5 | GPIO4 |
| UART TX (to LV2) | G6 | GPIO5 |
| Shifter LV | 3V3 | 3V3 |
| GND | G | GND |

## Protocol

5 V UART, 9600 baud, 8N1. While the desk moves, the box sends a frame about every 210 ms:

```
F2 F2 01 03 03 21 07 2F 7E
│     │  │  └─┬─┘    │  └ end
│     │  │    │      └ checksum (sum of bytes from cmd on, low byte)
│     │  │    └ height in mm, big-endian: 0x0321 = 801 → 80.1 cm
│     │  └ payload length
│     └ command 01 = height
└ header from the box (commands to the box start with F1 F1)
```

The [Rocka84 `jiecang_desk_controller`](https://github.com/Rocka84/esphome_components)
component implements the protocol; this repo only wraps it for MITTZON.

## Step by step

1. **Unplug the desk from mains** whenever you change wiring.
2. Make the cable and plug it into port F. **Measure** every pin against pin 2.
   Values must match the table above. More than 6 V on a pin means motor supply: stop.
3. **Listen test.** Wire only GND, +5 V → HV, pin 3 → HV1, and LV1 → ESP RX (plus LV → 3V3, GND → GND).
   Copy [esphome/secrets.example.yaml](esphome/secrets.example.yaml) to `secrets.yaml`, fill it in,
   then flash [esphome/mittzon-listen.yaml](esphome/mittzon-listen.yaml) over USB:
   ```
   esphome run mittzon-listen.yaml
   ```
   Plug the desk in and move it with the handset. The log must show `F2 F2 01 03 ...` frames.
   This firmware never sends anything to the desk.
4. **Full control.** Unplug the desk, add pin 5 → HV2 and LV2 → ESP TX, and flash
   [esphome/mittzon-desk.yaml](esphome/mittzon-desk.yaml).
5. Home Assistant discovers the ESPHome device; add it with the API key from `secrets.yaml`.
6. **Optional:** power the ESP from the box (pin 4 +5 V → ESP 5 V pin). Then **never plug
   USB in at the same time**; update over Wi-Fi only (`esphome run mittzon-desk.yaml --device <ip>`).
   Port F has been powering an AtomS3 Lite without problems.

Do the first movement test with someone next to the desk.

## Home Assistant entities

With `device_name: desk` and friendly name `Desk`:

| Entity | What |
|---|---|
| `cover.desk` | slider, 0 % = lowest limit, 100 % = highest |
| `number.desk_height` | exact target height in cm |
| `sensor.desk_height` | current height in cm |
| `sensor.desk_sit_height`, `_stand_height`, `_position_3_height`, `_position_4_height` | heights stored in M1–M4 |
| `button.desk_sit`, `_stand`, `_position_3`, `_position_4` | go to M1–M4 |
| `button.desk_save_sit`, `_save_stand`, `_save_position_3`, `_save_position_4` | store the current height in M1–M4 (config) |
| `button.desk_step_up`, `_step_down`, `_stop` | small step / stop |
| `button.desk_move_up`, `_move_down` | move to the end (stop with Stop) |
| `sensor.desk_posture` | `sitting` / `standing` (threshold: middle between M1 and M2) |
| `sensor.desk_height_min`, `_height_max` | box limits (diagnostic) |
| `button.desk_refresh`, `button.desk_restart` | re-read limits and presets / restart the ESP (diagnostic) |

M1 is named **Sit** and M2 **Stand**. Rename them in the YAML if you use the presets differently.

The Lovelace pop-up is in [homeassistant/desk-popup.yaml](homeassistant/desk-popup.yaml)
(needs Bubble Card and Mushroom). The time counters are in
[homeassistant/history-stats.yaml](homeassistant/history-stats.yaml).

## Dashboard card

`card/mittzon-desk-card.js` is a plain JS card with no dependencies.

![card](docs/card.png)

1. Copy it to `/config/www/mittzon-desk-card.js`.
2. Add the resource `/local/mittzon-desk-card.js` as a JavaScript module (Settings → Dashboards → Resources).
3. Add the card:

```yaml
type: custom:mittzon-desk-card
prefix: desk            # entity IDs <domain>.desk_<name>, as in mittzon-desk.yaml
presets:                # optional, default Sit (M1) and Stand (M2)
  - {name: Sit, button: button.desk_sit, height: sensor.desk_sit_height,
     today: sensor.desk_sitting_today, icon: mdi:chair-rolling, color: green}
  - {name: Stand, button: button.desk_stand, height: sensor.desk_stand_height,
     today: sensor.desk_standing_today, icon: mdi:human-handsup, color: orange}
  - {name: Low, button: button.desk_position_3, height: sensor.desk_position_3_height,
     icon: mdi:arrow-collapse-down, color: light-blue}
```

- Drag along the arc (or tap it) to pick a height; on release the desk moves there.
- The presets show the time in that posture today (`today:`, optional history_stats sensors from `homeassistant/history-stats.yaml`) or else the stored height. Coloured dots on the arc mark them.
- Stop and the lock are top right; while locked, the arc and presets are disabled.
- The arc turns blue while the desk is moving.

## Gotchas

- **The box falls asleep.** After it has been idle for a while it ignores the first command,
  just like the handset needs a wake-up click. The config sends a harmless settings query first,
  waits 300 ms, then sends the move. If the height has not changed after 1.2 s, it sends the move once more.
- **Never send a second move while the desk is moving.** The box treats it as stop.
  That is why the move is not repeated unconditionally.
- **The component's own height number** reports a fixed 0–100 range to Home Assistant, so values
  above 100 cm are rejected. The config uses its own template number (62–126 cm) instead.
- Limits and presets are read 15 s after boot, so a box that powers up together with the ESP has time to start.
  Press **Refresh** to read them again.
- The travel range here is 62–126 cm. Different frames may differ; the real limits come from the box,
  and `min_cm` / `max_cm` are only the fallback.

## Credits

- [Rocka84/esphome_components](https://github.com/Rocka84/esphome_components): the `jiecang_desk_controller` ESPHome component.
- [j0rdsta/ha-desky](https://github.com/j0rdsta/ha-desky): inspiration for the slider and preset handling.
- Jiecang protocol notes from the Upsy Desky and Desky communities.

## Disclaimer

Not affiliated with IKEA or Jiecang. Opening and wiring into your desk is at your own risk
and may void its warranty. A moving desk can crush things and people: keep the area clear when you automate it.

## License

MIT, see [LICENSE](LICENSE).
