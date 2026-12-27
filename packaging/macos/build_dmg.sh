#!/usr/bin/env bash
set -euo pipefail

# BonsAI — Create .dmg disk image for macOS (darwin) supporting side-by-side Stable & Beta.
# Reads version and channel directly from version.json.

APP_VERSION="$(python3 -c 'import json; print(json.load(open("version.json"))["version"])')"
APP_CHANNEL="$(python3 -c 'import json; d=json.load(open("version.json")); print("beta" if d.get("channel")=="beta" or "-beta" in d.get("version","") else "stable")')"

if [[ "$APP_CHANNEL" == "beta" ]]; then
  APP_NAME="BonsAI Beta"
  ICON_STEM="bonsai-icon-beta"
  DMG_OUT="dist/installer/BonsAI-Beta-${APP_VERSION}.dmg"
else
  APP_NAME="BonsAI"
  ICON_STEM="bonsai-icon"
  DMG_OUT="dist/installer/BonsAI-${APP_VERSION}.dmg"
fi

APP_PATH="dist/${APP_NAME}.app"
ICON_PNG="assets/brand/${ICON_STEM}-1024.png"
ICON_ICNS="assets/brand/${ICON_STEM}.icns"

# Ensure macOS .icns icon exists (auto-generate from 1024px PNG when running on macOS)
if [[ ! -f "$ICON_ICNS" && -f "$ICON_PNG" ]] && command -v sips >/dev/null 2>&1 && command -v iconutil >/dev/null 2>&1; then
  ICONSET_DIR="$(mktemp -d)/${ICON_STEM}.iconset"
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
  cp -f "$ICON_ICNS" "$APP_PATH/Contents/Resources/${ICON_STEM}.icns"
fi

mkdir -p "$(dirname "$DMG_OUT")"
rm -f "$DMG_OUT"

hdiutil create \
  -volname "$APP_NAME" \
  -srcfolder "$APP_PATH" \
  -ov \
  -format UDZO \
  "$DMG_OUT"

echo "macOS installer created: $DMG_OUT"
