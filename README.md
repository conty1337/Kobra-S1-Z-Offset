# Kobra S1 – Z-Offset je Druckplatte (Node-RED)

[English](README.en.md) | **Deutsch**

Node-RED-Flow, der beim **Anycubic Kobra S1** mit **Rinkhals/GoKlipper** den Z-Offset automatisch passend zur eingelegten Druckplatte setzt.

Die Firmware ignoriert `SET_GCODE_OFFSET` aus der Druckdatei. Der Flow schickt den Befehl deshalb über die **Moonraker-API** (`/printer/gcode/script`), also auf demselben Weg wie die Fluidd-Konsole.

## Funktionsweise

1. **CONFIG** (beim Deploy): Die Werte werden aus den Umgebungsvariablen des Tabs gelesen, geprüft und in `flow.kobra_cfg` abgelegt. Bei ungültiger Config zeigt die Node einen roten Status und der Flow bleibt inaktiv.
2. **Polling alle 2 s**: Der Flow fragt `print_stats`, `virtual_sdcard` und `gcode_move` von Moonraker ab. Solange eine Abfrage noch offen ist, wird keine neue gestartet.
3. **Neuer Druck**: Einmalig werden die letzten 64 KB der Gcode-Datei geladen (HTTP-Range-Request). Daraus werden `; curr_bed_type = …` und `; filament_type = …` (OrcaSlicer) gelesen. Gibt es [Regeln je Platte + Filament](#optional-regeln-je-platte--filament), lädt der Flow zusätzlich die ersten 128 KB. Das erste `T<n>` darin ist das Start-Werkzeug und bestimmt das Filament der ersten Schicht. Der Ziel-Offset kommt aus einer passenden Regel, sonst aus der `OFFSET_*`-Variable der Platte.
4. **Erste Schicht** (`current_layer == 1`, beginnt mit dem Skirt): Der Flow sendet `SET_GCODE_OFFSET Z=<Ziel> MOVE=1`.
5. **Wächter**: Solange Schicht 1 läuft, wird der Offset bei einer Abweichung über der Toleranz neu gesetzt (Mindestabstand und Höchstzahl der Versuche sind einstellbar).
6. **Ab Schicht 2**: Der Flow fasst nichts mehr an. Manuelles Nachregeln in Fluidd bleibt möglich.
7. **Telegram** (delete-and-resend, es bleibt also nur die letzte Meldung stehen): ✅ gesetzt / ℹ️ Regel „aus“ / ⚠️ Platte unbekannt / ❌ Fehler.

Ist der Plattentyp unbekannt, wird **nichts** gesetzt. Lieber gar kein Offset als ein falscher.

> Hinweis: Wer während Schicht 1 manuell nachregelt, wird vom Wächter zurückgesetzt.

## Voraussetzungen

- Node-RED ≥ 3.x
- [`node-red-contrib-telegrambot`](https://flows.nodered.org/node/node-red-contrib-telegrambot) (getestet mit 19.0.3)
- Moonraker auf dem Drucker erreichbar (Standard-Port `7125`)
- Druckdateien aus **OrcaSlicer** (wegen `; curr_bed_type = …` im Gcode)

## Installation

1. In Node-RED über **Menü → Importieren** die Datei [`Kobra_S1_Z-Offset.json`](Kobra_S1_Z-Offset.json) importieren (deutsch). Eine englische Fassung mit gleicher Funktion ist [`Kobra_S1_Z-Offset.en.json`](Kobra_S1_Z-Offset.en.json). Importiere nur eine der beiden.
2. In der Telegram-Bot-Config-Node (`Node-Red Debug`) den **Bot-Token** eintragen. Der Token ist nicht im Export enthalten. Unter *Chat-IDs* kannst du optional deine Chat-ID als Freigabe eintragen.
3. Mit einem Doppelklick auf den Tab **Kobra S1 Z-Offset** die **Umgebungsvariablen** öffnen, die Platzhalter ersetzen und die Offsets anpassen (siehe unten).
4. **Deploy**. Die Node `CONFIG aus Env laden` sollte grün „CONFIG geladen (…)“ mit den aktiven Platten anzeigen.

## Konfiguration (Tab-Umgebungsvariablen)

Doppelklick auf den Tab **Kobra S1 Z-Offset** → **Umgebungsvariablen**.

### Pflicht: Platzhalter ersetzen

| Name | Platzhalter | Beispiel |
|---|---|---|
| `PRINTER_URL` | `http://PRINTER-IP:7125` | `http://192.168.1.50:7125` (Moonraker) |
| `TELEGRAM_CHAT_ID` | `YOUR_CHAT_ID` | `123456789` (Gruppen: negative Zahl) |

Solange ein Platzhalter drinsteht, zeigt `CONFIG aus Env laden` einen roten Status und der Flow bleibt inaktiv.

### Z-Offset je Druckplatte

Jede Platte hat eine eigene Variable. Der Wert ist der **Gesamt-Z-Offset in mm** (Punkt oder Komma). **Ist das Feld leer, gilt die Platte als auskommentiert**: Für sie wird kein Offset gesetzt, und es kommt eine ⚠️-Meldung.

| Variable | Orca-Name (`curr_bed_type`) | Bezeichnung in Orca | Standard |
|---|---|---|---|
| `OFFSET_COOL_PLATE` | `Cool Plate` | Glatte kalte Druckplatte | `0.17` |
| `OFFSET_HIGH_TEMP_PLATE` | `High Temp Plate` | Glatte Hochtemperatur-Platte (Effekt-Platten) | `0.17` |
| `OFFSET_TEXTURED_PEI_PLATE` | `Textured PEI Plate` | Texturierte PEI-Platte | `0.12` |
| `OFFSET_ENGINEERING_PLATE` | `Engineering Plate` | Technische Druckplatte | *leer* |
| `OFFSET_TEXTURED_COOL_PLATE` | `Textured Cool Plate` | Strukturierte kalte Druckplatte | *leer* |
| `OFFSET_SUPERTACK_PLATE` | `Supertack Plate` | Kalte Druckplatte (SuperTack) | *leer* |

Trag eine Platte erst ein, wenn du ihren Wert ermittelt hast. Die Zuordnung von Variable zu Orca-Name steht oben in der Function-Node `CONFIG aus Env laden` (`PLATES`). Dort lassen sich bei Bedarf weitere Platten ergänzen.

### Optional: Regeln je Platte + Filament

Druckst du verschiedene Filamente auf derselben Platte, z. B. PLA und PETG auf der Cool Plate, kannst du je Kombination einen eigenen Offset festlegen oder den Offset dort gar nicht anfassen lassen. Das geht über die Variable `OFFSET_PLATE_FILAMENT` (standardmäßig leer):

```
Cool Plate|PETG=aus; Textured PEI Plate|PETG=0.15
```

**Vorlage zum Kopieren** mit PLA, PETG, ABS, ASA und TPU. Die Zahlen sind nur Beispiele, trag deine eigenen ermittelten Werte ein und lösch Kombinationen, die du nicht brauchst:

```
Cool Plate|PLA=0.17; Cool Plate|PETG=aus; Textured PEI Plate|PLA=0.12; Textured PEI Plate|PETG=0.15; Textured PEI Plate|ABS=0.12; Textured PEI Plate|ASA=0.12; Textured PEI Plate|TPU=0.20
```

Weitere Filamente (z. B. `PC`, `PA`, `PLA-CF`) gehen genauso, sie müssen nur so heißen wie `filament_type` in Orca.

- Format `Platte|Filament=Wert`, mehrere Einträge mit `;` getrennt.
- Die Platte muss exakt einem Orca-Namen aus der Tabelle oben entsprechen. Beim Filament (`filament_type` aus Orca, z. B. `PLA`, `PETG`) spielt Groß-/Kleinschreibung keine Rolle.
- Wert in mm (Punkt oder Komma). `aus`, `off`, `-` oder leer bedeutet: Bei dieser Kombination wird der Offset nicht angefasst, und es kommt eine ℹ️-Meldung.
- Eine Regel hat Vorrang vor dem Plattenwert. Ohne passende Regel gilt wie bisher der Plattenwert.
- Ein ungültiger Eintrag macht die ganze Config ungültig (roter Status).
- Ohne Regeln lädt der Flow den Dateianfang gar nicht und verhält sich genau wie v1.2.

Bei mehreren Filamenten in einer Datei gilt das Filament des ersten `T<n>` im Gcode. Fehlt das (z. B. bei anderen Slicern), greift nur der Plattenwert.

### Optional: Feintuning

| Name | Standard | Bedeutung |
|---|---|---|
| `ENFORCE_UNTIL_LAYER` | `1` | Bis zu dieser Schicht setzen/überwachen |
| `TOLERANCE_MM` | `0.004` | Abweichung in mm, ab der neu gesetzt wird |
| `RETRY_MS` | `4000` | Mindestabstand zwischen zwei Setz-Versuchen |
| `MAX_ATTEMPTS` | `5` | Danach Abbruch und Telegram-Warnung |
| `TAIL_BYTES` | `65536` | So viele Bytes vom Dateiende laden (Plattenerkennung) |

## Messwerte (Log 28.09.)

- `G9111` setzt den Offset in mehreren Schritten (0,02 → 0,12 → 0 → 0,02 → 0,05), danach ist er stabil. Deshalb gibt es den Wächter.
- `current_layer` springt beim Beginn des Skirts auf 1. `SET_PRINT_STATS_INFO` ist nicht nötig, weil GoKlipper `;LAYER_CHANGE` auswertet.

## Changelog

- **v1.3** – Optionale Regeln je Platte + Filament (`OFFSET_PLATE_FILAMENT`), z. B. PETG auf der Cool Plate nicht anfassen. Das Filament der ersten Schicht kommt aus `filament_type` und dem Start-Werkzeug `T<n>`. Englische Fassung des Flows (`Kobra_S1_Z-Offset.en.json`) und englische README.
- **v1.2**
  - Jede Platte hat eine eigene Umgebungsvariable (leer = auskommentiert). Alle Orca-Platten sind vorbereitet.
  - Platzhalter für Drucker-IP und Telegram-Chat-ID.
  - Variablen umbenannt (`PRINTER_URL`, `TELEGRAM_CHAT_ID`, `OFFSET_*`, …).
- **v1.1**
  - Config in Tab-Umgebungsvariablen ausgelagert, mit Prüfung beim Deploy.
  - Plattenerkennung wird bei einem HTTP-Fehler erneut versucht, statt still hängen zu bleiben.
  - Status-Abfrage wird übersprungen, solange die vorige noch läuft. So stauen sich bei ausgeschaltetem Drucker keine Requests.
- **v1.0** – Erste Version: Plattenerkennung per Range-Request, Offset-Setzen und Wächter in Schicht 1, Telegram-Meldungen.

## Lizenz

[MIT](LICENSE)
