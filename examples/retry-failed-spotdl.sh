#!/bin/bash
# Example Songwire script: run the exact spotDL command Songwire built, but only for the songs
# spotDL recorded as failed last time. Handy after YouTube was in a bad mood.
# Requires: spotDL mode, Advanced -> Remember downloaded songs switched on.
set -e
errors="${XDG_DATA_HOME:-$HOME/.local/share}/songwire/logs/spotdl-errors.txt"
if [ ! -s "$errors" ]; then echo "No failed songs recorded. Nothing to do."; exit 0; fi
echo "Retrying $(wc -l < "$errors") song(s) that failed last time..."
# spotDL's error file lists Spotify/YouTube URLs, one per line, with the error after " - ".
grep -oE 'https?://[^ ]+' "$errors" | sort -u > /tmp/songwire-retry.txt
mapfile -t urls < /tmp/songwire-retry.txt
spotdl download "${urls[@]}" --threads "$SONGWIRE_THREADS" --output "{artists} - {title}.{output-ext}" --overwrite skip --simple-tui
echo "Done. Re-run your playlist in Songwire to pick up anything that still fails."
