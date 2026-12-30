# Only front speakers, quiet voices, silent rears: what to check

Written after setting up a 5.1 system on a freshly installed Windows 11 PC (optical output, Realtek).

## 1. Find out which speakers work

Open the extension popup and click **Speaker test**. Each speaker says its name.

| You hear | Meaning |
|---|---|
| The right name from the right place | Cabling and Windows are fine |
| A name from the wrong place | Two cables are swapped |
| Nothing from one speaker | Cable, plug or level knob of that speaker |

A center speaker plugged into the wrong socket makes voices almost vanish in 5.1 while stereo sounds normal.

## 2. Only two speakers play in the browser

Web video is mostly stereo. Either your sound driver fills the other speakers, or nobody does. That is what this
extension is for.

## 3. Windows only offers stereo

- `Win+R`, `mmsys.cpl`, your output, **Configure**, choose **5.1**.
- **Optical (S/PDIF)** carries only two uncompressed channels. 5.1 over optical needs an encoder in the sound
  driver (Dolby Digital Live or DTS Interactive). Many stock drivers ship without one. HDMI and three analogue
  jacks do not have this limit.
- Community-modified drivers can add the encoder. Some install their own root certificate: know what you are
  trusting before you install one.

## 4. 5.1 suddenly comes out of two speakers only

Turn off **Spatial sound** (Windows Sonic). It folds 5.1 down to two channels.

## 5. Voices too quiet, rears too loud

Set levels on the speaker system itself: center a little above front, rear until it sounds as loud as the front
from your seat, subwoofer last. Use the speaker test while you turn the knobs.

## 6. An effects app did nothing

Extra sound apps do not necessarily load on every driver and output. Do not trust a slider: run the speaker test
or play something and listen at the rear speaker.
