#!/usr/bin/env python3
"""Songwire by SimplStudios - an easy-to-use GUI for spotDL and yt-dlp on Linux.

Songwire never downloads anything by itself. It politely drives two famous
open source tools (spotDL and yt-dlp), watches their output, and explains what
happened in plain English. Made by SimplStudios with open source tools.
"""
import glob, io, json, os, platform, random, re, shlex, shutil, signal, socket, subprocess, sys, tempfile, threading, time
import urllib.request, urllib.error, urllib.parse, zipfile

APP, VENDOR, VERSION = "Songwire", "SimplStudios", "2.0.0"
WEBSITE = "https://simplstudios.vercel.app"
EMAIL = "simplstudios@protonmail.com"
REPO = "https://github.com/SimplStudios/Songwire"

HERE = os.path.dirname(os.path.realpath(__file__))
DATA = os.path.expanduser("~/.local/share/songwire")
CFG = os.path.expanduser("~/.config/songwire.json")
OLD_CFG = os.path.expanduser("~/.config/spotdlplus.json")
FONTS = os.path.expanduser("~/.local/share/fonts/songwire")
SCRIPTS = os.path.join(DATA, "scripts")
BIN = os.path.join(DATA, "bin")
VENV = os.path.join(DATA, "venv")
LOGDIR = os.path.join(DATA, "logs")
CACHE = os.path.expanduser("~/.cache/songwire")
ICON = os.path.join(HERE, "icon.svg")
ENGINE_COLORS = {"spotdl": "#1ed760", "ytdlp": "#ff3b30"}
ENGINES = (("spotdl", "spotDL", "Audio with proper Spotify tags"), ("ytdlp", "yt-dlp", "Audio and video from YouTube"))
DOWNLOADS = os.path.expanduser("~/Downloads")

# Everything below is plain data: defaults, option lists and sample text.
DEF = {
    "engine": "spotdl", "tour": False, "nerd": False, "dark": False, "size": "10.5", "accent": "auto", "details": "simple",
    "profile": "auto", "facts": True, "celebrate": True, "notify": True,
    "dest": "downloads", "player": "/media/user/MP3 PLAYER", "folder": "Music", "custom": DOWNLOADS,
    "links": "", "source": "", "copyas": "playlist", "allfiles": False,
    "spotdl": {"format": "mp3", "bitrate": "320k", "threads": "auto", "art": "300", "youtube": True, "lyrics": False,
               "playlist": True, "order": True, "explicit": False, "sponsor": False, "force": False,
               "metadata": True, "thumbnail": True, "name": "{artists} - {title}"},
    "ytdlp": {"format": "mp3", "quality": "1080", "bitrate": "320k", "threads": "auto", "playlist": True, "order": True,
              "sponsor": False, "chapters": False, "subtitles": False, "force": False,
              "metadata": True, "thumbnail": True, "name": "{artists} - {title}"},
    "advanced": {"extra_spotdl": "", "extra_ytdlp": "", "env": "", "proxy": "", "cookies": "", "archive": True,
                 "raw": False, "log": "INFO", "jsruntime": "", "player_client": "", "fragments": "", "retries": "10",
                 "ratelimit": ""},
}
AUDIO = tuple("." + e for e in "mp3 m4a m4b mp4 aac flac alac ogg oga opus wav aiff aif wma ape wv mka webm amr mid".split())
VIDEO = (".mp4", ".mkv", ".webm")
PRESETS = [("{artists} - {title}", "Artist - Song"), ("{title} - {artists}", "Song - Artist"), ("{title}", "Song only"),
           ("{list-position} - {title}", "Playlist number - Song"), ("{album}/{track-number} - {title}", "Album folders")]
SAMPLE = {"artists": "Nova, Kai", "artist": "Nova", "title": "Night Drive", "album": "Neon", "track-number": "03",
          "list-position": "07", "year": "2026", "genre": "Synthwave"}
SPOTDL_FORMATS = [("mp3", "MP3 (plays everywhere)"), ("m4a", "M4A / AAC"), ("flac", "FLAC (lossless, big files)"),
                  ("ogg", "OGG Vorbis"), ("opus", "Opus (small, great quality)"), ("wav", "WAV (huge, uncompressed)")]
BITRATES = [("320k", "320 kbps (best MP3)"), ("256k", "256 kbps"), ("192k", "192 kbps"), ("128k", "128 kbps (small)"),
            ("auto", "Automatic (keeps the original quality)"), ("disable", "No re-encoding (fastest, only for m4a/opus)")]
YTDLP_FORMATS = [("mp3", "MP3 audio (plays everywhere)"), ("m4a", "M4A / AAC audio"), ("opus", "Opus audio (small)"),
                 ("flac", "FLAC audio (lossless, big files)"), ("mp4", "MP4 video (best for players)"),
                 ("mkv", "MKV video (keeps everything)"), ("webm", "WebM video (as YouTube made it)")]
QUALITIES = [("best", "Best available"), ("2160", "2160p (4K)"), ("1440", "1440p"), ("1080", "1080p (Full HD)"),
             ("720", "720p (HD)"), ("480", "480p"), ("360", "360p (small files)")]
ORDERS = [("playlist", "Playlist order (as it is online)"), ("reverse", "Reversed"), ("az", "A to Z by title"),
          ("za", "Z to A by title"), ("shuffle", "Shuffle")]
THREADS = [str(n) for n in (1, 2, 3, 4, 6, 8, 12, 16)]
PROFILES = [("auto", "Automatic (picked from your machine)"), ("eco", "Gentle (old or busy computers)"),
            ("balanced", "Balanced"), ("beast", "Speed demon (strong computers)")]
DETAIL_STYLES = [("simple", "Simple (pictures and plain words)"), ("terminal", "Terminal (green text, every line)")]
LOG_LEVELS = ["ERROR", "WARNING", "INFO", "DEBUG"]
YTDLP_CLIENTS = [("", "Default (let yt-dlp decide)"), ("web", "web"), ("android", "android"), ("ios", "ios"),
                 ("tv", "tv"), ("mweb", "mweb"), ("web_safari", "web_safari")]
LINK_RE = re.compile(r"https://([\w-]+\.)*(spotify\.com|youtube\.com|youtu\.be|music\.youtube\.com)/[\w/?=&%.+-]+", re.I)
NOISE = (re.compile(r"Failed to fetch secrets", re.I), re.compile(r"Falling back to default secret", re.I),
         re.compile(r"^Processing query:", re.I), re.compile(r"^\s*$"))
# engine error -> (what it means for a human, how to fix it)
EXPLAIN = [
    (re.compile(r"confirm you'?re not a bot|Sign in to confirm", re.I),
     "YouTube wants this device to prove it is human.",
     "Wait a few minutes and try again, or add a cookies.txt file in Advanced."),
    (re.compile(r"No supported JavaScript runtime|require Deno|download-deno", re.I),
     "Deno is missing, and YouTube refuses to download without it.", "Open Setup and install Deno."),
    (re.compile(r"This video is unavailable|Video unavailable|is private|Private video|removed by the uploader", re.I),
     "This song is private, blocked or gone from YouTube.", "Nothing to fix. It will be listed at the end."),
    (re.compile(r"age.?restricted|inappropriate for some users", re.I),
     "This song is age-restricted on YouTube.", "A cookies file from a signed-in browser (Advanced) unlocks it."),
    (re.compile(r"HTTP Error 429|Too Many Requests|rate.?limit|throttl", re.I),
     "YouTube is slowing this network down for a while.", "Songwire keeps trying. If it persists, wait a few minutes."),
    (re.compile(r"Name or service not known|Temporary failure in name resolution|Network is unreachable|Connection refused|No route to host|Connection reset|is not connected|Network Error|Errno -2|Errno -3|Errno 101|Errno 110|Errno 111|timed out|Timeout", re.I),
     "The internet connection dropped or YouTube is unreachable from here.", "Check your Wi-Fi or cable. Songwire keeps waiting and continues when it is back."),
    (re.compile(r"ffmpeg is not installed|ffmpeg not found|FFmpegError|FFprobeError|Could not find ffmpeg|Unable to find ffmpeg", re.I),
     "FFmpeg is missing or broken.", "Open Setup and install FFmpeg."),
    (re.compile(r"Requested format is not available", re.I),
     "That quality does not exist for this song.", "It falls back to the next best quality on its own."),
    (re.compile(r"Unsupported URL|is not a valid URL", re.I),
     "The tool does not understand that link.", "Paste a Spotify or YouTube link."),
    (re.compile(r"Spotify.*rate.?limit|Spotify is rate|SpotifyException|Failed to get Spotify|invalid_client|Could not initialize Spotify", re.I),
     "Spotify is refusing anonymous requests for a while.", "Wait a few minutes, or add Spotify API credentials in Advanced."),
    (re.compile(r"LookupError: No results found|No results found for song", re.I),
     "The song was not found on YouTube Music or YouTube.", "Try a YouTube link to the exact video instead."),
    (re.compile(r"ExtractorError|Unable to extract|nsig extraction failed|Sign in", re.I),
     "YouTube changed something and the tool does not understand it yet.", "Open Setup and update the tool."),
    (re.compile(r"Unable to download webpage|HTTP Error 5\d\d|HTTP Error 403", re.I),
     "YouTube answered with a server error.", "Songwire keeps trying. This usually clears up by itself."),
    (re.compile(r"AudioProviderError|YT-DLP download error", re.I),
     "The download was refused by the source.", "Check the lines above for the exact reason; usually Deno, cookies or the network."),
    (re.compile(r"disk|No space left|Errno 28", re.I),
     "The destination drive is full.", "Free some space or pick another folder at the top."),
    (re.compile(r"Permission denied|Errno 13|Read-only file system|Errno 30", re.I),
     "Songwire is not allowed to write to that folder.", "Pick another folder or fix the folder's permissions."),
    (re.compile(r"Song encoding failed|Conversion failed|Error while decoding", re.I),
     "A song could not be converted.", "It will be skipped and listed at the end. FFmpeg usually recovers on a retry."),
]


def clock(s):
    """Seconds -> '45s', '12m 05s', '1h 12m'. Hours take over once a job crosses an hour."""
    s = max(0, int(s))
    if s < 60: return f"{s}s"
    if s < 3600: return f"{s // 60}m {s % 60:02d}s"
    h, m = divmod(s, 3600)
    return f"{h}h {m // 60:02d}m"


def size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1000 or unit == "TB": return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1000.0
    return f"{n:.1f} TB"


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f: return f.read()
    except OSError: return ""


def fetch(url, timeout=10):
    """Small GET that returns text or ''. Never raises."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Songwire/" + VERSION})
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.read().decode("utf-8", "replace")
    except Exception: return ""


def latest_pypi(pkg):
    try:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{pkg}/json", timeout=8) as r: return json.load(r)["info"]["version"]
    except Exception: return ""


def host_python():
    """The user's own python3 (not Songwire's bundled one), for private virtual environments."""
    for p in ("/usr/bin/python3", "/usr/local/bin/python3"):
        if os.path.isfile(p): return p
    found = shutil.which("python3") or ""
    return "" if found and os.path.dirname(os.path.realpath(found)) == os.path.dirname(os.path.realpath(sys.executable)) else found


def engine_icon(engine):
    """Return a cached icon tinted to match the active engine."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"icon-{engine}.svg")
    try:
        if not os.path.exists(path) or os.path.getmtime(path) < os.path.getmtime(ICON):
            svg = read(ICON).replace("#1ed760", ENGINE_COLORS[engine]).replace("#1ED760", ENGINE_COLORS[engine])
            with open(path, "w") as f: f.write(svg)
    except OSError:
        return ICON
    return path


def deno_path():
    for p in (shutil.which("deno"), os.path.expanduser("~/.config/spotdl/deno"), os.path.join(BIN, "deno")):
        if p and os.path.isfile(p) and os.access(p, os.X_OK): return p
    return ""


def version_of(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
        out = (r.stdout + r.stderr).strip().splitlines()
        return out[0].strip() if out else ""
    except (OSError, subprocess.TimeoutExpired, IndexError): return ""


def dependencies(engine):
    """What this engine needs. 'required' items stop a download; optional ones add extra features."""
    items = []
    if engine == "spotdl":
        items.append({
            "id": "spotdl", "title": "spotDL", "required": True,
            "why": "Reads Spotify links and tags your songs properly.",
            "details": "spotDL looks up tracks, albums, and playlists from Spotify, finds matching audio on YouTube Music or YouTube, and writes complete tags (title, artist, album, track number, and cover art) into each file.",
            "without": "Songwire cannot download Spotify links in spotDL mode.",
            "cmds": "pipx install spotdl\n# or without pipx:\npip install --user spotdl",
            "install": "spotdl", "ver": ["spotdl", "--version"],
        })
    else:
        items.append({
            "id": "yt-dlp", "title": "yt-dlp", "required": True,
            "why": "Downloads songs and videos from YouTube.",
            "details": "yt-dlp fetches audio and video directly from YouTube and YouTube Music. In Songwire it supports MP3, M4A, Opus, and FLAC audio plus MP4, MKV, and WebM video up to 4K, with optional chapters and subtitles.",
            "without": "Songwire cannot download anything in yt-dlp mode.",
            "cmds": "pipx install yt-dlp\n# or without pipx:\nsudo apt install yt-dlp   # Debian/Ubuntu/Mint\nsudo dnf install yt-dlp   # Fedora\nsudo pacman -S yt-dlp     # Arch",
            "install": "ytdlp", "ver": ["yt-dlp", "--version"],
        })
    items += [
        {
            "id": "ffmpeg", "title": "FFmpeg", "required": True,
            "why": "Converts and tags every file.",
            "details": "FFmpeg is the open source audio and video toolkit that converts downloaded streams into MP3, M4A, FLAC, MP4, or MKV, merges video and audio tracks, and embeds metadata tags and cover art.",
            "without": "Downloads cannot be converted to your chosen format or tagged.",
            "cmds": "sudo apt install ffmpeg   # Debian/Ubuntu/Mint\nsudo dnf install ffmpeg   # Fedora\nsudo pacman -S ffmpeg     # Arch",
            "install": "ffmpeg", "ver": ["ffmpeg", "-version"],
        },
        {
            "id": "deno", "title": "Deno", "required": True,
            "why": "JavaScript runtime required by YouTube.",
            "details": "YouTube uses JavaScript challenges to serve media URLs. Both yt-dlp and spotDL rely on a JavaScript runtime like Deno to solve those challenges reliably.",
            "without": "YouTube frequently rejects downloads with extraction errors.",
            "cmds": "Use the Install Deno button in Setup, or install Deno from https://deno.com",
            "install": "deno", "ver": ["deno", "--version"],
        },
        {
            "id": "notify-send", "title": "Desktop notifications", "required": False,
            "why": "Shows a system notification when a download finishes.",
            "details": "notify-send (part of libnotify) lets Songwire display a native desktop notification when a playlist or file copy finishes while the window is in the background.",
            "without": "Songwire still works completely; you just won't get pop-up desktop notifications.",
            "cmds": "sudo apt install libnotify-bin   # Debian/Ubuntu/Mint\nsudo dnf install libnotify       # Fedora\nsudo pacman -S libnotify         # Arch",
            "install": "", "ver": None,
        },
        {
            "id": "pipx", "title": "pipx", "required": False,
            "why": "Installs spotDL and yt-dlp in isolated environments.",
            "details": "pipx keeps Python command-line tools like spotDL and yt-dlp cleanly isolated from your system Python packages. If pipx isn't installed, Songwire creates a private virtual environment inside ~/.local/share/songwire/venv.",
            "without": "Songwire falls back to a private Python virtual environment (requires python3-venv).",
            "cmds": "sudo apt install pipx   # Debian/Ubuntu/Mint\nsudo dnf install pipx   # Fedora\nsudo pacman -S python-pipx   # Arch",
            "install": "", "ver": None,
        },
    ]
    if engine == "ytdlp":
        items.append({
            "id": "AtomicParsley", "title": "AtomicParsley", "required": False,
            "why": "Embeds cover art inside M4A and MP4 files.",
            "details": "AtomicParsley handles artwork tags inside MPEG-4 containers (.m4a and .mp4). MP3, FLAC, and Opus don't need it.",
            "without": "M4A and MP4 downloads still work, just without embedded cover art.",
            "cmds": "sudo apt install atomicparsley   # Debian/Ubuntu/Mint\nsudo dnf install AtomicParsley   # Fedora\nsudo pacman -S atomicparsley     # Arch",
            "install": "", "ver": None,
        })
    for d in items:
        d["path"] = deno_path() if d["id"] == "deno" else (shutil.which(d["id"]) or "")
        d["ok"] = bool(d["path"])
        if d["ok"] and d["ver"]:
            d["version"] = version_of([d["path"], *d["ver"][1:]])
            if d["id"] == "ffmpeg": d["version"] = d["version"].split(" Copyright")[0].replace("ffmpeg version ", "")
            if d["id"] == "deno": d["version"] = d["version"].split(" ")[1] if len(d["version"].split(" ")) > 1 else d["version"]
        else: d["version"] = ""
    return items


def missing_required(engine):
    return [d for d in dependencies(engine) if d["required"] and not d["ok"]]


def machine():
    """Facts about the computer Songwire is running on. Everything is read from /proc and friends."""
    m = {"cores": os.cpu_count() or 1, "ram": 0.0, "cpu": platform.processor() or "", "kernel": platform.release(),
         "arch": platform.machine() or "unknown", "python": platform.python_version(), "hostname": socket.gethostname(),
         "desktop": os.environ.get("XDG_CURRENT_DESKTOP", "").replace(":", " / "), "shell": os.path.basename(os.environ.get("SHELL", "")),
         "uptime": 0.0, "swap": 0.0, "battery": False, "ssd": None, "distro": ""}
    try:
        info = platform.freedesktop_os_release()
        m["distro"] = " ".join(x for x in (info.get("NAME"), info.get("VERSION_ID") or info.get("VERSION")) if x)
    except OSError: pass
    try:
        m["ram"] = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        m["swap"] = int(re.search(r"SwapTotal:\s+(\d+)", read("/proc/meminfo")).group(1) or 0) * 1024
    except (ValueError, OSError, AttributeError, IndexError): pass
    cpu = re.search(r"model name\s*:\s*(.+)", read("/proc/cpuinfo"))
    if cpu: m["cpu"] = re.sub(r"\((R|TM)\)", "", cpu.group(1)).strip()
    up = re.match(r"([\d.]+)", read("/proc/uptime"))
    if up: m["uptime"] = float(up.group(1))
    m["battery"] = bool(glob.glob("/sys/class/power_supply/BAT*"))
    try:
        home = os.path.realpath(os.path.expanduser("~"))
        for block in reversed(home.split("/")):
            if os.path.isdir(f"/sys/block/{block}"):
                m["ssd"] = read(f"/sys/block/{block}/queue/rotational").strip() == "0"
                break
    except OSError: pass
    return m


def auto_threads(m, profile, engine):
    """Pick 'songs at a time' from the machine's muscle. Never more than the network can chew."""
    cores, ram = m["cores"], m["ram"] / 1e9
    if cores <= 1: n = 1
    elif cores == 2 or ram < 3.5: n = 2
    elif cores <= 4: n = 3
    elif cores <= 8: n = 4
    else: n = 6
    if profile == "eco": n = max(1, n // 2)
    elif profile == "beast": n = min(8, n * 2)
    if engine == "ytdlp": n = min(n, 4) if profile != "beast" else min(n, 6)
    return n


def facts(m, engine, deps, dest, files):
    """True statements about THIS device, shown while Songwire is busy."""
    out = [f"Your computer has {m['cores']} processing thread{'s' if m['cores'] != 1 else ''}.",
           f"You are running {m['distro'] or 'Linux'} with kernel {m['kernel']}.",
           f"Songwire is running on Python {m['python']} inside a {m['arch']} machine."]
    if m["cpu"]: out.append(f"Your processor is {m['cpu']}.")
    if m["ram"]: out.append(f"This machine has {m['ram'] / 1e9:.1f} GB of memory.")
    if m["desktop"]: out.append(f"{m['desktop']} is drawing your desktop right now.")
    if m["hostname"]: out.append(f"Your computer calls itself {m['hostname']}.")
    if m["shell"]: out.append(f"Your login shell is {m['shell']}.")
    if m["uptime"]: out.append(f"This computer has been on for {clock(m['uptime'])} without a restart.")
    if m["battery"]: out.append("You are on a laptop, so there is a battery to think about.")
    if m["swap"]: out.append(f"There is {m['swap'] / 1e9:.1f} GB of swap space for when memory gets tight.")
    try:
        load = os.getloadavg()[0]
        out.append(f"Right now the processor is about {min(100, load / max(1, m['cores']) * 100):.0f}% busy.")
    except OSError: pass
    try:
        u = shutil.disk_usage(dest)
        out.append(f"The destination drive has {u.free / 1e9:.1f} GB free out of {u.total / 1e9:.0f} GB.")
        if m["ssd"] is not None: out.append("That drive is an SSD, so writing songs is quick." if m["ssd"] else "That drive is a spinning hard disk, so big playlists take a little longer.")
    except OSError: pass
    if files is not None: out.append(f"There are already {files} song{'s' if files != 1 else ''} in your music folder.")
    for d in deps:
        if d["ok"] and d["version"]: out.append(f"Your {d['title']} is version {d['version']}.")
    return out


def count_songs(folder):
    try: return sum(1 for e in os.scandir(folder) if e.is_file() and e.name.lower().endswith(AUDIO + VIDEO) and not e.name.startswith("."))
    except OSError: return None


def spotdl_command(c, adv, queries, threads, m3u, archive, errors, binary="spotdl"):
    """The exact spotDL command Songwire will run. Also shown in Advanced."""
    cmd = [binary, "download", *queries, "--threads", str(threads), "--format", c["format"], "--bitrate", c["bitrate"],
           "--output", c["name"] + ".{output-ext}", "--audio", "youtube-music", "youtube",
           "--overwrite", "force" if c["force"] else "skip", "--archive", archive, "--print-errors",
           "--save-errors", errors, "--simple-tui", "--log-level", adv["log"], "--max-retries", "5"]
    if c["lyrics"]: cmd += ["--lyrics", "genius", "musixmatch", "azlyrics"]
    if c["explicit"]: cmd.append("--skip-explicit")
    if c["sponsor"]: cmd.append("--sponsor-block")
    if m3u: cmd += ["--m3u", m3u]
    if adv["proxy"]: cmd += ["--proxy", adv["proxy"]]
    if adv["cookies"]: cmd += ["--cookie-file", adv["cookies"]]
    if adv["extra_spotdl"]:
        try: cmd += shlex.split(adv["extra_spotdl"])
        except ValueError: pass
    return cmd


def ytdlp_command(c, adv, urls, archive, binary="yt-dlp"):
    """The exact yt-dlp command for one worker. Also shown in Advanced."""
    video = c["format"] in ("mp4", "mkv", "webm")
    cmd = [binary, "--newline", "--no-colors", "--progress", "--no-warnings" if adv["log"] != "DEBUG" else "--verbose",
           "--print", "before_dl:__SONG__%(title)s", "--print", "after_move:__FILE__%(filepath)s",
           "--progress-template", "download:__P__%(progress._percent_str)s",
           "--force-overwrites" if c["force"] else "--no-overwrites", "--continue", "--ignore-errors", "--no-abort-on-error",
           "--retries", adv["retries"] or "10", "--output-na-placeholder", "Unknown", "-o", c["name"] + ".%(ext)s"]
    if adv["archive"]: cmd += ["--download-archive", archive]
    if video:
        cap = "" if c["quality"] == "best" else f"[height<={c['quality']}]"
        cmd += ["-f", f"bv*{cap}+ba/b{cap}/b", "--merge-output-format", c["format"]]
        if c["subtitles"]: cmd += ["--embed-subs", "--sub-langs", "all"]
        if c["chapters"]: cmd.append("--embed-chapters")
    else:
        cmd += ["-x", "--audio-format", c["format"], "--audio-quality", c["bitrate"].replace("k", "K")]
    if c["metadata"]: cmd.append("--embed-metadata")
    if c["thumbnail"]: cmd.append("--embed-thumbnail")
    if c["sponsor"]: cmd += ["--sponsorblock-remove", "sponsor,selfpromo,interaction"]
    deno = deno_path() or adv["jsruntime"]
    if deno: cmd += ["--js-runtimes", f"deno:{adv['jsruntime'] or deno}"]
    if adv["player_client"]: cmd += ["--extractor-args", f"youtube:player_client={adv['player_client']}"]
    if adv["fragments"]: cmd += ["-N", adv["fragments"]]
    if adv["ratelimit"]: cmd += ["--limit-rate", adv["ratelimit"]]
    if adv["proxy"]: cmd += ["--proxy", adv["proxy"]]
    if adv["cookies"]: cmd += ["--cookies", adv["cookies"]]
    if adv["extra_ytdlp"]:
        try: cmd += shlex.split(adv["extra_ytdlp"])
        except ValueError: pass
    return cmd + urls


def explain(line):
    """Turn an engine error into (what happened, how to fix it) or None."""
    for rx, what, fix in EXPLAIN:
        if rx.search(line): return what, fix
    return None


def is_noise(line, raw=False):
    return not raw and any(rx.search(line) for rx in NOISE)


def clean_line(raw_line):
    """Strip colours, the [HH:MM:SS] stamp and trailing spaces from an engine line."""
    line = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", raw_line).rstrip()
    return re.sub(r"^\[\d\d:\d\d:\d\d\]\s*", "", line)


def kind_of(url):
    u = url.lower()
    if "spotify.com" in u:
        for k in ("playlist", "album", "track", "artist"):
            if f"/{k}/" in u: return "spotify-" + k
    if "youtu.be/" in u or "watch?v=" in u or "shorts/" in u or "music.youtube.com/watch" in u: return "youtube-video"
    if "playlist?list=" in u or "/playlist/" in u: return "youtube-playlist"
    if "spotify.com" in u: return "spotify"
    return "youtube"


def link_id(url):
    m = re.search(r"(?:playlist|album|track|artist)/([A-Za-z0-9]+)|[?&]list=([A-Za-z0-9_-]+)|[?&]v=([A-Za-z0-9_-]{6,})|youtu\.be/([A-Za-z0-9_-]{6,})|shorts/([A-Za-z0-9_-]{6,})", url)
    return next((g for g in m.groups() if g), "") if m else ""


def safe_name(text, fallback="Playlist"):
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", text).strip(" .")[:80]
    return text or fallback


def spotify_name(url):
    data = fetch(f"https://embed.spotify.com/oembed?url={urllib.parse.quote(url, safe='')}", 8)
    try: return json.loads(data).get("title", "")
    except ValueError: return ""


def spotify_tracks(url):
    """Public embed page -> ordered Spotify track URLs. Used for 'start from song N' and reordering."""
    k, ident = kind_of(url), link_id(url)
    if k not in ("spotify-playlist", "spotify-album", "spotify-artist") or not ident: return []
    page = fetch(f"https://open.spotify.com/embed/{k.split('-')[1]}/{ident}", 15)
    seen, out = set(), []
    for m in re.finditer(r"spotify:track:([A-Za-z0-9]+)", page):
        if m.group(1) not in seen:
            seen.add(m.group(1)); out.append(f"https://open.spotify.com/track/{m.group(1)}")
    return out


def safe_files(folder):
    """Snapshot of finished audio/video files in a folder (used to notice new files arriving)."""
    try: return {e.name for e in os.scandir(folder) if e.is_file() and e.name.lower().endswith(AUDIO + VIDEO)}
    except OSError: return set()


def merge_m3u(path, lines):
    """Add songs to a playlist file without losing the ones already there (keeps the old order)."""
    old = [l.strip() for l in read(path).splitlines() if l.strip() and not l.startswith("#")]
    merged = old + [l for l in lines if l not in old]
    try:
        with open(path, "w", encoding="utf-8") as f: f.write("# Created by Songwire by SimplStudios\n" + "\n".join(merged) + "\n")
    except OSError: pass
    return merged


import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Gio, Pango  # noqa: E402


def pill(label=None, classes=(), icon=None, tooltip=None):
    """A flat button styled as a pill. Songwire marks the selected one with the 'active' class itself,
    because GTK 3's :checked styling on radio buttons is unreliable across builds."""
    b = Gtk.Button(relief=Gtk.ReliefStyle.NONE, tooltip_text=tooltip)
    b.set_focus_on_click(False)
    for c in classes: b.get_style_context().add_class(c)
    if icon:
        box = Gtk.Box(spacing=8)
        img = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU); img.set_pixel_size(16)
        box.pack_start(img, False, False, 0)
        lbl = Gtk.Label(label=label, xalign=0)
        pass
        box.pack_start(lbl, False, False, 0)
        b.add(box)
    else:
        b.add(Gtk.Label(label=label))
    return b


def mark_active(buttons, key):
    for k, b in buttons.items():
        ctx = b.get_style_context()
        ctx.add_class("active") if k == key else ctx.remove_class("active")


class App(Gtk.Window):
    def __init__(self):
        super().__init__(title=f"{APP} by {VENDOR}")
        self.load_cfg()
        if os.path.isdir(os.path.join(HERE, "icons")):
            Gtk.IconTheme.get_default().prepend_search_path(os.path.join(HERE, "icons"))
        self.set_resizable(True)
        # Fit comfortably inside the user's actual screen workarea instead of overflowing
        win_w, win_h = 940, 620
        try:
            display = Gdk.Display.get_default()
            mon = display.get_primary_monitor() or (display.get_monitor(0) if display.get_n_monitors() else None)
            if mon:
                wa = mon.get_workarea()
                win_w = max(720, min(960, wa.width - 80))
                win_h = max(480, min(640, wa.height - 80))
        except Exception:
            pass
        self.set_default_size(win_w, win_h)
        self.set_size_request(700, 460)
        self.update_window_icons(self.cfg["engine"])
        self.m = machine()
        self.proc, self.thread, self.running, self.stopped = None, None, False, False
        self.w, self.pages, self.nav, self.songs = {}, {}, {}, {}
        self.tool_filter = "all"
        self.done = self.total = 0
        self.frac, self.stamps, self.stage, self.list_name = 0.0, [], "", ""
        self.fail_list, self.skipped, self.files_new, self.shown_facts = [], 0, [], []
        self.style = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.style, 600)

        head = Gtk.HeaderBar(title=APP, subtitle=f"by {VENDOR}", show_close_button=True, has_subtitle=True)
        head.get_style_context().add_class("titlebar")
        head.set_decoration_layout(":minimize,maximize,close")
        head.props.spacing = 6
        self.head_title = Gtk.Label(label=f"{APP}  ·  {'spotDL' if self.cfg['engine'] == 'spotdl' else 'yt-dlp'} mode", ellipsize=Pango.EllipsizeMode.END)
        self.head_title.get_style_context().add_class("head-title")
        head.set_custom_title(self.head_title)

        # Working Help / Tutorial button and App Icon menu button in top right
        help_btn = Gtk.Button(label="?", relief=Gtk.ReliefStyle.NONE, tooltip_text="Open the Songwire guide")
        help_btn.get_style_context().add_class("head-icon-btn")
        help_btn.set_focus_on_click(False)
        help_btn.connect("clicked", lambda *_: self.tour())
        head.pack_end(help_btn)

        self.top_icon_img = Gtk.Image()
        self.top_icon_img.set_pixel_size(20)
        top_pb = self.pixbuf(engine_icon(self.cfg["engine"]), 20)
        if top_pb: self.top_icon_img.set_from_pixbuf(top_pb)
        menu_btn = Gtk.MenuButton(relief=Gtk.ReliefStyle.NONE, tooltip_text="Songwire menu")
        menu_btn.get_style_context().add_class("head-icon-btn")
        menu_btn.set_focus_on_click(False)
        menu_btn.add(self.top_icon_img)
        menu = Gtk.Menu()
        for label, cb in (
            ("Tutorial / Guide", lambda: self.tour()),
            ("Setup & Tools", lambda: self.go("setup")),
            ("Settings", lambda: self.go("settings")),
            ("About Songwire", lambda: self.about()),
            ("Quit", lambda: self.closing()),
        ):
            mi = Gtk.MenuItem(label=label)
            mi.connect("activate", lambda _, fn=cb: fn())
            menu.append(mi)
        menu.show_all()
        menu_btn.set_popup(menu)
        head.pack_end(menu_btn)
        self.set_titlebar(head)

        self.overlay = Gtk.Overlay()
        self.add(self.overlay)
        shell = Gtk.Box(spacing=0)
        self.overlay.add(shell)
        self.build_sidebar(shell)
        self.build_main(shell)

        self.cheer = Gtk.Revealer(valign=Gtk.Align.START, halign=Gtk.Align.CENTER, transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, transition_duration=450, can_focus=False)
        self.cheer_box = Gtk.Box(spacing=10, margin=10)
        self.cheer_box.get_style_context().add_class("cheer")
        self.cheer_label = Gtk.Label()
        self.cheer_box.add(self.cheer_label)
        self.cheer.add(self.cheer_box)
        self.overlay.add_overlay(self.cheer)
        self.overlay.set_overlay_pass_through(self.cheer, True)
        self.toast_rev = Gtk.Revealer(valign=Gtk.Align.END, halign=Gtk.Align.CENTER, transition_type=Gtk.RevealerTransitionType.SLIDE_UP, transition_duration=300, margin=20, can_focus=False)
        self.toast_label = Gtk.Label(margin=8)
        self.toast_label.get_style_context().add_class("toast")
        self.toast_rev.add(self.toast_label)
        self.overlay.add_overlay(self.toast_rev)
        self.overlay.set_overlay_pass_through(self.toast_rev, True)
        self.confetti = Gtk.DrawingArea(halign=Gtk.Align.FILL, valign=Gtk.Align.FILL, app_paintable=True, can_focus=False)
        self.confetti.set_no_show_all(True)
        self.overlay.add_overlay(self.confetti)
        self.overlay.set_overlay_pass_through(self.confetti, True)
        self.confetti.connect("draw", self.draw_confetti)

        self.mon = Gio.VolumeMonitor.get()
        for sig in ("mount-added", "mount-removed"): self.mon.connect(sig, lambda *a: self.refresh())
        self.connect("key-press-event", self.key)
        self.connect("delete-event", self.closing)
        self.deps = []
        self.build_download(); self.build_songs(); self.build_settings(); self.build_look(); self.build_setup(); self.build_advanced()
        self.engine_img.set_from_pixbuf(self.pixbuf(engine_icon(self.cfg["engine"]), 46))
        self.refresh()
        self.theme()
        self.go("download")
        self.update_summary()
        GLib.timeout_add(200, self.tick)
        self.install_fonts()
        GLib.idle_add(self.check)
        if not self.cfg["tour"]: GLib.timeout_add(400, self.tour)

    # ---------- configuration ---------------------------------------------------
    OLD_MAP = {"format": ("spotdl", "format"), "bitrate": ("spotdl", "bitrate"), "art": ("spotdl", "art"), "threads": ("spotdl", "threads"),
               "name": ("spotdl", "name"), "youtube": ("spotdl", "youtube"), "lyrics": ("spotdl", "lyrics"), "playlist": ("spotdl", "playlist"),
               "dates": ("spotdl", "order"), "explicit": ("spotdl", "explicit"), "sponsor": ("spotdl", "sponsor"), "force": ("spotdl", "force")}

    def load_cfg(self):
        self.cfg = json.loads(json.dumps(DEF))
        for path in (OLD_CFG, CFG):
            try:
                with open(path) as f: old = json.load(f)
            except (OSError, ValueError): continue
            if not isinstance(old, dict): continue
            for k, v in old.items():
                if path == OLD_CFG and k in self.OLD_MAP:
                    self.cfg[self.OLD_MAP[k][0]][self.OLD_MAP[k][1]] = v
                elif path == OLD_CFG and k == "accent":
                    if re.fullmatch(r"#[0-9a-fA-F]{6}", str(v)) and v.lower() != "#1ed760": self.cfg["accent"] = v
                elif k in DEF and not isinstance(DEF[k], dict):
                    if k == "accent" and not re.fullmatch(r"auto|#[0-9a-fA-F]{6}", str(v)): continue
                    if k == "engine" and v not in ENGINE_COLORS: v = "spotdl"
                    if type(v) is type(DEF[k]) or (isinstance(DEF[k], str) and isinstance(v, str)): self.cfg[k] = v
                elif k in DEF and isinstance(DEF[k], dict) and isinstance(v, dict):
                    self.cfg[k].update({a: b for a, b in v.items() if a in DEF[k] and type(b) is type(DEF[k][a])})

    def save(self):
        free = ("env", "extra_spotdl", "extra_ytdlp", "proxy", "cookies", "ratelimit", "jsruntime", "fragments", "retries", "player_client")
        for key, w in self.w.items():
            if isinstance(w, Gtk.Entry): val = w.get_text().strip() if key.split(".")[-1] in free else w.get_text().strip().strip("/")
            elif isinstance(w, Gtk.Switch): val = w.get_active()
            elif isinstance(w, Gtk.ComboBoxText): val = w.get_active_id() or ""
            elif isinstance(w, Gtk.SpinButton): val = str(int(w.get_value()))
            elif isinstance(w, Gtk.FileChooserButton): val = w.get_filename() or ""
            else: continue
            if "." in key:
                section, name = key.split(".", 1); self.cfg[section][name] = val
            else: self.cfg[key] = val
        self.cfg["links"] = self.links_text()
        self.cfg["source"] = self.source.get_filename() or ""
        try:
            os.makedirs(os.path.dirname(CFG), exist_ok=True)
            with tempfile.NamedTemporaryFile("w", dir=os.path.dirname(CFG), delete=False, suffix=".tmp") as f:
                json.dump(self.cfg, f, indent=1); tmp = f.name
            os.replace(tmp, CFG)
        except OSError as e: self.say(f"Couldn't save settings: {e}")

    # ---------- look -------------------------------------------------------------
    def pixbuf(self, path, px):
        try: return GdkPixbuf.Pixbuf.new_from_file_at_scale(path, px, px, True)
        except (GLib.Error, OSError): return None

    def update_window_icons(self, engine):
        path = engine_icon(engine)
        icons = [p for p in (self.pixbuf(path, s) for s in (16, 32, 48, 128, 256)) if p]
        if icons:
            self.set_icon_list(icons)
            Gtk.Window.set_default_icon_list(icons)
        if hasattr(self, "top_icon_img"):
            pb = self.pixbuf(path, 20)
            if pb: self.top_icon_img.set_from_pixbuf(pb)

    def accent(self):
        a = self.cfg["accent"]
        return a if re.fullmatch(r"#[0-9a-fA-F]{6}", a or "") else ENGINE_COLORS[self.cfg["engine"]]

    def theme(self):
        a = self.accent()
        on = "#000" if sum(int(a[i:i + 2], 16) * k for i, k in ((1, .3), (3, .6), (5, .1))) > 110 else "#fff"
        red, green, dim = "#e0242a", "#17a34a", "#77777d"
        if self.cfg["dark"]:
            bg, card, side, fg, border, dim = "#161618", "#242428", "#0c0c0d", "#f5f5f7", "#2a2a2e", "#9a9aa2"
        else:
            bg, card, side, fg, border, dim = "#ffffff", "#f0f0f3", "#f6f6f8", "#1d1d1f", "#e4e4e9", "#6e6e76"
        term = self.cfg["details"] == "terminal"
        css = f"""
        * {{ font-family: "Inter", "SF Pro Text", "DejaVu Sans", sans-serif; font-size: {self.cfg['size']}pt; }}
        window, stack, textview text, menu, list, list row {{ background: {bg}; color: {fg}; }}
        headerbar.titlebar {{ background: {bg}; color: {fg}; border: none; box-shadow: none; min-height: 34px; }}
        .head-title {{ font-size: 10pt; font-weight: bold; color: {dim}; letter-spacing: .3px; }}
        button.head-icon-btn {{ background: transparent; padding: 4px 8px; border-radius: 8px; min-width: 28px; min-height: 28px; }}
        button.head-icon-btn:hover {{ background: {card}; box-shadow: none; }}
        .sidebar {{ background: {side}; border-right: 1px solid {border}; }}
        .brand-title {{ font-size: 15pt; font-weight: bold; }}
        .brand-sub {{ font-size: 9pt; color: {dim}; }}
        .dim {{ color: {dim}; }} .muted {{ opacity: .65; }}
        .side-status {{ font-size: 9pt; padding: 4px 10px; border-radius: 12px; background: {card}; color: {fg}; }}
        .side-status.warn {{ color: #9a5b00; }}
        button, entry, spinbutton, combobox {{ background: {card}; color: {fg}; border: none; box-shadow: none; text-shadow: none; border-radius: 9px; }}
        button {{ padding: 6px 13px; transition: 180ms ease; }}
        button:hover {{ box-shadow: 0 0 0 2px {a}; }}
        button.flat {{ background: transparent; }}
        button.link {{ background: transparent; padding: 2px 4px; color: {dim}; }}
        button.go {{ background: {a}; color: {on}; font-weight: bold; padding: 10px 26px; font-size: 11pt; }}
        button.go label {{ color: {on}; }}
        button.danger {{ background: {red}; color: #fff; }}
        button.danger label {{ color: #fff; }}
        button:disabled {{ opacity: .4; }}
        combobox button, spinbutton button {{ background: transparent; box-shadow: none; }}
        combobox button {{ padding: 4px 8px; }}
        button.nav, button.engine, button.seg {{ background: transparent; border-radius: 10px; padding: 7px 10px; transition: 220ms ease; box-shadow: none; }}
        button.nav:hover, button.engine:hover, button.seg:hover {{ background: {card}; }}
        button.nav.active {{ background: {a}; color: {on}; }}
        button.nav.active label, button.nav.active image {{ color: {on}; }}
        button.nav image {{ padding-right: 8px; }}
        button.engine {{ border-radius: 18px; padding: 6px 0; }}
        button.engine.active {{ font-weight: bold; }}
        button.engine-spotdl.active {{ background: {ENGINE_COLORS['spotdl']}; color: #000; }}
        button.engine-spotdl.active label {{ color: #000; }}
        button.engine-ytdlp.active {{ background: {ENGINE_COLORS['ytdlp']}; color: #fff; }}
        button.engine-ytdlp.active label {{ color: #fff; }}
        button.seg {{ border-radius: 8px; padding: 5px 10px; }}
        button.seg.active {{ background: {a}; color: {on}; }}
        button.seg.active label {{ color: {on}; }}
        .card {{ background: {card}; border-radius: 12px; padding: 10px 14px; }}
        button.tool-card {{ background: {card}; border-radius: 12px; padding: 10px 14px; }}
        button.tool-card:hover {{ box-shadow: 0 0 0 2px {a}; }}
        .card entry, .card textview text {{ background: {bg}; }}
        .stamp-ok {{ color: {green}; font-size: 20pt; font-weight: bold; }}
        .stamp-missing {{ color: {red}; font-size: 20pt; font-weight: bold; }}
        .tag {{ border-radius: 10px; padding: 2px 9px; font-size: 8.5pt; background: {bg}; color: {dim}; }}
        .tag-required {{ color: {red}; }} .tag-optional {{ color: {green}; }}
        .song-title {{ font-weight: bold; }}
        .cheer {{ background: {a}; color: {on}; border-radius: 16px; padding: 12px 22px; font-size: 13pt; font-weight: bold;
                  box-shadow: 0 6px 24px rgba(0,0,0,.25); }}
        .cheer label {{ color: {on}; }}
        .toast {{ background: {fg}; color: {bg}; border-radius: 18px; padding: 7px 16px; font-size: 9.5pt; }}
        switch:checked, progressbar progress {{ background: {a}; border-color: {a}; }}
        switch {{ border-radius: 16px; }}
        progressbar trough, progressbar progress {{ min-height: 10px; border-radius: 10px; }}
        progressbar text {{ color: {fg}; font-size: 9pt; }}
        scale trough {{ background: {card}; }}
        scrollbar {{ background: transparent; }}
        .terminal {{ background: #0b0f0c; border-radius: 12px; }}
        .terminal text {{ background: #0b0f0c; color: #39ff7a; font-family: "DejaVu Sans Mono", "Monospace", monospace; font-size: 9.5pt; caret-color: #39ff7a; }}
        .terminal text selection {{ background: #1ed760; color: #000; }}
        .simple-log {{ background: {card}; border-radius: 12px; }}
        .simple-log text {{ background: {card}; color: {fg}; }}
        .mono {{ font-family: "DejaVu Sans Mono", monospace; font-size: 9pt; }}
        .fact {{ color: {dim}; font-size: 9.5pt; font-style: italic; }}
        .section {{ font-weight: bold; font-size: 11pt; }}
        .warn-box {{ background: #fff4d6; color: #5a4300; border-radius: 12px; padding: 10px; }}
        .warn-box label {{ color: #5a4300; }}
        """
        self.css = css
        self.style.load_from_data(css.encode())
        self.head_title.set_text(f"{APP}  ·  {'spotDL' if self.cfg['engine'] == 'spotdl' else 'yt-dlp'} mode  ·  v{VERSION}")

    # ---------- sidebar ----------------------------------------------------------
    def build_sidebar(self, shell):
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0, width_request=216, margin=12)
        side.get_style_context().add_class("sidebar")
        shell.pack_start(side, False, False, 0)
        brand = Gtk.Box(spacing=10)
        self.engine_img = Gtk.Image(margin_end=2)
        brand.pack_start(self.engine_img, False, False, 0)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0, valign=Gtk.Align.CENTER)
        t = Gtk.Label(label=APP, xalign=0); t.get_style_context().add_class("brand-title")
        s = Gtk.Label(label=f"by {VENDOR}", xalign=0); s.get_style_context().add_class("brand-sub")
        text.pack_start(t, False, False, 0); text.pack_start(s, False, False, 0)
        brand.pack_start(text, True, True, 0)
        side.pack_start(brand, False, False, 0)

        switch = Gtk.Box(spacing=4, margin_top=14)
        self.engine_btns = {}
        for key, title, _ in ENGINES:
            b = pill(title, ("engine", "engine-" + key), tooltip="Switch to " + title)
            b.connect("clicked", lambda _, k=key: self.switch_engine(k))
            switch.pack_start(b, True, True, 0)
            self.engine_btns[key] = b
        mark_active(self.engine_btns, self.cfg["engine"])
        side.pack_start(switch, False, False, 0)

        self.side_status = Gtk.Label(label="Checking your tools…", xalign=0.5, margin_top=10)
        self.side_status.get_style_context().add_class("side-status")
        self.side_status.get_style_context().add_class("warn")
        status_btn = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        status_btn.get_style_context().add_class("flat")
        status_btn.add(self.side_status)
        status_btn.connect("clicked", lambda *_: self.go("setup"))
        status_btn.set_tooltip_text("Opens Setup")
        side.pack_start(status_btn, False, False, 0)

        nav = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_top=14)
        side.pack_start(nav, True, True, 0)
        for key, title, icon in (("download", "Download", "songwire-download-symbolic"), ("songs", "My songs", "songwire-songs-symbolic"),
                                 ("settings", "Settings", "songwire-settings-symbolic"), ("look", "Look", "songwire-look-symbolic"),
                                 ("setup", "Setup", "songwire-setup-symbolic"), ("advanced", "Advanced", "songwire-advanced-symbolic")):
            b = pill(title, ("nav",), icon, tooltip=title)
            b.connect("clicked", lambda _, k=key: self.go(k))
            nav.pack_start(b, False, False, 0)
            self.nav[key] = b

        foot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_top=10)
        v = Gtk.Label(label=f"v{VERSION}  ·  {WEBSITE.replace('https://', '')}", xalign=0)
        v.get_style_context().add_class("brand-sub"); v.set_selectable(True)
        link = Gtk.Button(label=f"Made by {VENDOR}", relief=Gtk.ReliefStyle.NONE, xalign=0)
        link.get_style_context().add_class("link")
        link.connect("clicked", lambda *_: self.open_url(WEBSITE))
        foot.pack_start(link, False, False, 0); foot.pack_start(v, False, False, 0)
        side.pack_end(foot, False, False, 0)

    def build_main(self, shell):
        self.right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=14)
        shell.pack_start(self.right, True, True, 0)
        row = self.row(self.right)
        row.pack_start(Gtk.Label(label="Save to"), False, False, 0)
        self.dest = Gtk.ComboBoxText()
        for cell in self.dest.get_cells():
            cell.set_property("ellipsize", Pango.EllipsizeMode.MIDDLE)
        self.dest.connect("changed", self.picked)
        row.pack_start(self.dest, True, True, 0)
        self.button("Other folder", self.browse, row)
        self.button("Open", lambda: self.open_url(self.target()) if os.path.isdir(self.target()) else self.toast("That folder doesn't exist yet"), row)
        self.eject_btn = self.button("Eject", self.eject, row)
        self.space = Gtk.Label(xalign=1)
        self.space.get_style_context().add_class("dim")
        row.pack_start(self.space, False, False, 8)

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_UP_DOWN, transition_duration=280)
        self.right.pack_start(self.stack, True, True, 0)

        status = self.row(self.right)
        self.spin = Gtk.Spinner()
        status.pack_start(self.spin, False, False, 0)
        self.bar = Gtk.ProgressBar(show_text=True, text="Ready when you are", valign=Gtk.Align.CENTER, pulse_step=0.03)
        status.pack_start(self.bar, True, True, 0)
        self.stop = self.button("Stop", self.confirm_stop, status)
        self.stop.set_sensitive(False)
        self.fact = Gtk.Label(xalign=0, wrap=True, margin_start=4)
        self.fact.get_style_context().add_class("fact")
        self.fact.set_no_show_all(True)
        self.right.pack_start(self.fact, False, False, 0)

        head = self.row(self.right)
        self.details_btn = self.button("▸ Details", self.toggle_details, head, "flat")
        self.style_btns = {}
        for key, label in (("simple", "Simple"), ("terminal", "Terminal")):
            b = pill(label, ("seg",), tooltip="Details style")
            b.connect("clicked", lambda _, k=key: self.set_details(k))
            head.pack_start(b, False, False, 0)
            self.style_btns[key] = b
        self.copy_btn = self.button("Copy log", self.copy_log, head)
        self.button("Clear", self.clear_log, head)
        head.pack_end(Gtk.Label(label="Ctrl+C copies the log", xalign=1), False, False, 0)
        head.get_children()[-1].get_style_context().add_class("dim")

        self.details = Gtk.Box(spacing=0)
        self.details.set_size_request(-1, 130)
        self.log = Gtk.TextView(editable=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=8, right_margin=8, top_margin=4, cursor_visible=False)
        self.log.get_style_context().add_class("terminal")
        self.log.set_tooltip_text("Ctrl+C copies (select text or copy everything)")
        self.log.connect("key-press-event", self.log_key)
        self.log_drag = Gtk.ScrolledWindow()
        self.log_drag.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.log.set_hexpand(True)
        self.log_drag.add(self.log)
        self.simple = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin=8)
        self.simple.get_style_context().add_class("simple-log")
        self.simple_drag = Gtk.ScrolledWindow()
        self.simple_drag.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.simple_drag.get_style_context().add_class("simple-log")
        self.simple_drag.add(self.simple)
        self.details.pack_start(self.log_drag, True, True, 0)
        self.details.pack_start(self.simple_drag, True, True, 0)
        self.details.show_all()
        self.log_drag.set_no_show_all(True); self.simple_drag.set_no_show_all(True)
        self.details.set_no_show_all(True)
        self.right.pack_start(self.details, False, False, 0)
        self.set_details(self.cfg["details"])
        self.toggle_details(False)

    # ---------- small helpers -------------------------------------------------------
    def row(self, box):
        r = Gtk.Box(spacing=8)
        box.pack_start(r, False, False, 0)
        return r

    def page(self, key, title, subtitle=None):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=2)
        head = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        t = Gtk.Label(label=title, xalign=0); t.get_style_context().add_class("section")
        head.pack_start(t, False, False, 0)
        if subtitle:
            s = Gtk.Label(label=subtitle, xalign=0, wrap=True); s.get_style_context().add_class("dim")
            head.pack_start(s, False, False, 0)
        box.pack_start(head, False, False, 0)
        s = Gtk.ScrolledWindow(min_content_height=180)
        s.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        s.add(box)
        self.stack.add_titled(s, key, title)
        self.pages[key] = box
        return box

    def button(self, text, fn, box, style=None, tooltip=None):
        b = Gtk.Button(label=text)
        b.connect("clicked", lambda *_: fn())
        if style: b.get_style_context().add_class(style)
        if tooltip: b.set_tooltip_text(tooltip)
        box.pack_start(b, False, False, 0)
        return b

    def card(self, page, title, desc, widget, pack=True, wide=False):
        box, text = Gtk.Box(spacing=12), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.get_style_context().add_class("card")
        text.pack_start(Gtk.Label(label=title, xalign=0), False, False, 0)
        if desc:
            d = Gtk.Label(label=desc, xalign=0, wrap=True, max_width_chars=58)
            d.get_style_context().add_class("dim")
            text.pack_start(d, False, False, 0)
        box.pack_start(text, not wide, wide, 0)
        widget.set_valign(Gtk.Align.CENTER)
        if wide: widget.set_hexpand(True)
        box.pack_start(widget, wide, wide, 0)
        if pack: page.pack_start(box, False, False, 0)
        return box

    def setting(self, page, key, title, desc, opts=None, wide=False):
        section, name = key.split(".", 1) if "." in key else (None, key)
        default = self.cfg[section][name] if section else self.cfg[name]
        if opts:
            w = Gtk.ComboBoxText()
            for value, label in opts: w.append(value, label)
            if not w.set_active_id(str(default)): w.set_active(0)
        elif isinstance(default, bool): w = Gtk.Switch(active=default)
        elif name == "fragments": w = Gtk.SpinButton.new_with_range(0, 32, 1); w.set_value(int(default or 0))
        elif name == "retries": w = Gtk.SpinButton.new_with_range(0, 100, 1); w.set_value(int(default or 0))
        else: w = Gtk.Entry(text=default)
        self.w[key] = w
        return self.card(page, title, desc, w, wide=wide or isinstance(w, Gtk.Entry))

    def auto_n(self):
        return auto_threads(self.m, self.cfg["profile"], self.cfg["engine"])

    def threads(self, engine=None):
        t = self.cfg[engine or self.cfg["engine"]].get("threads", "auto")
        return int(t) if str(t).isdigit() else auto_threads(self.m, self.cfg["profile"], engine or self.cfg["engine"])

    def open_url(self, target):
        try: subprocess.Popen(["xdg-open", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError: self.toast("Couldn't open that (xdg-open missing)")

    def toast(self, text, seconds=2.6):
        self.toast_label.set_text(text)
        self.toast_rev.set_reveal_child(True)
        GLib.timeout_add(int(seconds * 1000), lambda: (self.toast_rev.set_reveal_child(False), False)[1])

    def go(self, key):
        if key == "advanced" and not self.nerd_gate():
            key = "download"
        mark_active(self.nav, key)
        child = self.stack.get_child_by_name(key)
        if child: self.stack.set_visible_child(child)
        if key == "setup": GLib.idle_add(self.check)
        if key == "advanced": GLib.idle_add(self.refresh_preview)

    def key(self, w, ev):
        if ev.state & Gdk.ModifierType.CONTROL_MASK and ev.keyval in (Gdk.KEY_q, Gdk.KEY_Q):
            self.closing(); return True
        return False

    def log_key(self, w, ev):
        """Ctrl+C in the log copies (everything, if nothing is selected). It never stops a download.

        This handler runs before the text view's own one, which would otherwise swallow Ctrl+C
        when nothing is selected.
        """
        if ev.state & Gdk.ModifierType.CONTROL_MASK and ev.keyval in (Gdk.KEY_c, Gdk.KEY_C):
            b = self.log.get_buffer()
            if not b.get_has_selection():
                b.select_range(*b.get_bounds())
                Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(b.get_text(*b.get_bounds(), False), -1)
            GLib.idle_add(self.toast, "Log copied to the clipboard. Downloads keep going.")
            return True
        return False

    def copy_log(self):
        b = self.log.get_buffer()
        if not b.get_has_selection(): b.select_range(*b.get_bounds())
        text = b.get_text(*b.get_bounds(), False)
        if text: Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(text, -1)
        self.toast("Log copied to the clipboard")
        return True

    def clear_log(self):
        self.log.get_buffer().set_text("")
        for c in self.simple.get_children(): self.simple.remove(c)
        self.songs = {}
        self.toast("Log cleared")

    def set_details(self, style):
        self.cfg["details"] = style
        mark_active(self.style_btns, style)
        if hasattr(self, "details_btn"): self.toggle_details(self.details.get_visible())
        self.log_drag.set_visible(style == "terminal")
        self.simple_drag.set_visible(style == "simple")
        self.log.set_tooltip_text("Ctrl+C copies the log. It never stops a download." if style == "terminal" else "")

    def toggle_details(self, show=None, *_):
        show = not self.details.get_visible() if show is None else show
        self.details.set_visible(show)
        self.details_btn.set_label(("▾ Details" if show else "▸ Details") + f"  ({'Simple' if self.cfg['details'] == 'simple' else 'Terminal'})")

    def install_fonts(self):
        if os.path.isdir(os.path.join(HERE, "fonts")) and not os.path.isdir(FONTS):
            try:
                shutil.copytree(os.path.join(HERE, "fonts"), FONTS)
                fc = shutil.which("fc-cache") or os.path.join(os.path.dirname(sys.executable), "fc-cache")
                if fc and os.path.isfile(fc): subprocess.run([fc, "-f", FONTS], timeout=30)
            except OSError: pass

    # ---------- confetti and celebration ---------------------------------------------
    def draw_confetti(self, w, cr):
        if not getattr(self, "parts", None): return False
        width, height = w.get_allocated_width(), w.get_allocated_height()
        for p in self.parts:
            cr.set_source_rgba(*p["c"]); cr.rectangle(p["x"], p["y"], p["s"], p["s"] * 0.6); cr.fill()
        return False

    def celebrate(self, text):
        self.cheer_label.set_text(text)
        self.cheer.set_reveal_child(True)
        GLib.timeout_add(5200, lambda: (self.cheer.set_reveal_child(False), False)[1])
        if not self.cfg["celebrate"]: return
        width, height = self.overlay.get_allocated_width(), self.overlay.get_allocated_height()
        colors = [(1, .12, .1, .95), (.11, .84, .38, .95), (1, .78, .05, .95), (.28, .55, 1, .95), (.9, .35, .95, .95), (.1, .1, .1, .8)]
        self.parts = [{"x": random.uniform(0, width), "y": random.uniform(-height * .5, 0), "s": random.uniform(5, 11), "vy": random.uniform(2.2, 5.5), "vx": random.uniform(-1.4, 1.4), "c": random.choice(colors)} for _ in range(110)]
        self.confetti.set_visible(True)
        def step():
            if not self.parts:
                self.confetti.set_visible(False); return False
            for p in self.parts:
                p["y"] += p["vy"]; p["x"] += p["vx"] + random.uniform(-.6, .6)
            self.parts = [p for p in self.parts if p["y"] < height + 20]
            self.confetti.queue_draw()
            return True
        GLib.timeout_add(30, step)

    # ---------- pages ---------------------------------------------------------------
    def scroll(self, child, height):
        s = Gtk.ScrolledWindow(min_content_height=height)
        s.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        s.get_style_context().add_class("card")
        s.add(child)
        return s

    def dropped(self, w, ctx, x, y, data, info, t):
        text = data.get_text()
        if text:
            b = self.links.get_buffer()
            b.insert(b.get_end_iter(), ("\n" if b.get_char_count() else "") + text.strip())
        Gtk.drag_finish(ctx, bool(text), False, t)
        self.update_summary()

    def paste(self):
        text = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text()
        if text:
            b = self.links.get_buffer()
            b.insert(b.get_end_iter(), ("\n" if b.get_char_count() else "") + text.strip())
            self.update_summary()

    def links_text(self):
        b = self.links.get_buffer() if hasattr(self, "links") else None
        return b.get_text(*b.get_bounds(), False) if b else self.cfg["links"]

    def urls(self):
        text = self.links_text()
        return list(dict.fromkeys(m.group(0) for m in LINK_RE.finditer(text)))

    def build_download(self):
        page = self.page("download", "Download", "Paste or drag in song, album or playlist links, one per line. Songwire checks your tools, then asks you to confirm before anything downloads.")
        self.links = Gtk.TextView(left_margin=8, top_margin=8, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.links.get_buffer().set_text(self.cfg["links"])
        self.links.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.COPY)
        self.links.drag_dest_add_text_targets()
        self.links.connect("drag-data-received", self.dropped)
        self.links.get_buffer().connect("changed", lambda *_: self.update_summary())
        page.pack_start(self.scroll(self.links, 140), True, True, 0)
        self.summary = Gtk.Label(xalign=0, wrap=True)
        self.summary.get_style_context().add_class("dim")
        page.pack_start(self.summary, False, False, 0)
        row = self.row(page)
        self.go_btn = self.button("Download songs", self.start, row, "go", "Checks your tools, then asks you to confirm")
        self.button("Paste", self.paste, row)
        self.button("Clear", lambda: self.links.get_buffer().set_text(""), row)
        row2 = self.row(page)
        l = Gtk.Label(label="Setup handles installing and updating tools. 'Check again' and 'Install missing' live there, not here.", xalign=0, wrap=True)
        l.get_style_context().add_class("dim")
        row2.pack_start(l, True, True, 0)

    def update_summary(self):
        if not hasattr(self, "summary"): return
        urls, deps = self.urls(), [d for d in getattr(self, "deps", []) if d["required"]]
        miss = [d["title"] for d in deps if not d["ok"]]
        what = f"{len(urls)} link{'s' if len(urls) != 1 else ''}" if urls else "no links yet"
        tools = "all tools ready" if deps and not miss else (f"missing: {', '.join(miss)}" if miss else "tools not checked yet")
        self.summary.set_text(f"Ready to download {what} as {self.cfg[self.cfg['engine']]['format'].upper()} using {'spotDL' if self.cfg['engine'] == 'spotdl' else 'yt-dlp'}  ·  {tools}")

    def build_songs(self):
        page = self.page("songs", "My songs", "Copy a folder of music you already own to the place picked at the top. No tools needed for this.")
        self.source = Gtk.FileChooserButton(title="Choose your music folder", action=Gtk.FileChooserAction.SELECT_FOLDER)
        if os.path.isdir(self.cfg["source"]): self.source.set_filename(self.cfg["source"])
        page.pack_start(self.source, False, False, 0)
        self.setting(page, "copyas", "Copy as", "A playlist also adds an .m3u file.", [("folder", "Folder"), ("playlist", "Folder + playlist")])
        self.setting(page, "allfiles", "Copy every file type", "Off copies audio only. On includes covers, lyrics and anything else.")
        self.copy_btn = self.button("Copy songs", self.start_copy, self.row(page), "go")

    def build_settings(self):
        page = self.page("settings", "Settings", None)
        self.engine_note = Gtk.Label(xalign=0, wrap=True)
        self.engine_note.get_style_context().add_class("tag")
        page.pack_start(self.engine_note, False, False, 0)
        sec = Gtk.Label(label="File names", xalign=0); sec.get_style_context().add_class("section")
        page.pack_start(sec, False, False, 0)
        page.pack_start(Gtk.Label(label="Pick a style or build your own with the buttons. The preview updates as you type.", xalign=0, wrap=True), False, False, 0)
        self.name_combo = {}
        for eng in ("spotdl", "ytdlp"):
            combo = Gtk.ComboBoxText()
            for pattern, label in PRESETS: combo.append(pattern, label)
            combo.set_active_id(self.cfg[eng]["name"])
            entry = self.entry(eng + ".name", self.cfg[eng]["name"])
            entry.connect("changed", lambda *_: self.show_name())
            combo.connect("changed", lambda c, e=entry: c.get_active_id() and e.set_text(c.get_active_id()))
            self.name_combo[eng] = (combo, entry)
        self.names_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=8)
        for eng in ("spotdl", "ytdlp"):
            self.names_box.pack_start(self.name_combo[eng][0], False, False, 0)
            self.names_box.pack_start(self.name_combo[eng][1], False, False, 0)
        chips = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=7)
        for token in SAMPLE:
            b = Gtk.Button(label="+ " + token.replace("-", " "))
            b.connect("clicked", lambda _, t=token: self.name_combo[self.cfg["engine"]][1].insert_at_cursor("{%s}" % t))
            chips.add(b)
        self.names_box.pack_start(chips, False, False, 0)
        page.pack_start(self.names_box, False, False, 0)
        self.name_preview = Gtk.Label(xalign=0, wrap=True)
        self.name_preview.get_style_context().add_class("dim")
        self.names_box.pack_start(self.name_preview, False, False, 0)

        self.sp_cards, self.yt_cards, self.vid_cards = [], [], []
        sec = Gtk.Label(label="Files", xalign=0); sec.get_style_context().add_class("section")
        page.pack_start(sec, False, False, 0)
        self.sp_cards.append(self.setting(page, "spotdl.format", "File type", "MP3 plays everywhere. spotDL only does audio; switch to yt-dlp for video.", SPOTDL_FORMATS))
        self.sp_cards.append(self.setting(page, "spotdl.bitrate", "Sound quality", "Higher sounds better and takes more space. Converting cannot add quality.", BITRATES))
        self.sp_cards.append(self.setting(page, "spotdl.art", "MP3 cover size", "Small covers load faster on old players.", [("300", "300 px (small)"), ("500", "500 px"), ("original", "Original size")]))

        self.yt_cards.append(self.setting(page, "ytdlp.format", "File type", "Audio or video. Video files are much bigger.", YTDLP_FORMATS))
        self.vid_cards.append(self.setting(page, "ytdlp.quality", "Video quality", "Best available under this height. 1080p is a safe choice.", QUALITIES))
        self.yt_cards.append(self.setting(page, "ytdlp.bitrate", "Sound quality", "Audio bitrate for audio files.", [b for b in BITRATES if b[0] != "disable"]))
        for key in ("spotdl.format", "ytdlp.format"):
            self.w[key].connect("changed", lambda *_: (self.show_name(), self.apply_engine_visibility()))

        sec = Gtk.Label(label="Tags", xalign=0); sec.get_style_context().add_class("section")
        page.pack_start(sec, False, False, 0)
        for eng, cards in (("spotdl", self.sp_cards), ("ytdlp", self.yt_cards)):
            cards.append(self.setting(page, eng + ".metadata", "Write tags (artist, title, album)", "Off leaves the files untagged. Most players sort by tags, so keep this on."))
            cards.append(self.setting(page, eng + ".thumbnail", "Cover art", "Off removes the cover image. Saves a little space."))

        sec = Gtk.Label(label="Downloading", xalign=0); sec.get_style_context().add_class("section")
        page.pack_start(sec, False, False, 0)
        self.sp_cards.append(self.setting(page, "spotdl.threads", "Songs at a time", "More is faster until downloads start failing. Automatic follows your machine.", [("auto", "Automatic")] + [(n, n) for n in THREADS]))
        self.yt_cards.append(self.setting(page, "ytdlp.threads", "Songs at a time", "How many yt-dlp workers run side by side. Automatic follows your machine.", [("auto", "Automatic")] + [(n, n) for n in THREADS]))
        self.sp_cards.append(self.setting(page, "spotdl.youtube", "Backup YouTube search", "Try regular YouTube when YouTube Music has no match."))
        self.sp_cards.append(self.setting(page, "spotdl.lyrics", "Lyrics", "Save lyrics inside songs. Slower."))
        for eng, cards in (("spotdl", self.sp_cards), ("ytdlp", self.yt_cards)):
            cards.append(self.setting(page, eng + ".playlist", "Playlist file (.m3u)", "Create a playlist file so your player lists the songs in order."))
            cards.append(self.setting(page, eng + ".order", "Keep playlist order", "Set file dates so players that sort by date follow the playlist."))
            cards.append(self.setting(page, eng + ".sponsor", "Trim non-music parts", "Uses SponsorBlock to cut ads and talking."))
            cards.append(self.setting(page, eng + ".force", "Download everything again", "Replaces songs you already have. Much slower."))
        self.sp_cards.append(self.setting(page, "spotdl.explicit", "Skip explicit songs", "Leaves out songs marked explicit."))
        self.vid_cards.append(self.setting(page, "ytdlp.chapters", "Keep chapters", "Video only. Keeps the chapter markers from YouTube."))
        self.vid_cards.append(self.setting(page, "ytdlp.subtitles", "Embed subtitles", "Video only. Adds every subtitle track YouTube offers."))

        sec = Gtk.Label(label="Songwire", xalign=0); sec.get_style_context().add_class("section")
        page.pack_start(sec, False, False, 0)
        self.setting(page, "profile", "Performance profile", "Songwire picks 'songs at a time' from this. Change it if downloads are too slow or your computer struggles.", PROFILES)
        self.machine_lbl = Gtk.Label(xalign=0, wrap=True)
        self.machine_lbl.get_style_context().add_class("dim")
        page.pack_start(self.machine_lbl, False, False, 0)
        self.setting(page, "facts", "Computer facts while loading", "Shows a true fact about your machine every 10 seconds while Songwire works.")
        self.setting(page, "celebrate", "Celebrate when finished", "A little confetti and a banner when a download completes.")
        self.setting(page, "notify", "Desktop notification", "Tells your desktop when a download finishes. Needs notify-send (Setup).")
        row = self.row(page)
        self.button("Replay the tour", self.tour, row)
        self.button("Reset settings", self.reset_settings, row)

        self.w["profile"].connect("changed", lambda *_: self.describe_machine())
        self.describe_machine()
        self.show_name()
        self.apply_engine_visibility()

    def entry(self, key, text):
        e = Gtk.Entry(text=text)
        self.w[key] = e
        return e

    def describe_machine(self):
        if "profile" in self.w and self.w["profile"].get_active_id():
            self.cfg["profile"] = self.w["profile"].get_active_id()
        n = self.auto_n()
        cores, ram = self.m["cores"], self.m["ram"] / 1e9
        self.machine_lbl.set_text(f"Your machine: {cores} thread{'s' if cores != 1 else ''}, {ram:.1f} GB memory. Automatic picks {n} song{'s' if n != 1 else ''} at a time for {'spotDL' if self.cfg['engine'] == 'spotdl' else 'yt-dlp'}.")

    def apply_engine_visibility(self):
        eng = self.cfg["engine"]
        yt_fmt = self.w["ytdlp.format"].get_active_id() if "ytdlp.format" in self.w else self.cfg["ytdlp"]["format"]
        video = yt_fmt in ("mp4", "mkv", "webm")
        for c in self.sp_cards: c.set_visible(eng == "spotdl")
        for c in self.yt_cards: c.set_visible(eng == "ytdlp")
        for c in self.vid_cards: c.set_visible(eng == "ytdlp" and video)
        for e, (combo, entry) in self.name_combo.items():
            for w in (combo, entry): w.set_visible(e == eng)
        self.engine_note.set_text(f"Showing settings for {'spotDL' if eng == 'spotdl' else 'yt-dlp'}. Switch engines at the top left to edit the other set.")

    def show_name(self):
        if not hasattr(self, "name_preview"): return
        eng = self.cfg["engine"]
        fmt = self.w[eng + ".format"].get_active_id() or self.cfg[eng]["format"]
        text = re.sub(r"\{([\w-]+)\}", lambda m: SAMPLE.get(m[1], m[0]), self.name_combo[eng][1].get_text())
        self.name_preview.set_text(f"Looks like: {text}.{fmt}")

    def reset_settings(self):
        if self.ask("Reset all settings?", "Engines, links, folders and looks go back to their defaults. Your downloaded songs are not touched.", "Reset"):
            keep = self.cfg["tour"]
            self.cfg = json.loads(json.dumps(DEF)); self.cfg["tour"] = keep
            self.save_silent()
            self.restart("Settings were reset. Songwire will restart.")

    def save_silent(self):
        try:
            os.makedirs(os.path.dirname(CFG), exist_ok=True)
            with open(CFG, "w") as f: json.dump(self.cfg, f, indent=1)
        except OSError: pass

    def restart(self, reason):
        self.toast(reason, 4)
        GLib.timeout_add(800, lambda: (subprocess.Popen([sys.executable, os.path.abspath(__file__)], start_new_session=True), self.closing(True), False)[2])

    def rgba_to_hex(self, rgba):
        return f"#{int(round(rgba.red * 255)):02x}{int(round(rgba.green * 255)):02x}{int(round(rgba.blue * 255)):02x}"

    def build_look(self):
        page = self.page("look", "Look", "Songwire adapts to your active engine unless you pick a custom accent colour.")
        combo = Gtk.ComboBoxText()
        combo.append("auto", "Follow active engine")
        combo.append("custom", "Custom colour")
        combo.set_active_id("auto" if self.cfg["accent"] == "auto" else "custom")
        self.accent_color = Gtk.ColorButton()
        rgba = Gdk.RGBA(); rgba.parse(self.accent() if self.cfg["accent"] != "auto" else "#1ed760")
        self.accent_color.set_rgba(rgba)
        self.accent_color.set_visible(combo.get_active_id() == "custom")
        combo.connect("changed", lambda c: (self.accent_color.set_visible(c.get_active_id() == "custom"), self.restyle("accent", "auto" if c.get_active_id() == "auto" else self.rgba_to_hex(self.accent_color.get_rgba()))))
        self.accent_color.connect("color-set", lambda b: self.restyle("accent", self.rgba_to_hex(b.get_rgba())))
        row = Gtk.Box(spacing=8); row.add(combo); row.add(self.accent_color)
        self.card(page, "Accent colour", "Buttons, progress and the active engine.", row)
        self.w["dark"] = Gtk.Switch(active=self.cfg["dark"]); self.card(page, "Dark mode", "Light mode is the default. We like it too.", self.w["dark"])
        self.w["dark"].connect("notify::active", lambda w, _: self.restyle("dark", w.get_active()))
        self.w["size"] = Gtk.ComboBoxText()
        for s in ("9.5", "10.5", "12", "14"): self.w["size"].append(s, s + " pt")
        self.w["size"].set_active_id(self.cfg["size"])
        self.card(page, "Text size", "", self.w["size"])
        self.w["size"].connect("changed", lambda c: self.restyle("size", c.get_active_id()))
        det = Gtk.ComboBoxText()
        for k, label in DETAIL_STYLES: det.append(k, label)
        det.set_active_id(self.cfg["details"])
        det.connect("changed", lambda c: self.set_details(c.get_active_id()))
        self.card(page, "Details style", "Simple shows pictures and plain words. Terminal shows every line in green on black.", det)
        self.restyle("dark", self.cfg["dark"])

    def restyle(self, key, value):
        self.cfg[key] = value
        if key in self.w:
            w = self.w[key]
            if isinstance(w, Gtk.Switch): w.set_active(value)
            elif isinstance(w, Gtk.ComboBoxText): w.set_active_id(str(value))
        self.theme()
        self.update_summary()

    def build_setup(self):
        page = self.page("setup", "Setup", "Songwire drives open source tools installed on your system. Click any tool below (or Required / Optional) to see what it does and how to install it.")
        row = self.row(page)
        self.install_btn = self.button("Install missing", self.install_missing, row, "go", "Installs every missing required tool that Songwire can install automatically")
        self.install_btn.set_sensitive(False)
        self.check_btn = self.button("Check again", lambda: self.check(), row, tooltip="Re-scans your system for installed tools")
        self.tool_filter_btns = {}
        for fkey, flabel in (("all", "All tools"), ("required", "Required"), ("optional", "Optional")):
            fb = pill(flabel, ("seg",), tooltip=f"Show {flabel.lower()}")
            fb.connect("clicked", lambda _, k=fkey: self.set_tool_filter(k))
            row.pack_end(fb, False, False, 0)
            self.tool_filter_btns[fkey] = fb
        mark_active(self.tool_filter_btns, self.tool_filter)
        self.stamp_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        page.pack_start(self.stamp_box, False, False, 0)
        sw = Gtk.Box(spacing=12)
        sw.get_style_context().add_class("card")
        txt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        txt.pack_start(Gtk.Label(label=f"Songwire v{VERSION} by {VENDOR}", xalign=0), False, False, 0)
        self.update_lbl = Gtk.Label(label="Checking for a newer Songwire…", xalign=0, wrap=True)
        self.update_lbl.get_style_context().add_class("dim")
        txt.pack_start(self.update_lbl, False, False, 0)
        sw.pack_start(txt, True, True, 0)
        rel = Gtk.Button(label="Releases page")
        rel.connect("clicked", lambda *_: self.open_url(REPO + "/releases"))
        sw.pack_start(rel, False, False, 0)
        page.pack_start(sw, False, False, 0)
        row = self.row(page)
        self.button("About Songwire", self.about, row)
        self.button("Report a problem", lambda: self.open_url(REPO + "/issues"), row)
        self.deps = []

    def set_tool_filter(self, fkey):
        self.tool_filter = fkey
        if hasattr(self, "tool_filter_btns"):
            mark_active(self.tool_filter_btns, fkey)
        self.render_stamps(self.deps)

    def show_tool_info(self, d):
        dlg = Gtk.Dialog(title=f"{d['title']} — Tool details", transient_for=self, modal=True)
        dlg.add_buttons("Close", Gtk.ResponseType.CLOSE)
        can_install = (not d["ok"] and d["install"] and not (d["install"] == "ffmpeg" and not shutil.which("spotdl")))
        if can_install:
            dlg.add_button("Install now", Gtk.ResponseType.OK)
        dlg.set_default_size(520, -1)
        box = dlg.get_content_area(); box.set_spacing(10); box.set_border_width(16)

        head = Gtk.Box(spacing=10)
        badge = Gtk.Label(label="Required" if d["required"] else "Optional")
        badge.get_style_context().add_class("tag")
        badge.get_style_context().add_class("tag-required" if d["required"] else "tag-optional")
        title = Gtk.Label(xalign=0)
        title.set_markup(f"<b>{GLib.markup_escape_text(d['title'])}</b>  —  {'Installed' if d['ok'] else 'Not installed'}")
        head.pack_start(title, True, True, 0)
        head.pack_end(badge, False, False, 0)
        box.pack_start(head, False, False, 0)

        for heading, body in (
            ("What it does", d.get("details", d["why"])),
            ("If missing", d.get("without", d["why"])),
        ):
            lbl = Gtk.Label(xalign=0); lbl.set_markup(f"<b>{heading}</b>")
            box.pack_start(lbl, False, False, 0)
            txt = Gtk.Label(label=body, xalign=0, wrap=True, max_width_chars=60)
            box.pack_start(txt, False, False, 0)

        status_lbl = Gtk.Label(xalign=0); status_lbl.set_markup("<b>Status on this machine</b>")
        box.pack_start(status_lbl, False, False, 0)
        st_text = f"Path: {d['path']}\nVersion: {d['version'] or 'unknown'}" if d["ok"] else self.install_hint(d)
        st = Gtk.Label(label=st_text, xalign=0, wrap=True, selectable=True, max_width_chars=60)
        st.get_style_context().add_class("dim")
        box.pack_start(st, False, False, 0)

        if d.get("cmds"):
            cmd_lbl = Gtk.Label(xalign=0); cmd_lbl.set_markup("<b>Manual install / update commands</b>")
            box.pack_start(cmd_lbl, False, False, 0)
            cmd_view = Gtk.TextView(editable=False, monospace=True, left_margin=8, right_margin=8, top_margin=6, bottom_margin=6, wrap_mode=Gtk.WrapMode.WORD_CHAR)
            cmd_view.get_buffer().set_text(d["cmds"])
            cmd_view.get_style_context().add_class("card")
            box.pack_start(cmd_view, False, False, 0)

        box.show_all()
        resp = dlg.run()
        dlg.destroy()
        if resp == Gtk.ResponseType.OK and can_install:
            self.install_tool(d["install"])

    def render_stamps(self, deps):
        self.deps = deps
        if not hasattr(self, "stamp_box"): return
        for c in self.stamp_box.get_children(): self.stamp_box.remove(c)
        shown = [d for d in deps if self.tool_filter == "all" or (self.tool_filter == "required" and d["required"]) or (self.tool_filter == "optional" and not d["required"])]
        for d in shown:
            row_wrap = Gtk.Box(spacing=8)
            info_btn = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
            info_btn.get_style_context().add_class("tool-card")
            info_btn.set_focus_on_click(False)
            info_btn.set_tooltip_text(f"Click for details about {d['title']}")
            info_btn.connect("clicked", lambda _, item=d: self.show_tool_info(item))

            box = Gtk.Box(spacing=12)
            stamp = Gtk.Label(label="✓" if d["ok"] else "✗")
            stamp.get_style_context().add_class("stamp-ok" if d["ok"] else "stamp-missing")
            stamp.set_size_request(30, -1)
            box.pack_start(stamp, False, False, 0)

            text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            title = Gtk.Box(spacing=8)
            t = Gtk.Label(label=d["title"], xalign=0); t.get_style_context().add_class("song-title")
            tag = Gtk.Label(label="Required" if d["required"] else "Optional")
            tag.get_style_context().add_class("tag"); tag.get_style_context().add_class("tag-required" if d["required"] else "tag-optional")
            title.pack_start(t, False, False, 0); title.pack_start(tag, False, False, 0)
            text.pack_start(title, False, False, 0)
            text.pack_start(Gtk.Label(label=d["why"], xalign=0, wrap=True, max_width_chars=62), False, False, 0)
            status = Gtk.Label(xalign=0, wrap=True, max_width_chars=62)
            status.get_style_context().add_class("dim")
            status.set_text(("Installed: " + (d["version"] or d["path"])) if d["ok"] else "Not installed — click for instructions")
            text.pack_start(status, False, False, 0)
            box.pack_start(text, True, True, 0)

            info_btn.add(box)
            row_wrap.pack_start(info_btn, True, True, 0)

            if not d["ok"] and d["install"]:
                if not (d["install"] == "ffmpeg" and not shutil.which("spotdl")):
                    label = {"spotdl": "Install spotDL", "ytdlp": "Install yt-dlp", "ffmpeg": "Install FFmpeg", "deno": "Install Deno"}[d["install"]]
                    b = Gtk.Button(label=label)
                    b.get_style_context().add_class("go" if d["required"] else "")
                    b.set_valign(Gtk.Align.CENTER)
                    b.connect("clicked", lambda _, k=d["install"]: self.install_tool(k))
                    row_wrap.pack_start(b, False, False, 0)
            row_wrap.show_all()
            self.stamp_box.pack_start(row_wrap, False, False, 0)
        req_missing = [d for d in deps if d["required"] and not d["ok"]]
        installable = [d for d in req_missing if d["install"] and not (d["install"] == "ffmpeg" and not shutil.which("spotdl"))]
        self.install_btn.set_sensitive(bool(installable) and not self.running)
        self.side_status.set_text("✓ All tools ready" if not req_missing else f"⚠ {len(req_missing)} tool{'s' if len(req_missing) != 1 else ''} missing")
        self.side_status.get_style_context().remove_class("warn") if not req_missing else self.side_status.get_style_context().add_class("warn")
        self.go_btn.set_tooltip_text("Checks your tools, then asks you to confirm" if not req_missing else "Open Setup to install missing required tools")
        self.update_summary()

    def install_hint(self, d):
        if d["id"] == "ffmpeg":
            return "Missing. Install with your package manager (sudo apt install ffmpeg / sudo dnf install ffmpeg / sudo pacman -S ffmpeg), or install spotDL first and Songwire can fetch a copy without sudo."
        if d["id"] == "notify-send": return "Not found. Comes with most desktops (package: libnotify). Songwire still works without it."
        if d["id"] == "pipx": return "Not found. Optional: Songwire will use a private Python environment instead (needs python3-venv)."
        if d["id"] == "AtomicParsley": return "Not found. Only needed for cover art in M4A/MP4 files (sudo apt install atomicparsley)."
        return "Missing. Press the button to install."

    def check(self):
        def look():
            deps = dependencies(self.cfg["engine"])
            GLib.idle_add(self.render_stamps, deps)
            GLib.idle_add(self.update_summary)
            latest = latest_pypi("spotdl") if self.cfg["engine"] == "spotdl" else latest_pypi("yt-dlp")
            GLib.idle_add(self.show_latest, latest, deps)
        threading.Thread(target=look, daemon=True).start()

    def show_latest(self, latest, deps):
        eng_id = "yt-dlp" if self.cfg["engine"] == "ytdlp" else "spotdl"
        have = next((d["version"] for d in deps if d["id"] == eng_id), "")
        name = "spotDL" if self.cfg["engine"] == "spotdl" else "yt-dlp"
        if not have: self.update_lbl.set_text(f"{name} is not installed yet.")
        elif not latest: self.update_lbl.set_text(f"{name} {have} is installed. Couldn't check for a newer version (offline?).")
        else: self.update_lbl.set_text(f"{name} {have} is installed. " + ("It is up to date." if have == latest else f"Version {latest} is available: press 'Install missing' or the install button to update."))

    def install_missing(self):
        todo = [d["install"] for d in self.deps if d["required"] and not d["ok"] and d["install"] and not (d["install"] == "ffmpeg" and not shutil.which("spotdl"))]
        if not todo: return self.toast("Nothing to install. If FFmpeg is missing, install spotDL first or use your package manager.")
        self.run(self.installer, todo, "Installing tools")

    def install_tool(self, kind):
        if self.running: return
        if kind == "ffmpeg" and not shutil.which("spotdl") and not shutil.which("pipx") and not host_python():
            return self.warn("FFmpeg needs a package manager", "Install spotDL first (Songwire can then fetch FFmpeg without sudo), or run: sudo apt install ffmpeg")
        self.run(self.installer, [kind], "Installing")

    def installer(self, todo, *args):
        for kind in todo:
            if self.stopped: return "Stopped. Finished installs were kept."
            what = {"spotdl": "spotDL", "ytdlp": "yt-dlp", "ffmpeg": "FFmpeg", "deno": "Deno"}[kind]
            self.stage = f"Installing {what}"
            self.say(f"--- Installing {what} ---")
            ok, msg = install(kind, self.say)
            self.say(msg)
            if not ok and not self.stopped: return f"{what} could not be installed. See details."
        GLib.idle_add(self.check)
        return "Tools installed. The stamps should be green now."

    # ---------- advanced options --------------------------------------------------
    def build_advanced(self):
        page = self.page("advanced", "Advanced", "Direct command-line options passed to spotDL or yt-dlp. Leave these blank unless you need custom behaviour.")
        self.cmd_preview = Gtk.TextView(editable=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=8, right_margin=8, top_margin=6, bottom_margin=6, monospace=True)
        self.cmd_preview.get_style_context().add_class("mono")
        cmd_scroll = Gtk.ScrolledWindow(min_content_height=72)
        cmd_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        cmd_scroll.get_style_context().add_class("card")
        cmd_scroll.add(self.cmd_preview)
        row = self.row(page)
        self.button("Copy command", self.copy_command, row)
        self.button("Refresh", self.refresh_preview, row)
        page.pack_start(cmd_scroll, False, False, 0)
        for key, title, desc in (("advanced.extra_spotdl", "Extra spotDL arguments", "Appended verbatim to every spotDL command. Example: --max-retries 10 --generate-lrc"),
                                 ("advanced.extra_ytdlp", "Extra yt-dlp arguments", "Appended verbatim to every yt-dlp command. Example: --write-info-json"),
                                 ("advanced.env", "Environment variables", "KEY=value KEY2=value2, passed to the tools. Example: SPOTIFY_CLIENT_ID=... "),
                                 ("advanced.proxy", "Proxy", "Example: socks5://127.0.0.1:9050"),
                                 ("advanced.jsruntime", "yt-dlp JavaScript runtime", "Path to a Deno binary to use instead of the one found automatically."),
                                 ("advanced.ratelimit", "yt-dlp rate limit", "Maximum download rate, e.g. 500K or 2M. Empty means unlimited."),
                                 ("advanced.player_client", "yt-dlp player client", "Which YouTube client yt-dlp pretends to be. Leave on default unless you know.")):
            opts = [(v, l) for v, l in YTDLP_CLIENTS] if key.endswith("player_client") else None
            self.setting(page, key, title, desc, opts)
        cookies = Gtk.FileChooserButton(title="Cookies file", action=Gtk.FileChooserAction.OPEN)
        if self.cfg["advanced"]["cookies"] and os.path.isfile(self.cfg["advanced"]["cookies"]): cookies.set_filename(self.cfg["advanced"]["cookies"])
        self.w["advanced.cookies"] = cookies
        self.card(page, "Cookies file (both engines)", "A cookies.txt exported from a signed-in browser. Unlocks age-restricted songs and 'not a bot' checks.", cookies, wide=True)
        self.w["advanced.cookies"].connect("file-set", lambda *_: self.cfg["advanced"].__setitem__("cookies", cookies.get_filename() or ""))
        self.setting(page, "advanced.log", "spotDL log level", "DEBUG shows everything spotDL thinks about.", [(l, l) for l in LOG_LEVELS])
        self.setting(page, "advanced.raw", "Show raw output", "Turns off Songwire's noise filter. You will see the 'Failed to fetch secrets' lines again.")
        self.setting(page, "advanced.archive", "Remember downloaded songs", "Writes an archive file so re-running a playlist continues where it left off.")
        self.setting(page, "advanced.fragments", "yt-dlp concurrent fragments", "Downloads a file in N parallel pieces. 0 = off. Helps on fast connections.")
        self.setting(page, "advanced.retries", "yt-dlp retries", "How many times to retry a stalled piece. More is more patient.")
        row = self.row(page)
        self.archive_lbl = Gtk.Label(xalign=0, selectable=True, wrap=True, max_width_chars=55)
        self.archive_lbl.get_style_context().add_class("dim")
        row.pack_start(self.archive_lbl, True, True, 0)
        self.button("Clear archives", self.clear_archives, row, tooltip="Forgets which songs were downloaded, so they can download again")

        sec = Gtk.Label(label="Scripts", xalign=0); sec.get_style_context().add_class("section")
        page.pack_start(sec, False, False, 0)
        warn = Gtk.Label(label="Scripts run in a real shell with your permissions. They can do anything you can. Only run scripts you understand. Songwire sets SONGWIRE_ENGINE, SONGWIRE_DEST, SONGWIRE_LINKS and adds your tools to PATH.", xalign=0, wrap=True)
        warn.get_style_context().add_class("warn-box")
        page.pack_start(warn, False, False, 0)
        self.script_list = Gtk.ListBox()
        self.script_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.script_list.set_size_request(-1, 96)
        page.pack_start(self.scroll(self.script_list, 96), False, False, 0)
        row = self.row(page)
        self.button("New script", lambda: self.script_editor(""), row)
        self.button("Import script", self.script_import, row)
        self.button("Download script", self.script_download, row)
        self.button("Edit", self.script_edit, row)
        self.button("Delete", self.script_delete, row)
        self.script_run_btn = self.button("Run script", self.script_run, row, "go")
        self.refresh_scripts()

        sec = Gtk.Label(label="Diagnostics", xalign=0); sec.get_style_context().add_class("section")
        page.pack_start(sec, False, False, 0)
        row = self.row(page)
        self.button("Open config folder", lambda: self.open_url(os.path.dirname(CFG)), row)
        self.button("Open logs folder", lambda: (os.makedirs(LOGDIR, exist_ok=True), self.open_url(LOGDIR)), row)
        self.button("Copy system report", self.system_report, row)
        self.button("Reset everything", self.reset_settings, row)

    def copy_command(self):
        cmd = self.cmd_preview.get_buffer().get_text(*self.cmd_preview.get_buffer().get_bounds(), False)
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(cmd, -1)
        self.toast("Command copied")

    def refresh_preview(self):
        if not hasattr(self, "cmd_preview"): return
        dest, name = self.target(), safe_name(self.list_name or "Playlist")
        archive = os.path.join(DATA, f"archive-{self.cfg['engine']}.txt")
        if self.cfg["engine"] == "spotdl":
            cmd = spotdl_command(self.cfg["spotdl"], self.cfg["advanced"], ["<links>"], self.threads(), os.path.join(dest, name + ".m3u"), archive, os.path.join(LOGDIR, "spotdl-errors.txt"), shutil.which("spotdl") or "spotdl")
        else:
            cmd = ytdlp_command(self.cfg["ytdlp"], self.cfg["advanced"], ["<links>"], archive, shutil.which("yt-dlp") or "yt-dlp")
        self.cmd_preview.get_buffer().set_text("cd " + shlex.quote(dest) + " && \\\n  " + " ".join(shlex.quote(c) for c in cmd) + "\n")
        total = 0
        for eng in ("spotdl", "ytdlp"):
            p = os.path.join(DATA, f"archive-{eng}.txt")
            total += len([l for l in read(p).splitlines() if l.strip()]) if os.path.exists(p) else 0
        self.archive_lbl.set_text(f"Archive: {total} song{'s' if total != 1 else ''} remembered in {DATA}")

    def clear_archives(self):
        if self.ask("Forget downloaded songs?", "Both archive files are emptied. Songs already on disk stay where they are.", "Forget"):
            for eng in ("spotdl", "ytdlp"):
                try: os.remove(os.path.join(DATA, f"archive-{eng}.txt"))
                except OSError: pass
            self.refresh_preview(); self.toast("Archives cleared")

    def scripts(self):
        os.makedirs(SCRIPTS, exist_ok=True)
        return sorted(f for f in os.listdir(SCRIPTS) if not f.startswith("."))

    def refresh_scripts(self):
        if not hasattr(self, "script_list"): return
        for c in self.script_list.get_children(): self.script_list.remove(c)
        for name in self.scripts():
            row = Gtk.ListBoxRow()
            row.add(Gtk.Label(label=name, xalign=0, margin=4))
            self.script_list.add(row)
        self.script_list.show_all()

    def picked_script(self):
        row = self.script_list.get_selected_row()
        return row.get_child().get_text() if row else ""

    def script_editor(self, name):
        path = os.path.join(SCRIPTS, name) if name else ""
        d = Gtk.Dialog(title="Script editor", transient_for=self, modal=True)
        d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Save", Gtk.ResponseType.OK)
        d.set_default_size(680, 480)
        box = d.get_content_area(); box.set_spacing(8); box.set_border_width(12)
        entry = Gtk.Entry(text=name or "my-script.sh", placeholder_text="File name, e.g. my-script.sh")
        box.pack_start(entry, False, False, 0)
        view = Gtk.TextView(monospace=True, left_margin=6, top_margin=6)
        if path and os.path.isfile(path): view.get_buffer().set_text(read(path))
        elif not name: view.get_buffer().set_text("#!/bin/bash\n# Songwire script. Variables: $SONGWIRE_ENGINE $SONGWIRE_DEST $SONGWIRE_LINKS\n# Your tools (spotdl, yt-dlp, ffmpeg, deno) are on PATH.\nset -e\n")
        drag = Gtk.ScrolledWindow(); drag.add(view)
        box.pack_start(drag, True, True, 0)
        box.show_all()
        if d.run() == Gtk.ResponseType.OK:
            fname = safe_name(entry.get_text().strip(), "script.sh")
            if not fname.endswith((".sh", ".py")): fname += ".sh"
            b = view.get_buffer()
            os.makedirs(SCRIPTS, exist_ok=True)
            with open(os.path.join(SCRIPTS, fname), "w") as f: f.write(b.get_text(*b.get_bounds(), False))
            try: os.chmod(os.path.join(SCRIPTS, fname), 0o755)
            except OSError: pass
            self.refresh_scripts(); self.toast(f"Saved {fname}")
        d.destroy()

    def script_edit(self):
        name = self.picked_script()
        if name: self.script_editor(name)
        else: self.toast("Pick a script first")

    def script_import(self):
        d = Gtk.FileChooserDialog(title="Import a script", transient_for=self, action=Gtk.FileChooserAction.OPEN)
        d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Import", Gtk.ResponseType.OK)
        if d.run() == Gtk.ResponseType.OK and d.get_filename():
            os.makedirs(SCRIPTS, exist_ok=True)
            shutil.copyfile(d.get_filename(), os.path.join(SCRIPTS, os.path.basename(d.get_filename())))
            self.refresh_scripts(); self.toast("Script imported")
        d.destroy()

    def script_download(self):
        url = self.ask_text("Download a script", "Paste the web address (https://) of a script. Songwire shows it to you before saving.", "https://")
        if not url: return
        text = fetch(url, 20)
        if not text or "<html" in text[:500].lower(): return self.warn("Couldn't download that", "The address didn't return plain text. Is it a raw script file?")
        name = safe_name(os.path.basename(urllib.parse.urlparse(url).path) or "downloaded.sh", "downloaded.sh")
        os.makedirs(SCRIPTS, exist_ok=True)
        path = os.path.join(SCRIPTS, name)
        with open(path, "w") as f: f.write(text)
        self.refresh_scripts()
        self.script_editor(name)

    def script_delete(self):
        name = self.picked_script()
        if name and self.ask(f"Delete {name}?", "The script file is removed from your scripts folder.", "Delete"):
            try: os.remove(os.path.join(SCRIPTS, name))
            except OSError as e: self.warn("Couldn't delete", str(e))
            self.refresh_scripts()

    def script_run(self):
        name = self.picked_script()
        if not name: return self.toast("Pick a script first")
        path = os.path.join(SCRIPTS, name)
        if self.ask(f"Run {name}?", "It will run with your permissions. Read it first (Edit). Stop button works.", "Run script"):
            self.run(self.run_script, path, "Running script")

    def run_script(self, path, label):
        """Run one of the user's own scripts. They confirmed the warning; the script gets Songwire's variables."""
        self.stage, self.total = label, 0
        dest = self.target()
        os.makedirs(dest, exist_ok=True)
        archive = os.path.join(DATA, f"archive-{self.cfg['engine']}.txt")
        if self.cfg["engine"] == "spotdl":
            engine_cmd = spotdl_command(self.cfg["spotdl"], self.cfg["advanced"], self.urls(), self.threads(), "", archive, os.path.join(LOGDIR, "spotdl-errors.txt"), shutil.which("spotdl") or "spotdl")
        else:
            engine_cmd = ytdlp_command(self.cfg["ytdlp"], self.cfg["advanced"], self.urls(), archive, shutil.which("yt-dlp") or "yt-dlp")
        env = self.child_env()
        env.update({"SONGWIRE_ENGINE": self.cfg["engine"], "SONGWIRE_DEST": dest, "SONGWIRE_LINKS": "\n".join(self.urls()),
                    "SONGWIRE_VERSION": VERSION, "SONGWIRE_ARCHIVE": archive, "SONGWIRE_ENGINE_CMD": " ".join(shlex.quote(c) for c in engine_cmd),
                    "SONGWIRE_THREADS": str(self.threads())})
        cmd = [path] if os.access(path, os.X_OK) else ["/bin/bash", path]
        self.say(f"$ cd {shlex.quote(dest)} && {shlex.join(cmd)}")
        self.say("Variables: $SONGWIRE_ENGINE $SONGWIRE_DEST $SONGWIRE_LINKS $SONGWIRE_ARCHIVE $SONGWIRE_ENGINE_CMD $SONGWIRE_THREADS")
        p = subprocess.Popen(cmd, cwd=dest, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=env, start_new_session=True)
        self.procs.append(p)
        for raw in p.stdout:
            if self.stopped: break
            line = clean_line(raw)
            if line: self.say(line)
            self.progress()
        code = p.wait()
        if self.stopped: return "Stopped. The script was interrupted."
        return "Script finished" if code == 0 else f"Script exited with code {code}. See details."

    def system_report(self):
        deps = dependencies(self.cfg["engine"])
        lines = [f"Songwire {VERSION} by {VENDOR}", f"Python {sys.version.split()[0]} · GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}.{Gtk.get_micro_version()}",
                 f"{self.m['distro']} · kernel {self.m['kernel']} · {self.m['arch']} · {self.m['cores']} threads · {self.m['ram'] / 1e9:.1f} GB RAM", ""]
        lines += [f"{d['title']}: {d['version'] or 'MISSING'}" for d in deps]
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text("\n".join(lines), -1)
        self.toast("System report copied")

    # ---------- dialogs ----------------------------------------------------------------
    def ask(self, title, detail, yes, no="Cancel"):
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.WARNING, text=title)
        d.format_secondary_text(detail)
        d.add_buttons(no, Gtk.ResponseType.CANCEL, yes, Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        answer = d.run()
        d.destroy()
        return answer == Gtk.ResponseType.OK

    def ask_text(self, title, detail, default=""):
        d = Gtk.Dialog(title=title, transient_for=self, modal=True)
        d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "OK", Gtk.ResponseType.OK)
        box = d.get_content_area(); box.set_spacing(8); box.set_border_width(14)
        box.pack_start(Gtk.Label(label=detail, wrap=True, xalign=0), False, False, 0)
        e = Gtk.Entry(text=default); box.pack_start(e, False, False, 0)
        e.connect("activate", lambda *_: d.response(Gtk.ResponseType.OK))
        box.show_all()
        ok = d.run() == Gtk.ResponseType.OK
        text = e.get_text().strip()
        d.destroy()
        return text if ok else ""

    def about(self):
        d = Gtk.AboutDialog(transient_for=self, modal=True)
        d.set_program_name(f"{APP} by {VENDOR}")
        d.set_version(VERSION)
        d.set_comments(f"An easy-to-use GUI for spotDL and yt-dlp on Linux.\n\nSongwire never downloads anything by itself. It drives spotDL and yt-dlp, two open source tools, and explains what happened in plain English.\n\nMade by {VENDOR} with open source tools.")
        d.set_copyright(f"© 2026 {VENDOR}. Released under the MIT licence.")
        d.set_website(WEBSITE); d.set_website_label(WEBSITE.replace("https://", ""))
        d.set_authors([VENDOR]); d.set_email(EMAIL)
        d.set_license_type(Gtk.License.MIT_X11)
        d.set_logo(self.pixbuf(ICON, 128))
        d.run(); d.destroy()

    def tour(self, *_):
        slides = [
            ("overview", "overview.svg", "How Songwire works",
             "Songwire doesn't download media itself — it guides two open source tools (spotDL and yt-dlp), watches their progress, and translates errors into plain English.\n\nPaste a link, pick a destination folder, confirm the summary, and Songwire handles the rest.",
             None, None),
            ("engines", "engines.svg", "Choosing an engine",
             "Use spotDL for Spotify links (tracks, albums, playlists) when you want audio files with full tags, cover art, and optional lyrics.\n\nUse yt-dlp for YouTube links when you want audio or video (up to 4K), chapters, or subtitles. You can switch engines anytime in the top left of the sidebar.",
             None, None),
            ("download", "download.svg", "1. Add links & pick a destination",
             "Set Save to at the top of the window — choose Downloads, a connected MP3 player, or any custom folder.\n\nPaste or drag one or more links (one per line) into Download, then click Download songs. A confirmation window lets you adjust playlist name, order, starting track, and .m3u playlist creation before anything starts.",
             "Open Download", "download"),
            ("setup", "setup.svg", "2. Check your tools in Setup",
             "Downloads require three tools: the engine (spotDL or yt-dlp), FFmpeg (converts and tags files), and Deno (JavaScript runtime needed by YouTube).\n\nIn Setup, filter by All tools, Required, or Optional, and click any tool card to read what it does and see exact install commands for your Linux distribution.",
             "Open Setup", "setup"),
            ("details", "details.svg", "3. Reading progress & logs",
             "Click ▸ Details at the bottom to expand the live view:\n• Simple shows each track with a status mark (● working, ✓ done, ↷ skipped, ✗ failed).\n• Terminal shows raw output from the tool.\n\nPress Ctrl+C to copy the log without stopping a download. Use the Stop button to cancel safely — finished tracks are kept.",
             None, None),
            ("settings", "settings.svg", "4. Customizing filenames & quality",
             "Settings controls each engine separately: file format (MP3, M4A, FLAC, Opus, or MP4/MKV/WebM), bitrate or video resolution, cover art, tags, and download concurrency.\n\nUse the filename pattern tokens to organize files automatically — the preview updates live as you type.",
             "Open Settings", "settings"),
            ("advanced", "advanced.svg", "5. My songs, shortcuts & Advanced",
             "My songs copies music folders you already own to your destination (including optional .m3u playlists) with no extra tools needed.\n\nAdvanced gives you the exact command preview, custom arguments, proxies, cookies.txt, archive controls, and shell scripts. Reopen this guide anytime with the ? button in the top right.",
             "Open My songs", "songs"),
        ]
        d = Gtk.Dialog(title=f"{APP} Guide", transient_for=self, modal=True)
        d.set_default_size(620, 440)
        box = d.get_content_area(); box.set_spacing(12); box.set_border_width(18)

        stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=220, vexpand=True)
        tut_dir = os.path.join(HERE, "tutorial")
        for key, svg_file, title, text, act_label, act_page in slides:
            vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, valign=Gtk.Align.START)
            svg_path = os.path.join(tut_dir, svg_file)
            pb = self.pixbuf(svg_path, 520) if os.path.isfile(svg_path) else self.pixbuf(engine_icon("spotdl"), 84)
            if pb:
                img = Gtk.Image.new_from_pixbuf(pb)
                img.set_halign(Gtk.Align.CENTER)
                vb.pack_start(img, False, False, 0)
            t = Gtk.Label(label=title, xalign=0)
            t.get_style_context().add_class("brand-title")
            b = Gtk.Label(label=text, wrap=True, xalign=0, max_width_chars=66)
            vb.pack_start(t, False, False, 0)
            vb.pack_start(b, False, False, 0)
            if act_label and act_page:
                ab = Gtk.Button(label=act_label, halign=Gtk.Align.START)
                ab.connect("clicked", lambda _, p=act_page: (d.response(Gtk.ResponseType.CLOSE), self.go(p)))
                vb.pack_start(ab, False, False, 4)
            stack.add_named(vb, key)
        box.pack_start(stack, True, True, 0)

        nav_row = Gtk.Box(spacing=8)
        skip_btn = Gtk.Button(label="Skip")
        back_btn = Gtk.Button(label="Back")
        next_btn = Gtk.Button(label="Next")
        next_btn.get_style_context().add_class("go")
        dots = Gtk.Box(spacing=2, halign=Gtk.Align.CENTER)
        dot_btns = []
        idx = [0]
        def paint():
            stack.set_visible_child_name(slides[idx[0]][0])
            for i, db in enumerate(dot_btns):
                db.set_label("●" if i == idx[0] else "○")
            back_btn.set_sensitive(idx[0] > 0)
            next_btn.set_label("Done" if idx[0] == len(slides) - 1 else "Next")
        for i in range(len(slides)):
            db = Gtk.Button(label="○", relief=Gtk.ReliefStyle.NONE)
            db.get_style_context().add_class("flat")
            db.set_focus_on_click(False)
            db.set_tooltip_text(f"Step {i + 1}: {slides[i][2]}")
            db.connect("clicked", lambda _, step=i: (idx.__setitem__(0, step), paint()))
            dot_btns.append(db)
            dots.pack_start(db, False, False, 0)
        skip_btn.connect("clicked", lambda *_: d.response(Gtk.ResponseType.CLOSE))
        back_btn.connect("clicked", lambda *_: (idx.__setitem__(0, max(0, idx[0] - 1)), paint()))
        def on_next(*_):
            if idx[0] >= len(slides) - 1: d.response(Gtk.ResponseType.OK)
            else: idx[0] += 1; paint()
        next_btn.connect("clicked", on_next)
        nav_row.pack_start(skip_btn, False, False, 0)
        nav_row.pack_start(dots, True, True, 0)
        nav_row.pack_end(next_btn, False, False, 0)
        nav_row.pack_end(back_btn, False, False, 0)
        box.pack_start(nav_row, False, False, 0)

        box.show_all()
        paint()
        d.run()
        d.destroy()
        self.cfg["tour"] = True
        self.save_silent()

    def nerd_gate(self):
        if getattr(self, "nerd_ok", False): return True
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.WARNING, text="Open Advanced settings?")
        d.format_secondary_text("Options here are passed directly to spotDL and yt-dlp, and custom scripts run with your user permissions. Incorrect values can cause downloads to fail.")
        d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Open Advanced", Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        ok = d.run() == Gtk.ResponseType.OK
        d.destroy()
        self.nerd_ok = ok
        return ok

    # ---------- destination -----------------------------------------------------------
    def target(self):
        c = self.cfg
        if c["dest"] == "player": return os.path.join(c["player"], c["folder"].strip("/"))
        return DOWNLOADS if c["dest"] == "downloads" else c["custom"]

    def drives(self):
        return [p for m in Gio.VolumeMonitor.get().get_mounts() for p in [m.get_root().get_path()] if p and p.startswith(("/media/", "/run/media/", "/mnt/"))]

    def refresh(self):
        found, saved = self.drives(), self.cfg["player"]
        items = [("p:" + p, "MP3 player: " + p) for p in found]
        if saved not in found: items.append(("p:" + saved, "MP3 player (not connected)"))
        items += [("downloads", "Downloads folder"), ("custom", "Folder: " + self.cfg["custom"])]
        current = "p:" + saved if self.cfg["dest"] == "player" else self.cfg["dest"]
        self.dest.handler_block_by_func(self.picked)
        self.dest.remove_all()
        for key, label in items: self.dest.append(key, label)
        self.dest.set_active_id(current)
        self.dest.handler_unblock_by_func(self.picked)
        self.show_space()

    def picked(self, combo):
        key = combo.get_active_id()
        if not key: return
        if key.startswith("p:"): self.cfg.update(dest="player", player=key[2:])
        else: self.cfg["dest"] = key
        self.show_space()

    def show_space(self):
        path = self.cfg["player"] if self.cfg["dest"] == "player" else self.target()
        ok = os.path.isdir(path) and (self.cfg["dest"] != "player" or path in self.drives())
        self.eject_btn.set_sensitive(ok and self.cfg["dest"] == "player" and not self.running)
        if not ok:
            return self.space.set_text("Plug in your player and turn on USB storage" if self.cfg["dest"] == "player" else "This folder will be created")
        try:
            u = shutil.disk_usage(path)
            self.space.set_text(f"{u.free / 1e9:.1f} GB free of {u.total / 1e9:.0f} GB")
        except OSError: self.space.set_text("")

    def browse(self):
        d = Gtk.FileChooserDialog(title="Choose a folder", transient_for=self, action=Gtk.FileChooserAction.SELECT_FOLDER)
        d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Choose", Gtk.ResponseType.OK)
        if d.run() == Gtk.ResponseType.OK:
            self.cfg.update(dest="custom", custom=d.get_filename())
            self.refresh()
        d.destroy()

    def eject(self):
        r = subprocess.run(["gio", "mount", "-e", self.cfg["player"]], capture_output=True, text=True)
        self.warn("Ejected. Safe to unplug." if r.returncode == 0 else "Eject failed: " + (r.stderr.strip() or "unknown reason"))

    def problem(self):
        c = self.cfg
        if c["dest"] == "player" and c["player"] not in self.drives() and not os.path.ismount(c["player"]): return "Your MP3 player isn't connected."
        try: os.makedirs(self.target(), exist_ok=True)
        except OSError as e: return f"Can't create that folder: {e}"
        if not os.access(self.target(), os.W_OK): return "That folder is read-only."
        try:
            if shutil.disk_usage(self.target()).free < 100e6: return "Less than 100 MB free there."
        except OSError: pass
        if ".." in c["spotdl"]["name"] or ".." in c["ytdlp"]["name"] or ".." in c["folder"]: return "Folder and file names can't contain '..'"
        return None

    # ---------- engines ----------------------------------------------------------------
    def switch_engine(self, key):
        if key == self.cfg["engine"]: return
        self.save()
        self.cfg["engine"] = key
        mark_active(self.engine_btns, key)
        self.fade_engine(key)
        self.update_window_icons(key)
        self.theme()
        self.apply_engine_visibility()
        self.describe_machine()
        self.show_name()
        self.go("download")
        self.check()
        self.save_silent()

    def fade_engine(self, key):
        img = self.engine_img
        def step(i=[0]):
            i[0] += 1
            if i[0] <= 4: img.set_opacity(1 - i[0] / 4); return True
            if i[0] == 5: img.set_from_pixbuf(self.pixbuf(engine_icon(key), 46))
            if i[0] <= 8: img.set_opacity((i[0] - 4) / 4); return True
            img.set_opacity(1); return False
        GLib.timeout_add(45, step)

    # ---------- download flow ------------------------------------------------------------
    def start(self):
        if self.running: return
        self.save()
        urls = self.urls()
        engine = self.cfg["engine"]
        bad = "Paste a Spotify or YouTube link first." if not urls else self.problem()
        if bad: return self.warn(bad)
        eng_id = "yt-dlp" if engine == "ytdlp" else "spotdl"
        deps = dependencies(engine) if not self.deps or self.deps[0]["id"] != eng_id else self.deps
        self.render_stamps(deps)
        missing = [d for d in deps if d["required"] and not d["ok"]]
        if missing:
            d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION, text="Songwire can't download yet.")
            names = ", ".join(x["title"] for x in missing)
            d.format_secondary_text(f"Missing on this computer: {names}.\n\nBoth spotDL and yt-dlp need FFmpeg and Deno, because YouTube refuses to download without a JavaScript runtime. Open Setup to install them.")
            d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Open Setup", Gtk.ResponseType.OK)
            d.set_default_response(Gtk.ResponseType.OK)
            go = d.run() == Gtk.ResponseType.OK
            d.destroy()
            if go: self.go("setup")
            return
        plan = self.confirm_plan(urls)
        if plan: self.run(self.work, plan)

    def confirm_plan(self, urls):
        engine, c = self.cfg["engine"], self.cfg[self.cfg["engine"]]
        kind = kind_of(urls[0])
        d = Gtk.Dialog(title="Confirm before downloading", transient_for=self, modal=True)
        d.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Change in Settings", 1, "Start download", Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.OK)
        d.set_default_size(620, -1)
        box = d.get_content_area(); box.set_spacing(10); box.set_border_width(16)
        head = Gtk.Label(xalign=0)
        head.set_markup(f"<b>{len(urls)} link{'s' if len(urls) != 1 else ''}</b> · {'spotDL' if engine == 'spotdl' else 'yt-dlp'} · {c['format'].upper()}{' ' + c['bitrate'] if engine == 'spotdl' or c['format'] not in ('mp4', 'mkv', 'webm') else (' ' + c['quality'] + 'p' if c['quality'] != 'best' else '')}")
        box.pack_start(head, False, False, 0)
        grid = Gtk.Grid(column_spacing=14, row_spacing=10, column_homogeneous=False)
        box.pack_start(grid, True, True, 0)

        def row(y, title, widget, desc=None):
            l = Gtk.Label(label=title, xalign=0); grid.attach(l, 0, y, 1, 1)
            if isinstance(widget, Gtk.Switch):
                holder = Gtk.Box(); holder.pack_start(widget, False, False, 0); widget = holder
            widget.set_hexpand(True); grid.attach(widget, 1, y, 1, 1)
            if desc:
                s = Gtk.Label(label=desc, xalign=0, wrap=True); s.get_style_context().add_class("dim"); grid.attach(s, 1, y + 1, 1, 1)
            return widget

        initial = safe_name(kind.replace("spotify-", "").replace("youtube-", "").title() + " " + link_id(urls[0])[-8:], "Playlist")
        name = Gtk.Entry(text=initial)
        name_status = Gtk.Label(label="Looking up the name…", xalign=0)
        name_status.get_style_context().add_class("dim")
        row(0, "Playlist name", name); grid.attach(name_status, 1, 1, 1, 1)
        style = Gtk.ComboBoxText()
        for pattern, label in PRESETS: style.append(pattern, label)
        style.set_active_id(c["name"])
        row(2, "Song name style", style, "How each file is named. Change the default in Settings.")
        order = Gtk.ComboBoxText()
        for key, label in ORDERS: order.append(key, label)
        order.set_active_id("playlist")
        row(4, "Order", order, "Reordering needs the song list first. Songwire fetches it before downloading.")
        threads = Gtk.ComboBoxText()
        threads.append("auto", f"Automatic ({self.threads()} right now)")
        for n in THREADS: threads.append(n, n)
        threads.set_active_id("auto" if str(c["threads"]) == "auto" else str(c["threads"]))
        row(6, "Songs at a time", threads, "More is faster until downloads start failing.")
        start_from = Gtk.SpinButton.new_with_range(1, 100000, 1)
        row(8, "Start from song #", start_from, "1 is the beginning. Songs you already downloaded are skipped automatically, so re-running a playlist continues where it left off.")
        m3u = Gtk.Switch(active=c["playlist"])
        row(10, "Add to a playlist file (.m3u)", m3u, "Keeps the songs in order on your player. If the playlist file already exists, new songs are added to it.")
        dest_lbl = Gtk.Label(label=self.target(), xalign=0, wrap=True, selectable=True)
        row(12, "Save to", dest_lbl)
        summary = Gtk.Label(xalign=0, wrap=True)
        summary.get_style_context().add_class("dim")
        box.pack_start(summary, False, False, 0)
        box.show_all()

        def resolve():
            label, total = "", 0
            if kind.startswith("spotify"):
                label, total = spotify_name(urls[0]), len(spotify_tracks(urls[0]))
            elif kind in ("youtube-playlist", "youtube-video"):
                label = json.loads(fetch("https://www.youtube.com/oembed?url=" + urllib.parse.quote(urls[0], safe="") + "&format=json", 8) or "{}").get("title", "")
                if shutil.which("yt-dlp") and kind == "youtube-playlist":
                    try:
                        r = subprocess.run([shutil.which("yt-dlp"), "--flat-playlist", "--no-warnings", "--print", "playlist_index:%(id)s", urls[0]], capture_output=True, text=True, timeout=60)
                        total = len([l for l in r.stdout.splitlines() if l.strip()])
                    except (OSError, subprocess.TimeoutExpired): pass
                total = max(total, 1)
            GLib.idle_add(apply, label, total)
        found = [0]
        def apply(label, total):
            found[0] = total
            if label and name.get_text() == initial: name.set_text(safe_name(label))
            name_status.set_text(f"Found {total} song{'s' if total != 1 else ''}." if total else "Song count appears when the download starts.")
            if total: start_from.set_range(1, total)
            update()
        def update(*_):
            n = start_from.get_value()
            t = threads.get_active_id()
            count = (found[0] - int(n) + 1) if found[0] else None
            summary.set_text(f"{count if count else '?'} song{'s' if count != 1 else ''} from #{int(n)}{' (' + str(found[0]) + ' in the list)' if found[0] and n > 1 else ''} → {name.get_text() or 'Playlist'} · {order.get_active_text().split(' (')[0].lower()} · {'Automatic' if t == 'auto' else t + ' at a time'}")
        for w in (name, order, threads): w.connect("changed", update)
        start_from.connect("value-changed", update)
        style.connect("changed", update)
        update()
        threading.Thread(target=resolve, daemon=True).start()
        r = d.run()
        plan = None
        if r == 1: self.go("settings")
        elif r == Gtk.ResponseType.OK:
            plan = {"urls": urls, "engine": engine, "name": safe_name(name.get_text()), "order": order.get_active_id(), "threads": threads.get_active_id(),
                    "start": int(start_from.get_value()), "m3u": m3u.get_active(), "pattern": style.get_active_id(), "dest": self.target(), "cfg": json.loads(json.dumps(c)), "adv": dict(self.cfg["advanced"])}
        d.destroy()
        return plan

    # ---------- job plumbing ---------------------------------------------------------------
    def run(self, job, *args):
        self.stopped, self.done, self.total, self.frac, self.stamps, self.fail_list, self.skipped = False, 0, 0, 0.0, [], [], 0
        self.files_new, self.files_by_index, self.stage, self.titles = [], {}, "", []
        self.worker_frac, self.procs, self.lock = {}, [], threading.Lock()
        self.t0 = self.last_progress = time.time()
        self.fact_t, self.fact_i, self.fact_pool, self.stall_note = self.t0, 0, [], 0
        self.busy(True)
        self.bar.set_text("Starting…")
        self.thread = threading.Thread(target=self.guard, args=(job, args), daemon=True)
        self.thread.start()

    def guard(self, job, args):
        try: end = job(*args)
        except Exception as e:
            end = f"Something went wrong: {e}"
            self.say(end)
            try:
                with open(os.path.join(LOGDIR, "crash.log"), "a") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + repr(e) + "\n")
            except OSError: pass
        GLib.idle_add(self.finished, end)

    def finished(self, end):
        self.busy(False)
        self.bar.set_fraction(0 if self.stopped else 1)
        self.bar.set_text("Stopped. Finished songs were kept." if self.stopped else end)
        self.save_log()
        if not self.stopped:
            self.celebrate(f"🎉  {end}")
            self.notify(end)
        self.refresh_preview()

    def save_log(self):
        try:
            os.makedirs(LOGDIR, exist_ok=True)
            text = self.log.get_buffer().get_text(*self.log.get_buffer().get_bounds(), False)
            path = os.path.join(LOGDIR, time.strftime("songwire-%Y%m%d-%H%M%S.log"))
            with open(path, "w") as f: f.write(text)
            for old in sorted(glob.glob(os.path.join(LOGDIR, "songwire-*.log")))[:-10]: os.remove(old)
        except OSError: pass

    def notify(self, text):
        if not self.cfg["notify"]: return
        if shutil.which("notify-send"):
            try: subprocess.Popen(["notify-send", "-i", engine_icon(self.cfg["engine"]), "-a", APP, f"{APP} by {VENDOR}", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError: pass
        if shutil.which("canberra-gtk-play"):
            try: subprocess.Popen(["canberra-gtk-play", "-i", "message-success"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError: pass

    def busy(self, on):
        self.running = on
        self.stop.set_sensitive(on)
        for w in (self.dest, self.stack, self.eject_btn, self.install_btn): w.set_sensitive(not on)
        self.spin.start() if on else self.spin.stop()
        if on: self.toggle_details(True)
        self.fact.set_visible(on)
        self.fact.set_text("Grab a coffee, this may take a while.")
        self.fact_t = time.time()
        self.show_space()
        if hasattr(self, "install_btn"): self.install_btn.set_sensitive(not on and bool([d for d in self.deps if d["required"] and not d["ok"] and d["install"] and not (d["install"] == "ffmpeg" and not shutil.which("spotdl"))]))

    def child_env(self, extra=""):
        env = dict(os.environ, COLUMNS="1000", PYTHONUNBUFFERED="1", TERM="dumb")
        try:
            pairs = shlex.split(extra or self.cfg["advanced"]["env"])
        except ValueError:
            pairs = []
        for pair in pairs:
            if "=" in pair:
                k, v = pair.split("=", 1); env[k] = v
        return env

    def popen(self, cmd, cwd):
        p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=self.child_env(), start_new_session=True)
        self.procs.append(p)
        return p

    def eta(self, now):
        if len(self.stamps) >= 2:
            window = self.stamps[-min(len(self.stamps), 12):]
            rate = (len(window) - 1) / max(0.1, window[-1] - window[0])
            return max(0, self.total - self.done - self.frac) / rate
        if self.done >= 1: return (now - self.t0) / self.done * max(0, self.total - self.done - self.frac)
        return None

    def tick(self):
        if not self.running: return True
        now, elapsed = time.time(), time.time() - self.t0
        if not self.total:
            self.bar.pulse()
            self.bar.set_text(f"{self.stage or 'Finding songs…'}  ·  {clock(elapsed)}")
        else:
            part = min(1, (self.done + min(self.frac, max(0, self.total - self.done))) / self.total)
            now_frac = self.bar.get_fraction()
            self.bar.set_fraction(now_frac + (part - now_frac) * 0.2)
            eta = self.eta(now)
            left = "finishing up" if eta is not None and eta < 2 else (f"about {clock(eta)} left" if eta is not None else "estimating time…")
            self.bar.set_text(f"{self.stage or 'Downloading'}  ·  {self.done}/{self.total} songs  ·  {left}")
        stall = now - self.last_progress
        if stall > 300 and now - self.stall_note > 600:
            self.stall_note = now
            self.fact.set_text(f"No progress for {clock(stall)}. YouTube can be slow. Songwire is patient and will keep waiting.")
            self.fact_t = now
        elif now - self.fact_t >= 10:
            self.fact_t = now
            if self.cfg["facts"]:
                if not self.fact_pool: self.fact_pool = facts(self.m, self.cfg["engine"], self.deps, self.target(), count_songs(self.target()))
                if self.fact_pool:
                    self.fact_i = (self.fact_i + 1) % len(self.fact_pool)
                    self.fact.set_text("Did you know? " + self.fact_pool[self.fact_i] + "  (" + clock(elapsed) + " so far)")
        return True

    def progress(self):
        self.last_progress = time.time()

    # ---------- logging -----------------------------------------------------------------------
    def say(self, text, kind="line"):
        def add():
            b = self.log.get_buffer()
            b.insert(b.get_end_iter(), text.rstrip() + "\n")
            mark = b.create_mark(None, b.get_end_iter(), False)
            self.log.scroll_mark_onscreen(mark)
            b.delete_mark(mark)
        GLib.idle_add(add)

    def song_row(self, title, state, note=""):
        """Simple mode: one line per song with a picture instead of a paragraph."""
        def add():
            if title not in self.songs:
                if len(self.songs) >= 400: return
                box, mark, status = Gtk.Box(spacing=8), Gtk.Label(label="●"), Gtk.Label(xalign=0)
                box.pack_start(mark, False, False, 0)
                t = Gtk.Label(label=title[:70], xalign=0); t.get_style_context().add_class("song-title")
                box.pack_start(t, False, False, 0)
                status.get_style_context().add_class("dim")
                box.pack_start(status, True, True, 0)
                self.simple.pack_start(box, False, False, 0)
                self.simple.show_all()
                self.songs[title] = (mark, status)
            mark, status = self.songs[title]
            mark.set_text({"busy": "●", "ok": "✓", "fail": "✗", "skip": "↷"}.get(state, "●"))
            mark.get_style_context().add_class({"ok": "stamp-ok", "fail": "stamp-missing"}.get(state, "dim"))
            status.set_text(note)
            adj = self.simple_drag.get_vadjustment()
            adj.set_value(adj.get_upper() - adj.get_page_size())
        GLib.idle_add(add)

    def warn(self, title, detail=""):
        self.toggle_details(True)
        self.say(f"{title}. {detail}".strip())
        self.bar.set_text(title)
        self.toast(title, 4)

    # ---------- the work -------------------------------------------------------------------------
    def work(self, plan):
        engine, dest = plan["engine"], plan["dest"]
        os.makedirs(dest, exist_ok=True)
        plan["cfg"]["name"] = plan["pattern"] or plan["cfg"]["name"]
        self.stage = "Finding songs"
        try: os.makedirs(DATA, exist_ok=True)
        except OSError: pass
        self.say(f"--- Songwire {VERSION} · {'spotDL' if engine == 'spotdl' else 'yt-dlp'} · {len(plan['urls'])} link{'s' if len(plan['urls']) != 1 else ''} ---")
        if engine == "spotdl": return self.run_spotdl(plan)
        return self.run_ytdlp(plan)

    def order_list(self, items, plan):
        start = max(0, plan["start"] - 1)
        items = items[start:]
        if plan["order"] == "reverse": items = items[::-1]
        elif plan["order"] == "shuffle": random.shuffle(items)
        return items

    def run_spotdl(self, plan):
        dest, c, adv = plan["dest"], plan["cfg"], plan["adv"]
        url, queries = plan["urls"][0], plan["urls"]
        kind = kind_of(url)
        sliced = False
        if plan["start"] > 1 or plan["order"] != "playlist":
            tracks = spotify_tracks(url) if kind.startswith("spotify") else self.youtube_ids(url)
            if tracks:
                queries = tracks; sliced = True
                self.say(f"Found {len(tracks)} songs. Starting at #{plan['start']} in {plan['order']} order.")
            else: self.say("Couldn't list the songs first, so order and 'start from' are skipped. Existing songs are still skipped.")
        archive = os.path.join(DATA, "archive-spotdl.txt") if adv["archive"] else os.path.join(dest, ".songwire-archive.txt")
        errors = os.path.join(LOGDIR, "spotdl-errors.txt")
        os.makedirs(LOGDIR, exist_ok=True)
        m3u_path = os.path.join(dest, plan["name"] + ".m3u")
        old_m3u = read(m3u_path).splitlines() if plan["m3u"] else []
        before = safe_files(dest)
        cmd = spotdl_command(c, adv, queries, plan["threads"] if str(plan["threads"]).isdigit() else self.threads("spotdl"), m3u_path if plan["m3u"] else "", archive, errors, shutil.which("spotdl"))
        self.say("$ " + " ".join(shlex.quote(x) for x in cmd[:12]) + (" …" if len(cmd) > 12 else ""))
        self.stage = "Finding songs"
        self.proc = self.popen(cmd, dest)
        pending = None
        for raw in self.proc.stdout:
            if self.stopped: break
            line = clean_line(raw)
            if is_noise(line, adv["raw"]): continue
            if not line: continue
            self.say(line)
            self.progress()
            m = re.search(r"Found (\d+) songs? in (.+?) \((\w+)\)", line)
            if m:
                self.total = int(m.group(1)); self.list_name = m.group(2); self.stage = "Downloading"
                self.song_row(f"{m.group(2)} ({self.total} songs)", "busy", "started")
                continue
            m = re.match(r"(\d+)/(\d+) complete", line)
            if m:
                self.done, self.total = int(m.group(1)), int(m.group(2)); self.stamps.append(time.time()); self.progress()
                continue
            m = re.match(r"(.+?): (Searching for song|Getting audio meta|Downloading|Converting.*|Downloading lyrics|Embedding lyrics|Applying metadata|Applying cover|Downloading cover|Tagging.*)$", line)
            if m:
                self.stage = f"{m.group(2)}: {m.group(1)[:38]}"; self.song_row(m.group(1), "busy", m.group(2).lower())
                continue
            if re.match(r"Skipping", line, re.I):
                self.skipped += 1
                t = re.sub(r"^Skipping\s+", "", line).split(" - ")[0].split(",")[0]
                self.song_row(t, "skip", "already downloaded")
                continue
            m = re.match(r"(https?://\S+) - ([A-Za-z]+Error): (.+)", line)
            if m:
                self.fail(m.group(3), m.group(1), pending); pending = None; continue
            m = re.match(r"([A-Za-z]+Error): (.+)", line)
            if m:
                pending = m.group(2); continue
            if pending and not line.startswith(("Saved", "M3U")): pending += " " + line
        code = self.proc.wait()
        if self.stopped: return "Stopped. Finished songs were kept."
        if code == 2 and not self.total: return "spotDL didn't understand the command. Check extra arguments in Advanced."
        if pending: self.fail(pending, "", "")
        self.finish_files(plan, before, old_m3u, m3u_path)
        if not self.total and not self.files_new: return "Nothing was downloaded. See details for the real reason."
        if self.fail_list: return f"Done, but {len(self.fail_list)} song{'s' if len(self.fail_list) != 1 else ''} had problems"
        return f"{'All done' if self.files_new else 'Everything was already there'}: {len(self.files_new)} new song{'s' if len(self.files_new) != 1 else ''}"

    def youtube_ids(self, url):
        ytdlp = shutil.which("yt-dlp")
        if not ytdlp: return []
        try:
            r = subprocess.run([ytdlp, "--flat-playlist", "--no-warnings", "--print", "playlist_index:%(id)s", url], capture_output=True, text=True, timeout=90)
            ids = [l.strip() for l in r.stdout.splitlines() if re.fullmatch(r"[\w-]{11}", l.strip())]
            return [f"https://www.youtube.com/watch?v={i}" for i in ids]
        except (OSError, subprocess.TimeoutExpired): return []

    def fail(self, reason, ident, pending=None):
        """Record a failure with a human explanation. Never raises."""
        what = (reason or pending or "Unknown error").strip()
        if what in [f[1] for f in self.fail_list]: return
        hint = explain(what)
        text = f"{what}" + (f"  →  {hint[0]} {hint[1]}" if hint else "")
        self.fail_list.append((ident or "", what, hint))
        self.song_row(os.path.basename(ident) or what[:50], "fail", hint[0] if hint else what[:60])
        self.say("✗ " + text, "fail")

    def run_ytdlp(self, plan):
        dest, c, adv = plan["dest"], plan["cfg"], plan["adv"]
        url = plan["urls"][0]
        self.stage = "Finding songs"
        items = []
        for u in plan["urls"]:
            if self.stopped: return "Stopped. Finished songs were kept."
            kind = kind_of(u)
            if kind.startswith("spotify"):
                found = self.spotify_via_spotdl(u)
            else: found = self.youtube_ids(u) or [u]
            items += found
            self.say(f"Found {len(found)} song{'s' if len(found) != 1 else ''} in {u}")
        if not items: return "No songs found for these links. See details."
        items = self.order_list(items, plan)
        self.total = len(items)
        self.stage = "Downloading"
        workers = plan["threads"] if str(plan["threads"]).isdigit() else self.threads("ytdlp")
        workers = max(1, min(workers, len(items)))
        size = -(-len(items) // workers)
        chunks = [items[i * size:(i + 1) * size] for i in range(workers)]
        self.say(f"Downloading {len(items)} songs with {workers} worker{'s' if workers != 1 else ''}.")
        archive = os.path.join(DATA, "archive-ytdlp.txt") if adv["archive"] else os.path.join(dest, ".songwire-archive.txt")
        before = safe_files(dest)
        self.worker_frac = {i: 0.0 for i in range(workers)}
        self.worker_start = {i: i * size for i in range(workers)}
        threads = [threading.Thread(target=self.ytdlp_worker, args=(i, chunk, plan, archive), daemon=True) for i, chunk in enumerate(chunks) if chunk]
        for t in threads: t.start()
        for t in threads: t.join()
        if self.stopped: return "Stopped. Finished songs were kept."
        m3u_path = os.path.join(dest, plan["name"] + ".m3u")
        self.finish_files(plan, before, read(m3u_path).splitlines() if plan["m3u"] else [], m3u_path)
        if self.fail_list: return f"Done, but {len(self.fail_list)} song{'s' if len(self.fail_list) != 1 else ''} had problems"
        if not self.files_new and self.skipped: return f"Everything was already there ({self.skipped} skipped)"
        return f"All done: {len(self.files_new)} new song{'s' if len(self.files_new) != 1 else ''}"

    def spotify_via_spotdl(self, url):
        spotdl = shutil.which("spotdl")
        if not spotdl:
            self.say("yt-dlp can't read Spotify links by itself. Install spotDL in Setup (it reads Spotify for us), or paste YouTube links.")
            return []
        try:
            r = subprocess.run([spotdl, "url", url], capture_output=True, text=True, timeout=900, env=self.child_env())
        except (OSError, subprocess.TimeoutExpired):
            self.say("spotDL took too long listing the songs."); return []
        links = [l.strip() for l in r.stdout.splitlines() if l.strip().startswith("http")]
        if not links: self.say("spotDL couldn't match these Spotify songs on YouTube: " + (r.stderr.strip()[-300:] or "no output"))
        return links

    def ytdlp_worker(self, wid, chunk, plan, archive):
        dest, c, adv = plan["dest"], plan["cfg"], plan["adv"]
        cmd = ytdlp_command(c, adv, chunk, archive, shutil.which("yt-dlp"))
        local = {"n": 0, "title": ""}
        self.say(f"[worker {wid + 1}] " + " ".join(shlex.quote(x) for x in cmd[:3]) + " …")
        p = self.popen(cmd, dest)
        for raw in p.stdout:
            if self.stopped: break
            line = clean_line(raw)
            if not line: continue
            self.progress()
            m = re.match(r"__SONG__(.*)", line)
            if m:
                local["title"] = m.group(1).strip() or f"Song {self.worker_start[wid] + local['n'] + 1}"
                self.song_row(local["title"], "busy", "downloading")
                self.stage = f"Downloading: {local['title'][:38]}"
                local["n"] += 1
                continue
            m = re.match(r"__P__\s*([\d.]+)%", line)
            if m:
                with self.lock: self.worker_frac[wid] = float(m.group(1)) / 100
                self.frac = sum(self.worker_frac.values()); continue
            m = re.match(r"__FILE__(.+)", line)
            if m:
                with self.lock:
                    self.done += 1; self.stamps.append(time.time()); self.worker_frac[wid] = 0.0
                    self.frac = sum(self.worker_frac.values())
                    idx = self.worker_start[wid] + local["n"] - 1
                    self.files_new.append(m.group(1)); self.files_by_index[idx] = os.path.basename(m.group(1))
                self.song_row(local["title"], "ok", os.path.basename(m.group(1)))
                self.say(f"✓ {local['title']} → {os.path.basename(m.group(1))}")
                continue
            if line.startswith("ERROR:"):
                reason = line[6:].strip()
                title = local["title"] or "Unknown song"
                self.fail(reason, title)
                with self.lock:
                    self.done += 1; self.stamps.append(time.time()); self.worker_frac[wid] = 0.0; self.frac = sum(self.worker_frac.values())
                continue
            if line.startswith("WARNING:"):
                if is_noise(line, adv["raw"]): continue
                if re.search(r"already been downloaded|has already been recorded", line):
                    self.skipped += 1; self.song_row(local["title"], "skip", "already downloaded"); continue
            m_step = re.match(r"\[(ExtractAudio|Merger|EmbedThumbnail|Metadata|VideoConvertor|VideoRemuxer|FixupM3u8)\]", line)
            if m_step:
                step_name = m_step.group(1)
                self.stage = f"{step_name}: {local['title'][:30]}"
                self.song_row(local["title"], "busy", step_name.lower())
            if not is_noise(line, adv["raw"]) and not line.startswith("[download] Destination"):
                self.say(line)
        p.wait()

    def finish_files(self, plan, before, old_m3u, m3u_path):
        """Post-processing: covers, tags, dates and the playlist file."""
        dest, c = plan["dest"], plan["cfg"]
        new = sorted(safe_files(dest) - before) if plan["engine"] == "spotdl" else [os.path.basename(f) for f in self.files_new]
        if plan["engine"] == "spotdl": self.files_new = new
        if not new: return
        if plan["engine"] == "spotdl":
            self.stage = "Finishing up"
            for name in new:
                if self.stopped: return
                self.tidy(os.path.join(dest, name), c)
        if plan["m3u"]:
            if plan["engine"] == "spotdl" and os.path.isfile(m3u_path):
                lines = [l.strip() for l in read(m3u_path).splitlines() if l.strip() and not l.startswith("#")]
            else: lines = [self.files_by_index[i] for i in sorted(self.files_by_index)] if self.files_by_index else new
            merge_m3u(m3u_path, old_m3u + lines)
            self.say(f"Playlist file: {os.path.basename(m3u_path)}")
        if c.get("order", True):
            base = time.time() - 2 * len(new)
            for i, name in enumerate(lines if plan["m3u"] else new):
                path = os.path.join(dest, name)
                if os.path.isfile(path):
                    try: os.utime(path, (base + 2 * i, base + 2 * i))
                    except OSError: pass
        self.say(f"{len(new)} song{'s' if len(new) != 1 else ''} saved to {dest}")

    def tidy(self, path, c):
        """spotDL always embeds a cover and tags; respect the switches by stripping what's off."""
        need = (not c["thumbnail"] or not c["metadata"]) or (c["art"] != "original" and path.lower().endswith(".mp3"))
        if not need: return
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "out" + os.path.splitext(path)[1])
            cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path, "-map", "0:a", "-map", "0:v?", "-c:a", "copy", "-c:v", "mjpeg"]
            if c["art"] != "original": cmd += ["-vf", f"scale={c['art']}:{c['art']}"]
            if not c["thumbnail"]: cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path, "-map", "0:a", "-c:a", "copy"]
            if not c["metadata"]: cmd += ["-map_metadata", "-1"]
            cmd += ["-id3v2_version", "3", out]
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                if r.returncode == 0 and os.path.getsize(out) > 0: shutil.copyfile(out, path)
                else: self.say(f"Couldn't tidy {os.path.basename(path)}: {(r.stderr or 'ffmpeg said no').strip()[:120]}")
            except (OSError, subprocess.TimeoutExpired) as e: self.say(f"Couldn't tidy {os.path.basename(path)}: {e}")

    # ---------- copying your own songs ---------------------------------------------------------
    def start_copy(self):
        if self.running: return
        self.save()
        src, bad = self.cfg["source"], self.problem()
        if not os.path.isdir(src): bad = "Choose your music folder first."
        if not bad:
            a, b = os.path.realpath(src), os.path.realpath(self.target())
            try:
                if os.path.commonpath([a, b]) in (a, b): bad = "The source and destination folders overlap. Pick another."
            except ValueError: pass
        if bad: return self.warn(bad)
        self.run(self.copy, src, json.loads(json.dumps(self.cfg)), self.target())

    def copy(self, src, c, music):
        name = os.path.basename(src.rstrip("/")) or "My songs"
        files, listed, need = [], [], 0
        for root, dirs, names in os.walk(src):
            dirs.sort()
            for n in sorted(names):
                if n.startswith(".") or not (c["allfiles"] or n.lower().endswith(AUDIO + VIDEO)): continue
                old = os.path.join(root, n)
                if not os.path.isfile(old): continue
                rel = "/".join(re.sub(r'[<>:"\\|?*]', "_", p) for p in os.path.join(name, os.path.relpath(old, src)).split(os.sep))
                new, fsize = os.path.join(music, rel), os.path.getsize(old)
                if n.lower().endswith(AUDIO + VIDEO): listed.append(rel)
                if not (os.path.exists(new) and os.path.getsize(new) == fsize):
                    files.append((old, new, fsize)); need += fsize
        if need > shutil.disk_usage(music).free - 10e6: raise OSError(f"Not enough space: {need / 1e9:.2f} GB needed")
        self.total, self.stamps, self.done_bytes, self.need = len(files), [], 0, need
        self.stage = f"Copying {len(files)} files"
        self.say(f"Copying {len(files)} file{'s' if len(files) != 1 else ''} ({size(need)})")
        failed = 0
        for i, (old, new, fsize) in enumerate(files):
            if self.stopped: return "Stopped. Finished files were kept."
            self.stage = f"File {i + 1} of {len(files)}"
            part = new + ".part"
            try:
                os.makedirs(os.path.dirname(new), exist_ok=True)
                with open(old, "rb") as f, open(part, "wb") as out:
                    while not self.stopped and (chunk := f.read(1 << 20)):
                        out.write(chunk); self.done_bytes += len(chunk); self.progress()
                if not self.stopped:
                    os.replace(part, new); self.done += 1; self.stamps.append(time.time())
                    self.song_row(os.path.basename(old), "ok", size(fsize))
            except OSError as e:
                failed += 1; self.say(f"Skipped {os.path.basename(old)}: {e}")
            finally:
                if os.path.exists(part): os.remove(part)
        if c["copyas"] == "playlist" and listed and not self.stopped:
            with open(os.path.join(music, re.sub(r'[<>:"\\|?*]', "_", name) + ".m3u"), "w", encoding="utf-8") as f: f.write("\n".join(listed) + "\n")
        if failed: return f"{failed} file(s) failed. See details"
        return f"Copied {len(files)} new file(s)" if files else "Everything was already there"

    # ---------- stop, close, crash ------------------------------------------------------------
    def halt(self):
        self.stopped = True
        for p in list(self.procs):
            if p.poll() is None:
                try: os.killpg(p.pid, signal.SIGTERM)
                except (ProcessLookupError, OSError): pass
        def kill_later():
            time.sleep(3)
            for p in list(self.procs):
                if p.poll() is None:
                    try: os.killpg(p.pid, signal.SIGKILL)
                    except (ProcessLookupError, OSError): pass
        threading.Thread(target=kill_later, daemon=True).start()

    def confirm_stop(self):
        if self.running and self.ask("Stop now?", "Finished songs stay. The ones in progress are thrown away.", "Stop"): self.halt()

    def closing(self, *args):
        force = args and args[0] is True
        if self.running and not force:
            if not self.ask("Quit while still working?", "This stops the current job. Finished songs stay.", "Quit"): return True
            self.halt(); self.thread.join(5)
        try: self.save()
        except Exception: pass
        Gtk.main_quit()
        return False


# ---------- installing tools (no root needed where possible) ------------------------------
def install(kind, say):
    os.makedirs(DATA, exist_ok=True); os.makedirs(BIN, exist_ok=True)
    env = dict(os.environ)
    pipx, py = shutil.which("pipx"), host_python()
    if kind in ("spotdl", "ytdlp"):
        pkg = "spotdl" if kind == "spotdl" else "yt-dlp"
        if pipx: cmd = [pipx, "install", "--force", pkg]
        else:
            if not py: return False, "No pipx and no python3 found. Install pipx (sudo apt install pipx) or python3-venv."
            if not os.path.isdir(os.path.join(VENV, "bin", "pip")):
                say(f"Creating a private Python environment in {VENV}")
                if subprocess.run([py, "-m", "venv", VENV], env=env).returncode:
                    return False, "Couldn't create a private Python environment. Install python3-venv (sudo apt install python3-venv) or pipx."
            cmd = [os.path.join(VENV, "bin", "pip"), "install", "-U", pkg]
        say("$ " + " ".join(cmd))
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, start_new_session=True)
        for line in p.stdout: say(line.rstrip())
        code = p.wait()
        ok = bool(shutil.which(pkg))
        return (ok or code == 0), (f"{pkg} installed: {version_of([shutil.which(pkg) or pkg, '--version'])}" if ok else f"pip finished with code {code}. Read the lines above.")
    if kind == "deno":
        spotdl = shutil.which("spotdl")
        if spotdl:
            say("$ spotdl --download-deno")
            p = subprocess.Popen([spotdl, "--download-deno"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, start_new_session=True)
            for line in p.stdout: say(line.rstrip())
            p.wait()
            if deno_path(): return True, f"Deno installed at {deno_path()}"
        latest = fetch("https://dl.deno.land/release-latest.txt", 15).strip()
        target = "aarch64-unknown-linux-gnu" if platform.machine() in ("aarch64", "arm64") else "x86_64-unknown-linux-gnu"
        if not latest or not re.fullmatch(r"v[\d.]+(?:[\w.-]*)", latest): return False, "Couldn't look up the latest Deno (offline?)."
        url = f"https://dl.deno.land/release/{latest}/deno-{target}.zip"
        say(f"Downloading {url}")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Songwire/" + VERSION})
            with urllib.request.urlopen(req, timeout=120) as r: data = r.read()
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                with z.open("deno") as src, open(os.path.join(BIN, "deno"), "wb") as out: shutil.copyfileobj(src, out)
            os.chmod(os.path.join(BIN, "deno"), 0o755)
            return True, f"Deno {latest} installed at {os.path.join(BIN, 'deno')}"
        except (OSError, urllib.error.URLError, zipfile.BadZipFile, KeyError) as e: return False, f"Deno download failed: {e}"
    if kind == "ffmpeg":
        spotdl = shutil.which("spotdl")
        if not spotdl: return False, "FFmpeg needs spotDL (no sudo) or your package manager: sudo apt install ffmpeg"
        say("$ spotdl --download-ffmpeg")
        p = subprocess.Popen([spotdl, "--download-ffmpeg"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, start_new_session=True)
        for line in p.stdout: say(line.rstrip())
        p.wait()
        return bool(shutil.which("ffmpeg")), ("FFmpeg is ready" if shutil.which("ffmpeg") else "FFmpeg still isn't visible. Use your package manager: sudo apt install ffmpeg")
    return False, "Nothing to do."


def crash_hook(exc_type, exc, tb):
    import traceback
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        os.makedirs(LOGDIR, exist_ok=True)
        with open(os.path.join(LOGDIR, "crash.log"), "a") as f: f.write(text + "\n")
    except OSError: pass
    sys.stderr.write(text)
    try:
        d = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE, text="Songwire hit a snag")
        d.format_secondary_text(f"Nothing is broken permanently. The details were saved to {LOGDIR}/crash.log.\n\n{exc}")
        d.run(); d.destroy()
    except Exception: pass


def main():
    os.makedirs(DATA, exist_ok=True); os.makedirs(LOGDIR, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
    os.environ["PATH"] = ":".join([os.path.join(VENV, "bin"), BIN, os.path.expanduser("~/.local/bin"), os.path.expanduser("~/.config/spotdl"), "/usr/local/bin", os.environ["PATH"]])
    os.environ.setdefault("PYTHONUNBUFFERED", "1")
    GLib.set_prgname("songwire"); GLib.set_application_name(APP)
    sys.excepthook = crash_hook
    app = App()
    app.show_all()
    if os.environ.get("SONGWIRE_SHOT"):  # QA hook: save a screenshot of the window and exit
        def snap():
            w = app.get_window()
            Gdk.pixbuf_get_from_window(w, 0, 0, w.get_width(), w.get_height()).savev(os.environ["SONGWIRE_SHOT"], "png", [], [])
            Gtk.main_quit()
            return False
        GLib.timeout_add(3000, snap)
    Gtk.main()


if __name__ == "__main__":
    main()
