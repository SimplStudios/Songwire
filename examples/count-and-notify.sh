#!/bin/bash
# Example Songwire script: count the songs in your destination and tell the desktop.
# Variables Songwire sets: $SONGWIRE_ENGINE $SONGWIRE_DEST $SONGWIRE_LINKS $SONGWIRE_ARCHIVE $SONGWIRE_ENGINE_CMD $SONGWIRE_THREADS
set -e
count=$(find "$SONGWIRE_DEST" -maxdepth 1 -type f \( -iname '*.mp3' -o -iname '*.m4a' -o -iname '*.flac' -o -iname '*.opus' -o -iname '*.mp4' \) | wc -l)
size=$(du -sh "$SONGWIRE_DEST" | cut -f1)
echo "Engine in use: $SONGWIRE_ENGINE ($SONGWIRE_THREADS songs at a time)"
echo "$count songs ($size) are waiting in $SONGWIRE_DEST"
command -v notify-send >/dev/null && notify-send -a Songwire "Songwire" "$count songs ($size) in your music folder"
