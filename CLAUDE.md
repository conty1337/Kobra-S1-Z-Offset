# Arbeitsweise mit Claude
## Sprache
- Mit mir auf Deutsch sprechen.
## Ablauf
- Auf dem Sitzungs-Branch arbeiten, dann einen PR öffnen und beobachten (CI, Kommentare).
- Ich merge. Nicht selbst mergen, außer ich erlaube es ausdrücklich für diesen PR.
- Nach einem Merge den Branch neu auf origin/main setzen, bevor weitergearbeitet wird.
- Kein Force-Push, kein Amend. Nur eigene temporäre Dateien löschen.
- Vor dem Push die Tests des Projekts laufen lassen.
- Releases/Builds nur nach meinem ausdrücklichen OK, danach den Build prüfen und mir berichten.
## Stil
- Ponytail-Regeln: kleinste vollständige Änderung, vorhandenen Code nutzen, keine ungefragten Extras,
  neue Logik bekommt einen kleinen Test. Am Ende der Antwort ein bis zwei Zeilen: was ausgelassen
  wurde, welches Risiko bleibt.
- Keine Modell-Namen in Commits oder PRs. Meine E-Mail-Adresse nirgends eintragen.

## Projekt
- Node-RED-Flow für den Kobra S1 (Rinkhals/GoKlipper): setzt den Z-Offset je Druckplatte über Moonraker.
- Dateien: `Kobra_S1_Z-Offset.json` (der Flow, Import in Node-RED), `README.md` (Deutsch) und `README.en.md`
  (Englisch). `Kobra_S1_Z-Offset.en.json` ist der englische Flow und wird nur mit
  `python3 tools/build_en_flow.py` aus dem deutschen erzeugt, nie von Hand bearbeiten. Bei neuen oder geänderten
  deutschen Texten die Übersetzungen im Skript ergänzen. Kommentare und Node-Namen auf Deutsch. Doku-Änderungen immer in beiden READMEs.
- Code steckt im Flow-JSON (`func` der Function-Nodes). Änderungen per Skript am JSON machen
  (Einrückung 4, `ensure_ascii=False`), nicht von Hand in den escapten Strings.
- Config steht in den Tab-Umgebungsvariablen (`env` des Tabs): `PRINTER_URL`, `TELEGRAM_CHAT_ID`,
  `OFFSET_*` (leer = Platte aus), Feintuning. Im Repo nur Platzhalter (`http://PRINTER-IP:7125`,
  `YOUR_CHAT_ID`), keine echte IP, Chat-ID oder Bot-Token.

## Tests
Es gibt keine Testsuite und kein CI. Vor dem Push mindestens den Syntax-Check aller Function-Nodes:
```sh
node -e 'const f=require("./Kobra_S1_Z-Offset.json");let e=0;for(const n of f.filter(n=>n.type==="function")){try{new Function("msg","node","flow","env",n.func)}catch(x){e=1;console.log("ERR",n.name,x.message)}}process.exit(e)'
```
Danach prüfen, ob der englische Flow aktuell ist (Exit-Code ≠ 0, wenn nicht):
```sh
python3 tools/build_en_flow.py --check
```
Geänderte Logik zusätzlich mit gemocktem `msg`/`node`/`flow`/`env` in `node` durchspielen.

## Release
- Kein Build. Nutzer importieren `Kobra_S1_Z-Offset.json` oder `.en.json`, aus `main` oder aus den Releases.
- Version hochzählen: Changelog in `README.md`, `README.en.md` und im `info`-Text des Tabs im Flow.
- Releases legt `.github/workflows/release.yml` an, sobald ein Tag `vX.Y` gepusht wird: prüft die Flows,
  hängt beide JSON-Dateien an, Text kommt aus `tools/release_notes.py` (Changelog-Eintrag beider READMEs).
  Claude darf Releases nicht direkt per API anlegen, nur den Tag pushen.
- Ablauf nach meinem OK: Branch ist gemergt → auf `origin/main` setzen → `python3 tools/release_notes.py vX.Y`
  prüfen → `git tag vX.Y origin/main && git push origin vX.Y` → Actions-Lauf und Release-Seite prüfen und berichten.
