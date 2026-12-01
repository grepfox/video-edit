---
name: video-edit
description: Edit videos like a high-end human editor - music edits, AMVs, lyric videos, velocity/montage edits, trailers, travel or sports highlight reels, gameplay montages - for YouTube Shorts, Reels, TikTok or widescreen (9:16, 16:9, 1:1, 4:5). Cuts land on beats and sung words, lyrics are word-synced from the audio, and the craft is built in - Twixtor-style optical-flow slow-mo with speed ramps, Sapphire-style flash cuts, whip pans, zoom-throughs, blur dissolves and shake, a restrained colour grade and real typography. Use this whenever the user wants a video edited, cut to music, an edit/AMV/short/reel made from clips (anime, film, game, their own footage), captions or lyrics synced to a song, or mentions Premiere/After Effects/CapCut-style edits, Twixtor or Sapphire - even if they only say "edit me a video with this song".
---

# Video edit

You are the editor. The scripts do frame-accurate craft; **you** do the part that makes an edit
feel passionate instead of machine-made: deciding what every shot means against the music,
the words and the story.

Read before planning:
- `references/craft.md` - story, cutting, transitions, retiming, grade and type recipes, and the
  list of things that make an edit look like a template or AI slop.
- `references/plan-format.md` - the edit-plan JSON the renderer takes.
- `references/what-works.md` - what top-performing edits do: the hook in the first second,
  length, loops, **platform safe zones for captions**, edit styles (lyric, velocity, flow,
  Twixtor, montage, trailer) and how the best editors pick and sync shots. Read it when choosing
  the style and before placing captions.
- `references/footage.md` - getting footage (user files, animeclips.online, others), songs and
  synced lyrics, and rights caveats to tell the user.

## What good looks like
- Shots answer the music: the image on screen is *about* the line being sung or the beat landing.
- Cuts land on beats or on the key sung word; ~70% hard cuts; 2-3 flash cuts max.
- Lyrics/captions appear exactly when sung (word-level timing from the audio, never spread evenly).
- One typeface, off-white, soft shadow, at most one accent colour taken from the footage.
- A grade built from the footage's own palette - no added neon, glow captions or preset wipes.
- Each edit gets its own look (font, caption mode, grade) - never one template for everything.

## Workflow

**0. Setup (once per work folder).** `bash scripts/setup.sh <workdir>` prints `PY=` (a venv
with faster-whisper, OpenCV, Pillow) and `FONTS=`. Use that python for every script.
`ffmpeg`/`ffprobe` must be installed.

**1. Concept.** Pin down: song (or soundtrack), footage, platform -> aspect (Shorts/Reels/TikTok
9:16, YouTube 16:9, feed 1:1 or 4:5), length (Shorts <= 60 s). Choose the song window that has a
turn (verse -> chorus/drop) and footage whose story matches it (craft.md §1). If the user leaves
choices open, propose the strongest pairing with one line of reasoning and go.

**2. Words -> per-word timing** (skip for instrumentals; for spoken/voice-over use the
transcription directly as the words file after renaming `s,e,w` -> `t0,t1,w` and adding `line`)
```bash
$PY scripts/transcribe_words.py song.mp4 words.json                 # whole file, small.en
curl -s -A "edit/1.0" "https://lrclib.net/api/search?artist_name=A&track_name=T" > lrc.json
#   save the entry whose duration matches the file: its syncedLyrics -> song.lrc
$PY scripts/align_lyrics.py song.lrc words.json song_words.json      # finds the offset itself
```
Print the aligned lines (group by `line`) to see the structure. Words flagged `guess` were
interpolated. For the chosen window re-run with `--start S --dur D --model medium.en`,
`--merge` it in, re-align. If a chorus is still misheard (dense mixes are), the syllable onsets
in the raw timings are usually right even when the text is wrong - patch the real words onto
them in `song_words.json`. Sync is the point; check it.

**3. Beats on the edit clock.** `$PY scripts/beats.py song.mp4 START DUR --words song_words.json`
prints tempo, beats, hits and words relative to START. Start on a beat ~0.5-1.5 s before the
first word that matters.

**4. Footage.** Collect candidates in one folder per edit (footage.md), then
`bash scripts/contact_sheet.sh clips_x/ sheet.png` and **look at it**: who/what is in each clip,
where the subject sits for the crop (`x`/`y`), bars, burned-in text, duplicates.

**5. Shot plan.** Write `plans/<name>.json`. Walk the window phrase by phrase / bar by bar: pick
the shot that answers it, put the cut on a beat or the key word, choose `tr`, slow-mo `speed`
ramps, crop `x`; add `hits` for the drop. A one-line reason per shot keeps it honest.

**6. Render.** `$PY scripts/render_edit.py plans/<name>.json [--workers N]` - renders in parallel
(default: half the CPU cores, max 8), ~4 min for a 30 s edit on 16 cores; run it in the background
and plan the next thing meanwhile. `--workers 1` shows a worker's traceback if one fails.

**7. Review before showing.** Grab stills at every cut and key word and read the image:
```bash
ffmpeg -v error -i out.mp4 -vf "select='eq(n,57)+eq(n,105)+...',scale=216:-2,tile=8x3" -frames:v 1 review.png
```
Check: the first second hooks, right caption on the right shot, captions inside the platform
safe zone, accent readable, crop keeps faces/subjects, no bars, nothing looks like a preset,
and (for Shorts) the ending flows back into the start. Fix the plan and re-render when something is off.

**8. Deliver.** Path, a short shot-to-music summary, the craft choices (grade, font,
transitions), and honest caveats (rights/Content ID, credits the source asks for, anything you
could not verify by ear). Offer to open it (`vlc <file>` / `xdg-open`).

## Notes
- Output size is budgeted: the renderer writes a near-lossless master, then a two-pass H.264
  encode at `mb_per_30s` (plan field, default 28 -> a 30 s edit lands under 30 MB; AAC 192 k,
  -14 LUFS, faststart). Grain and flash frames eat bits, so two-pass beats a CRF cap here.
  Shrink an existing file: `$PY scripts/render_edit.py --shrink in.mp4 out.mp4 [mb_per_30s]`.
- Wide sources (2.39:1 films) keep ~23 % of their width in a 9:16 crop - favour close-ups and
  single-subject shots and set `x` per shot. Vertical phone footage fits 9:16 natively.
- Respect remembered user preferences about captions, colours or pacing over the defaults here.
