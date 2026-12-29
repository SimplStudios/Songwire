# Songwire by SimplStudios

**An easy-to-use GUI for spotDL and yt-dlp on Linux.**

Songwire is a friendly remote control for two famous open source tools. Paste a link,
check a summary, press one button, and your songs land in a folder with proper tags and cover art.
It never downloads anything by itself: it politely drives [spotDL](https://github.com/spotDL/spotify-downloader)
or [yt-dlp](https://github.com/yt-dlp/yt-dlp), watches what they say, and explains it in plain English.

![Songwire in spotDL mode](docs/screenshot-spotdl.png)

<p align="center"><img src="docs/screenshot-ytdlp.png" alt="Songwire in yt-dlp mode" width="49%"></p>

<sub>Left: the main window. Right: the same window in yt-dlp mode (red).</sub>

> Songwire is for saving music and videos **you have the right to save**. Please read the
> [disclaimers](#disclaimers-please-read-these) before using it.

---

## Why Songwire?

- **Two engines, one remote.** spotDL (green) is brilliant at Spotify links and perfect tags.
  yt-dlp (red) does audio *and* video straight from YouTube. Switch at the top left any time; the icon changes colour so you always know which one is driving.
- **It refuses to fail silently.** If spotDL, FFmpeg or Deno are missing, Songwire will not start a download. It tells you exactly what is missing and offers to install it.
- **No mysteries.** Simple view shows pictures and plain words. Terminal view shows every line in green on black. Press `Ctrl+C` to copy the log (it never stops a download).
- **Confirm before downloading.** Playlist name, file naming, order, how many songs at a time, where to save, which song to start from. Change the defaults in Settings.
- **Pick up where you left off.** Already-downloaded songs are skipped automatically, in both engines. Re-run a playlist and only the new songs come down.
- **Patient by design.** Slow network? YouTube being fussy? Songwire keeps waiting and tells you what is going on. It never gives up on a download because of a timer.
- **Knows your machine.** "Songs at a time" is picked from your CPU and memory. While it works, it shows a true fact about your computer every ten seconds.
- **For nerds, when you want it.** Advanced mode shows the exact command, lets you add arguments, proxy, cookies, run your own scripts. It warns you first.
- **Nothing phones home.** No accounts, no telemetry. The only network calls are the look-ups the tools themselves need.

## Getting Songwire

### The easy way: AppImage (any Linux distro)

1. Go to the [Releases page](https://github.com/SimplStudios/Songwire/releases) and download `Songwire-x.y.z-x86_64.AppImage`.
2. Make it executable: `chmod +x Songwire-*-x86_64.AppImage` (or right-click → Properties → Permissions → "Allow executing file as program").
3. Double-click it. That is it. Nothing is installed; the file carries its own Python and GTK.

The AppImage runs on any reasonably modern x86_64 Linux (it is built against an old glibc on purpose).
Songwire itself is self-contained. The **tools** it drives (spotDL, FFmpeg, Deno) are separate programs:
open **Setup** and press **Install missing**. Songwire installs them into your home folder where it can, without sudo.

### From source (if your distro already has Python + GTK)

```bash
git clone https://github.com/SimplStudios/Songwire.git
cd Songwire
./install.sh          # copies Songwire into ~/.local/share and adds it to your app menu
```

`install.sh` needs `python3`, PyGObject and GTK 3, which most desktop distros already have.
On Debian/Ubuntu/Mint, if it complains: `sudo apt install python3-gi gir1.2-gtk-3.0`.

Or just run it without installing: `python3 songwire.py`.

## Your first download

1. **Setup.** Open Setup and check the stamps. Green ticks mean you are ready. Red crosses come with an install button.
2. **Paste a link.** On the Download page, paste one or more Spotify or YouTube links (songs, albums or playlists), one per line.
3. **Press "Download songs".** Songwire checks your tools, then shows a summary: playlist name, file naming, order, songs at a time, start-from number, destination.
4. **Start.** Watch the progress bar and the time estimate. Feel free to click around while it works; Songwire only locks the settings until the job is done.
5. **Done.** A banner, some confetti and (if your desktop allows it) a notification. Songs are in the folder you picked at the top.

### Tips

- **Resume:** press Download again on the same link. Songs you already have are skipped; only the rest comes down.
- **Start from song 40:** set "Start from song #" in the confirm window.
- **Add to an existing playlist:** keep "Add to a playlist file (.m3u)" on. If the `.m3u` already exists, new songs are appended in order.
- **Video:** switch to yt-dlp (top left), pick *MP4 video* and a quality in Settings.
- **MP3 player:** plug it in and choose it under "Save to". The Eject button makes it safe to unplug.
- **Your own music:** the "My songs" page copies a folder of music you already own to the player. No tools needed.

## What the tools need (and why Setup insists)

| Tool | Needed for | Why |
|---|---|---|
| **spotDL** | spotDL mode | Reads Spotify links and tags songs properly. |
| **yt-dlp** | yt-dlp mode | Downloads audio and video from YouTube. |
| **FFmpeg** | both | Converts and tags every file. |
| **Deno** | both | YouTube demands a JavaScript runtime. Without Deno, both spotDL and yt-dlp get refused ("Sign in to confirm you're not a bot" or a silent failure). |
| Desktop notifications (optional) | finish alerts | Comes with most desktops. Songwire works without it. |
| pipx (optional) | cleaner installs | Without it, Songwire uses a private Python environment in `~/.local/share/songwire`. |
| AtomicParsley (optional) | cover art in M4A/MP4 | Only for yt-dlp's M4A and MP4 outputs. |

In yt-dlp mode, Spotify links are read by spotDL for you, so install spotDL too if you want to use them there.

## Settings worth knowing

- **File names:** pick a style or build your own with `{artists}`, `{title}`, `{album}`, `{track-number}`, `{list-position}`. The preview updates as you type.
- **Tags and cover art:** both can be switched off per engine.
- **Songs at a time:** Automatic follows your machine. Drop to 1 or 2 if downloads start failing.
- **Details style:** Simple (pictures and plain words) or Terminal (green on black, every line). Also toggled above the log.
- **Accent colour:** follows the engine (green for spotDL, red for yt-dlp) unless you pick your own in Look.
- **Advanced (nerds only):** the exact command Songwire will run, extra arguments for either tool, environment variables, proxy, a cookies file, log level, an archive of downloaded songs, and a script runner. Scripts get `$SONGWIRE_ENGINE`, `$SONGWIRE_DEST`, `$SONGWIRE_LINKS`, `$SONGWIRE_ARCHIVE`, `$SONGWIRE_ENGINE_CMD` and `$SONGWIRE_THREADS`, and your tools on `PATH`. See `examples/`.

## Building the AppImage yourself

```bash
./build-appimage.sh      # needs curl and tar; downloads a portable Python + GTK stack and appimagetool
```

The same script can run on GitHub for you; see below.

### Automatic AppImage builds on GitHub (optional)

`pack/appimage-workflow.yml` is a GitHub Actions workflow that builds the AppImage every time you push a `v*` tag and attaches it to the release.
It is kept out of the hidden `.github` folder so that the first upload of this repository works with any token. To switch it on, do this once on github.com:
**Add file → Create new file**, name it `.github/workflows/appimage.yml`, paste in the contents of `pack/appimage-workflow.yml`, and commit.

## Where things live

| What | Where |
|---|---|
| Settings | `~/.config/songwire.json` |
| Tools Songwire installed, scripts, archives | `~/.local/share/songwire/` |
| Logs (last 10 jobs, crash log) | `~/.local/share/songwire/logs/` |
| Inter font (for the look) | `~/.local/share/fonts/songwire/` |

Reset everything from **Advanced → Reset everything**, or just delete those folders.

## Troubleshooting

| You see | What it means | What to do |
|---|---|---|
| "YouTube wants this device to prove it is human" | YouTube is rate-limiting your network. | Wait a few minutes, or (nerds) export a `cookies.txt` from a signed-in browser and set it in Advanced. |
| "Songwire can't download yet" | A required tool is missing. | Press **Open Setup**, then **Install missing**. |
| The bar says "No progress for a while" | The network or YouTube is slow. | Nothing. Songwire keeps waiting and carries on when it can. |
| A song shows a red cross | That one song is private, blocked or gone. | Nothing to fix; the rest continue. The reason is in the details. |
| Downloads fail one after another | Your connection or "songs at a time" is too ambitious. | Settings → Songs at a time → 2. |

Found a bug? Please open an issue with the log (**Copy log** button) and the system report (**Advanced → Copy system report**).

## Disclaimers (please read these)

- Songwire is a graphical front-end. **It does not download, host, or distribute any media itself.** All downloading is performed by the separate open source projects spotDL and yt-dlp, which you install yourself.
- Songwire is **not affiliated with, endorsed by, or sponsored by** Spotify AB, Google LLC (YouTube), the spotDL project, or the yt-dlp project. "Spotify" and "YouTube" are trademarks of their respective owners.
- **You are responsible for how you use Songwire.** Downloading copyrighted material without the permission of the rights holder may violate copyright law and the Terms of Service of Spotify and YouTube. Only save content that you own, have permission to save, or that is offered for free by its rights holder.
- Some jurisdictions prohibit circumventing technical protection measures. Songwire does not circumvent any such measures; it only calls the tools above with links you supply.
- The software is provided **"as is"**, without warranty of any kind, under the MIT Licence (see [LICENSE](LICENSE)). In no event shall SimplStudios be liable for any claim or damages arising from its use.

## Licence

Songwire is released under the **MIT Licence**. The bundled Inter font is licensed under the SIL Open Font License 1.1 (see `fonts/OFL.txt`).
Songwire uses, but does not include, spotDL (MIT), yt-dlp (Unlicense), FFmpeg (LGPL/GPL depending on build) and Deno (MIT). Please respect their licences too.

## Credits

Made by **SimplStudios** with open source tools.

- Website: <https://simplstudios.vercel.app>
- Email: <mailto:simplstudios@protonmail.com>
- Source and releases: <https://github.com/SimplStudios/Songwire>

Thank you to the teams behind spotDL, yt-dlp, FFmpeg, Deno, GTK, PyGObject, conda-forge, AppImage, and the Inter typeface. Songwire would be nothing without you.

© 2026 SimplStudios

Songwire is made by humans, with open source tools.
