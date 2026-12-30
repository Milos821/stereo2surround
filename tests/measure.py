"""End-to-end check on a real 5.1 output: load the extension in Chromium and measure all six channels.

Windows only (WASAPI loopback). Run:
    uv run --with playwright --with pyaudiowpatch --with numpy python tests/measure.py
Play nothing else while it runs.
"""

import functools
import hashlib
import http.server
import pathlib
import sys
import tempfile
import threading
import time
import wave

import numpy as np
import pyaudiowpatch as pa
from playwright.sync_api import sync_playwright

EXT = str(pathlib.Path(__file__).resolve().parents[1] / "extension")
# Chrome derives the id of an unpacked extension from its path.
EXT_ID = "".join(
    chr(ord("a") + int(c, 16))
    for c in hashlib.sha256(EXT.encode("utf-16-le")).hexdigest()[:32]
)
RATE = 48000
T = np.arange(RATE * 8) / RATE
SILENT = np.zeros_like(T)


def tone(freq):
    return 0.15 * np.sin(2 * np.pi * freq * T)


def write(folder, name, channels):
    data = (np.stack(channels, axis=1) * 32767).astype("<i2")
    with wave.open(str(folder / f"{name}.wav"), "wb") as w:
        w.setnchannels(len(channels))
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    (folder / f"{name}.html").write_text(
        f'<audio src="{name}.wav" autoplay loop></audio>'
    )


class Quiet(http.server.SimpleHTTPRequestHandler):
    other = ""  # base URL of a second origin, the target of /away/...

    def do_GET(self):
        if not self.path.startswith("/away/"):
            return super().do_GET()
        self.send_response(302)
        self.send_header("Location", self.other + self.path.removeprefix("/away"))
        self.end_headers()

    def log_message(self, format, *args):
        pass


def audible(audio, device, seconds=2):
    """Which of the output channels carry a signal during the next seconds."""
    n = device["maxInputChannels"]
    stream = audio.open(
        format=pa.paFloat32,
        channels=n,
        rate=int(device["defaultSampleRate"]),
        input=True,
        input_device_index=device["index"],
        frames_per_buffer=4800,
    )
    x = np.concatenate(
        [
            np.frombuffer(stream.read(4800), "float32").reshape(-1, n)
            for _ in range(seconds * 10)
        ]
    )
    stream.close()
    return [bool(np.sqrt((x[:, i] ** 2).mean()) > 1e-4) for i in range(n)]


def launch(p, autoplay):
    return p.chromium.launch_persistent_context(
        "",
        headless=False,
        channel="chromium",
        args=[f"--autoplay-policy={autoplay}", f"--disable-extensions-except={EXT}", f"--load-extension={EXT}"],
    )


def main():
    front = [True, True, False, False, False, False]
    centre = [False, False, True, False, False, False]
    cases = [
        ("stereo is upmixed", "stereo", {}, [True] * 6),
        # a same-origin URL that redirects elsewhere must keep playing, not go silent
        ("redirect stays audible", "redirect", {}, front),
        ("real 5.1 is untouched", "surround", {}, centre),
        ("switched off", "stereo", {"enabled": False}, front),
        ("off for this site", "stereo", {"off": ["127.0.0.1"]}, front),
        (
            "rear slider at zero",
            "stereo",
            {"surround": 0},
            [True, True, True, True, False, False],
        ),
    ]
    audio = pa.PyAudio()
    device = audio.get_default_wasapi_loopback()
    if device["maxInputChannels"] < 6:
        sys.exit("The default output must be set to 5.1.")
    failed = 0
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        folder = pathlib.Path(tmp)
        write(folder, "stereo", [tone(440) + tone(60), tone(660) + tone(60)])
        write(folder, "surround", [SILENT, SILENT, tone(440), SILENT, SILENT, SILENT])
        (folder / "redirect.html").write_text('<audio src="away/stereo.wav" autoplay loop></audio>')
        server, other = (
            http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=tmp))
            for _ in range(2)
        )
        Quiet.other = f"http://127.0.0.1:{other.server_port}"
        for s in (server, other):
            threading.Thread(target=s.serve_forever, daemon=True).start()
        context = launch(p, "no-user-gesture-required")
        options = context.new_page()
        options.goto(f"chrome-extension://{EXT_ID}/popup.html")
        page = context.new_page()
        for label, name, settings, expected in cases:
            options.evaluate(
                "async (s) => { await chrome.storage.sync.clear(); await chrome.storage.sync.set(s) }",
                settings,
            )
            page.goto(f"http://127.0.0.1:{server.server_port}/{name}.html")
            time.sleep(2)
            got = audible(audio, device)
            failed += got != expected
            print(
                "PASS" if got == expected else "FAIL",
                f"{label:24}",
                "".join("#" if on else "." for on in got),
            )
        options.evaluate("chrome.storage.sync.clear()")
        page.goto(f"chrome-extension://{EXT_ID}/test.html")
        for channel in range(6):
            page.click(f"[data-channel='{channel}']")
            got = audible(audio, device, seconds=3)
            # the sub is announced on the front speakers, then hums on its own channel
            expected = [i == channel or (channel == 3 and i < 2) for i in range(6)]
            failed += got != expected
            print(
                "PASS" if got == expected else "FAIL",
                f"speaker test {channel}".ljust(24),
                "".join("#" if on else "." for on in got),
            )
            time.sleep(0.5)
        context.close()
        # Chrome as installed: audio may start only after a gesture. A muted video plays on its own, the click unmutes.
        context = launch(p, "document-user-activation-required")
        page = context.new_page()
        warnings = []
        page.on("console", lambda m: warnings.append(m.text) if "AudioContext" in m.text else None)
        (folder / "click.html").write_text(
            '<video src="stereo.wav" autoplay loop muted></video>'
            '<button onclick="document.querySelector(\'video\').muted = false">unmute</button>'
        )
        page.goto(f"http://127.0.0.1:{server.server_port}/click.html")
        time.sleep(2)
        page.click("button")
        time.sleep(2)
        got = audible(audio, device)
        ok = got == [True] * 6 and not warnings
        failed += not ok
        print(
            "PASS" if ok else "FAIL",
            "first click, no warning".ljust(24),
            "".join("#" if on else "." for on in got),
            f"warnings={len(warnings)}",
        )
        context.close()
        server.shutdown()
        other.shutdown()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
