# Craft reference: how a premium edit is built

Examples below come from anime music edits, but the rules hold for any footage: film,
gameplay, sports, travel or the user's own clips.

The bar: it should look like a passionate human editor cut it, not like a template or an AI.
Every choice below exists because the cheap alternative is instantly recognisable.

## Contents
1. Story first: matching shots to lyrics
2. Cutting: where cuts go
3. Transitions vocabulary (and what to never use)
4. Retiming (Twixtor-style)
5. Hits: shake, punch, split, invert
6. Grade recipes
7. Typography recipes
8. Pacing shape of a 30s short

---

## 1. Story first
- Pick the footage by **theme**, not by popularity: what the song is *about* should be what the
  scenes are about. For montages without a narrative (travel, sports, gameplay), let the song's
  energy curve drive it: establishing/wide in the intro, motion and detail in the build, peak
  action on the drop, a quiet resolving image at the end. ("Dangerous" = a seductive girl who is a threat -> Chainsaw Man: Reze. "Billie Jean" = a
  mysterious girl, a mother's warning -> Cyberpunk: Edgerunners, Lucy + Gloria.
  "Smooth Criminal" = a fight / "Annie are you OK" -> a climactic battle.)
- Pick the song **window** where the lyrics tell a mini-story with a turn (verse -> chorus drop).
- Write the lyric lines of the window down, then assign each line a shot that *literally or
  emotionally* answers it: "mother always told me" = the mother; "she left me standing alone" =
  the boy waiting with flowers in an empty cafe; "dangerous" = the moment the threat is revealed.
- Calm/sweet shots for the setup, the reveal on the turn, the payoff on the drop, a quiet image
  to end on. Never fill time with random action.
- Check every clip on a contact sheet before using it - wrong character, burned-in credits or
  subtitles, and letterbox/pillarbox bars all need to be caught by looking.

## 2. Cutting
- Most cuts are **hard cuts on a beat**. A cut on the beat is felt; anything else feels sloppy.
- Cut on a **sung word** when the word carries meaning ("bad", "dangerous", "Billie") - a cut on
  the consonant of the key word beats the nearest grid beat.
- Verse: a shot per 2-4 beats. Chorus/drop: 1-2 beats. Final shot: hold long, let it breathe.
- Hold a shot through a line when the face *is* the line (a close-up of eyes for the hook).

## 3. Transitions vocabulary
Use sparingly; roughly 70% hard cuts. Each is in `render_edit.py`:

| tr      | Use it for                                   | Feel |
|---------|----------------------------------------------|------|
| (cut)   | default                                      | clean, confident |
| `flash` | the hook / drop / reveal word (2-3 per edit) | exposure blow-out, decays ~4 frames |
| `whip`  | motion between places, energy lift (`dir` ±1)| real directional blur, 4+4 frames |
| `zoom`  | pushing *into* intensity mid-drop            | punch-in + radial blur, land at 1.3x |
| `blur`  | time/place shift, memory, emotion            | lens-defocus dissolve, 6 frames |
| `dip`   | open / close of the edit, section breaks     | 3 frames to black |

Never use generic xfade presets (pixelize, circleopen, radial wipes, squeeze, slide, "fadewhite"
crossfades), star wipes, glitch-pack overlays, light-leak overlays or emoji. They are the
signature of template edits.

## 4. Retiming (Twixtor-style)
- Anime/animation is drawn on 2s/3s: duplicate frames are dropped before interpolating, otherwise
  flow interpolation stutters. The engine does this automatically (harmless on live action).
- `speed` can be a constant (`0.5`) or a graph `[[u, speed], ...]` over normalised shot time.
  Classic velocity ramp into a hit: `[[0,0.8],[0.7,0.35],[1,0.35]]` (slow into the cut);
  explosion: `[[0,0.3],[0.55,0.3],[1,1.3]]` (hang, then rip).
- Slow-mo below ~0.85 interpolates; above that, frames/drawings are held (true source timing).
- Slow-mo belongs on faces, eyes, embers, debris - not on talking mouths.

## 5. Hits (`plan.hits`)
- `shake` on the 2-4 biggest moments only (drop, reveal). Smoothed noise + rotation + motion blur.
- `punch` (small zoom pulse) on downbeats inside the chorus, amt 0.4-0.8. Not in the verse.
- `split` chromatic split for 3 frames, only with shake on the reveal.
- `invert` single negative frame: at most once per edit.
- `flash` as a hit = exposure kick without changing shot.

## 6. Grade recipes (`style.grade`)
Build from the footage's own palette; never add neon or a colour that isn't in the scene.
- **Selective colour** (one hue carries the story, everything else falls to near-monochrome):
  `keep_hue` (deg: red≈0-8, orange≈30, cyan≈185), `keep_width` 25-40, `rest_sat` 0.2-0.35.
  Dangerous used `keep_hue 8, keep_width 38, rest_sat 0.32` so Reze's sweet scenes read as cold
  memory and red/fire carry the danger.
- **Restrained noir** for already-saturated shows (Edgerunners): `saturation 0.72`, cool shadows
  `[-0.012,0.006,0.02]`, warm highlights `[0.022,0.012,-0.006]`, black lift 0.03, halation 0.22.
- **Neutral filmic**: contrast 1.05-1.1, s_curve 0.25-0.3, saturation 0.9, black 0.02.
- halation 0.2-0.3 (highlights only, tinted). grain 0.03. vignette 0.18-0.22. Push (slow
  camera drift) 0.03-0.06 so no frame is ever static.

## 7. Typography recipes (`style.type`)
One typeface per edit, chosen for the song. Fonts come from `setup.sh` (OFL, Google Fonts).
- **Aggressive / one-word punches** (Dangerous): Archivo `axes [800, 62]` (= weight 800, width 62
  condensed; axes order is [Weight, Width]), uppercase, size ~170, `mode word`, y 0.6-0.65,
  off-white `[238,234,228]`, one `accent` sampled from the footage for the title word only.
  The engine drops the accent automatically when the plate behind the word is the same hue.
- **Smooth / narrative** (Billie Jean): Instrument Serif Italic, sentence case, size ~100,
  `mode line` (the line builds word by word as sung), y ~0.68 (stay above the Shorts UI -
  see what-works.md §2), fade_in 0.08, rise 10, `scrim` 0.35 for legibility on bright plates.
- **Apple Music style** (`mode apple`): left-aligned stack, the sung line bright and filling word by
  word with a soft wipe, one dim/defocused line before and after, smooth scroll-up on each new
  line. Inter Tight `axes [760]`, sentence case, size ~86, tracking -1.5, y ~0.6, x 0.075,
  max_width 0.8, dim 0.3, scrim 0.3. Best when the words carry the story (Chicago × Perfect Blue).
- **Clean modern** (fight edits): Inter Tight `axes [650]`, uppercase, size ~120, tracking 2-4.
- Never: glow, neon outline, gradient fill, stroke outlines, bouncing scale pops, emoji,
  Bebas/Montserrat/Impact. A soft low-opacity drop shadow is the only effect.
- `(ad-libs)` and quote marks from the lrc are stripped automatically.

## 8. Pacing shape (30-35 s short; scale sections for longer edits)
0-1 s: hook - open on the strongest image or on motion (dip in ≤ 3 frames).
Verse: 2-4 beat shots, cool and quiet, captions carry the story.
Pre-drop: one held/slowed shot, tension (a breath before the hook).
Drop: flash on the hook word, 1-2 beat cuts, punches on downbeats, shake on the biggest hit.
Last 2-3 s: a single slow, quiet shot as the line resolves; for Shorts make it flow back into
the first frame (loop) rather than a long fade.
