#!/usr/bin/env python3
"""Erzeugt Kobra_S1_Z-Offset.en.json (englischer Flow) aus Kobra_S1_Z-Offset.json.

Aufruf (im Repo-Root):
    python3 tools/build_en_flow.py          # englische Datei neu schreiben
    python3 tools/build_en_flow.py --check  # nur pruefen, ob sie aktuell ist (Exit 1 wenn nicht)

Bricht ab, wenn eine Uebersetzung im deutschen Flow nicht mehr vorkommt, deutscher Text
uebrig bleibt oder sich die deutsche Tab-Info geaendert hat (dann TAB_INFO_EN anpassen
und TAB_INFO_DE_SHA256 aktualisieren).
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "Kobra_S1_Z-Offset.json", ROOT / "Kobra_S1_Z-Offset.en.json"

# Node-Namen (exakt)
NAMES = {
    "Kobra S1 – Z-Offset je Druckplatte über Moonraker (siehe Tab-Info)": "Kobra S1 – Z-offset per build plate via Moonraker (see tab info)",
    "beim Deploy": "on deploy",
    "CONFIG aus Env laden": "load CONFIG from env",
    "alle 2 s": "every 2 s",
    "Abfrage vorbereiten": "prepare query",
    "Status auswerten": "evaluate status",
    "Gcode laden (Ende/Anfang)": "load G-code (end/start)",
    "Platte + Filament lesen": "read plate + filament",
    "SET_GCODE_OFFSET senden": "send SET_GCODE_OFFSET",
    "Antwort prüfen": "check response",
    "Message-ID merken": "remember message ID",
    "HTTP-Fehler": "HTTP error",
    "Drucker nicht erreichbar": "printer unreachable",
}

# Ersetzungen im Code der Function-Nodes (in dieser Reihenfolge, jede muss vorkommen)
CODE = [
    ("// Werte stehen in den Umgebungsvariablen des Tabs (Doppelklick auf Tab -> Umgebungsvariablen)",
     "// Values live in the tab's environment variables (double-click the tab -> Environment variables)"),
    ('// Umgebungsvariable -> Plattenname, wie er im Gcode steht ("; curr_bed_type = ...", immer Englisch)',
     '// Environment variable -> plate name as written in the G-code ("; curr_bed_type = ...", always English)'),
    ("// Leerer Wert = auskommentiert (fuer diese Platte wird kein Offset gesetzt)",
     "// Empty value = disabled (no offset is set for this plate)"),
    ("// Glatte kalte Druckplatte", "// smooth cool plate"),
    ("// Glatte Hochtemperatur-Platte (Effekt-Platten)", "// smooth high temp plate (effect plates)"),
    ("// Texturierte PEI-Platte", "// textured PEI plate"),
    ("// Technische Druckplatte", "// engineering plate"),
    ("// Strukturierte kalte Druckplatte", "// textured cool plate"),
    ("// Kalte Druckplatte (SuperTack)", "// cool plate (SuperTack)"),
    ("// leer -> auskommentiert", "// empty -> disabled"),
    ('// Regeln je Platte + Filament: "Platte|Filament=Wert; ..." (Wert aus/off/-/leer = Offset nicht anfassen)',
     '// Rules per plate + filament: "Plate|Filament=Value; ..." (value off/aus/-/empty = leave offset untouched)'),
    ("// Pruefen (Platzhalter muessen ersetzt sein)", "// Validate (placeholders must be replaced)"),
    ('errors.push("keine OFFSET_*")', 'errors.push("no OFFSET_*")'),
    ('"Kobra CONFIG ungueltig: "', '"Kobra CONFIG invalid: "'),
    ('"CONFIG ungueltig: "', '"CONFIG invalid: "'),
    ("`CONFIG geladen (", "`CONFIG loaded ("),
    (" Regeln` : \"\"})`", " rules` : \"\"})`"),
    ("// Vorige Abfrage noch offen? (max. 30 s warten, dann trotzdem neu)",
     "// Previous query still pending? (wait max. 30 s, then query anyway)"),
    ("// Ausgaenge: [0] Gcode laden (Ende/Anfang), [1] Offset senden, [2] Telegram",
     "// Outputs: [0] load G-code (end/start), [1] send offset, [2] Telegram"),
    ('text:"keine Daten"', 'text:"no data"'),
    ("// Kein Druck -> Job zuruecksetzen", "// Not printing -> reset job"),
    ("// Neuer Druck -> neuen Job anlegen", "// New print -> create new job"),
    ("// 1) Plattentyp + Filamente einmalig vom Dateiende holen,\n"
     "//    Start-Werkzeug (erstes T<n>) vom Dateianfang nur, wenn Platte+Filament-Regeln existieren",
     "// 1) Fetch plate type + filaments once from the end of the file,\n"
     "//    starting tool (first T<n>) from the start of the file only if plate+filament rules exist"),
    ("// 2) Waehrend der ersten Schicht Offset setzen / ueberwachen", "// 2) Set / watch the offset during the first layer"),
    ("\\nRegel ${job.plate} + ${job.filament} = aus.\\nZ-Offset bleibt bei ",
     "\\nRule ${job.plate} + ${job.filament} = off.\\nZ-offset stays at "),
    ('\\nPlattentyp „${job.plate || "unbekannt"}“ nicht in CONFIG.\\nZ-Offset bleibt bei ',
     '\\nPlate type "${job.plate || "unknown"}" not in CONFIG.\\nZ-offset stays at '),
    ("\\nZ-Offset nach ${job.attempts} Versuchen bei ${origin.toFixed(3)} statt ${job.target.toFixed(2)} mm.\\nBitte manuell pruefen!",
     "\\nZ-offset still at ${origin.toFixed(3)} instead of ${job.target.toFixed(2)} mm after ${job.attempts} attempts.\\nPlease check manually!"),
    ('const vorher = job.measured === null ? "passte bereits" : `gemessen ${job.measured.toFixed(3)}`;',
     'const before = job.measured === null ? "already matched" : `measured ${job.measured.toFixed(3)}`;'),
    ("\\nZ-Offset <b>${job.target.toFixed(2)} mm</b> gesetzt\\nPlatte: ${job.plate}",
     "\\nZ-offset <b>${job.target.toFixed(2)} mm</b> set\\nPlate: ${job.plate}"),
    ('" (Regel)"', '" (rule)"'),
    ("\\n(${vorher}, Versuche: ${job.attempts})", "\\n(${before}, attempts: ${job.attempts})"),
    ("// Nach der ersten Schicht nichts mehr anfassen (manuelles Nachregeln bleibt moeglich)",
     "// After the first layer, touch nothing (manual fine-tuning stays possible)"),
    ('// Teile sammeln: "tail" (Platte, Filamente), "head" (Start-Werkzeug, nur bei Regeln)',
     '// Collect parts: "tail" (plate, filaments), "head" (starting tool, only with rules)'),
    ("// Gcode-Text nicht im Kontext behalten", "// don't keep the G-code text in the context"),
    ("// Filament der ersten Schicht = filament_type[Start-Werkzeug]", "// Filament of the first layer = filament_type[starting tool]"),
    ('// null = Regel "aus"', '// null = rule "off"'),
    ('"nicht gefunden"', '"not found"'),
    ('(job.ruleOff ? "Regel aus" : "kein Offset")', '(job.ruleOff ? "rule off" : "no offset")'),
    ('"Fehler " + msg.statusCode', '"Error " + msg.statusCode'),
    ("\\nBefehl fehlgeschlagen (HTTP ${msg.statusCode}):", "\\nCommand failed (HTTP ${msg.statusCode}):"),
    ("// Delete-and-resend: letzte Meldung loeschen, neue senden", "// Delete-and-resend: delete the last message, send the new one"),
    ("// Drucker aus / nicht erreichbar -> nur Status, kein Telegram-Spam", "// Printer off / unreachable -> status only, no Telegram spam"),
    ("// Gcode-Abfrage (Ende/Anfang) fehlgeschlagen -> beim naechsten Poll erneut versuchen",
     "// G-code request (end/start) failed -> retry on the next poll"),
    ('toLocaleTimeString("de-DE")', 'toLocaleTimeString("en-GB")'),
    (': "Fehler"}`', ': "Error"}`'),
]

TAB_INFO_DE_SHA256 = "2ed507e7a6a14de8a25bb9643d43f729141e71b80da688538a42093c078baee5"
TAB_INFO_EN = """Automatically sets the Z-offset on the Kobra S1 (Rinkhals/GoKlipper) depending on the build plate, because the firmware ignores `SET_GCODE_OFFSET` from the print file. Instead, Node-RED sends the command through the Moonraker API – the same way as the Fluidd console.

## How it works
1. **CONFIG** (on deploy): read the values from the **environment variables of this tab** (double-click the tab → *Environment variables*), validate them and store them in `flow.kobra_cfg`. Invalid config → red status, flow stays inactive.
2. **Polling every 2 s**: `print_stats`, `virtual_sdcard`, `gcode_move` from Moonraker.
3. **New print**: load the last 64 KB of the G-code file once (HTTP range) and read `; curr_bed_type = …` and `; filament_type = …`. If there are plate+filament rules, also load the first 128 KB: the first `T<n>` is the starting tool → filament of the first layer. Target offset: matching rule, otherwise plate value.
4. **First layer** (`current_layer == 1`, starts with the skirt): `SET_GCODE_OFFSET Z=<target> MOVE=1` via `/printer/gcode/script`.
5. **Watchdog**: while layer 1 is printing, the offset is set again on a deviation > 0.004 mm (min. 4 s apart, max. 5 attempts).
6. **From layer 2 on**: the flow touches nothing → manual fine-tuning in Fluidd stays possible.
7. **Telegram** (Node-Red Debug bot, delete-and-resend): ✅ set / ℹ️ rule "off" / ⚠️ plate unknown / ❌ error.

Plate type unknown → **nothing** is set (no offset is better than a wrong one).

Note: manual adjustments during layer 1 are reset by the watchdog.

## Environment variables
| Name | Meaning |
|---|---|
| `PRINTER_URL` | Moonraker URL, e.g. `http://192.168.1.50:7125` (replace the placeholder `PRINTER-IP`) |
| `TELEGRAM_CHAT_ID` | Telegram chat ID (replace the placeholder `YOUR_CHAT_ID`) |
| `OFFSET_COOL_PLATE` | Cool Plate – smooth cool plate |
| `OFFSET_HIGH_TEMP_PLATE` | High Temp Plate – smooth high temp plate / effect plates |
| `OFFSET_TEXTURED_PEI_PLATE` | Textured PEI Plate – textured PEI plate |
| `OFFSET_ENGINEERING_PLATE` | Engineering Plate |
| `OFFSET_TEXTURED_COOL_PLATE` | Textured Cool Plate |
| `OFFSET_SUPERTACK_PLATE` | Supertack Plate – cool plate (SuperTack) |
| `OFFSET_PLATE_FILAMENT` | Rules per plate + filament, e.g. `Cool Plate|PETG=off; Textured PEI Plate|PETG=0.15` (empty = none) |
| `ENFORCE_UNTIL_LAYER` | set/watch up to this layer (1) |
| `TOLERANCE_MM` | deviation in mm that triggers setting it again (0.004) |
| `RETRY_MS` | minimum time between attempts (4000) |
| `MAX_ATTEMPTS` | max. attempts, then Telegram warning (5) |
| `TAIL_BYTES` | bytes from the end of the file for plate detection (65536) |

**Offsets:** total Z-offset in mm (dot or comma). **Empty = disabled** → no offset is set for this plate (⚠️ message).

**Rules** (`OFFSET_PLATE_FILAMENT`): `Plate|Filament=Value`, multiple separated by `;`. Plate exactly as in the G-code, filament case-insensitive. Value `off`, `aus`, `-` or empty → leave the offset untouched for this combination (ℹ️ message). Rules take precedence over the plate value.

Template (example values, enter your own): `Cool Plate|PLA=0.17; Cool Plate|PETG=off; Textured PEI Plate|PLA=0.12; Textured PEI Plate|PETG=0.15; Textured PEI Plate|ABS=0.12; Textured PEI Plate|ASA=0.12; Textured PEI Plate|TPU=0.20`

## Measurements (log from Sept 28)
- G9111 sets the offset in several steps (0.02 → 0.12 → 0 → 0.02 → 0.05), stable afterwards.
- `current_layer` jumps to 1 when the skirt starts (no `SET_PRINT_STATS_INFO` needed, GoKlipper evaluates `;LAYER_CHANGE`).

## Changelog
- **v1.3** – Optional rules per plate + filament (`OFFSET_PLATE_FILAMENT`), e.g. leave PETG on the Cool Plate untouched. Filament of the first layer from `filament_type` and the starting tool `T<n>`. English version of the flow.
- **v1.2** – One offset per plate as its own environment variable (empty = off), all Orca plates prepared; placeholders for printer IP and chat ID; variables renamed (`PRINTER_URL`, `TELEGRAM_CHAT_ID`, …).
- **v1.1** – Config moved to tab environment variables (with validation); plate detection is retried after an HTTP error instead of silently getting stuck; status polling skips while the previous request is pending (no request pile-up when the printer is off).
- **v1.0** – First version: plate detection via range request, setting the offset + watchdog in layer 1, Telegram messages."""

# Reste, die auf deutschen Text hindeuten (Werte wie "aus" in der Regel-Liste bleiben erlaubt)
GERMAN = re.compile(r"[äöüßÄÖÜ„“]|\b(nicht|und|oder|bei|nach|fuer|Platte|Regel|Regeln|Fehler|Drucker|Schicht|"
                    r"Versuche|gesetzt|geladen|ungueltig|keine?|leer|bleibt|laden|lesen|senden|merken|pruefen)\b")


def build():
    flow = json.loads(SRC.read_text(encoding="utf-8"))
    tab = flow[0]
    if hashlib.sha256(tab["info"].encode()).hexdigest() != TAB_INFO_DE_SHA256:
        sys.exit("Deutsche Tab-Info geaendert: TAB_INFO_EN anpassen und TAB_INFO_DE_SHA256 aktualisieren.")
    tab["info"] = TAB_INFO_EN

    used = set()
    for n in flow:
        if n.get("type") != "tab" and n.get("name") in NAMES:
            used.add(n["name"])
            n["name"] = NAMES[n["name"]]
        if "func" in n:
            for i, (de, en) in enumerate(CODE):
                if de in n["func"]:
                    used.add(i)
                    n["func"] = n["func"].replace(de, en)
    missing = [k for k in NAMES if k not in used] + [CODE[i][0] for i in range(len(CODE)) if i not in used]
    if missing:
        sys.exit("Nicht mehr im deutschen Flow gefunden:\n  " + "\n  ".join(missing))

    leftovers = [f'{n.get("name", n["id"])}: {m.group(0)!r}' for n in flow if n.get("type") != "global-config"
                 for field in ("name", "func", "info") if isinstance(n.get(field), str)
                 for m in GERMAN.finditer(n[field])]
    if leftovers:
        sys.exit("Deutscher Text uebrig:\n  " + "\n  ".join(leftovers))
    return json.dumps(flow, ensure_ascii=False, indent=4) + "\n"


if __name__ == "__main__":
    out = build()
    if "--check" in sys.argv:
        if not DST.exists() or DST.read_text(encoding="utf-8") != out:
            sys.exit(f"{DST.name} ist nicht aktuell: python3 tools/build_en_flow.py ausfuehren.")
        print(f"{DST.name} ist aktuell.")
    else:
        DST.write_text(out, encoding="utf-8")
        print(f"{DST.name} geschrieben.")
