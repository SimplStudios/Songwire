#!/usr/bin/env bash
# Build Songwire-<version>-<arch>.AppImage on any Linux with curl and tar.
#
# How it works: a small, relocatable Python + GTK 3 + PyGObject stack is fetched from conda-forge
# (built against an old glibc, so the result runs on old and new distros), everything Songwire
# doesn't need is thrown away, and the rest is squashed into a single file with appimagetool.
#
#   ./build-appimage.sh              -> Songwire-2.0.0-x86_64.AppImage
#   BUILD=keep ./build-appimage.sh   -> keep the AppDir for poking at it
#
# Made by SimplStudios with open source tools.
set -euo pipefail
cd "$(dirname "${0}")"
VERSION="$(grep -m1 -E '^APP, VENDOR, VERSION' songwire.py | sed -E 's/.*"([0-9]+\.[0-9]+\.[0-9]+)".*/\1/')"
ARCH="$(uname -m)"
BUILD="${BUILD:-build}"
ENV="${BUILD}/env"
APPDIR="${BUILD}/Songwire.AppDir"
OUT="Songwire-${VERSION}-${ARCH}.AppImage"
TOOLKIT="python=3.12 pygobject gtk3 gobject-introspection adwaita-icon-theme hicolor-icon-theme glib-tools gdk-pixbuf librsvg"

log() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }

log "Songwire ${VERSION}: fetching micromamba (a tiny static package manager)"
mkdir -p "${BUILD}/bin" "${BUILD}/mamba"
if [ ! -x "${BUILD}/bin/micromamba" ]; then
  curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C "${BUILD}" bin/micromamba
fi
export MAMBA_ROOT_PREFIX="${PWD}/${BUILD}/mamba"

if [ ! -x "${ENV}/bin/python3.12" ]; then
  log "Installing the portable Python + GTK 3 stack from conda-forge (this takes a few minutes the first time)"
  "${BUILD}/bin/micromamba" create -y -p "${ENV}" -c conda-forge ${TOOLKIT}
fi

log "Pruning things Songwire never uses (headers, docs, translations, pip, Tk)"
rm -rf "${ENV}/include" "${ENV}/conda-meta" "${ENV}/pkgs" "${ENV}/share/doc" "${ENV}/share/man" "${ENV}/share/gtk-doc" \
       "${ENV}/share/locale" "${ENV}/share/info" "${ENV}/share/aclocal" "${ENV}/share/bash-completion" "${ENV}/share/pkgconfig" \
       "${ENV}/lib/pkgconfig" "${ENV}/lib/cmake" "${ENV}/lib/python3.12/test" "${ENV}/lib/python3.12/idlelib" \
       "${ENV}/lib/python3.12/tkinter" "${ENV}/lib/python3.12/ensurepip" "${ENV}/lib/python3.12/config-"* \
       "${ENV}/lib/python3.12/lib2to3" "${ENV}/lib/python3.12/site-packages/pip" "${ENV}/lib/python3.12/site-packages/setuptools" \
       "${ENV}/lib/python3.12/site-packages/pip-"* "${ENV}/lib/python3.12/site-packages/setuptools-"* \
       "${ENV}/lib/python3.12/site-packages/_distutils_hack" "${ENV}/lib/python3.12/site-packages/distutils-precedence.pth" \
       "${ENV}/share/icons/Adwaita/cursors" "${ENV}/share/icons/Adwaita/16x16" "${ENV}/share/icons/Adwaita/24x24" \
       "${ENV}/share/icons/Adwaita/36x36" "${ENV}/share/icons/Adwaita/48x48" "${ENV}/share/icons/Adwaita/64x64" \
       "${ENV}/share/icons/Adwaita/96x96" "${ENV}/share/icons/Adwaita/256x256" "${ENV}/share/icons/Adwaita/512x512" \
       "${ENV}/share/icons/Adwaita/symbolic-up-to-16" "${ENV}/share/icons/hicolor/"*/emblems "${ENV}/share/icons/hicolor/"*/*/emblem-* 2>/dev/null || true
find "${ENV}" \( -name '*.a' -o -name '*.la' -o -name '*.pyc' -o -name '*.pyo' -o -name '__pycache__' \) -delete 2>/dev/null || true
for b in pip pip3 pip3.12 idle idle3 python3.12-config tclsh wish wish8.6 gtk-demo gtk3-demo; do
  rm -f "${ENV}/bin/${b}"
done
# A few tools stay because Songwire calls them: fc-cache, gdk-pixbuf-query-loaders, glib-compile-schemas
log "Stripping debug symbols"
find "${ENV}" -type f \( -name '*.so*' -o -path "${ENV}/bin/*" \) -exec strip --strip-unneeded {} 2>/dev/null \; || true

log "Assembling the AppDir"
rm -rf "${APPDIR}"
mkdir -p "${APPDIR}/usr/share/songwire" "${APPDIR}/usr/share/icons/hicolor/scalable/apps"
cp -a "${ENV}/." "${APPDIR}/usr/"
cp songwire.py icon.svg "${APPDIR}/usr/share/songwire/"
cp -r fonts "${APPDIR}/usr/share/songwire/fonts"
[ -d tutorial ] && cp -r tutorial "${APPDIR}/usr/share/songwire/tutorial"
mkdir -p "${APPDIR}/usr/share/fonts/songwire" && cp fonts/*.ttf "${APPDIR}/usr/share/fonts/songwire/"   # Inter from the first launch
cp -r icons/. "${APPDIR}/usr/share/icons/"
cp icon.svg "${APPDIR}/usr/share/icons/hicolor/scalable/apps/songwire.svg"
cp icon.svg "${APPDIR}/usr/share/icons/hicolor/scalable/apps/Songwire.svg"
cp icon.svg "${APPDIR}/songwire.svg"
cp icon.svg "${APPDIR}/Songwire.svg"
cp pack/AppRun "${APPDIR}/AppRun"
cp pack/Songwire.desktop "${APPDIR}/Songwire.desktop"
chmod +x "${APPDIR}/AppRun"

log "Rendering the PNG icon and compiling GSettings schemas"
export LD_LIBRARY_PATH="${APPDIR}/usr/lib"
export GI_TYPELIB_PATH="${APPDIR}/usr/lib/girepository-1.0"
"${APPDIR}/usr/bin/gdk-pixbuf-query-loaders" "${APPDIR}"/usr/lib/gdk-pixbuf-2.0/2.10.0/loaders/*.so > "${BUILD}/loaders.cache"
export GDK_PIXBUF_MODULE_FILE="${PWD}/${BUILD}/loaders.cache"
for d in 16x16 32x32 48x48 128x128 256x256 512x512; do mkdir -p "${APPDIR}/usr/share/icons/hicolor/${d}/apps"; done
"${APPDIR}/usr/bin/python3.12" - <<'PY'
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
for px in (16, 32, 48, 128, 256, 512):
    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale("icon.svg", px, px, True)
    pb.savev(f"build/Songwire.AppDir/usr/share/icons/hicolor/{px}x{px}/apps/songwire.png", "png", [], [])
    pb.savev(f"build/Songwire.AppDir/usr/share/icons/hicolor/{px}x{px}/apps/Songwire.png", "png", [], [])
pb256 = GdkPixbuf.Pixbuf.new_from_file_at_scale("icon.svg", 256, 256, True)
pb256.savev("build/Songwire.AppDir/songwire.png", "png", [], [])
pb256.savev("build/Songwire.AppDir/Songwire.png", "png", [], [])
print("icons rendered")
PY
cp "${BUILD}/loaders.cache" "${APPDIR}/usr/lib/gdk-pixbuf-2.0/2.10.0/loaders.cache"
"${APPDIR}/usr/bin/glib-compile-schemas" "${APPDIR}/usr/share/glib-2.0/schemas/"

log "Fetching appimagetool (the tool that squashes a folder into an AppImage)"
if [ ! -x "${BUILD}/appimagetool-sq/AppRun" ]; then
  curl -L -o "${BUILD}/appimagetool.AppImage" https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x "${BUILD}/appimagetool.AppImage"
  (cd "${BUILD}" && rm -rf squashfs-root appimagetool-sq && ./appimagetool.AppImage --appimage-extract >/dev/null 2>&1 && mv squashfs-root appimagetool-sq && rm -f appimagetool.AppImage)
fi
log "Squashing into ${OUT}"
ARCH="${ARCH}" "${BUILD}/appimagetool-sq/AppRun" --no-appstream --comp zstd "${APPDIR}" "${OUT}"
chmod +x "${OUT}"
[ "${BUILD}" = "keep" ] || rm -rf "${APPDIR}"
log "Done: ${OUT} ($(du -h "${OUT}" | cut -f1))"
echo "Make it executable with: chmod +x ${OUT}"
echo "Then double-click it, or run: ./${OUT}"
