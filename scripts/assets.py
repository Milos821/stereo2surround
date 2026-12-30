"""Render icons, store images, the README hero and the demo GIF from the real extension UI.

    uv run --with playwright python scripts/assets.py
Needs ffmpeg on PATH.
"""

import base64
import hashlib
import json
import pathlib
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXT = str(ROOT / "extension")
EXT_ID = "".join(
    chr(ord("a") + int(c, 16))
    for c in hashlib.sha256(EXT.encode("utf-16-le")).hexdigest()[:32]
)
ART = ROOT / "assets" / "art"
STORE = ROOT / "archive" / "store" / "images"  # store listing art, not part of the repo
# Show the popup as it looks on a video site.
FAKE_TAB = "chrome.tabs.query = async () => [{ url: 'https://www.youtube.com/watch' }]"


def uri(path, kind="jpeg"):
    return f"data:image/{kind};base64," + base64.b64encode(path.read_bytes()).decode()


def card(page, out, size, art, body, shade=True):
    width, height = size
    page.set_viewport_size({"width": width, "height": height})
    veil = (
        "linear-gradient(90deg, rgba(8,11,17,.96) 0%, rgba(8,11,17,.75) 45%, rgba(8,11,17,0) 70%)"
        if shade
        else "none"
    )
    page.set_content(f"""<!doctype html><style>
      html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden}}
      body{{background:{veil},url({uri(art)}) center/cover;color:#edf0f5;font-family:'Segoe UI',system-ui,sans-serif}}
      .box{{position:absolute;left:{width // 18}px;top:50%;transform:translateY(-50%);max-width:{width // 2}px}}
      h1{{font-size:{width // 22}px;line-height:1.1;margin:0 0 {height // 40}px}}
      p{{font-size:{width // 52}px;line-height:1.4;margin:0;color:#b9c3d4}}
      b{{color:#4fd1c5}}
      .shot{{position:absolute;right:{width // 14}px;top:50%;transform:translateY(-50%);border-radius:14px;
             box-shadow:0 30px 80px rgba(0,0,0,.6),0 0 0 1px #2b3342}}
    </style>{body}""")
    page.wait_for_load_state("networkidle")
    page.screenshot(path=str(out), type="jpeg" if out.suffix == ".jpg" else "png")


def main():
    STORE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        browser = p.chromium.launch()
        page = browser.new_page()
        svg = uri(ROOT / "assets" / "icon.svg", "svg+xml")
        for size in (16, 32, 48, 128):
            page.set_viewport_size({"width": size, "height": size})
            page.set_content(
                f"<style>html,body{{margin:0;background:transparent}}</style><img src='{svg}' width='{size}'>"
            )
            page.screenshot(
                path=str(ROOT / "extension" / "icons" / f"{size}.png"),
                omit_background=True,
            )

        context = p.chromium.launch_persistent_context(
            "",
            channel="chromium",
            headless=False,
            device_scale_factor=2,
            args=[
                f"--disable-extensions-except={EXT}",
                f"--load-extension={EXT}",
                "--lang=en-US",
            ],
        )
        popup = context.new_page()
        popup.add_init_script(FAKE_TAB)
        popup.set_viewport_size({"width": 300, "height": 320})
        popup.goto(f"chrome-extension://{EXT_ID}/popup.html")
        popup.wait_for_function("document.getElementById('status').textContent !== ''")
        popup.screenshot(path=str(tmp / "popup.png"), full_page=True)

        # demo GIF: drag the sliders, switch off and on
        frames = tmp / "frames"
        frames.mkdir()
        steps = [("surround", v / 20) for v in range(14, 21)] + [
            ("center", v / 20) for v in range(14, 8, -1)
        ]
        for i, (slider, value) in enumerate(steps):
            popup.eval_on_selector(
                f"#{slider}",
                "(el, v) => { el.value = v; el.dispatchEvent(new Event('input')) }",
                value,
            )
            popup.screenshot(path=str(frames / f"{i:03}.png"))
        for i, _ in enumerate(range(12), start=len(steps)):
            if i in (len(steps), len(steps) + 6):
                popup.click("#enabled")
                popup.wait_for_timeout(250)
            popup.screenshot(path=str(frames / f"{i:03}.png"))
        popup.evaluate("chrome.storage.sync.clear()")

        test = context.new_page()
        test.set_viewport_size({"width": 620, "height": 520})
        test.goto(f"chrome-extension://{EXT_ID}/test.html")
        test.click("[data-channel='2']")
        test.wait_for_timeout(300)
        test.screenshot(path=str(tmp / "test.png"))
        context.close()

        shot = lambda name, width: (
            f"<img class='shot' src='{uri(tmp / name, 'png')}' width='{width}'>"
        )
        room, waves = ART / "room.jpg", ART / "waves.jpg"
        pitch = "<div class='box'><h1>Stereo in.<br><b>Six speakers</b> out.</h1><p>Videos and music in Chrome fill your whole 5.1 system.<br>Real 5.1 stays untouched.</p></div>"
        card(page, ROOT / "assets" / "hero.jpg", (1280, 640), room, pitch)
        card(page, ROOT / "assets" / "social-preview.jpg", (1280, 640), room, pitch)
        card(page, STORE / "1-screenshot.jpg", (1280, 800), room, pitch)
        card(
            page,
            STORE / "2-screenshot.jpg",
            (1280, 800),
            waves,
            "<div class='box'><h1>Three sliders.<br>That is all.</h1><p>Voices, rear speakers and subwoofer.<br>Switch it off per site.</p></div>"
            + shot("popup.png", 380),
        )
        card(
            page,
            STORE / "3-screenshot.jpg",
            (1280, 800),
            waves,
            "<div class='box' style='max-width:440px'><h1>Built-in <b>speaker test</b></h1><p>Find swapped or dead cables in ten seconds.</p></div>"
            + shot("test.png", 620),
        )
        card(
            page,
            STORE / "promo-small-440x280.jpg",
            (440, 280),
            waves,
            "<div class='box' style='max-width:230px'><h1 style='font-size:28px'>Stereo 2 Surround</h1><p style='font-size:16px'>Stereo to 5.1</p></div>",
        )
        card(
            page,
            STORE / "promo-marquee-1400x560.jpg",
            (1400, 560),
            waves,
            "<div class='box'><h1>Stereo 2 Surround</h1><p>Stereo video and music on all six speakers.</p></div>",
        )
        browser.close()

        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-framerate",
                "6",
                "-i",
                str(frames / "%03d.png"),
                "-vf",
                "scale=300:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                str(ROOT / "assets" / "demo.gif"),
            ],
            check=True,
        )
    print(
        json.dumps(
            {
                f.relative_to(ROOT).as_posix(): f.stat().st_size
                for f in [*STORE.iterdir(), *ROOT.glob("assets/*.*")]
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
