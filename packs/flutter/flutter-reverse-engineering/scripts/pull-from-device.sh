#!/usr/bin/env bash
# pull-from-device.sh — Pull an APK from a connected Android device via ADB
# Usage: pull-from-device.sh <package_name_or_search> [output_dir] [--device <serial>]
set -euo pipefail

usage() {
  cat <<EOF
Usage: pull-from-device.sh <package_or_search> [output_dir] [OPTIONS]

Pull an APK from a connected Android device via ADB.

Arguments:
  <package_or_search>  Full package name (com.example.app) or search term (e.g., "whatsapp")
  [output_dir]         Where to save the APK (default: ./flutter-re-output)

Options:
  --device <serial>    Target a specific device (from 'adb devices')
  --wireless <ip>      Connect to device wirelessly first (ip:port)
  --list               List all third-party packages on device
  --check-flutter      Check if the pulled app is a Flutter app
  -h, --help           Show this help

Examples:
  pull-from-device.sh com.example.myapp
  pull-from-device.sh "feelins"
  pull-from-device.sh --list
  pull-from-device.sh com.example.app --device 192.168.1.5:5555
  pull-from-device.sh com.example.app --wireless 192.168.1.5
EOF
  exit 0
}

# --- Parse args ---
PACKAGE=""
OUTPUT_DIR="./flutter-re-output"
DEVICE_SERIAL=""
WIRELESS_IP=""
LIST_ONLY=false
CHECK_FLUTTER=false
ADB_ARGS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --device)       DEVICE_SERIAL="$2"; shift 2 ;;
    --wireless)     WIRELESS_IP="$2"; shift 2 ;;
    --list)         LIST_ONLY=true; shift ;;
    --check-flutter) CHECK_FLUTTER=true; shift ;;
    -h|--help)      usage ;;
    -*)             echo "Unknown option: $1"; usage ;;
    *)
      if [[ -z "$PACKAGE" ]]; then
        PACKAGE="$1"
      else
        OUTPUT_DIR="$1"
      fi
      shift
      ;;
  esac
done

# --- Check ADB ---
if ! command -v adb &>/dev/null; then
  echo "Error: ADB is not installed."
  echo "Run the install script: bash scripts/install-adb.sh"
  echo "Or install manually: https://developer.android.com/studio/releases/platform-tools"
  exit 1
fi

# --- Device serial ---
if [[ -n "$DEVICE_SERIAL" ]]; then
  ADB_ARGS+=("-s" "$DEVICE_SERIAL")
fi

# --- Wireless connection ---
if [[ -n "$WIRELESS_IP" ]]; then
  echo "Connecting to device at $WIRELESS_IP..."
  # Try common ADB ports
  if adb connect "${WIRELESS_IP}:5555" 2>/dev/null | grep -q "connected"; then
    DEVICE_SERIAL="${WIRELESS_IP}:5555"
  elif adb connect "${WIRELESS_IP}:5037" 2>/dev/null | grep -q "connected"; then
    DEVICE_SERIAL="${WIRELESS_IP}:5037"
  else
    echo "Error: Could not connect to $WIRELESS_IP"
    echo "Make sure:"
    echo "  1. Phone and computer are on the same WiFi network"
    echo "  2. ADB over WiFi is enabled on the phone"
    echo "  3. Try: adb connect ${WIRELESS_IP}:5555"
    exit 1
  fi
  ADB_ARGS+=("-s" "$DEVICE_SERIAL")
  echo "Connected to $DEVICE_SERIAL"
  echo ""
fi

# --- Check device connection ---
echo "Checking connected devices..."
DEVICES=$(adb devices -l 2>/dev/null | grep -v "^List" | grep -v "^$" || true)

if [[ -z "$DEVICES" ]]; then
  echo "Error: No devices connected."
  echo ""
  echo "For USB connection:"
  echo "  1. Enable USB Debugging (Settings → Developer Options → USB Debugging)"
  echo "  2. Connect phone via USB"
  echo "  3. Accept the USB debugging prompt on your phone"
  echo ""
  echo "For wireless ADB:"
  echo "  1. Enable Wireless Debugging (Settings → Developer Options → Wireless Debugging)"
  echo "  2. Run: pull-from-device.sh --wireless <phone-ip>"
  exit 1
fi

DEVICE_COUNT=$(echo "$DEVICES" | wc -l)
echo "Found $DEVICE_COUNT device(s):"
echo "$DEVICES"
echo ""

# Check for unauthorized devices
if echo "$DEVICES" | grep -q "unauthorized"; then
  echo "WARNING: Device is unauthorized. Check your phone for the USB debugging approval popup."
  exit 1
fi

# If multiple devices and no serial specified
if [[ $DEVICE_COUNT -gt 1 && -z "$DEVICE_SERIAL" ]]; then
  echo "Multiple devices found. Please specify one with --device <serial>"
  echo "Available serials:"
  echo "$DEVICES" | awk '{print "  " $1}'
  exit 1
fi

# --- List packages mode ---
if [[ "$LIST_ONLY" == true ]]; then
  echo "Third-party packages on device:"
  echo "================================"
  adb "${ADB_ARGS[@]}" shell pm list packages -3 | sed 's/package://' | sort
  exit 0
fi

# --- Need a package ---
if [[ -z "$PACKAGE" ]]; then
  echo "Error: No package name or search term provided."
  usage
fi

# --- Find the package ---
echo "Searching for '$PACKAGE'..."

# Try exact match first
if adb "${ADB_ARGS[@]}" shell pm list packages | grep -q "^package:${PACKAGE}$"; then
  FOUND_PACKAGE="$PACKAGE"
  echo "Exact match: $FOUND_PACKAGE"
else
  # Search by partial match
  MATCHES=$(adb "${ADB_ARGS[@]}" shell pm list packages | sed 's/package://' | grep -i "$PACKAGE" || true)

  if [[ -z "$MATCHES" ]]; then
    echo "No packages found matching '$PACKAGE'"
    echo ""
    echo "Try: pull-from-device.sh --list  (to see all installed packages)"
    exit 1
  fi

  MATCH_COUNT=$(echo "$MATCHES" | wc -l)
  if [[ $MATCH_COUNT -eq 1 ]]; then
    FOUND_PACKAGE="$MATCHES"
    echo "Found: $FOUND_PACKAGE"
  else
    echo "Multiple matches found:"
    echo "$MATCHES" | nl
    echo ""
    echo "Please use the full package name. Example:"
    echo "  pull-from-device.sh $(echo "$MATCHES" | head -1)"
    exit 1
  fi
fi

echo ""

# --- Get APK path(s) ---
echo "Getting APK path..."
APK_PATHS=$(adb "${ADB_ARGS[@]}" shell pm path "$FOUND_PACKAGE" | sed 's/package://' | tr -d '\r')

if [[ -z "$APK_PATHS" ]]; then
  echo "Error: Could not find APK path for $FOUND_PACKAGE"
  exit 1
fi

PATH_COUNT=$(echo "$APK_PATHS" | wc -l)
echo "Found $PATH_COUNT APK part(s)"

# --- Pull APK(s) ---
mkdir -p "$OUTPUT_DIR"

if [[ $PATH_COUNT -eq 1 ]]; then
  # Single APK
  APK_FILE="$OUTPUT_DIR/${FOUND_PACKAGE}.apk"
  echo "Pulling APK..."
  adb "${ADB_ARGS[@]}" pull "$(echo "$APK_PATHS" | tr -d '\r')" "$APK_FILE"
  echo ""
  echo "Saved to: $APK_FILE"
else
  # Split APKs
  echo "Split APK detected — pulling all parts..."
  SPLIT_DIR="$OUTPUT_DIR/${FOUND_PACKAGE}-split"
  mkdir -p "$SPLIT_DIR"

  COUNTER=0
  while IFS= read -r apk_path; do
    apk_path=$(echo "$apk_path" | tr -d '\r')
    PART_NAME=$(basename "$apk_path")
    echo "  Pulling: $PART_NAME"
    adb "${ADB_ARGS[@]}" pull "$apk_path" "$SPLIT_DIR/$PART_NAME"
    ((COUNTER++))
  done <<< "$APK_PATHS"

  echo ""
  echo "Pulled $COUNTER APK parts to: $SPLIT_DIR/"

  # Use base.apk as the main APK for analysis
  APK_FILE=$(find "$SPLIT_DIR" -name "base.apk" 2>/dev/null | head -1)
  if [[ -z "$APK_FILE" ]]; then
    # Use the largest APK
    APK_FILE=$(find "$SPLIT_DIR" -name "*.apk" -print0 | xargs -0 ls -S | head -1)
  fi
  echo "Primary APK for analysis: $APK_FILE"
fi

# --- Flutter check ---
if [[ "$CHECK_FLUTTER" == true || true ]]; then
  echo ""
  echo "Checking if this is a Flutter app..."

  # Quick check via unzip listing
  IS_FLUTTER=false
  if unzip -l "$APK_FILE" 2>/dev/null | grep -q "libflutter.so"; then
    IS_FLUTTER=true
    echo "  [x] libflutter.so found — Flutter engine detected"
  fi
  if unzip -l "$APK_FILE" 2>/dev/null | grep -q "flutter_assets"; then
    IS_FLUTTER=true
    echo "  [x] flutter_assets found — Flutter assets detected"
  fi
  if unzip -l "$APK_FILE" 2>/dev/null | grep -q "libapp.so"; then
    IS_FLUTTER=true
    echo "  [x] libapp.so found — Compiled Dart code detected"
  fi

  if [[ "$IS_FLUTTER" == true ]]; then
    echo ""
    echo "✓ This IS a Flutter app!"
  else
    echo ""
    echo "✗ This does NOT appear to be a Flutter app."
    echo "  It may be native Android (Java/Kotlin) or React Native."
  fi
fi

echo ""
echo "=== Done ==="
echo "APK saved to: $APK_FILE"
echo ""
echo "Next step: Run the analysis script:"
echo "  bash scripts/analyze-flutter-apk.sh \"$APK_FILE\""
