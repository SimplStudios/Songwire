#!/bin/bash
# Install Songwire for the current user (no sudo). Needs python3 with PyGObject and GTK 3.
# On Debian/Ubuntu/Mint: sudo apt install python3-gi gir1.2-gtk-3.0
set -e
cd "$(dirname "$0")"
app="$HOME/.local/share/songwire"
icons="$HOME/.local/share/icons/hicolor/scalable/apps"
menu="$HOME/.local/share/applications"
mkdir -p "$app" "$icons" "$menu"
cp songwire.py icon.svg "$app/"
cp -r fonts "$app/fonts"
cp icon.svg "$icons/songwire.svg"
if [ -d icons/hicolor ]; then
  mkdir -p "$HOME/.local/share/icons"
  cp -r icons/hicolor/. "$HOME/.local/share/icons/" 2>/dev/null || true
fi
if ! python3 -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk" 2>/dev/null; then
  echo "Songwire needs PyGObject and GTK 3. On Debian/Ubuntu/Mint run:"
  echo "  sudo apt install python3-gi gir1.2-gtk-3.0"
  echo "Then run this script again. (Or use the AppImage, which carries its own.)"
  exit 1
fi
cat > "$menu/songwire.desktop" <<END
[Desktop Entry]
Type=Application
Name=Songwire by SimplStudios
Comment=An easy-to-use GUI for spotDL and yt-dlp
Exec=python3 $app/songwire.py
Icon=songwire
Categories=AudioVideo;Audio;Network;
StartupWMClass=songwire
Terminal=false
END
rm -f "$menu/spotdlplus.desktop"
echo "Installed! Find Songwire in your applications menu."
echo "Next: open Setup inside Songwire and press 'Install missing'."
