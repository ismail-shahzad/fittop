#!/usr/bin/env bash
# Install or remove fittop, fittop-gui and fittop-guard for the current user.
#   ./install.sh               install to ~/.local/bin (plus an app-grid launcher for the GUI)
#   ./install.sh --uninstall   remove them again
set -euo pipefail
cd "$(dirname "$0")"

BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
TOOLS=(fittop fittop-gui fittop-guard)
DESKTOP="$APP_DIR/io.github.fittop.Fittop.desktop"

if [ "${1:-}" = "--uninstall" ]; then
  for tool in "${TOOLS[@]}"; do rm -fv "$BIN_DIR/$tool"; done
  rm -fv "$DESKTOP"
  exit 0
fi

mkdir -p "$BIN_DIR" "$APP_DIR"
for tool in "${TOOLS[@]}"; do
  install -m 755 "$tool" "$BIN_DIR/$tool"
  echo "installed $BIN_DIR/$tool"
done

cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=fittop
Comment=Does your local LLM fit? Live memory, GPU and disk graphs
Exec=$BIN_DIR/fittop-gui
Icon=utilities-system-monitor
Categories=System;Monitor;
Terminal=false
EOF
echo "installed $DESKTOP"

if ! /usr/bin/python3 -c 'import gi, cairo' 2>/dev/null; then
  echo
  echo "note: fittop-gui needs GTK bindings for the system Python:"
  echo "      sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0"
fi
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo; echo "note: $BIN_DIR is not on your PATH (fish: fish_add_path $BIN_DIR)" ;;
esac
