# Contributing

Bug reports are most useful with: the site, your Chrome version, your operating system, the audio output
(HDMI, optical, analogue) and what the speaker test shows.

For code:

1. Keep it small: no build step, no dependencies, no new permission without a reason.
2. `node --test tests/*.test.mjs` must pass. Audio changes also need the output of `tests/measure.py`.
3. New interface text goes into both `_locales/en` and `_locales/de`.
