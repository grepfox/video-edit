#!/usr/bin/env python3
"""
transcribe_words.py - word-level timestamps for a song (or a window of it) with faster-whisper.

  transcribe_words.py AUDIO OUT.json [--start S --dur D] [--model small.en|medium.en]

Whole song with small.en first (fast). Lyrics over a dense mix often come back
misheard; re-run just the window you will use with medium.en and merge:
  transcribe_words.py song.mp4 win.json --start 66 --dur 40 --model medium.en
  transcribe_words.py --merge whole.json win.json merged.json
Output: [{"s": start, "e": end, "w": word, "p": prob}, ...] in song seconds.
"""
import json, subprocess, sys


def main():
    a = sys.argv[1:]
    if a and a[0] == "--merge":
        whole, win, out = a[1:4]
        A, B = json.load(open(whole)), json.load(open(win))
        lo, hi = B[0]["s"] - 0.5, B[-1]["e"] + 0.5
        m = sorted([w for w in A if w["s"] < lo] + B + [w for w in A if w["s"] > hi], key=lambda w: w["s"])
        json.dump(m, open(out, "w"))
        print(f"merged {len(m)} words -> {out}")
        return
    src, out = a[0], a[1]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    t0, dur, model = float(opt("--start", 0)), opt("--dur", None), opt("--model", "small.en")
    import numpy as np
    from faster_whisper import WhisperModel
    cmd = ["ffmpeg", "-v", "error", "-ss", str(t0)] + (["-t", str(dur)] if dur else []) + \
          ["-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    audio = np.frombuffer(subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout, np.float32)
    m = WhisperModel(model, device="cpu", compute_type="int8")
    # numpy input on purpose: some PyAV builds break faster-whisper's own file decoder
    segs, _ = m.transcribe(audio, word_timestamps=True, condition_on_previous_text=False, beam_size=5)
    words = [dict(s=t0 + x.start, e=t0 + x.end, w=x.word.strip(), p=x.probability) for s in segs for x in s.words]
    json.dump(words, open(out, "w"))
    print(f"{len(words)} words -> {out}")


if __name__ == "__main__":
    main()
