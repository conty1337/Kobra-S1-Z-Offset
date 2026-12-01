# Kobra S1 – Z-offset per build plate (Node-RED)

**English** | [Deutsch](README.md)

Node-RED flow that automatically sets the Z-offset on the **Anycubic Kobra S1** running **Rinkhals/GoKlipper** to match the build plate in use.

The firmware ignores `SET_GCODE_OFFSET` from the print file. That's why the flow sends the command through the **Moonraker API** (`/printer/gcode/script`), the same way the Fluidd console does.

> There are two versions of the flow with the same function: [`Kobra_S1_Z-Offset.en.json`](Kobra_S1_Z-Offset.en.json) (English node names, status texts and Telegram messages) and [`Kobra_S1_Z-Offset.json`](Kobra_S1_Z-Offset.json) (German). The environment variables are the same in both.

## How it works

1. **CONFIG** (on deploy): The values are read from the tab's environment variables, validated and stored in `flow.kobra_cfg`. If the config is invalid, the node shows a red status and the flow stays inactive.
2. **Polling every 2 s**: The flow queries `print_stats`, `virtual_sdcard` and `gcode_move` from Moonraker. While a request is still pending, no new one is started.
3. **New print**: The last 64 KB of the G-code file are loaded once (HTTP range request). From these, `; curr_bed_type = …` and `; filament_type = …` (OrcaSlicer) are read. If there are [rules per plate + filament](#optional-rules-per-plate--filament), the flow also loads the first 128 KB. The first `T<n>` in there is the starting tool and determines the filament of the first layer. The target offset comes from a matching rule, otherwise from the plate's `OFFSET_*` variable.
4. **First layer** (`current_layer == 1`, starts with the skirt): The flow sends `SET_GCODE_OFFSET Z=<target> MOVE=1`.
5. **Watchdog**: As long as layer 1 is printing, the offset is set again whenever it deviates by more than the tolerance (minimum interval and maximum number of attempts are configurable).
6. **From layer 2 on**: The flow doesn't touch anything. You can still fine-tune manually in Fluidd.
7. **Telegram** (delete-and-resend, so only the latest message stays): ✅ set / ℹ️ rule "off" / ⚠️ plate unknown / ❌ error.

If the plate type is unknown, **nothing** is set. No offset is better than a wrong one.

> Note: If you adjust the offset manually during layer 1, the watchdog resets it.

## Requirements

- Node-RED ≥ 3.x
- [`node-red-contrib-telegrambot`](https://flows.nodered.org/node/node-red-contrib-telegrambot) (tested with 19.0.3)
- Moonraker reachable on the printer (default port `7125`)
- Print files from **OrcaSlicer** (because of `; curr_bed_type = …` in the G-code)

## Installation

1. In Node-RED, import [`Kobra_S1_Z-Offset.en.json`](Kobra_S1_Z-Offset.en.json) via **Menu → Import**. Import only one of the two versions.
2. Enter the **bot token** in the Telegram bot config node (`Node-Red Debug`). The token is not part of the export. Optionally, add your chat ID under *Chat IDs* as an allowed user.
3. Double-click the **Kobra S1 Z-Offset** tab to open its **environment variables**, replace the placeholders and adjust the offsets (see below).
4. **Deploy**. The node `load CONFIG from env` should show a green "CONFIG loaded (…)" with the active plates.

## Configuration (tab environment variables)

Double-click the **Kobra S1 Z-Offset** tab → **Environment variables**.

### Required: replace the placeholders

| Name | Placeholder | Example |
|---|---|---|
| `PRINTER_URL` | `http://PRINTER-IP:7125` | `http://192.168.1.50:7125` (Moonraker) |
| `TELEGRAM_CHAT_ID` | `YOUR_CHAT_ID` | `123456789` (groups: negative number) |

As long as a placeholder is still there, `load CONFIG from env` shows a red status and the flow stays inactive.

### Z-offset per build plate

Each plate has its own variable. The value is the **total Z-offset in mm** (dot or comma). **An empty field means the plate is disabled**: no offset is set for it, and you get a ⚠️ message.

| Variable | Orca name (`curr_bed_type`) | Default |
|---|---|---|
| `OFFSET_COOL_PLATE` | `Cool Plate` | `0.17` |
| `OFFSET_HIGH_TEMP_PLATE` | `High Temp Plate` (incl. effect plates) | `0.17` |
| `OFFSET_TEXTURED_PEI_PLATE` | `Textured PEI Plate` | `0.12` |
| `OFFSET_ENGINEERING_PLATE` | `Engineering Plate` | *empty* |
| `OFFSET_TEXTURED_COOL_PLATE` | `Textured Cool Plate` | *empty* |
| `OFFSET_SUPERTACK_PLATE` | `Supertack Plate` | *empty* |

The defaults are the values for my printer. Only enter a plate once you've measured its value. The mapping from variable to Orca name is at the top of the function node `load CONFIG from env` (`PLATES`), where you can add more plates if needed.

### Optional: rules per plate + filament

If you print different filaments on the same plate, e.g. PLA and PETG on the Cool Plate, you can set a separate offset for each combination, or leave the offset untouched for it. Use the variable `OFFSET_PLATE_FILAMENT` (empty by default):

```
Cool Plate|PETG=off; Textured PEI Plate|PETG=0.15
```

**Copy-paste template** with PLA, PETG, ABS, ASA and TPU. The numbers are only examples. Enter your own measured values and delete the combinations you don't need:

```
Cool Plate|PLA=0.17; Cool Plate|PETG=off; Textured PEI Plate|PLA=0.12; Textured PEI Plate|PETG=0.15; Textured PEI Plate|ABS=0.12; Textured PEI Plate|ASA=0.12; Textured PEI Plate|TPU=0.20
```

Other filaments (e.g. `PC`, `PA`, `PLA-CF`) work the same way. They just have to match `filament_type` in Orca.

- Format `Plate|Filament=Value`, multiple entries separated by `;`.
- The plate must match one of the Orca names in the table above exactly. The filament (`filament_type` from Orca, e.g. `PLA`, `PETG`) is case-insensitive.
- Value in mm (dot or comma). `off`, `aus`, `-` or empty means: the offset is left untouched for this combination, and you get an ℹ️ message.
- A rule takes precedence over the plate value. Without a matching rule, the plate value applies as before.
- An invalid entry makes the whole config invalid (red status).
- Without rules, the flow doesn't load the start of the file at all and behaves exactly like v1.2.

If a file uses several filaments, the filament of the first `T<n>` in the G-code counts. If there is none (e.g. with other slicers), only the plate value applies.

### Optional: fine-tuning

| Name | Default | Meaning |
|---|---|---|
| `ENFORCE_UNTIL_LAYER` | `1` | Set/watch up to this layer |
| `TOLERANCE_MM` | `0.004` | Deviation in mm that triggers setting it again |
| `RETRY_MS` | `4000` | Minimum time between two attempts |
| `MAX_ATTEMPTS` | `5` | Then give up and send a Telegram warning |
| `TAIL_BYTES` | `65536` | Bytes loaded from the end of the file (plate detection) |

## Measurements (log from Sept 28)

- `G9111` sets the offset in several steps (0.02 → 0.12 → 0 → 0.02 → 0.05), after that it stays stable. That's why the watchdog exists.
- `current_layer` jumps to 1 when the skirt starts. `SET_PRINT_STATS_INFO` isn't needed, because GoKlipper evaluates `;LAYER_CHANGE`.

## Changelog

- **v1.3** – Optional rules per plate + filament (`OFFSET_PLATE_FILAMENT`), e.g. leave PETG on the Cool Plate untouched. The filament of the first layer comes from `filament_type` and the starting tool `T<n>`. English version of the flow (`Kobra_S1_Z-Offset.en.json`) and English README.
- **v1.2**
  - Each plate has its own environment variable (empty = disabled). All Orca plates are prepared.
  - Placeholders for the printer IP and Telegram chat ID.
  - Variables renamed (`PRINTER_URL`, `TELEGRAM_CHAT_ID`, `OFFSET_*`, …).
- **v1.1**
  - Config moved to tab environment variables, validated on deploy.
  - Plate detection is retried after an HTTP error instead of silently getting stuck.
  - Status polling is skipped while the previous request is still pending, so requests don't pile up when the printer is off.
- **v1.0** – First version: plate detection via range request, setting the offset plus watchdog in layer 1, Telegram messages.

## License

[MIT](LICENSE)
