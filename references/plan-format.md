# Edit plan format (input to render_edit.py)

All paths are relative to the plan file's folder (absolute also fine).

```json
{
  "aspect": "9:16",                  // 9:16 (default) | 16:9 | 1:1 | 4:5
  "fps": 30,
  "mb_per_30s": 28,                  // file-size budget: MB per 30 s (two-pass encode)
  "audio": "../song.mp4",            // any file ffmpeg can read
  "start": 81.41,                    // song second where the edit begins (put it on a beat)
  "duration": 33.6,                  // <= 60 for Shorts
  "words": "../song_words.json",     // align_lyrics.py output (optional)
  "out": "../final.mp4",
  "style": {
    "grade": {"contrast": 1.08, "s_curve": 0.3, "keep_hue": 8, "keep_width": 38,
              "rest_sat": 0.32, "keep_sat": 1.08, "saturation": 1.0,
              "shadows": [-0.005, 0.008, 0.018], "highlights": [0.02, 0.008, -0.012],
              "black": 0.025, "halation": 0.3, "halation_tint": [1.0, 0.45, 0.35]},
    "grain": 0.032, "vignette": 0.22, "push": 0.04,
    "type": {"font": "/abs/fonts/Archivo%5Bwdth,wght%5D.ttf", "axes": [800, 62],
             "size": 172, "upper": true, "mode": "word",          // "word" | "line" | "apple"
             "y": 0.63, "tracking": 1, "color": [238, 234, 228],
             "accent": [198, 28, 46], "accent_words": ["dangerous"],
             "hold": 0.3, "fade_in": 0.0, "rise": 0, "max_width": 0.82,
             "leading": 1.05, "line_scale": 1.0, "shadow": true, "skip_parens": true,
             "scrim": 0.0}            // soft dark band behind captions, 0..0.6
  },
  "hits": [ {"t": 7.91, "fx": ["shake", "split"], "amt": 1.0},
            {"t": 26.04, "fx": ["punch"], "amt": 0.8} ],
  "shots": [
    {"at": 0.00, "clip": "../clips/a.mp4", "in": 0.0, "x": 0.36, "y": 0.5, "zoom": 1.0,
     "tr": "dip", "speed": 1.0, "push": 0.05},
    {"at": 6.91, "clip": "../clips/b.mp4", "speed": [[0, 0.8], [0.7, 0.35], [1, 0.35]]},
    {"at": 7.91, "clip": "../clips/c.mp4", "tr": "flash"},
    {"at": 14.63, "clip": "../clips/d.mp4", "tr": "whip", "dir": -1}
  ]
}
```

Shot fields
- `at` – edit-timeline second the shot starts (beat or word time from `beats.py`); a shot ends
  where the next begins.
- `clip`, `in` – source file and in-point (seconds into the clip).
- `mode: "apple"` (Apple Music-style lyrics) extra fields: `x` (left margin, 0.075), `before`/`after`
  (context lines, 1/1), `dim` (0.3), `line_gap` (0.42), `scroll` (s, 0.45), `wipe_soft` (px, 9),
  `defocus` (px, 2.2), `lead` (s the first line shows early, 0.5), `top`/`bottom` safe zone (0.14/0.78).
- Ad-libs in brackets, e.g. `(she was lovin' me)`, are hidden as a whole group
  (`type.skip_parens`, default true).
- `x`, `y` – centre of the output-aspect crop window in the source (0..1). Put faces/eyes
  inside it: look at the contact sheet. `zoom` > 1 crops tighter.
- `tr` – how this shot *enters*: cut (default), flash, whip (+`dir` ±1), zoom, blur, dip.
- `speed` – constant or graph `[[u, speed], ...]`; < 0.85 => optical-flow interpolation.
- `push` – slow scale drift over the shot (negative = pull out). `drift` – slow horizontal pan.
- `interp` – force interpolation on/off.

Times in `hits` are edit-timeline seconds. Clips must be long enough for `len × speed` (+ the
in-point); if not, the last drawing is held.

Render cost: ~0.5-0.7 s per frame on CPU (a 33 s edit ≈ 10 min). Run in the background and
review stills while it runs.
