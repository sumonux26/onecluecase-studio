# One Clue Case studio

Makes the **One Clue Case** Shorts: real heists, frauds and hacks that fell apart because of one tiny mistake, told as a vertical 2D cartoon with a calm British narrator.

- `studio/writer.py` – Gemini (free tier) checks the facts of a case from `topics.json` and writes 8 narration lines on 8 fixed beats (hook, setup, target, crime, slip, found, caught, question).
- `studio/case.py`, `objects.py`, `toon.py`, `fx.py`, `sound.py` – draw the cartoon, time every action to the spoken word, and mix voice, music and effects.
- `studio/thumb.py` – the thumbnail (2-word white/red headline, shocked villain, detective holding the clue).
- `studio/run.py` – the loop: make → owner approves in Telegram → post at the next slot (`config.json`) on YouTube and Facebook.
- Runs on GitHub Actions (`.github/workflows/onecluecase.yml`); state is kept in `state/state.json`.

Secrets: `GEMINI_API_KEY`, `TG_TOKEN`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, `FB_PAGE_ID`, `FB_PAGE_TOKEN`.
