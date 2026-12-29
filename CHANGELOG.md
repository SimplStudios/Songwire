# Changelog

Every notable change to Songwire is written down here. The plain-English explanation comes first; the technical
details follow underneath for anyone who cares. Formats loosely follow [Keep a Changelog](https://keepachangelog.com/).

## [2.0.0] - 2026-12-29 · "Songwire"

The big one. SpotDL Plus grows up, gets a proper name, and learns a second engine.

### For everyone

- **New name, new home.** SpotDL Plus is now **Songwire by SimplStudios**. The icon you liked stays exactly as it was;
  it just turns red when you switch to yt-dlp, so the top-left corner always tells you which engine is driving.
- **yt-dlp mode.** Switch engines at the top left. spotDL (green) is for Spotify links and perfect tags.
  yt-dlp (red) does audio *and* video straight from YouTube: MP3, M4A, Opus, FLAC, or MP4/MKV/WebM in any quality up to 4K.
  Each engine has its own settings. Spotify links work in yt-dlp mode too (spotDL reads them for you).
- **The endless "Finding songs…" is gone.** The real cause was boring: YouTube now refuses to download anything without a
  JavaScript runtime called **Deno**, and the old app never checked for it. spotDL would sit there, producing nothing.
  Songwire checks for Deno (and spotDL and FFmpeg) *before* downloading, explains what is missing, and installs it for you.
- **Setup with stamps.** Every tool gets a big green tick or a red cross, labelled Required or Optional, with an install
  button on the crosses. "Check again" and "Install missing" live on the Setup page, clearly separate from "Download songs".
- **Confirm before downloading.** Songwire shows a summary first: playlist name (looked up for you), file naming style,
  order, how many songs at a time, which song to start from, and the destination. Don't like the defaults? There is a
  button that takes you straight to Settings.
- **Continue where you left off, in both engines.** Already-downloaded songs are skipped automatically. Start from song #40,
  re-run a playlist next week and only the new songs come down, and new songs are appended to your existing `.m3u` playlist file.
- **Two ways to see the details.** *Simple* shows one line per song with a picture: tick for done, cross for failed, arrow for skipped.
  *Terminal* shows every line in green on black, for people who like that sort of thing.
- **Ctrl+C copies the log.** Select some text or press it on an empty log to copy everything. It never, ever stops a download;
  that is what the Stop button is for.
- **Calmer logs.** The harmless "Failed to fetch secrets: 404. Falling back to default secret" lines are hidden, because spotDL
  recovers from them on its own. Real errors stay, translated into plain English with a suggested fix.
- **Grab a coffee.** While Songwire works you can still click around; it only locks the settings. Every ten seconds it shows a
  true fact about *your* computer. When the job is done: a banner, confetti, and a desktop notification if you have them.
- **A tour on first launch.** Seven short slides explain the engines, Setup, the confirm window, the details styles and Advanced.
  Replay it any time from Settings.
- **Light mode is the default.** Dark mode is still one switch away in Look.
- **Sidebar, rebuilt.** Brand, engine switch, a tool status pill, six clean destinations with Songwire's own icons, and the version.
- **Settings for tags and cover art.** Switch either off per engine. There is also a performance profile (Gentle, Balanced, Speed demon)
  and toggles for facts, celebration and notifications.
- **Better time estimates.** Based on how long the last twelve songs actually took. Shows hours once a job crosses an hour.
- **Advanced, for nerds only.** It warns you first. Inside: the exact command Songwire will run, extra arguments for either tool,
  environment variables, proxy, cookies file, log level, a raw-output switch, the archive of downloaded songs, yt-dlp player
  clients, concurrent fragments, retries and rate limits, and a script runner with import, download and edit. Have fun.
- **AppImage.** One file, 69 MB, carries its own Python and GTK. Runs on old and new distros alike. Also: a GitHub repo, a README,
  a licence, and disclaimers, because SimplStudios is doing this properly.

### For developers

- **spotdl 4.6 compatibility.** `--print-skips` no longer exists, `--lyrics` takes provider names, `print` became `url`/`save`.
  Songwire passes `--lyrics genius musixmatch azlyrics` only when lyrics are on, and uses `--archive`, `--print-errors`,
  `--save-errors`, `--max-retries` and `--simple-tui`. spotDL exits `0` even when songs fail, so results come from the
  `--print-errors` summary, not the exit code.
- **Output handling.** Child processes run with `COLUMNS=1000` (rich wraps at 80 columns when piped, which broke line parsing),
  `TERM=dumb`, and `PYTHONUNBUFFERED=1`. Lines are stripped of ANSI codes and `[HH:MM:SS]` stamps. Progress for spotDL comes from
  `Found N songs in <name>` and `X/Y complete`; the song list for "start from N" and reordering comes from Spotify's public
  embed page, and the playlist name from `embed.spotify.com/oembed`. No login, no API keys.
- **yt-dlp integration.** Playlists are listed with `--flat-playlist --print playlist_index:%(id)s`, then split across N worker
  processes. Each worker prints `__SONG__`, `__P__` (via `--progress-template`) and `__FILE__` (via `--print after_move`), with
  `--progress` forced because `--print` implies `--quiet`. Deno is passed as `--js-runtimes deno:<path>`. Resume uses
  `--download-archive`. Video uses `-f bv*[height<=Q]+ba/b[height<=Q]/b --merge-output-format`.
- **Noise filter and error translation.** `NOISE` hides known-harmless lines; `EXPLAIN` maps engine errors (bot checks, 429s,
  private videos, network drops, missing Deno/FFmpeg, extractor changes, disk and permission errors) to a plain-English sentence and a fix.
  Advanced → Show raw output disables the filter.
- **Never give up.** There is no download timeout anywhere. A 5-minute stall produces a notice, not a failure. Stop is the only way a job ends early.
- **Resume.** Archives live at `~/.local/share/songwire/archive-<engine>.txt`. `.m3u` files are merged (existing order kept, new songs appended).
- **Machine-aware defaults.** `auto_threads()` picks concurrency from `os.cpu_count()` and physical memory, adjusted by the performance profile.
- **Crash precautions.** `sys.excepthook` logs to `logs/crash.log` and shows the real exception; config writes are atomic
  (temp file + rename); config loading validates types and migrates `~/.config/spotdlplus.json`; child processes run in their own
  session and the whole group is terminated on Stop (SIGTERM, then SIGKILL after 3 s).
- **AppImage build.** `build-appimage.sh` creates a conda-forge environment (Python 3.12, PyGObject 3.58, GTK 3.24.52, built against a
  glibc 2.17-era sysroot), prunes headers/locales/pip/Tk, strips symbols, and squashes with appimagetool (zstd). `AppRun`
  regenerates the gdk-pixbuf loader cache (its paths are absolute and the mount point changes every launch) and writes a fontconfig
  file that adds the bundled Inter font to the host's font setup. An optional GitHub Actions workflow (`pack/appimage-workflow.yml`) runs the
  same script on every `v*` tag once it is placed in `.github/workflows/`.

## [1.0.0] · "SpotDL Plus"

- The first release. Paste links, pick a destination (including an MP3 player), download with spotDL, and copy your own music to the player.
