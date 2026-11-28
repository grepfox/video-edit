# Footage, songs and lyrics

## Footage sources
- **The user's own files** first (phone clips, recordings, gameplay captures, downloads they
  provide). Read nothing you were not given; keep one folder per edit (`clips_<name>/`).
- **animeclips.online** - free library of pre-cut anime clips for editors (H.264 mp4,
  1920×1080 or 1920×800/802 cinemascope, 23.976 fps). Their terms forbid scraping,
  mass-downloading and downloader tools; the FAQ says no permission is needed to use clips in
  content and credit is appreciated. So browse and download **a handful of chosen clips** through
  their own UI only - never script bulk pulls or hit media URLs directly - and tell the user to
  credit "clips: animeclips.online".
  - `/clips/` lists every title as `a.cm-tile` links
    (`[...document.querySelectorAll('a.cm-tile')].map(a=>a.querySelector('img')?.alt+'='+a.href)`).
  - A title opens a folder gallery. Movies are split into folders often **named by scene**
    ("9 - Reze becomes the Bomb Devil") - use the names to find story beats. TV shows are split
    by episode with no names.
  - The gallery remembers the last folder; "Previous folder" (top-left) goes up; the refresh
    icon (top-right of the breadcrumb bar) fixes a stale listing.
  - Thumbnails lazy-load: send mouse-wheel scrolls and wait. The site gets very slow while a
    render is hogging the CPU - collect footage before rendering.
  - Download: click a thumbnail -> lightbox; **right-click the video -> "Download clip"**; the
    lightbox's arrows step through the folder; Escape closes it. Point
    `Browser.setDownloadBehavior` at the edit's clip folder first.
  - At a 1400×1000 viewport (×1.4 vs a 1000-px screenshot): grid columns x≈97,257,418,578,739,899,
    rows 125 px apart; lightbox video centre ≈(500,330); "Download clip" ≈ +55,+15 from the
    right-click; next arrow ≈(531,487). Re-check with a screenshot - layouts shift.
- **Other footage** (film, game, sports, stock): use what the user has rights to or supplies;
  for free stock prefer sources with clear licences (e.g. Pexels/Pixabay). Don't rip from
  streaming services.

## Songs
- Use the audio file the user supplies. Music-video versions often have long intros or a
  different cut - never assume album timings; `align_lyrics.py` finds the offset.
- Synced lyrics: `https://lrclib.net/api/search?artist_name=..&track_name=..` (generic
  User-Agent). Pick the entry whose `duration` matches the file.
- Don't paste full lyrics into chat - they only go into the words JSON and the burned captions.
- Tell the user a commercial song will likely get a Content ID claim (revenue to the label,
  maybe muted/blocked in some regions); on Reels/TikTok, picking the track from the in-app
  library avoids most of that.
