#!/usr/bin/env python3
"""
render_edit.py - frame-accurate music/montage edit renderer (9:16, 16:9, 1:1, 4:5) (numpy + OpenCV + Pillow + ffmpeg).

Renders a hand-written EDIT PLAN (JSON) - you decide the story, this does the craft:

  * Twixtor-style retiming: duplicate-frame removal (anime is drawn on 2s/3s),
    DIS optical-flow frame interpolation, and a speed GRAPH per shot
    (e.g. [[0,2.0],[0.35,0.2],[1,1.0]] = fast -> slow on the hit -> normal).
  * Sapphire-style FX, done with restraint:
      cut       - hard cut (the default; most cuts should be this)
      flash     - S_FlashCut: exposure blow-out on the incoming frame, decays over ~4 frames
      whip      - whip pan: accelerating translate + true directional motion blur across the cut
      zoom      - zoom-through: punch into A with radial zoom blur, land on B settling from 1.3x
      dip       - dip to black (section changes)
      blur      - S_DissolveLensBlur: defocus out of A / into B, cross-dissolved
      shake     - S_Shake on hits: smoothed noise translation + rotation, motion-blurred, decaying
      split     - chromatic split for 2-3 frames on a hit (subtle, px-limited)
      invert    - single-frame negative on a hit (use once, maybe twice, per edit)
  * Grade per style (selective color, split-tone, filmic curve), highlight halation,
    luma film grain, gentle vignette.
  * Typography: one real typeface per edit, word-synced from align_lyrics.py output.

Usage:  python render_edit.py plan.json
"""
import json, math, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30


# ------------------------------------------------------------------ helpers
def ease_in(x):  return x * x * x
def ease_out(x): return 1 - (1 - x) ** 3
def smooth(x):   return x * x * (3 - 2 * x)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(n) / float(d), float(j["format"]["duration"])


def decode(path, t0, dur, crop):
    """decode [t0, t0+dur] of a clip, cropped to the output-aspect window, as float32 RGB 0..1"""
    w, h, fps, _ = probe(path)
    cw, ch, cx, cy = crop
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, t0):.3f}", "-t", f"{dur:.3f}", "-i", path,
           "-vf", f"crop={cw}:{ch}:{cx}:{cy}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, ch, cw, 3)
    times = [max(0, t0) + i / fps for i in range(len(fr))]
    return fr, times, fps


def crop_window(path, xc=0.5, yc=0.5, zoom=1.0):
    """largest output-aspect window inside the source, centred at (xc, yc), optional extra zoom"""
    w, h, _, _ = probe(path)
    ch = h / zoom
    cw = ch * W / H
    if cw > w:
        cw = w / zoom
        ch = cw * H / W
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    cx = int(clamp(xc * w - cw / 2, 0, w - cw))
    cy = int(clamp(yc * h - ch / 2, 0, h - ch))
    return cw, ch, cx, cy


# ------------------------------------------------------------------ Twixtor-style source
class Source:
    """unique (de-duplicated) frames of one shot + optical-flow sampling at any time"""

    def __init__(self, path, t0, dur, xc, yc, zoom):
        crop = crop_window(path, xc, yc, zoom)
        frames, times, self.fps = decode(path, t0, dur, crop)
        if len(frames) == 0:
            raise SystemExit(f"no frames decoded from {path} @ {t0}")
        keep_f, keep_t, prev = [], [], None
        for f, t in zip(frames, times):
            small = cv2.resize(f, (96, 170), interpolation=cv2.INTER_AREA).astype(np.int16)
            if prev is None or np.abs(small - prev).mean() > 1.2:   # new drawing
                keep_f.append(f)
                keep_t.append(t)
                prev = small
        self.f = keep_f
        self.t = np.array(keep_t)
        self.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.cache = {}

    def _flow(self, i):
        if i not in self.cache:
            a = cv2.cvtColor(self.f[i], cv2.COLOR_RGB2GRAY)
            b = cv2.cvtColor(self.f[i + 1], cv2.COLOR_RGB2GRAY)
            s = 0.5
            a2 = cv2.resize(a, None, fx=s, fy=s)
            b2 = cv2.resize(b, None, fx=s, fy=s)
            fl = self.dis.calc(a2, b2, None)
            fl = cv2.resize(fl, (a.shape[1], a.shape[0])) / s
            self.cache[i] = fl
        return self.cache[i]

    def sample(self, t, interp=True):
        """frame at source time t. interp=False holds drawings (true anime timing)"""
        if t <= self.t[0]:
            return self.f[0]
        if t >= self.t[-1]:
            return self.f[-1]
        i = int(np.searchsorted(self.t, t, side="right") - 1)
        if not interp:
            return self.f[i]
        a = (t - self.t[i]) / max(1e-6, self.t[i + 1] - self.t[i])
        if a < 0.04:
            return self.f[i]
        if a > 0.96:
            return self.f[i + 1]
        fl = self._flow(i)
        h, w = fl.shape[:2]
        gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        a32 = np.float32(a)
        m0x, m0y = gx - a32 * fl[..., 0], gy - a32 * fl[..., 1]
        m1x, m1y = gx + (1 - a32) * fl[..., 0], gy + (1 - a32) * fl[..., 1]
        f0 = cv2.remap(self.f[i], m0x, m0y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        f1 = cv2.remap(self.f[i + 1], m1x, m1y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return cv2.addWeighted(f0, float(1 - a), f1, float(a), 0)


def speed_at(graph, u):
    """speed graph: [[u, speed], ...] over normalised shot time u in 0..1, smooth between keys"""
    if not graph:
        return 1.0
    if isinstance(graph, (int, float)):
        return float(graph)
    if u <= graph[0][0]:
        return graph[0][1]
    for (u0, s0), (u1, s1) in zip(graph, graph[1:]):
        if u <= u1:
            k = smooth((u - u0) / max(1e-6, u1 - u0))
            return s0 + (s1 - s0) * k
    return graph[-1][1]


def source_offsets(graph, dur, n=400):
    """integrate the speed graph -> source seconds consumed at each output time"""
    us = np.linspace(0, 1, n)
    sp = np.array([speed_at(graph, u) for u in us])
    cum = np.concatenate([[0], np.cumsum((sp[1:] + sp[:-1]) / 2 * np.diff(us) * dur)])
    return us, cum


# ------------------------------------------------------------------ camera / FX
def place(img, scale=1.0, dx=0.0, dy=0.0, rot=0.0):
    """fit crop to W x H with extra scale/translate/rotate in one resample"""
    h, w = img.shape[:2]
    s = (H / h) * scale
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, s)
    M[0, 2] += W / 2 - w / 2 + dx
    M[1, 2] += H / 2 - h / 2 + dy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def motion_blur(img, length, angle_deg=0):
    length = int(abs(length))
    if length < 3:
        return img
    k = np.zeros((length, length), np.float32)
    k[length // 2, :] = 1.0
    M = cv2.getRotationMatrix2D((length / 2 - 0.5, length / 2 - 0.5), angle_deg, 1.0)
    k = cv2.warpAffine(k, M, (length, length))
    k /= k.sum()
    return cv2.filter2D(img, -1, k)


def zoom_blur(img, amount, steps=8):
    """radial blur: average of progressively scaled copies around the centre"""
    if amount < 0.005:
        return img
    acc = img.astype(np.float32)
    for i in range(1, steps):
        s = 1 + amount * i / steps
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
        acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / steps


def shake_offsets(seed, n):
    rng = np.random.default_rng(seed)
    raw = rng.normal(size=(n + 8, 3))
    k = np.array([1, 4, 6, 4, 1], np.float32) / 16
    sm = np.stack([np.convolve(raw[:, i], k, mode="same") for i in range(3)], 1)
    return sm[4:4 + n] / (sm.std() + 1e-6)


# ------------------------------------------------------------------ grade
def grade(img, st):
    x = img.astype(np.float32) / 255.0
    g = st.get("grade", {})
    # exposure / filmic contrast (soft S curve around mid grey)
    x = x * (2 ** g.get("exposure", 0.0))
    c = g.get("contrast", 1.0)
    x = np.clip(0.5 + (x - 0.5) * c, 0, 1)
    x = x * x * (3 - 2 * x) * g.get("s_curve", 0.0) + x * (1 - g.get("s_curve", 0.0))
    # selective colour: keep one hue family, pull the rest toward luma
    if "keep_hue" in g:
        hsv = cv2.cvtColor((x * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
        hue = hsv[..., 0] * 2  # 0..360
        tgt, width = g["keep_hue"], g.get("keep_width", 28)
        d = np.minimum(np.abs(hue - tgt), 360 - np.abs(hue - tgt))
        keep = np.clip(1 - (d - width) / 20, 0, 1)[..., None]
        luma = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        sat_rest = g.get("rest_sat", 0.2)
        x = luma + (x - luma) * (keep * g.get("keep_sat", 1.15) + (1 - keep) * sat_rest)
    else:
        luma = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        x = luma + (x - luma) * g.get("saturation", 1.0)
    # split tone: shadows / highlights tint (RGB offsets, small)
    luma = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    sh = np.array(g.get("shadows", [0, 0, 0]), np.float32)
    hi = np.array(g.get("highlights", [0, 0, 0]), np.float32)
    x = x + sh * (1 - luma) ** 2 + hi * luma ** 2
    # black point / roll-off
    x = g.get("black", 0.0) + x * (1 - g.get("black", 0.0) - g.get("white_rolloff", 0.0))
    x = np.clip(x, 0, 1)
    # halation: only true highlights bloom, tinted, low strength
    hal = g.get("halation", 0.0)
    if hal > 0:
        hl = np.clip((luma - 0.72) / 0.28, 0, 1) * x
        hl = cv2.GaussianBlur(hl, (0, 0), 18)
        tint = np.array(g.get("halation_tint", [1.0, 0.55, 0.4]), np.float32)
        x = 1 - (1 - x) * (1 - hl * tint * hal)
    return x


def finish(x, st, frame_idx, vig):
    gr = st.get("grain", 0.035)
    if gr > 0:
        rng = np.random.default_rng(frame_idx)
        n = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
        luma = x.mean(axis=2, keepdims=True)
        x = x + n[..., None] * gr * (0.35 + 0.65 * (1 - np.abs(luma - 0.45) * 1.6).clip(0.2, 1))
    x = x * vig
    return np.clip(x * 255 + 0.5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ typography
class Type:
    def __init__(self, st, words, start, dur):
        t = st["type"]
        self.t = t
        self.font = ImageFont.truetype(t["font"], t["size"])
        if t.get("axes"):
            try:
                self.font.set_variation_by_axes(t["axes"])
            except Exception:
                pass
        self.small = ImageFont.truetype(t["font"], int(t["size"] * t.get("line_scale", 1.0)))
        if t.get("axes"):
            try:
                self.small.set_variation_by_axes(t["axes"])
            except Exception:
                pass
        # backing-vocal ad-libs "(she was lovin' me)" span several tokens: drop the whole group
        keep, inside = [], False
        for w in words:
            if w["w"].startswith("("):
                inside = True
            if not (inside and t.get("skip_parens", True)):
                keep.append(w)
            if w["w"].endswith(")"):
                inside = False
        self.words = [dict(w, t0=w["t0"] - start, t1=w["t1"] - start) for w in keep
                      if w["t0"] >= start - 0.05 and w["t0"] < start + dur]   # no stray tail of the previous line
        for w in self.words:   # quotes are punctuation in the lrc, not something to typeset
            w["w"] = w["w"].strip('"')
        self.cache = {}

    def _txt(self, s):
        return s.upper() if self.t.get("upper") else s

    def layer(self, t, frame=None):
        """returns RGBA overlay (or None) for time t (seconds into the edit)"""
        self.frame = frame
        mode = self.t.get("mode", "word")
        hold = self.t.get("hold", 0.35)
        if mode == "apple":
            return self._apple(t)
        if mode == "word":
            cur = [w for w in self.words if w["t0"] <= t < max(w["t1"] + hold, w["t0"] + 0.22)]
            if not cur:
                return None
            w = cur[-1]
            nxt = [v for v in self.words if v["t0"] > w["t0"]]
            if nxt and t >= nxt[0]["t0"]:
                return None
            return self._render([(w, self._txt(w["w"]))], t)
        # mode == "line": words of the current line accumulate as they are sung
        cur = [w for w in self.words if w["t0"] <= t]
        if not cur:
            return None
        line = cur[-1]["line"]
        lw = [w for w in self.words if w["line"] == line]
        end = max(x["t1"] for x in lw) + hold
        nxt = [v for v in self.words if v["line"] != line and v["t0"] > lw[0]["t0"]]
        if t > end or (nxt and t >= nxt[0]["t0"]):
            return None
        return self._render([(w, self._txt(w["w"])) for w in lw], t, line_mode=True)

    # ---------------------------------------------------------- Apple Music-style lyrics
    def _wrap(self, font, words, track, maxw):
        space = font.getlength(" ") + track
        rows, cur, cw = [], [], 0
        for w in words:
            s = self._txt(w["w"])
            ww = sum(font.getlength(ch) + track for ch in s) - track
            if cur and cw + space + ww > maxw:
                rows.append(cur)
                cur, cw = [], 0
            cur.append((w, s, ww))
            cw += (space if len(cur) > 1 else 0) + ww
        if cur:
            rows.append(cur)
        return rows, space

    def _apple(self, t):
        """Left-aligned stack of lines: the active line is bright and fills word by word with a
        soft left-to-right wipe as each word is sung; neighbours are dimmed and defocused; the
        stack scrolls up with an ease-out when the line changes (Apple Music time-synced lyrics)."""
        T = self.t
        if not hasattr(self, "_lines"):
            from itertools import groupby
            self._lines = [list(g) for _, g in groupby(self.words, key=lambda w: w["line"])]
            font, track = self.font, T.get("tracking", 0)
            self._lay = [self._wrap(font, l, track, W * T.get("max_width", 0.78)) for l in self._lines]
        L = self._lines
        if not L:
            return None
        font, track = self.font, T.get("tracking", 0)
        asc, desc = font.getmetrics()
        lh = (asc + desc) * T.get("leading", 1.0)
        gap = lh * T.get("line_gap", 0.42)
        heights = [len(r[0]) * lh for r in self._lay]
        starts = [l[0]["t0"] for l in L]
        lead = T.get("lead", 0.5)
        end = L[-1][-1]["t1"] + T.get("hold", 0.8)
        if t < starts[0] - lead or t > end + 0.3:
            return None
        vis = clamp((t - (starts[0] - lead)) / 0.25) * clamp((end + 0.3 - t) / 0.3)
        c = max([i for i, s0 in enumerate(starts) if s0 <= t], default=-1)
        cd = max(c, 0)
        offset = 0.0
        if c >= 1:
            k = ease_out(clamp((t - starts[c]) / T.get("scroll", 0.45)))
            offset = (1 - k) * (heights[c - 1] + gap)
        anchor, x0 = H * T.get("y", 0.56), W * T.get("x", 0.075)
        top, bottom = H * T.get("top", 0.14), H * T.get("bottom", 0.78)   # platform safe zone
        dim = T.get("dim", 0.3)
        alpha = np.zeros((H, W), np.float32)
        for j in range(max(0, cd - T.get("before", 1)), min(len(L), cd + 1 + T.get("after", 1))):
            y = anchor + offset
            if j < cd:
                y -= sum(heights[m] + gap for m in range(j, cd))
            else:
                y += sum(heights[m] + gap for m in range(cd, j))
            if j != c and (y < top - lh * 0.3 or y + heights[j] > bottom):
                continue          # neighbours respect the safe zone; the sung line is never hidden
            layer = Image.new("L", (W, H), 0)
            d = ImageDraw.Draw(layer)
            active = j == c
            mask = Image.new("L", (W, H), 0) if active else None
            md = ImageDraw.Draw(mask) if active else None
            rows, space = self._lay[j]
            for ri, row in enumerate(rows):
                xx, yy = x0, y + ri * lh
                for w, s, ww in row:
                    cx = xx
                    for ch in s:
                        d.text((cx, yy), ch, font=font, fill=255)
                        cx += font.getlength(ch) + track
                    if active:
                        frac = clamp((t - w["t0"]) / max(0.08, w["t1"] - w["t0"]))
                        if frac > 0:
                            md.rectangle([xx - 6, yy - lh * 0.15, xx + frac * (ww + 6), yy + lh * 1.05], fill=255)
                    xx += ww + space
            a = np.asarray(layer, np.float32) / 255
            if active:
                m = np.asarray(mask.filter(ImageFilter.GaussianBlur(T.get("wipe_soft", 9))), np.float32) / 255
                a = a * (dim + (1 - dim) * m)
            else:
                dist = min(abs(j - cd), 2)
                b = T.get("defocus", 2.2) * dist
                if b > 0:
                    a = np.asarray(layer.filter(ImageFilter.GaussianBlur(b)), np.float32) / 255
                a = a * dim * (0.7 if dist >= 2 else 1.0)
            alpha = 1 - (1 - alpha) * (1 - a)
        alpha *= vis
        col = np.array(T.get("color", [246, 246, 244]), np.float32) / 255
        sh = cv2.GaussianBlur(alpha, (0, 0), 12) * T.get("shadow_opacity", 0.35) * (1 - alpha)
        A = alpha + sh
        rgb = np.where(A[..., None] > 1e-4, col * (alpha / np.maximum(A, 1e-4))[..., None], 0)
        return np.dstack([rgb, A]).astype(np.float32)

    def _render(self, items, t, line_mode=False):
        T = self.t
        col = tuple(T.get("color", [236, 233, 226]))
        acc = tuple(T.get("accent", col))
        acc_words = set(a.lower() for a in T.get("accent_words", []))
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        font = self.font if not line_mode else self.small
        track = T.get("tracking", 0)
        # layout: wrap to max width
        maxw = W * T.get("max_width", 0.82)
        space = font.getlength(" ") + track
        lines, cur, cw = [], [], 0
        for w, s in items:
            ww = sum(font.getlength(ch) + track for ch in s) - track
            if cur and cw + space + ww > maxw:
                lines.append(cur); cur, cw = [], 0
            cur.append((w, s, ww)); cw += (space if len(cur) > 1 else 0) + ww
        if cur:
            lines.append(cur)
        asc, desc = font.getmetrics()
        lh = (asc + desc) * T.get("leading", 1.05)
        y0 = H * T.get("y", 0.5) - lh * len(lines) / 2
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        for li, ln in enumerate(lines):
            tot = sum(x[2] for x in ln) + space * (len(ln) - 1)
            x = (W - tot) / 2
            y = y0 + li * lh
            for w, s, ww in ln:
                if t < w["t0"]:
                    x += ww + space
                    continue
                age = t - w["t0"]
                a = clamp(age / max(1e-3, T.get("fade_in", 0.06)))
                rise = (1 - ease_out(clamp(age / 0.18))) * T.get("rise", 0)
                key = w["w"].lower().strip(",.!?\"'")
                c = col
                if key in acc_words:
                    c = acc
                    # accent must read against the picture: if the plate behind the word is
                    # already in the accent's hue family, fall back to the base colour
                    if getattr(self, "frame", None) is not None:
                        y0i, y1i = int(max(0, y)), int(min(H, y + lh))
                        x0i, x1i = int(max(0, x)), int(min(W, x + ww))
                        bg = self.frame[y0i:y1i, x0i:x1i].reshape(-1, 3).mean(0) * 255
                        a_ = np.array(acc, np.float32)
                        if np.abs(bg - a_).sum() < 220 or (a_.argmax() == bg.argmax() and bg.max() - bg.min() > 50):
                            c = col
                xx = x
                for ch in s:
                    sd.text((xx + 2, y + rise + 4), ch, font=font, fill=(0, 0, 0, int(150 * a)))
                    d.text((xx, y + rise), ch, font=font, fill=c + (int(255 * a),))
                    xx += font.getlength(ch) + track
                x += ww + space
        if T.get("shadow", True):
            shadow = shadow.filter(ImageFilter.GaussianBlur(10))
            shadow.alpha_composite(img)
            img = shadow
        return np.asarray(img).astype(np.float32) / 255.0


# ------------------------------------------------------------------ main render
ASPECTS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}


def main():
    global W, H, FPS
    plan = json.load(open(sys.argv[1]))
    W, H = ASPECTS[plan.get("aspect", "9:16")]
    FPS = plan.get("fps", FPS)
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    st = plan["style"]
    start, dur = plan["start"], plan["duration"]
    shots = plan["shots"]
    # shot timing: each shot has "at" (seconds into the edit); end = next shot's "at"
    for i, s in enumerate(shots):
        s["end"] = shots[i + 1]["at"] if i + 1 < len(shots) else dur
        s["len"] = s["end"] - s["at"]
    words = json.load(open(os.path.join(base, plan["words"]))) if plan.get("words") else []
    typ = Type(st, words, start, dur) if words and st.get("type") else None
    hits = plan.get("hits", [])            # [{"t":..,"fx":["shake","split","invert"],"amt":1}]
    nfr = int(round(dur * FPS))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    vig = (1 - st.get("vignette", 0.18) * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
    # caption scrim: a soft vertical gradient darkening behind the caption band (legibility on
    # bright plates without outlines/glow). style.type.scrim = strength 0..0.6
    scrim = None
    if st.get("type", {}).get("scrim"):
        ty = st["type"].get("y", 0.5) * H
        band = np.exp(-((np.arange(H, dtype=np.float32) - ty) / (H * 0.13)) ** 2)
        scrim = (1 - st["type"]["scrim"] * band)[:, None, None].astype(np.float32)

    out_path = os.path.join(base, plan["out"])
    master = out_path + ".master.mkv"
    seg = None
    if "--segment" in sys.argv:                     # worker: render frames [n0, n1) only
        k = sys.argv.index("--segment")
        n0, n1, seg = int(sys.argv[k + 1]), int(sys.argv[k + 2]), sys.argv[k + 3]
    else:                                           # parent: fan out over CPU cores
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv \
            else max(1, min(8, (os.cpu_count() or 2) // 2))
        render_parallel(sys.argv[1], nfr, workers, master, base, plan, start, dur)
        deliver(master, out_path, dur, plan.get("mb_per_30s", 28.0))
        os.remove(master)
        print("done ->", plan["out"], f"({os.path.getsize(out_path) / 1e6:.1f} MB)")
        return
    cv2.setNumThreads(2)
    # near-lossless intermediate; the size-targeted encode happens once, in deliver()
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-pix_fmt", "yuv420p",
         "-threads", "2", seg], stdin=subprocess.PIPE)

    srcs = {}

    def get_src(i):
        if i not in srcs:
            s = shots[i]
            g = s.get("speed", 1.0)
            us, cum = source_offsets(g, s["len"] + 0.5)
            need = cum[-1] + 0.6
            srcs[i] = (Source(os.path.join(base, s["clip"]), s.get("in", 0.0), need,
                              s.get("x", 0.5), s.get("y", 0.5), s.get("zoom", 1.0)), us, cum)
            for k in list(srcs):
                if k < i - 1:
                    del srcs[k]
        return srcs[i]

    def shot_frame(i, t_local, extra_scale=1.0, dx=0.0, dy=0.0, rot=0.0):
        s = shots[i]
        src, us, cum = get_src(i)
        L = s["len"] + 0.5
        off = float(np.interp(clamp(t_local / L), us, cum))
        interp = s.get("interp", speed_at(s.get("speed", 1.0), clamp(t_local / L)) < 0.85)
        img = src.sample(src.t[0] + off, interp=interp)
        u = clamp(t_local / max(0.01, s["len"]))
        push = s.get("push", st.get("push", 0.04))      # slow camera drift = life in every shot
        sc = (1 + push * (u if push > 0 else (u - 1))) * extra_scale
        drift = s.get("drift", 0) * u * 40
        return place(img, sc, dx + drift, dy, rot)

    seeds = shake_offsets(7, nfr + 10)
    for n in range(n0, n1):
        t = n / FPS
        i = max(k for k, s in enumerate(shots) if s["at"] <= t + 1e-6)
        s = shots[i]
        tl = t - s["at"]
        tr_in = s.get("tr", "cut")
        nxt = shots[i + 1] if i + 1 < len(shots) else None
        tr_out = nxt.get("tr", "cut") if nxt else "cut"
        to_end = s["end"] - t
        fr_in = tl * FPS          # frames since this shot began
        fr_out = to_end * FPS     # frames until this shot ends

        sc, dx, rot, mblur, zb, dissolve = 1.0, 0.0, 0.0, 0.0, 0.0, None
        dirn = (nxt or s).get("dir", 1)
        # ---- outgoing half of a transition
        if tr_out == "whip" and fr_out <= 4:
            k = ease_in(1 - fr_out / 4)
            dx -= dirn * k * W * 0.55
            mblur = k * 160
        if tr_out == "zoom" and fr_out <= 5:
            k = ease_in(1 - fr_out / 5)
            sc *= 1 + 0.55 * k
            zb = 0.35 * k
        if tr_out == "blur" and fr_out <= 6:
            dissolve = ("out", 1 - fr_out / 6)
        # ---- incoming half
        dirn_in = s.get("dir", 1)
        if tr_in == "whip" and fr_in < 4:
            k = 1 - ease_out(fr_in / 4)
            dx += dirn_in * k * W * 0.55
            mblur = k * 160
        if tr_in == "zoom" and fr_in < 7:
            k = 1 - ease_out(fr_in / 7)
            sc *= 1 + 0.3 * k
            zb = 0.25 * k

        # ---- hits: shake / split / invert / punch
        shx = shy = shr = 0.0
        split = 0.0
        invert = False
        expo = 0.0
        for h in hits:
            dt = t - h["t"]
            if dt < -1e-6 or dt > 0.6:
                continue
            a = h.get("amt", 1.0)
            fx = h.get("fx", ["shake"])
            if "shake" in fx:
                dec = math.exp(-dt * 9) * a
                shx += seeds[n][0] * 26 * dec
                shy += seeds[n][1] * 26 * dec
                shr += seeds[n][2] * 0.8 * dec
                mblur = max(mblur, abs(seeds[n][0]) * 30 * dec)
            if "punch" in fx:
                sc *= 1 + 0.07 * a * math.exp(-dt * 10)
            if "split" in fx and dt < 3 / FPS:
                split = max(split, 9 * a)
            if "invert" in fx and dt < 1 / FPS:
                invert = True
            if "flash" in fx:
                expo = max(expo, 1.6 * a * math.exp(-dt * 16))

        img = shot_frame(i, tl, sc, dx + shx, shy, shr)
        if dissolve and nxt:
            # S_DissolveLensBlur: defocus A, dissolve into defocused B
            k = smooth(dissolve[1])
            b = shot_frame(i + 1, 0.0)
            sig = 1 + 22 * math.sin(k * math.pi)
            img = cv2.addWeighted(cv2.GaussianBlur(img, (0, 0), sig), 1 - k, cv2.GaussianBlur(b, (0, 0), sig), k, 0)
        if tr_in == "blur" and fr_in < 6:
            k = 1 - fr_in / 6
            img = cv2.GaussianBlur(img, (0, 0), 1 + 22 * math.sin(k * math.pi / 2))
        if mblur:
            img = motion_blur(img, mblur, 0)
        if zb:
            img = zoom_blur(img, zb)
        x = grade(img, st)
        # flash cut (exposure, not a white overlay): incoming frames of a "flash" shot
        if tr_in == "flash" and fr_in < 5:
            expo = max(expo, 2.2 * math.exp(-fr_in * 0.9))
        if tr_in == "dip" and fr_in < 3:
            x *= (fr_in + 1) / 4
        if tr_out == "dip" and fr_out <= 3:
            x *= max(0.0, fr_out - 1) / 3
        if expo > 0:
            x = 1 - (1 - x) ** (1 + expo)
        if split > 0:
            sp = int(split)
            x[..., 0] = np.roll(x[..., 0], sp, axis=1)
            x[..., 2] = np.roll(x[..., 2], -sp, axis=1)
        if invert:
            x = 1 - x
        if typ is not None:
            ov = typ.layer(t, x)
            if scrim is not None:      # constant, so it never pops between lines
                x = x * scrim
            if ov is not None:
                a = ov[..., 3:4]
                x = x * (1 - a) + ov[..., :3] * a
        out = finish(x, st, n, vig)
        enc.stdin.write(out.tobytes())
        if n % 60 == 0:
            print(f"  frame {n}/{nfr}", flush=True)
    enc.stdin.close()
    enc.wait()


def render_parallel(plan_path, nfr, workers, master, base, plan, start, dur):
    """split the timeline into contiguous frame ranges, render each in its own process,
    then concat (stream copy) and mux the processed audio into the master."""
    import time
    bounds = [round(nfr * k / workers) for k in range(workers + 1)]
    segs = [f"{master}.part{k:02d}.mkv" for k in range(workers)]
    procs = [subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), plan_path, "--segment",
                               str(bounds[k]), str(bounds[k + 1]), segs[k]],
                              stdout=subprocess.DEVNULL) for k in range(workers)]
    t0 = time.time()
    while any(p.poll() is None for p in procs):
        time.sleep(5)
        done = sum(p.poll() is not None for p in procs)
        print(f"  {done}/{workers} parts done, {time.time() - t0:.0f}s", flush=True)
    if any(p.returncode for p in procs):
        raise SystemExit("a render worker failed - run with --workers 1 to see the error")
    lst = master + ".txt"
    with open(lst, "w") as f:
        f.writelines(f"file '{s}'\n" for s in segs)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", os.path.join(base, plan["audio"]),
                    "-filter_complex",
                    f"[1:a]afade=t=in:d=0.08,afade=t=out:st={dur - 0.6:.3f}:d=0.6,loudnorm=I=-14:TP=-1:LRA=11[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "flac", master], check=True)
    for f in segs + [lst]:
        os.remove(f)


def deliver(src, out, dur, mb_per_30s=28.0, audio_kbps=192):
    """two-pass H.264 to a size budget: mb_per_30s megabytes per 30 s of video (default 28,
    i.e. a 30 s edit lands under 30 MB). Two-pass spends the bits where the picture needs them,
    which beats a CRF+maxrate cap on grainy, flashy edits."""
    total_kbps = mb_per_30s * 8000 / 30.0
    v_kbps = int(total_kbps * 0.97 - audio_kbps)           # ~3% container/mux headroom
    log = out + ".2pass"
    common = ["-c:v", "libx264", "-preset", "slow", "-b:v", f"{v_kbps}k",
              "-maxrate", f"{int(v_kbps * 1.8)}k", "-bufsize", f"{int(v_kbps * 2)}k",
              "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", "60", "-bf", "3",
              "-x264-params", "aq-mode=3:aq-strength=0.9:psy-rd=1.0,0.15",
              "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
              "-passlogfile", log]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src] + common + ["-pass", "1", "-an", "-f", "null", "-"],
                   check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src] + common +
                   ["-pass", "2", "-c:a", "aac", "-b:a", f"{audio_kbps}k", "-ar", "48000",
                    "-movflags", "+faststart", out], check=True)
    for f in os.listdir(os.path.dirname(os.path.abspath(log))):
        if f.startswith(os.path.basename(log)):
            os.remove(os.path.join(os.path.dirname(os.path.abspath(log)), f))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--shrink":
        # re-encode an existing edit to the size budget: --shrink in.mp4 out.mp4 [mb_per_30s]
        d = probe(sys.argv[2])[3]
        deliver(sys.argv[2], sys.argv[3], d, float(sys.argv[4]) if len(sys.argv) > 4 else 28.0)
        print(f"{sys.argv[3]}: {os.path.getsize(sys.argv[3]) / 1e6:.1f} MB")
    else:
        main()
