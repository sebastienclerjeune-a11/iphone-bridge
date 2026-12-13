#!/usr/bin/env bash
# Builds an UNSIGNED .ipa on macOS (local Mac or a GitHub Actions macOS runner).
# Sideloadly re-signs it on Windows with your Apple ID.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/ios"

if ! command -v xcodegen >/dev/null 2>&1; then
  echo "Falta xcodegen. Instálalo con: brew install xcodegen" >&2
  exit 1
fi

echo "==> Versiones"
xcodebuild -version
xcodegen --version
swift --version || true

echo "==> Generando proyecto Xcode"
xcodegen generate

echo "==> Compilando (sin firma)"
rm -rf build
xcodebuild \
  -project iPhoneBridge.xcodeproj \
  -scheme iPhoneBridge \
  -configuration Release \
  -sdk iphoneos \
  -destination 'generic/platform=iOS' \
  -derivedDataPath build/DerivedData \
  build \
  CODE_SIGNING_ALLOWED=NO \
  CODE_SIGNING_REQUIRED=NO \
  CODE_SIGN_IDENTITY=""

APP_PATH="build/DerivedData/Build/Products/Release-iphoneos/iPhoneBridge.app"
if [ ! -d "$APP_PATH" ]; then
  echo "No se encontró la app compilada en $APP_PATH" >&2
  exit 1
fi

EXTENSION_PATH="$APP_PATH/PlugIns/BroadcastExtension.appex"
if [ ! -d "$EXTENSION_PATH" ]; then
  echo "La app no incluye BroadcastExtension.appex en $EXTENSION_PATH" >&2
  exit 1
fi

if grep -q "IB-AAAA-AAAA-AAAA-AAAA-AAAA-AAAA-AA" "$APP_PATH/iPhoneBridge" 2>/dev/null; then
  echo "AVISO: el IPA usa el código de emparejamiento de ejemplo." >&2
fi

echo "==> Empaquetando .ipa sin firmar"
rm -rf build/Payload build/iPhoneBridge-unsigned.ipa
mkdir -p build/Payload
cp -R "$APP_PATH" build/Payload/
(cd build && zip -qry iPhoneBridge-unsigned.ipa Payload)

echo ""
echo "Listo: $ROOT/ios/build/iPhoneBridge-unsigned.ipa"
