#!/usr/bin/env bash
set -euo pipefail

# BonsAI — Creazione immagine disco .dmg per macOS (darwin)
# Eseguire dalla root del progetto su macOS dopo `python packaging/build.py`.

APP_PATH="dist/BonsAI.app"
DMG_OUT="dist/installer/BonsAI-0.2.10-beta.1.dmg"

if [[ ! -d "$APP_PATH" ]]; then
  echo "Errore: $APP_PATH non trovato. Esegui prima: python packaging/build.py"
  exit 1
fi

mkdir -p "$(dirname "$DMG_OUT")"
rm -f "$DMG_OUT"

hdiutil create \
  -volname "BonsAI" \
  -srcfolder "$APP_PATH" \
  -ov \
  -format UDZO \
  "$DMG_OUT"

echo "Installer macOS creato: $DMG_OUT"
