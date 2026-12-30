<p align="center"><img src="assets/hero.jpg" alt="Stereo 2 Surround: stereo to 5.1 upmix for Chrome" width="100%"></p>

<h1 align="center">Stereo 2 Surround</h1>
<p align="center"><b>Only your front speakers playing? Upmix stereo to 5.1 surround in Chrome.</b><br>
YouTube, web video and music on all six speakers. Free, no driver, no extra program, no data collected.</p>

<p align="center">
<a href="https://github.com/Milos821/stereo2surround/actions/workflows/ci.yml"><img src="https://github.com/Milos821/stereo2surround/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<a href="https://github.com/Milos821/stereo2surround/releases/latest"><img src="https://img.shields.io/github/v/release/Milos821/stereo2surround" alt="Latest release"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

## Install in one minute

1. Download the zip from the [latest release](https://github.com/Milos821/stereo2surround/releases/latest) and unzip it.
2. Open `chrome://extensions`, switch on **Developer mode**, click **Load unpacked** and pick the folder.
3. Set your speakers to **5.1** in your system sound settings and reload open tabs.

<p align="center"><img src="assets/demo.gif" alt="Popup with sliders for center, surround and subwoofer" width="300"></p>

## Why

Most of what you play in a browser is stereo. On a 5.1 system that means two speakers work and four stay silent,
and some PC sound drivers do not fill them either. Stereo 2 Surround does it inside the browser and changes nothing
in your system audio.

## What you get

| | |
|---|---|
| Upmix | Front stays as it is, the center gets the voices, the rears follow the front, the sub gets the lows (below 120 Hz) |
| Real 5.1 | Detected from the samples and passed through untouched |
| Three sliders | Center, surround, subwoofer |
| Per site | Switch it off where you want plain stereo |
| Speaker test | Each speaker says its own name, so swapped or dead cables show at once |
| Languages | English, German |

## Optical output and Dolby Digital Live

It works when Windows shows six channels, whatever carries them. It was tested on a Realtek optical output with
Dolby Digital Live switched on: Chrome hands over six channels and the encoder does the rest. The extension does
not add such an encoder. If your optical output only offers stereo, read
[Troubleshooting](docs/TROUBLESHOOTING.md).

## FAQ

**Does it work on YouTube?** Yes, measured: all six channels.

**Netflix or other protected players?** They are left untouched and stay as they are.

**Does it change games, VLC or Spotify's desktop app?** No. It only works inside Chrome.

**Only two speakers, or quiet voices?** See [Troubleshooting](docs/TROUBLESHOOTING.md).

## How it works

A content script routes the page's `<video>` and `<audio>` elements through one
[AudioWorklet](extension/upmix.js):

```
L ───────────────► front left
R ───────────────► front right
(L+R)/2 × center ► center
(L+R)/2, 120 Hz ─► subwoofer
L × surround ────► surround left
R × surround ────► surround right
```

## Limits

- Tested on Windows 11 with Chrome. Other Chromium browsers and systems are untested.
- DRM-protected players and media from another origin stay as they are.
- A site that processes its own audio with Web Audio can conflict with it: switch the extension off for that site.
- After switching between speakers and headphones, reload the tab.

## Privacy

Nothing leaves your computer. No server, no analytics, no network requests. Your settings are stored in Chrome's
sync storage. Details: [PRIVACY.md](PRIVACY.md).

## Development

```bash
node --test tests/*.test.mjs                 # processor logic
uv run --with playwright --with pyaudiowpatch --with numpy python tests/measure.py   # Windows, 5.1 output: measures all six channels
python scripts/package.py                    # dist/stereo2surround-<version>.zip
uv run --with playwright python scripts/assets.py    # icons, store images, demo GIF
```

No build step and no runtime dependencies. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Support

Free and staying free. If it woke up your rear speakers, a star helps others find it.

## License

Code: [MIT](LICENSE). The spoken clips in `extension/audio/` were generated with ElevenLabs.
Dolby, DTS, Realtek, YouTube and Chrome are trademarks of their owners; this project is not affiliated with them.
