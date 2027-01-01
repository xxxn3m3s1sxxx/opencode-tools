#!/usr/bin/env bash
# OpenCode Tools — Linux/macOS installer
# Installs all OpenCode plugin tools in one command.
#
# Usage:
#   ./install.sh
#   ./install.sh /path/to/project

set -euo pipefail

REPO="https://raw.githubusercontent.com/xxxn3m3s1sxxx/opencode-tools/main"
TOOLS="utils hashline impact verify trace rename graph changelog search lint refactor health snapshot todo tags check audit fmt churn report ghost"

# --- Detect local mode ---
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOCAL=false
for arg in "$@"; do
  [ "$arg" = "--local" ] || [ "$arg" = "-local" ] && LOCAL=true
  [ "$arg" = "--uninstall" ] || [ "$arg" = "-uninstall" ] && { echo ""; echo "  Uninstalling..."; rm -rf "$PLUGIN_DIR"; rm -rf "$PROJECT/.opencode/plugins"; for t in $TOOLS; do [ "$t" = "utils" ] && continue; pyf="$t"; [ "$t" = "trace" ] && pyf="calltrace"; rm -f "$PROJECT/$pyf.py"; done; echo "  Uninstall complete."; exit 0; }
done
OPCODE_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
PLUGIN_DIR="$OPCODE_DIR/plugins"

# Detect project root
PROJECT="${1:-}"
if [ -z "$PROJECT" ]; then
  PROJECT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
fi

echo ""
echo "  +------------------------------------------+"
echo "  |  OpenCode Tools Installer                |"
echo "  |  20 plugins + engines                    |"
echo "  +------------------------------------------+"
echo ""
echo "  Config:  $OPCODE_DIR"
echo "  Project: $PROJECT"
echo ""

# Create dirs
mkdir -p "$PLUGIN_DIR"

download_atomic() {
  url="$1"
  dst="$2"
  tmp="${dst}.tmp"
  rm -f "$tmp"
  if curl -fsSL "$url" -o "$tmp"; then
    if [ ! -s "$tmp" ]; then
      rm -f "$tmp"
      return 1
    fi
    mv -f "$tmp" "$dst"
  else
    rm -f "$tmp"
    return 1
  fi
}

# common.py (shared dependency)
if $LOCAL && [ -f "$SCRIPT_DIR/src/common.py" ]; then
  cp "$SCRIPT_DIR/src/common.py" "$PLUGIN_DIR/common.py"
  echo "  [common] common.py -> $PLUGIN_DIR/common.py (local)"
elif [ -f "src/common.py" ]; then
  cp "src/common.py" "$PLUGIN_DIR/common.py"
  echo "  [common] common.py -> $PLUGIN_DIR/common.py (local)"
else
  echo "  [common] common.py -> downloading..."
  download_atomic "$REPO/src/common.py" "$PLUGIN_DIR/common.py" || echo "  [WARN] common.py download failed"
fi

# Install plugins (.ts)
for tool in $TOOLS; do
  tsfile="$tool"
  [ "$tool" = "trace" ] && tsfile="calltrace"
  src="${tsfile}.ts"
  dst="$PLUGIN_DIR/$src"
  if $LOCAL && [ -f "$SCRIPT_DIR/plugins/$src" ]; then
    cp "$SCRIPT_DIR/plugins/$src" "$dst"
    echo "  [plugin] $tool -> $dst (local)"
  elif [ -f "plugins/$src" ]; then
    cp "plugins/$src" "$dst"
    echo "  [plugin] $tool -> $dst (local)"
  else
    echo "  [plugin] $tool -> downloading..."
    download_atomic "$REPO/plugins/$src" "$dst" || echo "  [WARN] $tool download failed"
  fi
done

# Install to .opencode/plugins/ (project-local, auto-discovered)
LOCAL_PLUGIN_DIR="$PROJECT/.opencode/plugins"
mkdir -p "$LOCAL_PLUGIN_DIR"
if $LOCAL && [ -f "$SCRIPT_DIR/src/common.py" ]; then
  cp "$SCRIPT_DIR/src/common.py" "$LOCAL_PLUGIN_DIR/common.py"
elif [ -f "src/common.py" ]; then
  cp "src/common.py" "$LOCAL_PLUGIN_DIR/common.py"
else
  download_atomic "$REPO/src/common.py" "$LOCAL_PLUGIN_DIR/common.py" || true
fi
for tool in $TOOLS; do
  tsfile="$tool"
  [ "$tool" = "trace" ] && tsfile="calltrace"
  src="${tsfile}.ts"
  dst="$LOCAL_PLUGIN_DIR/$src"
  if $LOCAL && [ -f "$SCRIPT_DIR/plugins/$src" ]; then
    cp "$SCRIPT_DIR/plugins/$src" "$dst"
  elif [ -f "plugins/$src" ]; then
    cp "plugins/$src" "$dst"
  else
    download_atomic "$REPO/plugins/$src" "$dst" || echo "  [WARN] $tool download failed"
  fi
done

# Install .py to plugin dir (for plugin system)
for tool in $TOOLS; do
  [ "$tool" = "utils" ] && continue
  pyfile="$tool"
  [ "$tool" = "trace" ] && pyfile="calltrace"
  src="${pyfile}.py"
  dst="$PLUGIN_DIR/$src"
  if $LOCAL && [ -f "$SCRIPT_DIR/src/$src" ]; then
    cp "$SCRIPT_DIR/src/$src" "$dst"
  elif [ -f "src/$src" ]; then
    cp "src/$src" "$dst"
  else
    download_atomic "$REPO/src/$src" "$dst" || echo "  [WARN] $tool download failed"
  fi
done

# Install engines (.py, skip utils.ts which has no .py)
for tool in $TOOLS; do
  [ "$tool" = "utils" ] && continue
  pyfile="$tool"
  [ "$tool" = "trace" ] && pyfile="calltrace"
  src="${pyfile}.py"
  dst="$PROJECT/$src"
  if [ -f "$dst" ]; then
    echo "  [engine] $tool -> $dst (exists)"
  elif $LOCAL && [ -f "$SCRIPT_DIR/src/$src" ]; then
    cp "$SCRIPT_DIR/src/$src" "$dst"
    echo "  [engine] $tool -> $dst (local)"
  elif [ -f "src/$src" ]; then
    cp "src/$src" "$dst"
    echo "  [engine] $tool -> $dst (local)"
  else
    echo "  [engine] $tool -> downloading..."
    download_atomic "$REPO/src/$src" "$dst" || echo "  [WARN] $tool download failed"
  fi
done

# --- Add pip hint ---
if [ -f "$SCRIPT_DIR/pyproject.toml" ]; then
  echo ""
  echo "  Optional: pip install -e $SCRIPT_DIR"
  echo "  (makes graph, lint, impact, ... available system-wide)"
fi

# Verify
echo ""
for tool in $TOOLS; do
  [ "$tool" = "utils" ] && continue
  pyfile="$tool"
  [ "$tool" = "trace" ] && pyfile="calltrace"
  ver=$(python3 "$PLUGIN_DIR/${pyfile}.py" --version 2>/dev/null || python "$PLUGIN_DIR/${pyfile}.py" --version 2>/dev/null || true)
  if [ -n "$ver" ]; then
    echo "  $ver"
  else
    echo "  [WARN] $tool: verify failed"
  fi
done

echo ""
echo "  Tools installed! Restart OpenCode to activate."
echo ""
