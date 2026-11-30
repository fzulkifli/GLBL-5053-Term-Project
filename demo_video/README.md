# Demo video (Remotion)

> **Provenance:** AI-generated (Claude Code, Claude Opus 5.5), 2026-11-28, at the user's request. Scaffolded with `create-video` (Remotion 4.0.547), then rewritten. Derives from real screenshots of the running app (`app.py` at commit `f4fedb7`).

Two versions (1920x1080, 30 fps):
- **`BtoDemo` (main, one take):** `agent_generated/outputs/bto_demo_video_onetake.mp4`, 164 s. A single continuous recording of the app with a visible mouse cursor, between a title card and a closing card.
- **`BtoDemoStills`:** the first version, 96 s, built from still screenshots. Its MP4 was moved to the Trash on 2026-11-30 (superseded); re-render with the command below if needed.

## One-take recording
`capture/record_take.py` drives the live app in a visible Chrome window (headless Chrome drops the 2x pixel density). It uses eased mouse moves, real clicks and wheel scrolls, and an injected cursor with click ripples, and saves every painted frame through Chrome's screencast. It also writes the caption times and camera targets. The frames are joined into `public/take.mp4` with ffmpeg's concat demuxer (constant 30 fps), and the timings are copied to `src/take.json`. Leave the Chrome window alone while it records (about 3 minutes). One caption was re-timed by hand after checking the frames: the P2 result now appears at 125.0 s, when it shows on screen.

## How it is made
1. **Screenshots.** Start the app with `.venv/bin/streamlit run app.py --server.port 8620 --server.headless true`. Then run `capture/capture.py` with Playwright, using the system Chrome from a separate venv (`pip install playwright`):
   `python capture/capture.py public/shots`
   This drives the app through P1 at its defaults, the AI explanation (cached), More/FAQ, the three tabs, P1 with the 80-year lease must-have, and P2. It writes `s01` to `s16` and `boxes.json`, the element positions used for zooms and highlights.
2. **Video.** `src/Composition.tsx` holds the scene list: the screenshot, camera target, highlight and caption for each scene. Caption figures are copied from the screenshots; never type in numbers the app did not show. `src/Shot.tsx` draws the browser frame, camera and caption. `src/Cards.tsx` holds the title and closing cards. Colours and fonts match `.streamlit/config.toml`.

## Commands (run in this folder)
- Install: `npm i`
- Preview and edit: `npx remotion studio`
- Render (one take): `npx remotion render BtoDemo ../agent_generated/outputs/bto_demo_video_onetake.mp4 --codec=h264 --crf=18`
- Render (stills, optional): `npx remotion render BtoDemoStills ../agent_generated/outputs/bto_demo_video.mp4 --codec=h264 --crf=18`

If the app's output changes, recapture the screenshots and check every caption against them before re-rendering.

`node_modules/` and `out/` are gitignored. Remotion is free for individuals and teams of up to three.
