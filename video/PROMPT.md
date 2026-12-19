# Prompt for Claude Code / Codex: build the Raahat demo video in code

Paste everything below the line into Claude Code or Codex, run from the repo root on your Mac
(the map tiles load there). Have the app running first: `npm run build --prefix web && .venv/bin/python local.py`
(or set BASE_URL to the live CloudFront link once deployed; prefer the live link for the final cut).

---

Build the Raahat hackathon demo video in code. Output: `video/out/raahat-demo.mp4`, 1920×1080, 30 fps, H.264 + AAC, **under 2:55**.

## Inputs (already in this repo; read them first)
- `video/voiceover.m4a`: final voice-over, cleaned and normalised to −16 LUFS, 2:47 long. This is the master timeline.
- `docs/shot-list.md`: 32 clips with start time, the voice-over line each plays under, what to show, and duration. Follow it exactly.
- `docs/voiceover-v4-short.md`: the voice-over text (use it for burned-in captions).
- `docs/architecture-live.png`, `docs/architecture.png`, `web/src/app/icon.svg`: stills for clips 24, 28 and the end card.
- `template.yaml`: shown for clip 28 if not using the diagram.

## Tools (use what's in the repo; install nothing heavy)
- Python Playwright (in `requirements-dev.txt`; run `.venv/bin/playwright install chromium` if needed) to **record browser clips** with `record_video_dir`, viewport **1600×900**, `device_scale_factor=1`. Upscale to 1920×1080 in ffmpeg.
- **ffmpeg** to cut, scale, make title cards (`drawtext`, system font or Inter), burn captions and mix audio.
- No Remotion, no paid services.

## Steps
1. **Script the browser clips** in `video/record.py`, one function per clip in `docs/shot-list.md` (2–23, 29, 30). `BASE_URL` comes from an env var (default `http://127.0.0.1:8080`). For each clip:
   - Open a **fresh browser context** (so seed 7 starts at 01:40), go to the page, wait for the map to finish loading (no "Loading Delhi map…"), then perform the actions in the shot list with human-like pacing (`page.mouse.move` with steps, small waits). Record 2 s of padding before and after.
   - Clip 9: type the Hinglish text with `page.keyboard.type(text, delay=35)`.
   - Clip 10: click **Extract fields with Bedrock** and wait for the fields to change. If it shows "AI unavailable", stop and tell me; that means Bedrock isn't connected, and the video must not claim it.
   - Clip 15: open Why panels until one shows **Split cluster** (a merged call).
   - Clip 16: hover a grey (stale) shelter marker (`.marker.site.stale`).
   - Clip 19: zoom (CSS `zoom` or a crop in ffmpeg) on the `.info` chip showing **✓ Plan audited**.
   - Clips 20–23: Manage shelter → Mark full → back to board (Why panel names a new shelter) → `/van/?id=<that van>` at 390×844 viewport → **Picked up**.
   - Clip 26: the `.info` chip must read **Road matrix**. If it says "Approx. travel", stop and tell me (Amazon Location isn't on, so that line must be cut).
   - Save each as `video/clips/NN.webm`.
2. **Title cards** with ffmpeg in `video/cards.sh`: black background, white Inter, a ticking clock `01:40:00 AM` (8 s, clip 1) and `03:59:55 → 04:00:00 AM` (5 s, clip 31). Fade text in word by word for clip 1: *Delhi. 5°C. Someone is asleep under a flyover.* End card (8 s, clip 32): the icon, **Raahat**, the live URL, the GitHub repo URL, and small text *Simulation · not an emergency service · in an emergency call 112*.
3. **AWS clips 25 and 27**: I'll record these myself (EC2 console, CloudFront console, Bedrock log line, `/health`) with QuickTime and save them as `video/clips/25.mov` and `video/clips/27.mov`. If they're missing, use a placeholder card that says "AWS CLIP 25" so I can see the gap.
4. **Assemble** in `video/build.py`:
   - Trim each clip to the duration in `docs/shot-list.md`, scale to 1920×1080 (pad if needed), 30 fps, and place it at its start time so it lines up with `video/voiceover.m4a`.
   - Speed up clip 9 (typing) and the Bedrock wait in clip 10 so they fit their slots.
   - Burn in captions from `docs/voiceover-v4-short.md`, timed to the shot list: bottom-centre, white text, semi-transparent dark box, max 2 lines.
   - Add an overlay on clips 5–7: *Calls simulated · shelters, vans and weather real*. Add overlays on clip 30: *Simulation: compares dispatch policies, not lives saved*, and on clip 2: *DUSIB occupancy report · 19 Dec 2026*.
   - Audio: `video/voiceover.m4a` at full level. Optional music bed from `video/music.mp3` if present at −24 dB, ducked under speech, **muted for the silence in clip 21**.
   - Crossfade 6 frames between clips; no flashy transitions.
5. **Verify** and print a report:
   - Duration under 2:55 (`ffprobe`). If over, shorten clips 3, 13 and 29 first; never cut clips 10, 21–22 or 25–27.
   - Loudness about −16 LUFS (`ffmpeg ebur128`).
   - Extract a frame from the middle of each clip to `video/out/frames/NN.jpg` and show me a contact sheet, so I can confirm the map loaded and nothing is blank.
6. Do not commit `video/clips/` or `video/out/` (add them to `.gitignore`).

When done, tell me the final duration, the loudness, and any clip that failed or used a placeholder.
