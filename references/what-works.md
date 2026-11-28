# What top edits do (and what the platforms reward)

Distilled from the patterns shared by the most-watched edits, AMVs and velocity edits on YouTube
Shorts, TikTok and Reels, and from long-running AMV contest culture. This is accumulated craft
knowledge, not measured analytics - treat it as strong defaults, and let the user's taste win.

## Contents
1. Retention mechanics (hook, length, loop)
2. Safe zones
3. Edit styles that travel, and what defines each
4. Audio choices
5. What separates the top 1% from the rest
6. Packaging: title, caption, credits

---

## 1. Retention mechanics
- **The first second decides the scroll.** Open on the strongest image you have, or on movement,
  never on a slow establishing shot, a black frame or a logo. A dip-in may last at most 3 frames.
  If the song's best moment is the drop, consider starting the window just before it, or
  opening on the hook line.
- **Length:** edits that perform well on Shorts/Reels/TikTok are usually 10-35 s. Long enough
  for one setup -> payoff arc, short enough to rewatch. Over 45 s needs a second turn or it sags.
- **Loop:** a Short that loops cleanly gets watched twice. End on an image or motion that flows
  into the first frame (same character, matching direction, or the same shot), and pick a window
  whose last beat leads back into its first. Avoid a long fade to black at the end of Shorts -
  hard-cut or a 2-frame dip on the final beat instead.
- **Rewatch triggers:** a moment so precisely synced (a cut on a syllable, a hit on a snare, an
  eye opening on the drop) that viewers replay it to see it again. Plan at least one.

## 2. Safe zones (9:16, 1080×1920)
Platform UI covers parts of the frame. Keep captions and key subjects inside:
- top ~10% (220 px): status bar / search / channel header - avoid text there.
- bottom ~22% (≈420 px from the bottom, so below y≈0.78 of the height): title, channel name,
  music ticker - **never put captions there**; keep caption `y` between ~0.18 and ~0.70.
- right ~13% (≈140 px): like/comment/share/remix buttons - keep `max_width` ≤ 0.78 when
  captions sit low or to the right, and keep faces left of it.
For 16:9 YouTube there are no overlays during playback, but keep text out of the bottom 10%
where the progress bar and subtitles appear.

## 3. Edit styles that travel
- **Lyric / story edit** (this skill's default): shots mean the words; captions word-synced;
  emotional grade. Wins on sync precision and story choice.
- **Velocity edit:** speed ramps on every shot - fast in, hang on the frame, fast out - synced to
  hi-hats/snares; heavy use of `speed` graphs like `[[0,2.2],[0.35,0.25],[0.7,0.25],[1,2.0]]`,
  shake on snares, whip/zoom transitions every 1-2 beats. Usually no captions, or one title word.
- **Flow edit:** continuous motion carried across cuts - match direction of movement from shot
  to shot (left-moving into left-moving), whip and zoom transitions that continue the motion,
  fewer flashes. Feels like one camera move.
- **Twixtor/"smooth" edit:** long slow-motion holds on faces, hair, particles, eyes, interpolated
  to buttery 30/60 fps, on slowed or atmospheric songs. Few cuts, subtle zoom drift, halation.
- **Character / "badass" edit:** one character, intro on a face reveal, power-up on the drop,
  hard cuts + shake, minimal text (name card at the start).
- **Montage / highlight (sports, gaming, travel):** energy curve from the song, best moment on
  the drop, match cuts on motion (ball, swing, jump), speed ramps on impacts, freeze-frame + flash
  on the single best play.
- **Trailer:** text cards between shots on beats, dip to black between acts, rising tempo,
  one huge hit, title card on the last downbeat.

## 4. Audio choices
- Pick the part of the song people already know (hook/chorus/drop) or a dramatic build into it.
- Edit-community "edit audios" (sped-up, slowed + reverb, bass-boosted mixes) are popular, but
  the user's own track wins; never alter a song's pitch/speed unless asked.
- Silence is a tool: a 1-2 beat dropout or breath before the drop, with a held or slowed shot,
  makes the drop hit twice as hard.
- Keep loudness around -14 LUFS (what the renderer targets) - louder gets turned down anyway.

## 5. What separates the top 1%
- **Clip selection.** Top editors spend most of their time finding the exact 0.5-2 s moments:
  eyes opening, a head turn, a blade catching light, a character's first smile. The best shot
  for a beat is usually a reaction, not the action itself.
- **Sync on the micro level.** Cut on the consonant, not "around" the beat; land shakes on the
  snare transient; make a character's movement (a punch, a turn) hit the beat inside the shot,
  by choosing the `in` point so the motion lands where the beat is.
- **Restraint.** One signature effect used with intent beats ten effects used everywhere.
  Most cuts are plain. Colour is unified. Text is sparse and precise.
- **Contrast in pacing.** Slow, quiet sections make fast sections feel fast. Never run at one
  speed the whole edit.
- **Consistency of world.** One show/film/source per short edit (or a clearly intentional
  pairing), one grade, one font - it reads as a piece, not a compilation.
- **Clean source.** No burned-in subtitles, watermarks, credits or letterbox bars; the crop
  keeps faces whole; no frames from the wrong character.

## 6. Packaging (tell the user)
- Title: the song + the source + a hook, e.g. "Dangerous × Reze - she was the bomb all along".
- Hashtags for the community: #edit #amv #anime (or the sport/game), the show and song names.
- Credits in the description: footage source (e.g. "clips: animeclips.online"), song/artist.
- Expect Content ID on commercial songs; explain the consequence plainly.
