#!/usr/bin/env bash
# analyze-flutter-apk.sh — Extract and analyze a Flutter APK's contents
# Usage: analyze-flutter-apk.sh <apk_path> [output_dir]
set -euo pipefail

usage() {
  cat <<EOF
Usage: analyze-flutter-apk.sh <apk_path> [output_dir]

Extract and analyze a Flutter APK file. Detects if it's a Flutter app,
extracts assets, native libraries, and runs string analysis on libapp.so.

Arguments:
  <apk_path>     Path to the .apk or .xapk file
  [output_dir]   Output directory (default: <filename>-flutter-analysis)

Output structure:
  <output_dir>/
  ├── extracted/            # Full APK contents
  ├── dart_strings.txt      # All strings from libapp.so
  ├── api_urls.txt          # Discovered API endpoints
  ├── packages.txt          # Detected Dart packages
  ├── class_names.txt       # Detected class/type names
  ├── routes.txt            # Screen/route names
  ├── error_messages.txt    # Error strings (reveal business logic)
  ├── storage_keys.txt      # SharedPreferences/storage keys
  ├── potential_secrets.txt  # Potential hardcoded secrets (REVIEW!)
  ├── firebase_strings.txt  # Firebase/Google config strings
  ├── native_libs.txt       # List of all native libraries
  ├── permissions.txt       # Extracted permissions
  └── analysis_summary.txt  # Quick summary of findings
EOF
  exit 0
}

[[ "${1:-}" == "-h" || "${1:-}" == "--help" ]] && usage
[[ -z "${1:-}" ]] && { echo "Error: No APK path provided."; usage; }

APK_PATH="$1"
if [[ ! -f "$APK_PATH" ]]; then
  echo "Error: File not found: $APK_PATH"
  exit 1
fi

EXT="${APK_PATH##*.}"
EXT_LOWER=$(echo "$EXT" | tr '[:upper:]' '[:lower:]')
BASENAME=$(basename "$APK_PATH" ".$EXT_LOWER")

OUTPUT_DIR="${2:-${BASENAME}-flutter-analysis}"
mkdir -p "$OUTPUT_DIR"

echo "=== Flutter APK Analyzer ==="
echo "Input:  $APK_PATH"
echo "Output: $OUTPUT_DIR"
echo ""

# --- Step 1: Handle XAPK ---
ACTUAL_APK="$APK_PATH"
if [[ "$EXT_LOWER" == "xapk" ]]; then
  echo "XAPK detected — extracting to find base APK..."
  XAPK_DIR="$OUTPUT_DIR/xapk-contents"
  mkdir -p "$XAPK_DIR"
  unzip -qo "$APK_PATH" -d "$XAPK_DIR"

  # Copy manifest
  [[ -f "$XAPK_DIR/manifest.json" ]] && cp "$XAPK_DIR/manifest.json" "$OUTPUT_DIR/"

  # Find base APK (usually the largest or named "base.apk")
  if [[ -f "$XAPK_DIR/base.apk" ]]; then
    ACTUAL_APK="$XAPK_DIR/base.apk"
  else
    # Find the largest APK
    ACTUAL_APK=$(find "$XAPK_DIR" -name "*.apk" -print0 | xargs -0 ls -S | head -1)
  fi

  echo "Using base APK: $(basename "$ACTUAL_APK")"
  echo ""

  # List all APKs found
  echo "APKs in XAPK:" | tee "$OUTPUT_DIR/xapk_apks.txt"
  find "$XAPK_DIR" -name "*.apk" -exec ls -lh {} \; | tee -a "$OUTPUT_DIR/xapk_apks.txt"
  echo ""
fi

# --- Step 2: Extract APK ---
echo "Extracting APK..."
EXTRACT_DIR="$OUTPUT_DIR/extracted"
mkdir -p "$EXTRACT_DIR"
unzip -qo "$ACTUAL_APK" -d "$EXTRACT_DIR"

# --- Step 3: Flutter detection ---
echo "Checking for Flutter markers..."
FLUTTER_MARKERS=0
FLUTTER_EVIDENCE=""

if [[ -d "$EXTRACT_DIR/assets/flutter_assets" ]]; then
  ((FLUTTER_MARKERS++))
  FLUTTER_EVIDENCE+="  [x] assets/flutter_assets/ found\n"
else
  FLUTTER_EVIDENCE+="  [ ] assets/flutter_assets/ NOT found\n"
fi

# Check multiple architectures for libflutter.so
LIBFLUTTER=$(find "$EXTRACT_DIR/lib/" -name "libflutter.so" 2>/dev/null | head -1)
if [[ -n "$LIBFLUTTER" ]]; then
  ((FLUTTER_MARKERS++))
  FLUTTER_EVIDENCE+="  [x] libflutter.so found ($(dirname "$LIBFLUTTER" | xargs basename))\n"
else
  FLUTTER_EVIDENCE+="  [ ] libflutter.so NOT found\n"
fi

LIBAPP=$(find "$EXTRACT_DIR/lib/" -name "libapp.so" 2>/dev/null | head -1)
if [[ -n "$LIBAPP" ]]; then
  ((FLUTTER_MARKERS++))
  FLUTTER_EVIDENCE+="  [x] libapp.so found ($(du -h "$LIBAPP" | cut -f1))\n"
else
  FLUTTER_EVIDENCE+="  [ ] libapp.so NOT found\n"
fi

echo -e "Flutter markers found: $FLUTTER_MARKERS/3"
echo -e "$FLUTTER_EVIDENCE"

if [[ $FLUTTER_MARKERS -lt 2 ]]; then
  echo "WARNING: This may NOT be a Flutter app (only $FLUTTER_MARKERS/3 markers found)."
  echo "Proceeding with analysis anyway..."
  echo ""
fi

# --- Step 4: Native libraries inventory ---
echo "Cataloging native libraries..."
find "$EXTRACT_DIR/lib/" -name "*.so" 2>/dev/null | while read -r lib; do
  ARCH=$(echo "$lib" | grep -oP '(?<=lib/)[^/]+')
  NAME=$(basename "$lib")
  SIZE=$(du -h "$lib" | cut -f1)
  echo "$ARCH/$NAME ($SIZE)"
done | sort > "$OUTPUT_DIR/native_libs.txt"

LIB_COUNT=$(wc -l < "$OUTPUT_DIR/native_libs.txt")
echo "Found $LIB_COUNT native libraries"
echo ""

# --- Step 5: Permissions extraction ---
echo "Extracting permissions..."
if [[ -f "$EXTRACT_DIR/AndroidManifest.xml" ]]; then
  # Try plaintext first
  if file "$EXTRACT_DIR/AndroidManifest.xml" | grep -q "XML"; then
    grep -oP 'android:name="android\.permission\.\K[^"]+' "$EXTRACT_DIR/AndroidManifest.xml" 2>/dev/null | sort > "$OUTPUT_DIR/permissions.txt" || true
  fi
fi

# Also try aapt/aapt2 for binary XML
if [[ ! -s "$OUTPUT_DIR/permissions.txt" ]]; then
  if command -v aapt2 &>/dev/null; then
    aapt2 dump permissions "$ACTUAL_APK" 2>/dev/null | grep "permission:" | sed 's/.*name=//' | tr -d "'" | sort > "$OUTPUT_DIR/permissions.txt" || true
  elif command -v aapt &>/dev/null; then
    aapt dump permissions "$ACTUAL_APK" 2>/dev/null | grep "permission:" | sed 's/.*name=//' | tr -d "'" | sort > "$OUTPUT_DIR/permissions.txt" || true
  fi
fi

if [[ -s "$OUTPUT_DIR/permissions.txt" ]]; then
  PERM_COUNT=$(wc -l < "$OUTPUT_DIR/permissions.txt")
  echo "Found $PERM_COUNT permissions"
else
  echo "Could not extract permissions (binary XML — install aapt2 for better results)"
fi
echo ""

# --- Step 6: Flutter assets analysis ---
echo "Analyzing Flutter assets..."
FLUTTER_ASSETS="$EXTRACT_DIR/assets/flutter_assets"
if [[ -d "$FLUTTER_ASSETS" ]]; then
  # Asset manifest
  [[ -f "$FLUTTER_ASSETS/AssetManifest.json" ]] && cp "$FLUTTER_ASSETS/AssetManifest.json" "$OUTPUT_DIR/"
  [[ -f "$FLUTTER_ASSETS/AssetManifest.bin" ]] && echo "AssetManifest.bin found (binary format)" >> "$OUTPUT_DIR/flutter_assets_info.txt"

  # Font manifest
  [[ -f "$FLUTTER_ASSETS/FontManifest.json" ]] && cp "$FLUTTER_ASSETS/FontManifest.json" "$OUTPUT_DIR/"

  # Shorebird
  [[ -f "$FLUTTER_ASSETS/shorebird.yaml" ]] && cp "$FLUTTER_ASSETS/shorebird.yaml" "$OUTPUT_DIR/"

  # Count assets
  ASSET_COUNT=$(find "$FLUTTER_ASSETS" -type f | wc -l)
  echo "Flutter assets: $ASSET_COUNT files"

  # List asset types
  echo "Asset types:" | tee "$OUTPUT_DIR/flutter_assets_info.txt"
  find "$FLUTTER_ASSETS" -type f | sed 's/.*\.//' | sort | uniq -c | sort -rn | tee -a "$OUTPUT_DIR/flutter_assets_info.txt"
fi
echo ""

# --- Step 7: String analysis on libapp.so (the gold mine) ---
if [[ -n "$LIBAPP" ]]; then
  echo "Running string analysis on libapp.so (this may take a moment)..."
  LIBAPP_SIZE=$(du -h "$LIBAPP" | cut -f1)
  echo "libapp.so size: $LIBAPP_SIZE"

  # Extract all strings (minimum length 4)
  strings -n 4 "$LIBAPP" > "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null || true
  STRING_COUNT=$(wc -l < "$OUTPUT_DIR/dart_strings.txt")
  echo "Extracted $STRING_COUNT strings"

  # API URLs
  grep -E "https?://" "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null | sort -u > "$OUTPUT_DIR/api_urls.txt" || true
  URL_COUNT=$(wc -l < "$OUTPUT_DIR/api_urls.txt")
  echo "  API URLs found: $URL_COUNT"

  # Package names
  grep -E "^package:" "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null | sort -u > "$OUTPUT_DIR/packages.txt" || true
  PKG_COUNT=$(wc -l < "$OUTPUT_DIR/packages.txt")
  echo "  Dart packages: $PKG_COUNT"

  # Class names (CamelCase with at least one uppercase mid-word)
  grep -E "^[A-Z][a-z]+[A-Z]" "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null | sort -u | head -500 > "$OUTPUT_DIR/class_names.txt" || true
  CLASS_COUNT=$(wc -l < "$OUTPUT_DIR/class_names.txt")
  echo "  Class names: $CLASS_COUNT"

  # Routes and screens
  grep -iE "(screen|page|route|view|/[a-z])" "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null | grep -v "http" | sort -u | head -200 > "$OUTPUT_DIR/routes.txt" || true
  ROUTE_COUNT=$(wc -l < "$OUTPUT_DIR/routes.txt")
  echo "  Route/screen names: $ROUTE_COUNT"

  # Error messages
  grep -iE "(error|exception|failed|invalid|not found|unauthorized|forbidden)" "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null | sort -u > "$OUTPUT_DIR/error_messages.txt" || true
  ERR_COUNT=$(wc -l < "$OUTPUT_DIR/error_messages.txt")
  echo "  Error messages: $ERR_COUNT"

  # Storage keys
  grep -iE "(pref|shared|storage|cache|key_|_key)" "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null | sort -u > "$OUTPUT_DIR/storage_keys.txt" || true

  # Firebase strings
  grep -iE "(firebase|google|fcm|firestore|crashlytics)" "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null | sort -u > "$OUTPUT_DIR/firebase_strings.txt" || true

  # Potential secrets (FLAG — do not expose)
  grep -iE "(api[_-]?key|api[_-]?secret|secret[_-]?key|access[_-]?token|private[_-]?key|password|client[_-]?id|client[_-]?secret)" "$OUTPUT_DIR/dart_strings.txt" 2>/dev/null | sort -u > "$OUTPUT_DIR/potential_secrets.txt" || true
  SECRET_COUNT=$(wc -l < "$OUTPUT_DIR/potential_secrets.txt")
  if [[ $SECRET_COUNT -gt 0 ]]; then
    echo ""
    echo "  ⚠ SECURITY: Found $SECRET_COUNT potential hardcoded secrets!"
    echo "  Review: $OUTPUT_DIR/potential_secrets.txt"
  fi
else
  echo "No libapp.so found — skipping string analysis"
fi
echo ""

# --- Step 8: Generate summary ---
echo "=== Generating analysis summary ==="

cat > "$OUTPUT_DIR/analysis_summary.txt" <<SUMMARY
Flutter APK Analysis Summary
============================
File: $APK_PATH
Date: $(date)

Flutter Detection: $FLUTTER_MARKERS/3 markers found
$( echo -e "$FLUTTER_EVIDENCE" )

Native Libraries: $LIB_COUNT
Permissions: $(wc -l < "$OUTPUT_DIR/permissions.txt" 2>/dev/null || echo "unknown")
Flutter Assets: ${ASSET_COUNT:-0} files

String Analysis:
  Total strings: ${STRING_COUNT:-0}
  API URLs: ${URL_COUNT:-0}
  Dart packages: ${PKG_COUNT:-0}
  Class names: ${CLASS_COUNT:-0}
  Routes/screens: ${ROUTE_COUNT:-0}
  Error messages: ${ERR_COUNT:-0}
  Potential secrets: ${SECRET_COUNT:-0}

Output files:
  extracted/            - Full APK contents
  dart_strings.txt      - All extracted strings
  api_urls.txt          - API endpoints
  packages.txt          - Dart package references
  class_names.txt       - Class/type names
  routes.txt            - Route/screen names
  error_messages.txt    - Error strings
  storage_keys.txt      - Storage/preference keys
  firebase_strings.txt  - Firebase config
  potential_secrets.txt - Potential secrets (REVIEW!)
  native_libs.txt       - Native library inventory
  permissions.txt       - Android permissions
  AssetManifest.json    - Flutter asset manifest
  FontManifest.json     - Font manifest
SUMMARY

echo ""
echo "=== Analysis complete ==="
echo "Results in: $OUTPUT_DIR/"
echo ""
echo "Key files to review:"
echo "  $OUTPUT_DIR/api_urls.txt          — API endpoints"
echo "  $OUTPUT_DIR/packages.txt          — Dart packages"
echo "  $OUTPUT_DIR/class_names.txt       — Classes/types"
echo "  $OUTPUT_DIR/routes.txt            — Screens/routes"
echo "  $OUTPUT_DIR/analysis_summary.txt  — Quick summary"
[[ ${SECRET_COUNT:-0} -gt 0 ]] && echo "  $OUTPUT_DIR/potential_secrets.txt  — ⚠ SECRETS (review!)"
