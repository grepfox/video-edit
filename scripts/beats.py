#!/usr/bin/env python3
"""
beats.py - tempo, beat grid and strong hits for a window of a song (numpy only).

  beats.py AUDIO START DUR [--words aligned_words.json]

Prints beat times and hit times both in song seconds and relative to START
(relative = edit timeline, what the plan's "at" values use). With --words it also
prints every lyric word in the window on the same relative clock, so shots can be
planned against beats AND words in one view.
"""
import json, subprocess, sys
import numpy as np


def detect(audio, start, dur, sr=22050, hop=512):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", audio,
                          "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
    y = np.frombuffer(raw, np.float32)
    n_fft = 2048
    frames = 1 + (len(y) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(frames)[:, None]
    spec = np.abs(np.fft.rfft(y[idx] * np.hanning(n_fft), axis=1))
    flux = np.maximum(0, np.diff(np.log1p(100 * spec), axis=0)).sum(1)
    flux = np.concatenate([[0], flux])
    flux -= np.convolve(flux, np.ones(16) / 16, mode="same")
    env = np.maximum(flux, 0)
    env /= env.max() + 1e-9
    fe = sr / hop
    ac = np.correlate(env, env, mode="full")[len(env) - 1:]
    lags = np.arange(len(ac))
    bpm = 60 * fe / np.maximum(lags, 1)
    ok = (bpm >= 70) & (bpm <= 180)
    wgt = np.exp(-0.5 * (np.log2(bpm / 110) / 0.9) ** 2)
    period = lags[ok][np.argmax((ac * wgt)[ok])] / fe

    def score(per, off):
        fr = (np.arange(off, dur, per) * fe).astype(int)
        fr = fr[fr < len(env) - 1]
        return np.maximum(env[fr], env[fr + 1]).sum() / max(len(fr), 1)

    best = max(((score(p, o), p, o) for p in np.linspace(period * .96, period * 1.04, 81)
                for o in np.linspace(0, p, 48, endpoint=False)))
    _, period, off = best
    beats = np.arange(off, dur, period)
    peaks = [i for i in range(1, len(env) - 1) if env[i] > env[i - 1] and env[i] >= env[i + 1]]
    thr = np.percentile(env[peaks], 90) if peaks else 1
    hits = [i / fe for i in peaks if env[i] >= thr]
    hits = [h for k, h in enumerate(hits) if k == 0 or h - hits[k - 1] > 0.35]
    return 60 / period, beats.tolist(), hits


def main():
    audio, start, dur = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    tempo, beats, hits = detect(audio, start, dur)
    print(f"tempo {tempo:.2f} BPM  (beat = {60 / tempo:.3f}s)")
    print("beats rel:", " ".join(f"{b:.2f}" for b in beats))
    print("hits  rel:", " ".join(f"{h:.2f}" for h in hits))
    if "--words" in sys.argv:
        W = json.load(open(sys.argv[sys.argv.index("--words") + 1]))
        print("words rel:", " ".join(f'{w["w"]}@{w["t0"] - start:.2f}{"?" if w.get("guess") else ""}'
                                     for w in W if start <= w["t0"] < start + dur))
        print("('?' = interpolated, not heard in the audio - verify before cutting on it)")


if __name__ == "__main__":
    main()
