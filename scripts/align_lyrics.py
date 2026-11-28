#!/usr/bin/env python3
"""
align_lyrics.py - per-word lyric timing.

Takes the true lyric text (an .lrc from lrclib, line-timed) and a word-timed
transcription of the *actual audio file* (faster-whisper JSON: [{s,e,w,p}]),
aligns the two token sequences, and writes per-word timings that use the real
lyric spelling with the transcription's timing.

Unmatched lyric words are interpolated between their matched neighbours and
clamped inside their line, so every word gets a time.

Usage:
  align_lyrics.py song.lrc words.json out.json [--lrc-offset auto|SECONDS]
Output: [{"w": "Dangerous", "t0": 61.42, "t1": 61.98, "line": 7}, ...]
"""
import difflib, json, re, sys
import numpy as np


def norm(w):
    w = w.lower().replace("’", "'")
    w = re.sub(r"[^a-z0-9']", "", w)
    return {"ok": "okay", "'cause": "cause", "cuz": "cause"}.get(w, w)


def parse_lrc(text):
    out = []
    for raw in text.splitlines():
        st = re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\]", raw)
        body = re.sub(r"\[[^\]]*\]|<[^>]*>", "", raw).strip()
        for m, s in st:
            out.append((int(m) * 60 + float(s), body))
    out.sort()
    return out


def best_offset(lines, words, lo=-90, hi=90):
    """global shift between the lrc's timeline and this audio file."""
    lt = []
    for t, body in lines:
        toks = [norm(x) for x in body.split() if norm(x)]
        for i, tok in enumerate(toks):
            lt.append((t + 0.35 * i, tok))
    wt = [(w["s"], norm(w["w"])) for w in words]
    best = (-1, 0)
    for off in np.arange(lo, hi, 0.1):
        sc = 0
        j = 0
        for t, tok in lt:
            tt = t + off
            while j < len(wt) and wt[j][0] < tt - 1.2:
                j += 1
            k = j
            while k < len(wt) and wt[k][0] <= tt + 1.2:
                if wt[k][1] == tok:
                    sc += 1
                    break
                k += 1
        if sc > best[0]:
            best = (sc, off)
    return round(float(best[1]), 2), best[0], len(lt)


def align(lines, words, offset):
    L = []  # lyric tokens
    for li, (t, body) in enumerate(lines):
        nxt = lines[li + 1][0] if li + 1 < len(lines) else t + 5
        for raw in body.split():
            if norm(raw):
                L.append(dict(w=raw, n=norm(raw), line=li, lt0=t + offset, lt1=nxt + offset))
    W = [dict(n=norm(w["w"]), s=w["s"], e=w["e"]) for w in words if norm(w["w"])]
    sm = difflib.SequenceMatcher(a=[x["n"] for x in L], b=[x["n"] for x in W], autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            wl, ww = L[a + k], W[b + k]
            # trust the transcription only when it agrees with the line timing
            if wl["lt0"] - 2.0 <= ww["s"] <= wl["lt1"] + 2.0:
                wl["t0"], wl["t1"] = ww["s"], ww["e"]
    # interpolate the rest inside each line
    for i, x in enumerate(L):
        if "t0" in x:
            continue
        p = next((L[j] for j in range(i - 1, -1, -1) if "t0" in L[j] and L[j]["line"] == x["line"]), None)
        q = next((L[j] for j in range(i + 1, len(L)) if "t0" in L[j] and L[j]["line"] == x["line"]), None)
        a0 = p["t1"] if p else x["lt0"]
        b0 = q["t0"] if q else min(x["lt1"], a0 + 2.5)
        same = [y for y in L if y["line"] == x["line"] and "t0" not in y and
                (not p or L.index(y) > L.index(p)) and (not q or L.index(y) < L.index(q))]
        k = same.index(x)
        step = max(0.12, (b0 - a0) / (len(same) + (0 if q else 0.5)))
        x["t0"] = a0 + k * step
        x["t1"] = x["t0"] + step * 0.9
        x["guess"] = True
    # enforce monotonic starts
    for i in range(1, len(L)):
        if L[i]["t0"] < L[i - 1]["t0"]:
            L[i]["t0"] = L[i - 1]["t0"] + 0.05
            L[i]["t1"] = max(L[i]["t1"], L[i]["t0"] + 0.1)
    # singers connect short pickup words ("the", "I", "my") to the next word; a pickup
    # stranded >0.7s before its neighbour is a transcription artefact -> pull it forward
    for i in range(len(L) - 2, -1, -1):
        a, b = L[i], L[i + 1]
        if a["line"] == b["line"] and len(a["n"]) <= 4 and b["t0"] - a["t0"] > 0.85:
            a["t0"] = b["t0"] - 0.24
            a["t1"] = b["t0"] - 0.02
    return [dict(w=x["w"], t0=round(x["t0"], 3), t1=round(x["t1"], 3), line=x["line"],
                 **({"guess": True} if x.get("guess") else {})) for x in L]


def main():
    lrc, wj, out = sys.argv[1:4]
    lines = [l for l in parse_lrc(open(lrc, encoding="utf-8").read()) if l[1]]
    words = json.load(open(wj))
    if "--lrc-offset" in sys.argv and sys.argv[sys.argv.index("--lrc-offset") + 1] != "auto":
        off = float(sys.argv[sys.argv.index("--lrc-offset") + 1])
    else:
        off, sc, tot = best_offset(lines, words)
        print(f"auto offset {off:+.2f}s ({sc}/{tot} tokens agree)")
    res = align(lines, words, off)
    g = sum(1 for r in res if r.get("guess"))
    json.dump(res, open(out, "w"), indent=0)
    print(f"{len(res)} words, {len(res) - g} timed from audio, {g} interpolated -> {out}")


if __name__ == "__main__":
    main()
