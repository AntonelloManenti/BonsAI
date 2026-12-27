#!/usr/bin/env bash
set -euo pipefail

# BonsAI — Create .dmg disk image for macOS (darwin)
# Run from the repository root on macOS after `python packaging/build.py`.

APP_PATH="dist/BonsAI.app"
DMG_OUT="dist/installer/BonsAI-0.2.10-beta.1.dmg"
ICON_PNG="assets/brand/bonsai-icon-1024.png"
ICON_ICNS="assets/brand/bonsai-icon.icns"

# Ensure macOS .icns icon exists (auto-generate from 1024px PNG when running on macOS)
if [[ ! -f "$ICON_ICNS" && -f "$ICON_PNG" ]] && command -v sips >/dev/null 2>&1 && command -v iconutil >/dev/null 2>&1; then
  ICONSET_DIR="$(mktemp -d)/bonsai-icon.iconset"
  mkdir -p "$ICONSET_DIR"
  for sz in 16 32 128 256 512; do
    sips -z "$sz" "$sz" "$ICON_PNG" --out "$ICONSET_DIR/icon_${sz}x${sz}.png" >/dev/null
    sz2=$((sz * 2))
    sips -z "$sz2" "$sz2" "$ICON_PNG" --out "$ICONSET_DIR/icon_${sz}x${sz}@2x.png" >/dev/null
  done
  iconutil -c icns "$ICONSET_DIR" -o "$ICON_ICNS"
  rm -rf "$(dirname "$ICONSET_DIR")"
fi

if [[ ! -d "$APP_PATH" ]]; then
  echo "Error: $APP_PATH not found. Run first: python packaging/build.py"
  exit 1
fi

if [[ -f "$ICON_ICNS" && -d "$APP_PATH/Contents/Resources" ]]; then
  cp -f "$ICON_ICNS" "$APP_PATH/Contents/Resources/bonsai-icon.icns"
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
