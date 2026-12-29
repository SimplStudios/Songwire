#!/bin/bash
# Install Songwire for the current user (no sudo). Needs python3 with PyGObject and GTK 3.
# On Debian/Ubuntu/Mint: sudo apt install python3-gi gir1.2-gtk-3.0
set -e
cd "$(dirname "$0")"
app="$HOME/.local/share/songwire"
icons="$HOME/.local/share/icons/hicolor"
menu="$HOME/.local/share/applications"
mkdir -p "$app" "$icons/scalable/apps" "$menu"
cp songwire.py icon.svg "$app/"
rm -rf "$app/fonts" "$app/tutorial" "$app/icons"
cp -r fonts "$app/fonts"
[ -d tutorial ] && cp -r tutorial "$app/tutorial"
[ -d icons ] && cp -r icons "$app/icons"
cp icon.svg "$icons/scalable/apps/songwire.svg"
cp icon.svg "$icons/scalable/apps/Songwire.svg"
if [ -d icons/hicolor ]; then
  cp -r icons/hicolor/. "$icons/" 2>/dev/null || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "$icons" 2>/dev/null || true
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
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$menu" 2>/dev/null || true
fi
rm -f "$menu/spotdlplus.desktop"
echo "Installed! Find Songwire in your applications menu."
echo "Next: open Setup inside Songwire and press 'Install missing'."
