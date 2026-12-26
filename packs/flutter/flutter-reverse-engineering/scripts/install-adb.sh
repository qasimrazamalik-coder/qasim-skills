#!/usr/bin/env bash
# install-adb.sh — Auto-install ADB (Android Debug Bridge) from Google's platform-tools
# Supports: Windows (Git Bash/MSYS2/WSL), macOS, Linux
# Installs to ~/.local/share/android-platform-tools, symlinks to ~/.local/bin
set -euo pipefail

echo "=== ADB Auto-Installer ==="
echo ""

# --- Detect OS ---
OS=""
ARCH=""
case "$(uname -s)" in
  Linux*)   OS="linux" ;;
  Darwin*)  OS="darwin" ;;
  MINGW*|MSYS*|CYGWIN*) OS="windows" ;;
  *)
    echo "Error: Unsupported OS: $(uname -s)"
    echo "Please install ADB manually: https://developer.android.com/studio/releases/platform-tools"
    exit 1
    ;;
esac

case "$(uname -m)" in
  x86_64|amd64)  ARCH="x86_64" ;;
  arm64|aarch64)  ARCH="arm64" ;;
  *)
    echo "Warning: Unusual architecture $(uname -m), trying x86_64 download"
    ARCH="x86_64"
    ;;
esac

echo "Detected OS: $OS ($ARCH)"

# --- Check if already installed ---
if command -v adb &>/dev/null; then
  echo "ADB is already installed: $(which adb)"
  adb version
  echo ""
  echo "If you need a different version, remove the existing one first."
  exit 0
fi

# --- Check package manager first (faster, system-managed) ---
install_via_package_manager() {
  if [[ "$OS" == "linux" ]]; then
    if command -v apt-get &>/dev/null; then
      echo "Found apt — installing android-tools-adb..."
      echo "This requires sudo. Enter your password if prompted."
      sudo apt-get update -qq && sudo apt-get install -y android-tools-adb
      return $?
    elif command -v dnf &>/dev/null; then
      echo "Found dnf — installing android-tools..."
      sudo dnf install -y android-tools
      return $?
    elif command -v pacman &>/dev/null; then
      echo "Found pacman — installing android-tools..."
      sudo pacman -S --noconfirm android-tools
      return $?
    fi
  elif [[ "$OS" == "darwin" ]]; then
    if command -v brew &>/dev/null; then
      echo "Found Homebrew — installing android-platform-tools..."
      brew install --cask android-platform-tools
      return $?
    fi
  fi
  return 1
}

# --- Download from Google (no sudo needed) ---
install_from_google() {
  local DOWNLOAD_URL=""
  local INSTALL_DIR="$HOME/.local/share/android-platform-tools"
  local BIN_DIR="$HOME/.local/bin"

  case "$OS" in
    linux)   DOWNLOAD_URL="https://dl.google.com/android/repository/platform-tools-latest-linux.zip" ;;
    darwin)  DOWNLOAD_URL="https://dl.google.com/android/repository/platform-tools-latest-darwin.zip" ;;
    windows) DOWNLOAD_URL="https://dl.google.com/android/repository/platform-tools-latest-windows.zip" ;;
  esac

  echo "Downloading Android Platform Tools from Google..."
  echo "URL: $DOWNLOAD_URL"
  echo ""

  # Download
  local TEMP_ZIP=$(mktemp "${TMPDIR:-/tmp}/platform-tools-XXXXXX.zip")

  if command -v curl &>/dev/null; then
    curl -L --progress-bar -o "$TEMP_ZIP" "$DOWNLOAD_URL"
  elif command -v wget &>/dev/null; then
    wget -q --show-progress -O "$TEMP_ZIP" "$DOWNLOAD_URL"
  else
    echo "Error: Neither curl nor wget found. Cannot download."
    rm -f "$TEMP_ZIP"
    exit 1
  fi

  # Extract
  echo "Extracting..."
  mkdir -p "$INSTALL_DIR"

  if command -v unzip &>/dev/null; then
    unzip -qo "$TEMP_ZIP" -d "$INSTALL_DIR"
  elif [[ "$OS" == "windows" ]] && command -v powershell &>/dev/null; then
    powershell -Command "Expand-Archive -Force '$TEMP_ZIP' '$INSTALL_DIR'"
  else
    echo "Error: No unzip tool available."
    rm -f "$TEMP_ZIP"
    exit 1
  fi
  rm -f "$TEMP_ZIP"

  # The ZIP extracts to platform-tools/ subfolder
  local ADB_DIR="$INSTALL_DIR/platform-tools"

  if [[ ! -f "$ADB_DIR/adb" && ! -f "$ADB_DIR/adb.exe" ]]; then
    echo "Error: ADB not found in extracted files."
    echo "Contents of $INSTALL_DIR:"
    ls -la "$INSTALL_DIR/"
    exit 1
  fi

  # Create symlinks in ~/.local/bin (which is usually in PATH)
  mkdir -p "$BIN_DIR"

  if [[ "$OS" == "windows" ]]; then
    # On Windows/MSYS, copy instead of symlink
    cp "$ADB_DIR/adb.exe" "$BIN_DIR/adb.exe" 2>/dev/null || true
    cp "$ADB_DIR/AdbWinApi.dll" "$BIN_DIR/" 2>/dev/null || true
    cp "$ADB_DIR/AdbWinUsbApi.dll" "$BIN_DIR/" 2>/dev/null || true
  else
    ln -sf "$ADB_DIR/adb" "$BIN_DIR/adb"
    ln -sf "$ADB_DIR/fastboot" "$BIN_DIR/fastboot"
  fi

  # Add to PATH for current session
  export PATH="$BIN_DIR:$PATH"

  # Check if ~/.local/bin is in PATH permanently
  if ! echo "$PATH" | tr ':' '\n' | grep -q "$BIN_DIR"; then
    echo ""
    echo "NOTE: Add this to your shell profile (~/.bashrc or ~/.zshrc):"
    echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
  fi

  echo ""
  echo "Installed to: $ADB_DIR"
  echo "Symlinked to: $BIN_DIR/adb"
}

# --- Try package manager first, fall back to direct download ---
echo ""
if install_via_package_manager 2>/dev/null; then
  echo ""
  echo "ADB installed via package manager."
else
  echo "No package manager available or install failed. Downloading directly from Google..."
  echo ""
  install_from_google
fi

# --- Verify ---
echo ""
echo "=== Verification ==="
if command -v adb &>/dev/null; then
  echo "SUCCESS: ADB is now available"
  adb version
  echo ""
  echo "Next steps:"
  echo "  1. Connect your phone via USB"
  echo "  2. Enable USB Debugging on the phone (Settings → Developer Options → USB Debugging)"
  echo "  3. Run: adb devices"
  echo "  4. Accept the USB debugging prompt on your phone"
else
  echo "FAILED: ADB not found in PATH after installation."
  echo ""
  echo "Try:"
  echo "  1. Restart your terminal"
  echo "  2. Or run: export PATH=\"\$HOME/.local/bin:\$PATH\""
  echo "  3. Then: adb version"
  exit 1
fi
