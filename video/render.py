#!/usr/bin/env python3
"""
Resonate.S.ynthesis — the unified film.

Every frame is computed procedurally from the four artworks in assets/art and
from the governor simulation in sim.py (the same numbers drive the motion, the
HUD read-outs and the soundtrack).

    python3 render.py --stills 4,12,25          # write preview PNGs
    python3 render.py --out film_video.mp4      # render the full picture track
    python3 render.py --aspect 16x9 --out ...   # 1920x1080 landscape cut (YouTube)
"""
import argparse
import functools
import math
import os
import subprocess
import sys
from collections import namedtuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ART_DIR = os.path.join(ROOT, "assets", "art")
sys.path.insert(0, HERE)
import sim as SIM  # noqa: E402

cv2.setNumThreads(1)

FPS = SIM.FPS
DUR = SIM.DURATION
NF = int(round(DUR * FPS))


def rgb(r, g, b):
    return np.array([b, g, r], np.float32) / 255.0  # frames are BGR


CYAN = rgb(60, 230, 255)
MAGENTA = rgb(255, 70, 230)
GOLD = rgb(255, 196, 70)
VIOLET = rgb(150, 95, 255)
WHITE = rgb(242, 238, 255)
LAVENDER = rgb(205, 190, 255)
DIM = rgb(150, 140, 190)
PALETTE = np.stack([CYAN, MAGENTA, GOLD, VIOLET])

ART_FILES = {
    "split": "01-split-mind.jpg",
    "coupled": "02-coupled-eyes.jpg",
    "observer": "03-observer.jpg",
    "ring": "04-coherence-ring.jpg",
}
# pupil centres and dark-pupil radii, in original 784x1168 pixel coordinates
EYE = {
    "split_cyan": (220.0, 505.0, 30.0),
    "split_void": (580.0, 506.0, 34.0),
    "up": (343.0, 394.0, 40.0),
    "low": (489.0, 631.0, 38.0),
    "obs": (397.0, 541.0, 22.0),
    "ring": (395.0, 514.0, 45.0),
}
# finale medallion crops: centre x, centre y, radius (original coordinates)
MED = {
    "split": (400.0, 505.0, 290.0),
    "coupled": (416.0, 512.0, 270.0),
    "observer": (397.0, 541.0, 200.0),
    "ring": (395.0, 514.0, 235.0),
}
ART_W, ART_H = 784.0, 1168.0
AMB_PAD, AMB_SC = 900, 0.25  # ambient fill (landscape): mirror padding in source px, working scale

# scene times
T_S1, T_S2, T_S3, T_S4, T_S5 = SIM.T_S1, SIM.T_S2, SIM.T_S3, SIM.T_S4, SIM.T_S5
T_EXIT = 60.6  # S4 collapses into a medallion
FIN_ANG = {"split": -0.75 * math.pi, "coupled": -0.25 * math.pi,
           "ring": 0.25 * math.pi, "observer": 0.75 * math.pi}

# ----------------------------------------------------------------------------- layouts
# Text slots: name -> (x, y, size[, t0, t1]). Optional t0/t1 override the scene's default timing
# (the landscape cut is narrated, so some captions follow the voice instead).
SLOTS_9x16 = {
    "title": (540, 900, 70), "subtitle": (540, 992, 34),
    "s1a": (540, 1480, 74), "s1b": (540, 1480, 50), "s1c": (540, 1480, 74),
    "s2a": (540, 1470, 48), "s2lab": (540, 1395, 66), "s2b": (540, 1535, 46),
    "s3lab": (540, 175, 66), "s3a": (540, 300, 46), "s3labH": (540, 175, 58), "s3b": (540, 300, 46),
    "s4a": (540, 1460, 66),
    "s5a": (540, 205, 66), "s5b": (540, 205, 50),
    "s5t": (540, 1555, 64), "s5c": (540, 1645, 42), "s5d": (540, 1728, 26),
}
TX = 440  # landscape: centre of the text column (the art stage sits to its right)
SLOTS_16x9 = {
    "title": (960, 498, 70, 1.2, 6.3), "subtitle": (960, 590, 34, 2.6, 6.3),
    "s1a": (TX, 470, 62, 6.9, 10.4), "s1b": (TX, 470, 42, 10.6, 17.9), "s1c": (TX, 470, 62, 18.3, 19.95),
    "s2a": (TX, 470, 40, 21.2, 28.6), "s2lab": (TX, 395, 58, 29.0, 32.95), "s2b": (TX, 510, 40, 29.4, 32.95),
    "s3lab": (TX, 395, 58, 34.9, 40.4), "s3a": (TX, 510, 40, 35.3, 40.4),
    "s3labH": (TX, 395, 48, 40.9, 47.3), "s3b": (TX, 510, 40, 41.3, 47.3),
    "s4a": (TX, 470, 56, 49.3, 54.2),
    "s5a": (TX, 420, 60), "s5b": (TX, 420, 44, 68.4, 74.0),
    "s5t": (TX, 650, 50), "s5c": (TX, 730, 36), "s5d": (TX, 795, 22),
    "s5e": (TX, 835, 20),  # narration credit (ElevenLabs free-plan attribution)
}
LAYOUTS = {
    "9x16": dict(W=1080, H=1920, S_BASE=1.40, OU=540.0, OV=960.0, INTRO=(540.0, 960.0, 300.0, 830.0),
                 FIN_C=(540.0, 880.0), FIN_R=330.0, MED_R=185.0, SLOTS=SLOTS_9x16,
                 HUD=(540.0, 34, 1.0), EQ=(540.0, 1345.0, 1.0), LAND=False),
    "16x9": dict(W=1920, H=1080, S_BASE=1.0, OU=1250.0, OV=540.0, INTRO=(960.0, 540.0, 260.0, 470.0),
                 FIN_C=(1250.0, 540.0), FIN_R=300.0, MED_R=165.0, SLOTS=SLOTS_16x9,
                 HUD=(float(TX), 34, 0.76), EQ=(float(TX), 470.0, 0.86), LAND=True),
}


def configure(aspect):
    """Set the module-level layout globals (W, H, framing, slots...). Workers inherit them on fork."""
    globals().update(LAYOUTS[aspect])
    globals()["ASPECT"] = aspect


configure("9x16")

Cam = namedtuple("Cam", "cx cy s ou ov")
G = {}  # per-process globals


# ----------------------------------------------------------------------------- utils
def sstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def env(t, t0, t1, fin=0.7, fout=0.6):
    if t < t0 or t > t1:
        return 0.0
    return sstep(t0, t0 + fin, t) * (1.0 - sstep(t1 - fout, t1, t))


def lerp(a, b, u):
    return a + (b - a) * u


# ----------------------------------------------------------------------------- init
def init(sim_path):
    G["sim"] = dict(np.load(sim_path))
    s = G["sim"]
    src = {}
    for k, fn in ART_FILES.items():
        im = cv2.imread(os.path.join(ART_DIR, fn)).astype(np.float32) / 255.0
        up = np.clip(cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4), 0, 1)
        lum = up @ np.array([0.114, 0.587, 0.299], np.float32)
        hp = np.clip(lum - cv2.GaussianBlur(lum, (0, 0), 5), 0, None)
        hp = np.clip(hp / (np.percentile(hp, 99.5) + 1e-6), 0, 1)
        src[k] = np.dstack([up, hp]).astype(np.float32)
    G["src"] = src
    uu, vv = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    G["uu"], G["vv"] = uu, vv
    G["uu2"], G["vv2"] = uu[::2, ::2].copy() + 0.5, vv[::2, ::2].copy() + 0.5
    # vignette
    d = np.sqrt(((uu - W / 2) / (W / 2)) ** 2 + ((vv - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    G["vig"] = (1.0 - 0.38 * d ** 2.4).astype(np.float32)[..., None]
    # grain
    rng = np.random.default_rng(3)
    G["grain"] = [cv2.resize(rng.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H),
                             interpolation=cv2.INTER_LINEAR).astype(np.float16) for _ in range(6)]
    # scrims
    v = np.arange(H, dtype=np.float32)
    G["scrim_bot"] = np.array([sstep(1160, 1920, y) for y in v], np.float32)
    G["scrim_top"] = np.array([1.0 - sstep(0, 560, y) for y in v], np.float32)
    if LAND:  # landscape: one darkening band behind the text column on the left
        hh = np.arange(W, dtype=np.float32)
        G["scrim_side"] = np.array([1.0 - sstep(560, 1000, x) for x in hh], np.float32)
        # ambient fill beyond the portrait art: the same work, mirrored outward, blurred and dimmed
        amb = {}
        for k, fn in ART_FILES.items():
            im = cv2.imread(os.path.join(ART_DIR, fn)).astype(np.float32) / 255.0
            im = cv2.copyMakeBorder(im, AMB_PAD, AMB_PAD, AMB_PAD, AMB_PAD, cv2.BORDER_REFLECT)
            im = cv2.resize(im, None, fx=AMB_SC, fy=AMB_SC, interpolation=cv2.INTER_AREA)
            im = cv2.GaussianBlur(im, (0, 0), 9)
            gray = im.mean(axis=2, keepdims=True)
            amb[k] = ((gray + (im - gray) * 0.85) * 0.58).astype(np.float32)
        G["amb"] = amb
    # finale backdrop: all four works, merged and dissolved into a nebula
    acc = np.zeros((H, W, 3), np.float32)
    for k in ART_FILES:
        im = cv2.resize(src[k][..., :3], (W, int(1168 * W / 784)), interpolation=cv2.INTER_AREA)
        y0 = (H - im.shape[0]) // 2
        if y0 >= 0:
            acc[y0:y0 + im.shape[0]] += im
        else:  # taller than the frame: keep the middle band
            acc += im[-y0:-y0 + H]
    G["backdrop"] = cv2.GaussianBlur(acc / 4.0, (0, 0), 28) * 0.55
    # oscillator radial jitter + dust
    G["rj"] = rng.uniform(-1, 1, SIM.N_OSC).astype(np.float32)
    G["dust"] = np.column_stack([rng.uniform(0, W, 420), rng.uniform(0, H, 420)]).astype(np.float32)
    G["dust_ph"] = rng.uniform(0, 2 * np.pi, 420).astype(np.float32)
    G["dust_col"] = PALETTE[rng.integers(0, 4, 420)]
    # integrated ring rotation for the coherence scene (speed follows coherence r)
    G["ring_ang"] = np.cumsum(0.10 + 0.55 * s["r"]) / FPS
    th = s["theta"]
    q = np.exp(1j * th).reshape(len(th), 4, SIM.N_OSC // 4).mean(axis=2)
    G["qr"], G["qpsi"] = np.abs(q), np.angle(q)


# ----------------------------------------------------------------------------- camera + warps
def to_screen(cam, x, y):
    return cam.ou + (x - cam.cx) * cam.s, cam.ov + (y - cam.cy) * cam.s


def region(cam, px, py, R, shape):
    u0, v0 = to_screen(cam, px - R, py - R)
    u1, v1 = to_screen(cam, px + R, py + R)
    u0, v0 = max(0, int(math.floor(u0))), max(0, int(math.floor(v0)))
    u1, v1 = min(shape[1], int(math.ceil(u1))), min(shape[0], int(math.ceil(v1)))
    if u1 <= u0 or v1 <= v0:
        return None
    return (slice(v0, v1), slice(u0, u1))


def warp_dilate(cam, x, y, px, py, pr, a):
    if abs(a - 1.0) < 1e-3:
        return
    R = 2.6 * pr
    reg = region(cam, px, py, 3.2 * R, x.shape)
    if reg is None:
        return
    dx, dy = x[reg] - px, y[reg] - py
    f = 1.0 / (1.0 + (a - 1.0) * np.exp(-(dx * dx + dy * dy) / (R * R)))
    x[reg] = px + dx * f
    y[reg] = py + dy * f


def warp_swirl(cam, x, y, px, py, R, ang):
    if abs(ang) < 1e-4:
        return
    reg = region(cam, px, py, 2.6 * R, x.shape)
    if reg is None:
        return
    dx, dy = x[reg] - px, y[reg] - py
    a = ang * np.exp(-(dx * dx + dy * dy) / (R * R))
    c, s = np.cos(a), np.sin(a)
    x[reg] = px + dx * c - dy * s
    y[reg] = py + dx * s + dy * c


def warp_ring(cam, x, y, px, py, r1, r2, ang, soft=7.0):
    reg = region(cam, px, py, r2 + 2 * soft, x.shape)
    if reg is None:
        return
    dx, dy = x[reg] - px, y[reg] - py
    d = np.sqrt(dx * dx + dy * dy)
    w1 = np.clip((d - (r1 - soft)) / (2 * soft), 0, 1)
    w2 = np.clip((d - (r2 - soft)) / (2 * soft), 0, 1)
    w = w1 * w1 * (3 - 2 * w1) * (1 - w2 * w2 * (3 - 2 * w2))
    a = ang * w
    c, s = np.cos(a), np.sin(a)
    x[reg] = px + dx * c - dy * s
    y[reg] = py + dx * s + dy * c


def sample(src, x, y):
    return cv2.remap(src, x * 2 + 0.5, y * 2 + 0.5, cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def pulse_field(x, y, ox, oy, t, wl, speed, sharp):
    xs, ys = x[::2, ::2], y[::2, ::2]
    d = np.sqrt((xs - ox) ** 2 + (ys - oy) ** 2)
    p = (0.5 + 0.5 * np.cos((d - speed * t) * (2 * np.pi / wl))) ** sharp
    return cv2.resize(p.astype(np.float32), (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR)


def cam_track(t, ts, te, base, emerge=None, dive=None):
    """base: (cx, cy, s). emerge: (px, py, s_big, dur). dive: (px, py, s_end, t_start)."""
    cx, cy, s = base
    zb, opening = 0.0, 0.0
    ou, ov = OU, OV  # where the art stage sits on screen; pupils travel to/from the frame centre
    if emerge is not None and t < ts + emerge[3]:
        px, py, sb, dur = emerge
        u = (t - ts) / dur
        e = 1 - (1 - u) ** 2.6
        sn = math.exp(math.log(sb) + (math.log(s) - math.log(sb)) * e)
        g = sstep(0.0, 1.0, u)
        ox, oy = (px - cx) * s * g, (py - cy) * s * g
        cx, cy, s = px - ox / sn, py - oy / sn, sn
        ou, ov = lerp(W / 2, OU, g), lerp(H / 2, OV, g)
        zb = (1 - u) ** 1.5
        opening = 0.6 * (1 - e)
    if dive is not None and t >= dive[3]:
        px, py, se, t0 = dive
        u = min((t - t0) / (te - t0), 1.0)
        e = u ** 2.4
        sn = math.exp(math.log(s) + (math.log(se) - math.log(s)) * e)
        g = sstep(0.0, 0.75, u)
        ox, oy = (px - cx) * s * (1 - g), (py - cy) * s * (1 - g)
        cx, cy, s = px - ox / sn, py - oy / sn, sn
        ou, ov = lerp(ou, W / 2, g), lerp(ov, H / 2, g)
        zb = max(zb, u ** 1.5)
        opening = max(opening, 0.7 * e)
    return Cam(cx, cy, s, ou, ov), zb, opening


def render_art(key, cam, t, warps, pulse=None, zoom_blur=0.0, zoom_c=None, shape=None, grid=None):
    """warps: list of ('dilate'|'swirl'|'ring', args). Returns (bgr, lines, x, y)."""
    if grid is None:
        x = cam.cx + (G["uu"] - cam.ou) / cam.s
        y = cam.cy + (G["vv"] - cam.ov) / cam.s
    else:
        uu, vv = grid
        x = cam.cx + (uu - cam.ou) / cam.s
        y = cam.cy + (vv - cam.ov) / cam.s
    for kind, args in warps:
        if kind == "dilate":
            warp_dilate(cam, x, y, *args)
        elif kind == "swirl":
            warp_swirl(cam, x, y, *args)
        elif kind == "ring":
            warp_ring(cam, x, y, *args)
    s4 = sample(G["src"][key], x, y)
    if zoom_blur > 0.02 and zoom_c is not None:
        px, py = zoom_c
        acc = s4.copy()
        for k in (-1, 1, 2):
            fk = 1.0 + 0.035 * zoom_blur * k
            acc += sample(G["src"][key], px + (x - px) * fk, py + (y - py) * fk)
        s4 = acc / 4.0
    img = s4[..., :3].copy()
    lines = s4[..., 3]
    if LAND and grid is None:
        # beyond the portrait art: feather its edge into the ambient fill instead of black
        F = 64.0
        a = np.clip(np.minimum(x, ART_W - x) / F, 0, 1) * np.clip(np.minimum(y, ART_H - y) / F, 0, 1)
        if a.min() < 0.999:
            a = a * a * (3 - 2 * a)
            xs, ys = x[::2, ::2], y[::2, ::2]
            am = cv2.remap(G["amb"][key], (xs + AMB_PAD) * AMB_SC, (ys + AMB_PAD) * AMB_SC,
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            am = cv2.resize(am, (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR)
            img = img * a[..., None] + am * (1 - a)[..., None]
            lines = lines * a
    if pulse is not None:
        ox, oy, wl, speed, gain, sharp = pulse
        if gain > 0.01:
            P = pulse_field(x, y, ox, oy, t, wl, speed, sharp)
            img += (img * 1.7 + 0.12) * (lines * P * gain)[..., None]
    return img, lines, x, y


def bloom(img, gain, thr=0.5):
    if gain <= 0.01:
        return img
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    b = np.clip(small - thr, 0, None)
    bl = cv2.GaussianBlur(b, (0, 0), 3.5) * 0.7 + cv2.GaussianBlur(b, (0, 0), 13) * 0.9
    img += cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR) * gain
    return img


# ----------------------------------------------------------------------------- particles + lines
def splat(img, pts, cols, inten, core=1.5, halo=7.0, kcore=10.0, khalo=40.0, occ=0.0, white=0.0):
    if len(pts) == 0:
        return
    u, v = pts[:, 0], pts[:, 1]
    m = (u > -30) & (u < W + 30) & (v > -30) & (v < H + 30) & (inten > 0.003)
    if not m.any():
        return
    u, v, cols, inten = u[m], v[m], cols[m], inten[m]
    pad = int(halo * 3) + 4
    u0, u1 = max(0, int(u.min()) - pad), min(W, int(u.max()) + pad + 1)
    v0, v1 = max(0, int(v.min()) - pad), min(H, int(v.max()) + pad + 1)
    if u1 <= u0 or v1 <= v0:
        return
    buf = np.zeros((v1 - v0, u1 - u0, 3), np.float32)
    uu, vv = u - u0, v - v0
    iu, iv = np.floor(uu).astype(np.int64), np.floor(vv).astype(np.int64)
    fu, fv = (uu - iu).astype(np.float32), (vv - iv).astype(np.float32)
    for du, dv, w in ((0, 0, (1 - fu) * (1 - fv)), (1, 0, fu * (1 - fv)),
                      (0, 1, (1 - fu) * fv), (1, 1, fu * fv)):
        jj, ii = iu + du, iv + dv
        ok = (jj >= 0) & (jj < buf.shape[1]) & (ii >= 0) & (ii < buf.shape[0])
        np.add.at(buf, (ii[ok], jj[ok]), cols[ok] * (inten[ok] * w[ok])[:, None])
    lay = cv2.GaussianBlur(buf, (0, 0), core) * kcore
    if white > 0:
        lay += lay.max(axis=2, keepdims=True) * white
    if khalo > 0:
        lay += cv2.GaussianBlur(buf, (0, 0), halo) * khalo
    lay = 1.3 * (1.0 - np.exp(-lay / 1.3))
    reg = img[v0:v1, u0:u1]
    if occ > 0:
        dk = cv2.GaussianBlur(buf.max(axis=2), (0, 0), halo * 1.3) * (khalo * occ * 4)
        reg *= (1.0 - np.clip(dk, 0, 0.7))[..., None]
    reg += lay


def splat_osc(img, P, C, I):
    splat(img, P, C, I, core=2.6, halo=10.0, kcore=16.0, khalo=55.0, occ=0.9, white=0.9)


def orbit_ring(img, cx, cy, R, alpha=1.0, color=None):
    """Faint guide circle: the orbit the oscillators live on."""
    if alpha <= 0.01 or R < 4 or R > 3000:
        return
    color = LAVENDER if color is None else color
    pad = 30
    u0, u1 = max(0, int(cx - R - pad)), min(W, int(cx + R + pad))
    v0, v1 = max(0, int(cy - R - pad)), min(H, int(cy + R + pad))
    if u1 <= u0 or v1 <= v0:
        return
    uu, vv = G["uu"][v0:v1, u0:u1], G["vv"][v0:v1, u0:u1]
    d = np.sqrt((uu - cx) ** 2 + (vv - cy) ** 2) - R
    ring = (np.exp(-(d / 1.2) ** 2) * 0.22 + np.exp(-(d / 9.0) ** 2) * 0.05) * alpha
    reg = img[v0:v1, u0:u1]
    reg *= (1 - np.exp(-(d / 14.0) ** 2) * 0.35 * alpha)[..., None]
    reg += ring[..., None] * color


def osc_points(f, cx, cy, R, idx=None, mirror=False, trail=10, inten=0.75, spin=0.0):
    th_all = G["sim"]["theta"]
    if idx is None:
        idx = np.arange(SIM.N_OSC)
    rj = G["rj"][idx]
    cols = PALETTE[idx % 4]
    P, C, I = [], [], []
    for k in range(trail):
        th = th_all[max(0, f - k)][idx] + spin
        if mirror:
            th = -th
        rr = R * (1.0 + 0.07 * rj)
        P.append(np.column_stack([cx + rr * np.cos(th), cy + rr * np.sin(th)]))
        C.append(cols)
        I.append(np.full(len(idx), inten * (0.78 ** k), np.float32))
    return np.vstack(P).astype(np.float32), np.vstack(C), np.concatenate(I)


def draw_lines(img, segs, glow=1.0):
    """segs: list of ((u0,v0),(u1,v1), bgr_color, intensity, thickness)."""
    segs = [s for s in segs if s[3] > 0.004]
    if not segs:
        return
    canvas = np.zeros((H, W, 3), np.uint8)
    for (p0, p1, col, it, th) in segs:
        c = tuple(int(min(255, 255 * ci * min(it, 1.0))) for ci in col)
        cv2.line(canvas, (int(p0[0] * 16), int(p0[1] * 16)), (int(p1[0] * 16), int(p1[1] * 16)),
                 c, th, cv2.LINE_AA, shift=4)
    lay = canvas.astype(np.float32) / 255.0
    small = cv2.resize(lay, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    img += lay + cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (W, H)) * 2.5 * glow


def shockwave(img, t, tc, cx, cy, color, strength=1.0):
    dt = t - tc
    if dt < 0 or dt > 0.9:
        return
    R = 40 + 1500 * dt ** 0.8
    wd = 6 + 40 * dt
    amp = (1 - dt / 0.9) ** 2 * 0.9 * strength
    d = np.sqrt((G["uu2"] - cx) ** 2 + (G["vv2"] - cy) ** 2)  # half-res grid in full-res coords
    ring = np.exp(-((d - R) / wd) ** 2) * amp
    if dt < 0.2:
        # a radial flash of light from the pupil, not a flat grey wash
        k = (0.2 - dt) / 0.2
        ring = ring + np.exp(-(d / (260 + 900 * dt)) ** 2) * 0.55 * k * k * strength
    img += cv2.resize(ring.astype(np.float32), (W, H))[..., None] * (color * 0.75 + 0.25)


def glitch(img, amt, f):
    if amt < 0.04:
        return img
    rng = np.random.default_rng(f * 7919 + 11)
    out = img.copy()
    for _ in range(int(3 + 12 * amt)):
        y0 = int(rng.integers(0, H - 8))
        h = int(rng.integers(3, int(8 + 90 * amt)))
        dx = int(rng.normal(0, 55 * amt))
        out[y0:y0 + h] = np.roll(img[y0:y0 + h], dx, axis=1)
    sh = int(2 + 12 * amt)
    out[..., 0] = np.roll(out[..., 0], -sh, axis=1)
    out[..., 2] = np.roll(out[..., 2], sh, axis=1)
    # sparks of fresh signal
    n = int(40 * amt)
    if n:
        pts = np.column_stack([rng.uniform(0, W, n), rng.uniform(0, H, n)]).astype(np.float32)
        splat(out, pts, np.tile(GOLD, (n, 1)), rng.uniform(0.3, 1.0, n).astype(np.float32), 1.2, 6, 10, 30)
    return out


def scrim(img, top=0.0, bot=0.0):
    if LAND:  # all text lives in the left column
        k = max(top, bot)
        if k > 0:
            img *= (1.0 - 0.72 * k * G["scrim_side"])[None, :, None]
        return
    if bot > 0:
        m = 1.0 - 0.75 * bot * G["scrim_bot"]
        img *= m[:, None, None]
    if top > 0:
        m = 1.0 - 0.80 * top * G["scrim_top"]
        img *= m[:, None, None]


# ----------------------------------------------------------------------------- text
FONTS = {
    "disp": "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf",
    "displight": "/usr/share/fonts/opentype/inter/InterDisplay-Light.otf",
    "body": "/usr/share/fonts/opentype/inter/Inter-Light.otf",
    "bodyit": "/usr/share/fonts/opentype/inter/Inter-LightItalic.otf",
    "mathit": "/usr/share/fonts/opentype/inter/Inter-Italic.otf",
    "math": "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
    "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf",
    "monolight": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Light.ttf",
    "script": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
}
PAD = 36


FALLBACK_FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf", "Arial.ttf"]


@functools.lru_cache(maxsize=None)
def font(key, size):
    for path in [FONTS[key]] + FALLBACK_FONTS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


@functools.lru_cache(maxsize=4096)
def text_mask(text, key, size, tracking=0.0, line_h=1.26):
    fnt = font(key, size)
    lines = text.split("\n")
    asc, desc = fnt.getmetrics()
    lh = int(size * line_h)

    def width(ln):
        if not tracking:
            return fnt.getlength(ln)
        return sum(fnt.getlength(c) for c in ln) + tracking * max(0, len(ln) - 1)

    ws = [width(ln) for ln in lines]
    Wt = int(max(ws)) + 2 * PAD
    Ht = lh * (len(lines) - 1) + asc + desc + 2 * PAD
    im = Image.new("L", (Wt, Ht), 0)
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        x = PAD + (max(ws) - ws[i]) / 2
        y = PAD + i * lh
        if tracking:
            for c in ln:
                d.text((x, y), c, font=fnt, fill=255)
                x += fnt.getlength(c) + tracking
        else:
            d.text((x, y), ln, font=fnt, fill=255)
    return np.asarray(im, np.float32) / 255.0


@functools.lru_cache(maxsize=64)
def rich_mask(runs):
    """runs: tuple of (text, font_key, size, kind) with kind in '', 'sub', 'sup', 'subsup' ('a|b')."""
    base = max(r[2] for r in runs if r[3] == "")
    items, x = [], PAD
    for text, key, size, kind in runs:
        fnt = font(key, size)
        if kind == "subsup":
            sub, sup = text.split("|")
            items += [(x, sub, fnt, "sub"), (x, sup, fnt, "sup")]
            x += max(fnt.getlength(sub), fnt.getlength(sup)) + 6
        else:
            items.append((x, text, fnt, kind))
            x += fnt.getlength(text) + (5 if kind else 0)
    Wt, Ht = int(x + PAD), int(base * 1.7 + 2 * PAD)
    baseline = PAD + int(base * 1.1)
    im = Image.new("L", (Wt, Ht), 0)
    d = ImageDraw.Draw(im)
    for (xx, text, fnt, kind) in items:
        y = baseline + (base * 0.24 if kind == "sub" else (-base * 0.46 if kind == "sup" else 0))
        d.text((xx, y), text, font=fnt, fill=255, anchor="ls")
    return np.asarray(im, np.float32) / 255.0


def put_mask(img, m, color, cx, cy, alpha=1.0, blur=0.0, glow=0.0, shadow=0.55):
    if alpha <= 0.003:
        return
    if blur > 0.25:
        m = cv2.GaussianBlur(m, (0, 0), blur)
    h, w = m.shape
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya:
        return
    mm = m[ya - y0:yb - y0, xa - x0:xb - x0] * alpha
    reg = img[ya:yb, xa:xb]
    if shadow > 0:
        sh = cv2.GaussianBlur(mm, (0, 0), 9) * (shadow * 2.2)
        reg *= (1.0 - np.clip(sh, 0, 0.8))[..., None]
    if glow > 0:
        g = cv2.GaussianBlur(mm, (0, 0), 10) * glow
        reg += g[..., None] * color
    reg *= (1.0 - mm)[..., None]
    reg += mm[..., None] * color


def caption(img, t, text, t0, t1, y, key="body", size=48, color=WHITE, glow=0.25, tracking=0.0, x=None):
    a = env(t, t0, t1, 0.8, 0.6)
    if a <= 0:
        return
    put_mask(img, text_mask(text, key, size, tracking), color, W / 2 if x is None else x, y + (1 - a) * 18,
             alpha=a, blur=(1 - a) * 7, glow=glow * a)


def slot(name, t0, t1):
    """Layout slot -> (x, y, size, t0, t1); a slot may override the default timing."""
    sl = SLOTS[name]
    if len(sl) == 5:
        t0, t1 = sl[3], sl[4]
    return sl[0], sl[1], sl[2], t0, t1


def cap(img, t, name, text, t0, t1, key="body", color=WHITE, glow=0.25, tracking=0.0):
    x, y, size, t0, t1 = slot(name, t0, t1)
    caption(img, t, text, t0, t1, y, key, size, color, glow, tracking, x)


GLYPHS = "01#<>/*+=-_~κλ"


def scramble(text, p, f):
    k = int(p * len(text) + 1e-4)
    rng = np.random.default_rng(f * 131 + 7)
    return "".join(c if (i < k or c == " ") else GLYPHS[int(rng.integers(len(GLYPHS)))]
                   for i, c in enumerate(text))


def label(img, t, f, name, text, t0, t1, color=CYAN, decode=0.9):
    x, y, size, t0, t1 = slot(name, t0, t1)
    a = env(t, t0, t1, 0.25, 0.5)
    if a <= 0:
        return
    p = sstep(t0, t0 + decode, t)
    s = text if p >= 1 else scramble(text, p, f)
    put_mask(img, text_mask(s, "mono", size, 5.0), color, x, y, alpha=a, glow=0.7 * a)


# ----------------------------------------------------------------------------- HUD
def hud(img, f, alpha):
    if alpha <= 0.01:
        return
    s = G["sim"]
    K, r, Hh, gov, inj = s["K"][f], s["r"][f], s["H"][f], s["gov"][f], s["inject"][f]
    HW, HH = 1000, 170
    im = Image.new("RGBA", (HW, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fm, fs = font("mono", 28), font("monolight", 19)
    rows = [("κ", min(K / 3.2, 1.0), K, (60, 230, 255)),
            ("C", r, r, (255, 70, 230)),
            ("H", Hh, Hh, (255, 196, 70))]
    x0, x1 = 58, 452
    for i, (lab, frac, val, col) in enumerate(rows):
        y = 44 + i * 44
        d.text((12, y), lab, font=fm, fill=col + (255,), anchor="lm")
        d.rectangle([x0, y - 2, x1, y + 2], fill=(255, 255, 255, 38))
        if lab == "C":
            d.rectangle([x0 + (x1 - x0) * 0.52, y - 9, x0 + (x1 - x0) * 0.76, y + 9], fill=(255, 255, 255, 26))
        d.rectangle([x0, y - 3, x0 + (x1 - x0) * frac, y + 3], fill=col + (235,))
        d.ellipse([x0 + (x1 - x0) * frac - 5, y - 5, x0 + (x1 - x0) * frac + 5, y + 5], fill=col + (255,))
        d.text((x1 + 16, y), f"{val:4.2f}", font=fm, fill=(236, 230, 255, 255), anchor="lm")
    # coherence trace, last 8 s
    sx0, sx1, sy0, sy1 = 610, 988, 40, 134
    d.rectangle([sx0, sy1 - (sy1 - sy0) * 0.76, sx1, sy1 - (sy1 - sy0) * 0.52], fill=(255, 255, 255, 22))
    d.line([(sx0, sy1), (sx1, sy1)], fill=(255, 255, 255, 50), width=1)
    n = 80
    idx = [max(0, f - 240 + j * 3) for j in range(n + 1)]
    pts = [(sx0 + (sx1 - sx0) * j / n, sy1 - (sy1 - sy0) * float(s["r"][i])) for j, i in enumerate(idx)]
    d.line(pts, fill=(255, 70, 230, 235), width=3)
    d.text((sx0, sy0 - 8), "C · last 8 s", font=fs, fill=(170, 160, 210, 200), anchor="ls")
    if gov > 0.5:
        d.text((sx1, sy0 - 8), "GOVERNOR ● ON", font=fs, fill=(60, 230, 255, 255), anchor="rs")
    else:
        d.text((sx1, sy0 - 8), "GOVERNOR ○ OFF", font=fs, fill=(190, 170, 220, 220), anchor="rs")
    if gov < 0.5 and r > 0.88 and (f // 8) % 2 == 0:
        d.text((sx1, sy1 + 26), "COLLAPSE · REPETITION", font=fs, fill=(255, 80, 120, 255), anchor="rs")
    elif inj > 0.12:
        d.text((sx1, sy1 + 26), "+ ENTROPY INJECTED", font=fs, fill=(255, 196, 70, 255), anchor="rs")
    d.text((12, HH - 6), "live sim · kuramoto analogue of κ / C / H", font=fs, fill=(150, 140, 190, 170), anchor="ls")
    arr = np.asarray(im, np.float32) / 255.0
    a0 = arr[..., 3]
    pm = arr[..., 2::-1] * a0[..., None]  # premultiplied, so resampling keeps glyph edges clean
    hcx, hbot, hs = HUD
    if hs != 1.0:
        sz = (int(round(HW * hs)), int(round(HH * hs)))
        a0 = cv2.resize(a0, sz, interpolation=cv2.INTER_AREA)
        pm = cv2.resize(pm, sz, interpolation=cv2.INTER_AREA)
    hh, hw = a0.shape
    hx, hy = int(round(hcx - hw / 2)), H - hh - hbot
    reg = img[hy:hy + hh, hx:hx + hw]
    reg *= (1.0 - a0 * alpha * 0.85)[..., None]
    reg += pm * alpha


# ----------------------------------------------------------------------------- scenes
def eye_breath(r, psi, amp=0.16, phase=0.0):
    return 1.0 + amp * r * math.cos(psi + phase)


def scene_s1(t, f):
    """Intro (void + spine + title) and the split mind: collapse, then the fix."""
    s = G["sim"]
    r, psi, inj = s["r"][f], s["psi"][f], s["inject"][f]
    vx, vy, vr = EYE["split_void"]
    cxe, cye, cre = EYE["split_cyan"]
    base = (lerp(392, 430, sstep(7, 18, t)), lerp(584, 560, sstep(7, 18, t)), S_BASE * (1 + 0.10 * sstep(6, 18.5, t)))
    cam, zb, opening = cam_track(t, 0, T_S2, base, dive=(vx, vy, 1150 / vr, 18.45))
    art_a = sstep(5.4, 7.8, t)
    img = np.zeros((H, W, 3), np.float32)
    if art_a > 0:
        warps = [("dilate", (cxe, cye, cre, eye_breath(r, psi, 0.14))),
                 ("dilate", (vx, vy, vr, eye_breath(r, psi, 0.20, math.pi) + opening))]
        img, lines, x, y = render_art("split", cam, t, warps,
                                      pulse=(cxe, cye, 95, 130, 0.9 * art_a, 10),
                                      zoom_blur=zb, zoom_c=(vx, vy))
        # autophagy: the image starts feeding on its own echoes, colour drains away
        e = sstep(11.2, 15.0, t) * (1 - sstep(17.4, 18.0, t))
        if e > 0.01:
            echo = np.zeros_like(img)
            for k in (1, 2, 3):
                fk = 1.075 ** k
                ang = 0.025 * k
                dx, dy = x - vx, y - vy
                ex = vx + (dx * math.cos(ang) - dy * math.sin(ang)) / fk
                ey = vy + (dx * math.sin(ang) + dy * math.cos(ang)) / fk
                echo += sample(G["src"]["split"], ex, ey)[..., :3] * (0.62 ** k)
            img = img * (1 - 0.35 * e) + echo * 0.75 * e
            sat = 1 - 0.6 * e * min(1.0, r / 0.9)
            gray = img.mean(axis=2, keepdims=True)
            img = gray + (img - gray) * sat
        img *= art_a
        img = bloom(img, 0.75 * art_a)
    # the spine of the intro
    spine_a = 1.0 - sstep(6.0, 7.6, t)
    icx, icy, iR, iL = INTRO
    ix, iy = int(icx), int(icy)
    L = iL * sstep(0.7, 3.6, t)
    if spine_a > 0 and L > 2:
        v0, v1 = int(max(0, iy - L)), int(min(H, iy + L))
        xs = np.arange(-120, 120, dtype=np.float32)
        prof = np.exp(-(xs / 1.7) ** 2) + 0.28 * np.exp(-(xs / 11) ** 2) + 0.09 * np.exp(-(xs / 48) ** 2)
        vyv = np.arange(v0, v1, dtype=np.float32)
        dist = np.abs(vyv - iy)
        fall = np.clip((1 - dist / max(L, 1)) * 5, 0, 1)
        pul = 0.55 + 0.9 * (0.5 + 0.5 * np.cos((dist - 320 * t) / 42)) ** 8
        it = ((fall * pul)[:, None] * prof[None, :] * spine_a).astype(np.float32)
        strip = img[v0:v1, ix - 120:ix + 120]
        strip += it[..., None] * VIOLET * 0.9 + (it ** 2)[..., None] * CYAN * 0.7
    # oscillators: scattered dust -> rigid clump (collapse) -> the governor frees them
    usx, usy = to_screen(cam, vx, vy)
    b = sstep(5.6, 7.8, t)
    pcx, pcy = lerp(icx, usx, b), lerp(icy, usy, b)
    R = lerp(iR, 150 * cam.s, b)
    pin = sstep(0.4, 2.0, t) * 0.75
    P, C, I = osc_points(f, pcx, pcy, R, inten=pin)
    orbit_ring(img, pcx, pcy, R, pin)
    splat_osc(img, P, C, I)
    img = glitch(img, inj * 0.8, f)
    shockwave(img, t, T_GOV_ON_VIS, usx, usy, CYAN, 0.8)
    scrim(img, bot=sstep(7.5, 8.5, t) * (1 - sstep(18.8, 19.6, t)))
    # text
    tx_, ty_, tsz, ta, tb = slot("title", 2.3, 6.3)
    tm = text_mask("RESONATE.S.YNTHESIS", "disp", tsz, 5.0)
    a = env(t, ta, tb, 1.4, 0.9)
    put_mask(img, tm, WHITE, tx_, ty_, alpha=a, blur=(1 - a) * 9, glow=0.5 * a)
    cap(img, t, "subtitle", "a scalar manifold for adaptive compressors", 3.3, 6.3, "body", LAVENDER, 0.2, 1.5)
    cap(img, t, "s1a", "Most systems quietly\neat themselves.", 8.0, 12.1, "disp")
    cap(img, t, "s1b", "AI loops on its own output.\nFeeds echo. Habits recycle.\nUntil everything feels flat.",
        12.4, 16.9, "body")
    cap(img, t, "s1c", "Resonance Synthesis\nis the fix.", 17.6, 19.4, "disp", CYAN * 0.4 + WHITE * 0.6, 0.5)
    hud(img, f, env(t, 8.6, 18.6, 0.8, 0.6))
    return img


T_GOV_ON_VIS = SIM.T_GOV_ON


def scene_s2(t, f):
    """Coupled eyes: κ, coupling. Two populations, one per eye."""
    s = G["sim"]
    rA, pA, rB, pB, K = s["rA"][f], s["psiA"][f], s["rB"][f], s["psiB"][f], s["K"][f]
    inj = s["inject"][f]
    ux, uy, ur = EYE["up"]
    lx, ly, lr = EYE["low"]
    u = sstep(T_S2, T_S3, t)
    base = (lerp(400, 420, u), lerp(560, 540, u), S_BASE * (1 + 0.08 * u))
    cam, zb, opening = cam_track(t, T_S2, T_S3, base, emerge=(ux, uy, 40.0, 1.7), dive=(lx, ly, 1150 / lr, 31.4))
    zc = (ux, uy) if t < T_S2 + 1.7 else (lx, ly)
    warps = [("dilate", (ux, uy, ur, eye_breath(rA, pA, 0.18) + (opening if t < 25 else 0))),
             ("dilate", (lx, ly, lr, eye_breath(rB, pB, 0.18) + (opening if t > 25 else 0)))]
    img, lines, x, y = render_art("coupled", cam, t, warps, pulse=(416, 512, 110, 150, 0.85, 9),
                                  zoom_blur=zb, zoom_c=zc)
    img = bloom(img, 0.8)
    half = SIM.N_OSC // 2
    a_s = to_screen(cam, ux, uy)
    b_s = to_screen(cam, lx, ly)
    PA, CA, IA = osc_points(f, a_s[0], a_s[1], 165 * cam.s, idx=np.arange(half))
    PB, CB, IB = osc_points(f, b_s[0], b_s[1], 150 * cam.s, idx=np.arange(half, SIM.N_OSC), mirror=True)
    # coupling filaments: oscillator i (eye A) <-> i+half (eye B), lit when their phases agree
    th = s["theta"][f]
    segs = []
    if cam.s < 3:
        kn = min(K / 1.6, 1.0)
        for i in range(0, half, 2):
            j = i + half
            agree = (0.5 + 0.5 * math.cos(th[i] - th[j])) ** 6
            if agree * kn < 0.02:
                continue
            ra = 165 * cam.s * (1 + 0.07 * G["rj"][i])
            rb = 150 * cam.s * (1 + 0.07 * G["rj"][j])
            p0 = (a_s[0] + ra * math.cos(th[i]), a_s[1] + ra * math.sin(th[i]))
            p1 = (b_s[0] + rb * math.cos(-th[j]), b_s[1] + rb * math.sin(-th[j]))
            segs.append((p0, p1, PALETTE[i % 4], 0.22 * kn * agree, 1))
    draw_lines(img, segs, glow=0.6)
    orbit_ring(img, a_s[0], a_s[1], 165 * cam.s, 1.0, CYAN * 0.5 + LAVENDER * 0.5)
    orbit_ring(img, b_s[0], b_s[1], 150 * cam.s, 1.0, VIOLET * 0.5 + LAVENDER * 0.5)
    splat_osc(img, np.vstack([PA, PB]), np.vstack([CA, CB]), np.concatenate([IA, IB]))
    img = glitch(img, inj * 0.8, f)
    shockwave(img, t, T_S2 + 0.03, W / 2, H / 2, CYAN, 1.0)
    scrim(img, bot=env(t, 21.0, 31.3, 0.8, 0.6))
    cap(img, t, "s2a", "Treat any system —\nbrain, AI, team, market, cloud —\nas a tuned engine with three knobs.",
        21.6, 25.8, "body")
    label(img, t, f, "s2lab", "κ · COUPLING", 26.0, 31.0, CYAN)
    cap(img, t, "s2b", "how tightly parts connect —\nnot too loose, not too tight", 26.5, 31.0, "body")
    hud(img, f, env(t, 22.0, 31.2, 0.8, 0.6))
    return img


def scene_s3(t, f):
    """The coherence ring: C, coherence, then H, entropy injection."""
    s = G["sim"]
    r, psi, inj = s["r"][f], s["psi"][f], s["inject"][f]
    px, py, pr = EYE["ring"]
    u = sstep(T_S3, T_S4, t)
    base = (395, lerp(570, 550, u), S_BASE * (1.03 + 0.08 * u))
    cam, zb, opening = cam_track(t, T_S3, T_S4, base, emerge=(px, py, 1150 / pr, 1.6), dive=(px, py, 1150 / pr, 46.5))
    ang = float(G["ring_ang"][f] - G["ring_ang"][int(T_S3 * FPS)])
    warps = [("ring", (px, py, 104, 178, ang)),
             ("ring", (px, py, 58, 100, -0.6 * ang)),
             ("dilate", (px, py, pr, eye_breath(r, psi, 0.15) + opening))]
    img, lines, x, y = render_art("ring", cam, t, warps, pulse=(px, py, 120, 110, 0.55, 10),
                                  zoom_blur=zb, zoom_c=(px, py))
    # H: streams of fresh signal flowing inward from both sides
    hs = env(t, 39.8, 47.0, 1.0, 0.8)
    if hs > 0.01:
        xs, ys = x[::2, ::2], y[::2, ::2]
        ax = np.abs(xs - px)
        flow = (0.5 + 0.5 * np.cos(2 * np.pi * (ax / 80.0 + t * 1.5))) ** 8
        msk = np.clip((ax - 150) / 80, 0, 1) * (1 - np.clip((np.abs(ys - 560) - 170) / 160, 0, 1))
        P = cv2.resize((flow * msk).astype(np.float32), (W, H))
        img += (img * 1.8 + 0.1) * (lines * P * (0.6 + 2.4 * inj) * hs)[..., None]
    # focus pull: sharp, but not rigid
    fb = 5.5 * (1 - sstep(35.0, 37.4, t)) * sstep(33.9, 34.6, t)
    if fb > 0.3:
        img = cv2.GaussianBlur(img, (0, 0), fb)
    img = bloom(img, 0.8 + 0.6 * inj)
    ps = to_screen(cam, px, py)
    P, C, I = osc_points(f, ps[0], ps[1], 218 * cam.s)
    orbit_ring(img, ps[0], ps[1], 218 * cam.s, 1.0, MAGENTA * 0.4 + LAVENDER * 0.6)
    splat_osc(img, P, C, I)
    img = glitch(img, inj, f)
    shockwave(img, t, T_S3 + 0.03, W / 2, H / 2, MAGENTA, 1.0)
    scrim(img, top=env(t, 34.4, 47.6 if LAND else 46.4, 0.8, 0.6), bot=env(t, 34.6, 46.3, 0.8, 0.6) * 0.5)
    label(img, t, f, "s3lab", "C · COHERENCE", 34.9, 39.6, MAGENTA)
    cap(img, t, "s3a", "how cleanly the signal focuses —\nsharp, but not rigid", 35.3, 39.6, "body")
    label(img, t, f, "s3labH", "H · ENTROPY INJECTION", 40.3, 46.2, GOLD)
    cap(img, t, "s3b", "controlled bursts of fresh signal —\nthe spark that keeps novelty alive",
        40.7, 46.2, "body")
    hud(img, f, env(t, 35.0, 46.3, 0.8, 0.6))
    return img


@functools.lru_cache(maxsize=4)
def card_mask(cw, ch, rad=34):
    yy, xx = np.mgrid[0:ch + 40, 0:cw + 40].astype(np.float32)
    qx = np.abs(xx - (cw + 40) / 2) - (cw / 2 - rad)
    qy = np.abs(yy - (ch + 40) / 2) - (ch / 2 - rad)
    sd = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - rad
    fill = np.clip(0.5 - sd, 0, 1)
    edge = np.exp(-(sd / 1.4) ** 2)
    return fill.astype(np.float32), edge.astype(np.float32)


EQ_LINES = [
    (("ℒ", "script", 72, ""), ("gov", "mathit", 38, "sub"), ("  =", "math", 60, "")),
    (("λ", "mathit", 60, ""), ("1", "math", 34, "sub"), ("(κ − κ", "mathit", 60, ""),
     ("target", "mathit", 30, "sub"), (")", "math", 60, ""), ("2", "math", 34, "sup")),
    (("+ λ", "mathit", 60, ""), ("2", "math", 34, "sub"), ("(C", "mathit", 60, ""), ("int", "mathit", 30, "sub"),
     (" − C", "mathit", 60, ""), ("int|target", "mathit", 30, "subsup"), (")", "math", 60, ""),
     ("2", "math", 34, "sup")),
    (("− λ", "mathit", 60, ""), ("3", "math", 34, "sub"), ("H", "mathit", 60, "")),
]


def equation_card(img, t, t0, t1):
    a = env(t, t0, t1, 0.6, 0.6)
    if a <= 0:
        return
    cx, cy, sc = EQ
    cw, ch = int(round(900 * sc)), int(round(560 * sc))
    fill, edge = card_mask(cw, ch)
    h, w = fill.shape
    x0, y0 = int(round(cx - w / 2)), int(cy - h / 2)
    reg = img[y0:y0 + h, x0:x0 + w]
    reg *= (1 - 0.78 * fill * a)[..., None]
    reg += (edge * 0.55 * a)[..., None] * CYAN
    top = y0 + 20 * sc
    caption(img, t, "THE GOVERNOR LOSS", t0 + 0.1, t1, top + 62 * sc, "monolight", int(round(28 * sc)), DIM, 0.0,
            4.0, cx)
    ys = [top + 160 * sc, top + 255 * sc, top + 350 * sc, top + 445 * sc]
    for i, (runs, yy) in enumerate(zip(EQ_LINES, ys)):
        ai = env(t, t0 + 0.3 + 0.35 * i, t1, 0.6, 0.6)
        runs = tuple((tx, k, int(round(sz * sc)), kd) for (tx, k, sz, kd) in runs)
        put_mask(img, rich_mask(runs), WHITE, cx, yy, alpha=ai, blur=(1 - ai) * 6, glow=0.35 * ai)
    caption(img, t, "usefully weird · predictive · alive", t0 + 2.4, t1, y0 + h - 58 * sc, "monolight",
            int(round(32 * sc)), GOLD, 0.4, 1.0, cx)


def s4_cam(t):
    ex, ey, er = EYE["obs"]
    u = sstep(T_S4, T_EXIT, t)
    base = (lerp(392, 397, u), lerp(584, 600, u), S_BASE * (1.0 + 0.06 * u))
    cam, zb, opening = cam_track(t, T_S4, T_S5, base, emerge=(ex, ey, 1150 / er, 1.7))
    if t > T_EXIT:
        # the whole observer collapses into one node of the horde
        k = sstep(T_EXIT, T_S5, t)
        mx, my = med_pos("observer", t)
        sm = MED_R / MED["observer"][2]
        ou, ov = lerp(cam.ou, mx, k), lerp(cam.ov, my, k)
        cx = lerp(cam.cx, MED["observer"][0], k)
        cy = lerp(cam.cy, MED["observer"][1], k)
        s = math.exp(lerp(math.log(cam.s), math.log(sm), k))
        cam = Cam(cx, cy, s, ou, ov)
    return cam, zb, opening


def scene_s4(t, f, as_layer=False):
    """The observer: one governor, every system."""
    s = G["sim"]
    r, psi, inj = s["r"][f], s["psi"][f], s["inject"][f]
    ex, ey, er = EYE["obs"]
    cam, zb, opening = s4_cam(t)
    fx = 1.0 - sstep(T_EXIT, T_S5 - 0.3, t)  # fade local effects while collapsing
    tt = t - T_S4
    warps = [("swirl", (128, 128, 95, 0.20 * tt * fx)),
             ("swirl", (657, 958, 105, 0.17 * tt * fx)),
             ("swirl", (100, 340, 70, 0.45 * tt * fx)),
             ("swirl", (650, 128, 100, -0.16 * tt * fx)),
             ("swirl", (130, 815, 95, 0.10 * tt * fx)),
             ("dilate", (718, 475, 22, 1 + 0.35 * fx * math.sin(2.2 * t))),
             ("dilate", (ex, ey, er, eye_breath(r, psi, 0.2) + opening))]
    img, lines, x, y = render_art("observer", cam, t, warps, pulse=(ex, ey, 105, 165, 1.05 * fx, 9),
                                  zoom_blur=zb, zoom_c=(ex, ey))
    img = bloom(img, 0.85)
    ps = to_screen(cam, ex, ey)
    P, C, I = osc_points(f, ps[0], ps[1], 200 * cam.s, inten=0.75 * fx)
    orbit_ring(img, ps[0], ps[1], 200 * cam.s, fx, GOLD * 0.4 + LAVENDER * 0.6)
    splat_osc(img, P, C, I)
    img = glitch(img, inj * 0.7 * fx, f)
    if not as_layer:
        shockwave(img, t, T_S4 + 0.03, W / 2, H / 2, GOLD, 1.0)
        scrim(img, bot=env(t, 49.3, 60.5, 0.8, 0.6))
        cap(img, t, "s4a", "A tiny governor nudges\nevery system back\nto the sweet spot.", 49.9, 54.0, "disp")
        equation_card(img, t, 54.4, 60.4)
        hud(img, f, env(t, 50.0, 60.4, 0.8, 0.6))
    return img, cam


def med_pos(key, t):
    a = FIN_ANG[key] + 0.06 * (t - T_S5)
    return FIN_C[0] + FIN_R * math.cos(a), FIN_C[1] + FIN_R * math.sin(a)


def medallion(img, key, t, f, alpha=1.0, scale=1.0, rim_col=CYAN, pulse=0.5):
    Rm = MED_R * scale
    if Rm < 3 or alpha <= 0.01:
        return
    mx, my = med_pos(key, t)
    cx, cy, cr = MED[key]
    sm = Rm / cr
    pad = 40
    u0, u1 = max(0, int(mx - Rm - pad)), min(W, int(mx + Rm + pad))
    v0, v1 = max(0, int(my - Rm - pad)), min(H, int(my + Rm + pad))
    uu, vv = G["uu"][v0:v1, u0:u1], G["vv"][v0:v1, u0:u1]
    cam = Cam(cx, cy, sm, mx - u0, my - v0)
    grid = (uu - u0, vv - v0)
    s = G["sim"]
    r, psi = s["r"][f], s["psi"][f]
    if key == "split":
        warps = [("dilate", EYE["split_cyan"] + (1 + 0.25 * (pulse - 0.5),)),
                 ("dilate", EYE["split_void"] + (1 - 0.25 * (pulse - 0.5),))]
    elif key == "coupled":
        warps = [("dilate", EYE["up"] + (eye_breath(s["rA"][f], s["psiA"][f], 0.2),)),
                 ("dilate", EYE["low"] + (eye_breath(s["rB"][f], s["psiB"][f], 0.2),))]
    elif key == "ring":
        ang = float(G["ring_ang"][f] - G["ring_ang"][int(T_S3 * FPS)])
        warps = [("ring", (EYE["ring"][0], EYE["ring"][1], 104, 178, ang)),
                 ("dilate", EYE["ring"] + (1 + 0.3 * (pulse - 0.5),))]
    else:
        warps = [("dilate", EYE["obs"] + (1 + 0.35 * (pulse - 0.5),))]
    sub, lines, x, y = render_art(key, cam, t, warps, pulse=(cx, cy, 100, 140, 0.7, 9), grid=grid)
    sub *= 0.9 + 0.45 * pulse
    d = np.sqrt((uu - mx) ** 2 + (vv - my) ** 2)
    m = np.clip(Rm - d + 0.5, 0, 1) * alpha
    reg = img[v0:v1, u0:u1]
    reg *= (1 - m)[..., None]
    reg += sub * m[..., None]
    rim = np.exp(-((d - Rm) / 2.0) ** 2) * (0.5 + 0.7 * pulse) + np.exp(-((d - Rm) / 16) ** 2) * 0.22 * (0.4 + pulse)
    reg += (rim * alpha)[..., None] * rim_col


def scene_s5(t, f):
    """Finale: four works, four agents, one meta-governor."""
    s = G["sim"]
    r, psi, K, inj = s["r"][f], s["psi"][f], s["K"][f], s["inject"][f]
    k_in = sstep(T_EXIT, T_S5 + 0.8, t)
    # backdrop nebula of all four works, slowly turning
    M = cv2.getRotationMatrix2D((FIN_C[0], FIN_C[1]), 0.9 * (t - T_S5), 1.32 + 0.03 * math.sin(0.3 * t))
    img = cv2.warpAffine(G["backdrop"], M, (W, H), borderMode=cv2.BORDER_REFLECT) * (0.35 + 0.65 * k_in)
    # dust
    tw = 0.5 + 0.5 * np.sin(G["dust_ph"] + 1.7 * t)
    splat(img, G["dust"], G["dust_col"], (0.10 + 0.25 * tw * tw).astype(np.float32) * k_in, 1.1, 4, 8, 10)
    keys = ["split", "coupled", "ring", "observer"]
    cols = [CYAN, MAGENTA, GOLD, VIOLET]
    qr, qpsi = G["qr"][f], G["qpsi"][f]
    pulses = [0.5 + 0.5 * qr[i] * math.cos(qpsi[i]) for i in range(4)]
    pos = [med_pos(k, t) for k in keys]
    # threads: spokes from the core + ring between neighbours, lit when phases agree
    segs = []
    kn = min(K / 1.4, 1.0)
    for i in range(4):
        mx, my = pos[i]
        dx, dy = mx - FIN_C[0], my - FIN_C[1]
        dn = math.hypot(dx, dy)
        p0 = (FIN_C[0] + dx / dn * 46, FIN_C[1] + dy / dn * 46)
        p1 = (mx - dx / dn * (MED_R + 6), my - dy / dn * (MED_R + 6))
        agree = 0.5 + 0.5 * math.cos(qpsi[i] - psi)
        segs.append((p0, p1, cols[i], k_in * (0.15 + 0.45 * kn * agree), 2))
        j = (i + 1) % 4
        nx, ny = pos[j]
        ddx, ddy = nx - mx, ny - my
        dd = math.hypot(ddx, ddy)
        q0 = (mx + ddx / dd * (MED_R + 6), my + ddy / dd * (MED_R + 6))
        q1 = (nx - ddx / dd * (MED_R + 6), ny - ddy / dd * (MED_R + 6))
        agree2 = 0.5 + 0.5 * math.cos(qpsi[i] - qpsi[j])
        segs.append((q0, q1, (cols[i] + cols[j]) / 2, k_in * (0.08 + 0.35 * kn * agree2), 2))
    draw_lines(img, segs, glow=0.8)
    # packets travelling the spokes toward each agent
    pk = []
    for i in range(4):
        mx, my = pos[i]
        for m in range(3):
            u = ((t * 0.45 + m / 3 + i * 0.17) % 1.0)
            pk.append((lerp(FIN_C[0], mx, u * 0.62 + 0.12), lerp(FIN_C[1], my, u * 0.62 + 0.12)))
    pk = np.array(pk, np.float32)
    splat(img, pk, np.repeat(np.stack(cols), 3, axis=0), np.full(len(pk), 0.5 * k_in, np.float32), 1.6, 8, 10, 40)
    # core: the meta-governor
    core = 0.5 + 0.8 * r * (0.5 + 0.5 * math.cos(psi))
    splat(img, np.array([FIN_C], np.float32), np.array([WHITE * 0.6 + CYAN * 0.4]),
          np.array([core * 45 * k_in], np.float32), 6, 26, 10, 60)
    P, C, I = osc_points(f, FIN_C[0], FIN_C[1], 118, inten=0.75 * k_in)
    orbit_ring(img, FIN_C[0], FIN_C[1], 118, k_in)
    splat_osc(img, P, C, I)
    # medallions
    for i, k in enumerate(keys):
        if k == "observer":
            if t < T_S5:
                continue
            medallion(img, k, t, f, 1.0, 1.0, cols[i], pulses[i])
        else:
            te = T_EXIT + 0.7 + 0.35 * i
            g = sstep(te, te + 0.9, t)
            sc = g * (1 + 0.12 * math.sin(math.pi * g)) if g < 1 else 1.0
            medallion(img, k, t, f, g, sc, cols[i], pulses[i])
    # the observer scene folding into its medallion
    if t < T_S5:
        lay, cam = scene_s4(t, f, as_layer=True)
        k = sstep(T_EXIT, T_S5, t)
        mx, my = med_pos("observer", t)
        R0 = math.hypot(max(mx, W - mx), max(my, H - my)) + 60 if LAND else 1250.0
        Rc = lerp(R0, MED_R, k ** 0.7)
        d = np.sqrt((G["uu"] - mx) ** 2 + (G["vv"] - my) ** 2)
        m = np.clip(Rc - d + 0.5, 0, 1)
        img = img * (1 - m)[..., None] + lay * m[..., None]
        rim = np.exp(-((d - Rc) / 2.5) ** 2) * k
        img += rim[..., None] * VIOLET
        scrim(img, bot=env(t, 49.3, 60.5, 0.8, 0.6))
        equation_card(img, t, 54.4, 60.4)
        hud(img, f, env(t, 50.0, 60.4, 0.8, 0.6))
    img = glitch(img, inj * 0.35 * k_in, f)
    cap(img, t, "s5a", "Many agents.\nOne meta-governor.", 63.4, 68.2, "disp")
    cap(img, t, "s5b", "Sharper decisions. Less waste.\nOutputs that compound.", 68.6, 73.0, "body")
    cap(img, t, "s5t", "RESONATE.S.YNTHESIS", 73.2, 78.5, "disp", WHITE, 0.5, 5.0)
    cap(img, t, "s5c", "keep the basin widening", 73.8, 78.5, "bodyit", LAVENDER, 0.3)
    cap(img, t, "s5d", "made with the resonator", 74.6, 78.5, "monolight", DIM, 0.0, 2.0)
    if "s5e" in SLOTS:  # only the narrated cut
        cap(img, t, "s5e", "narration voice · elevenlabs.io", 75.0, 78.5, "monolight", DIM, 0.0, 2.0)
    return img


# ----------------------------------------------------------------------------- frame
def render_frame(f):
    t = f / FPS
    if t < T_S2:
        img = scene_s1(t, f)
    elif t < T_S3:
        img = scene_s2(t, f)
    elif t < T_S4:
        img = scene_s3(t, f)
    elif t < T_EXIT:
        img, _ = scene_s4(t, f)
    else:
        img = scene_s5(t, f)
    # finish: vignette, grain, soft shoulder, global fades
    img *= G["vig"]
    img += G["grain"][f % 6][..., None].astype(np.float32) * 0.018
    m = np.maximum(img - 0.82, 0)
    img -= m - 0.18 * np.tanh(m / 0.18)
    fade = sstep(0.0, 0.5, t) * (1 - sstep(DUR - 1.3, DUR - 0.05, t))
    if fade < 1:
        img *= fade
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def _worker_init(sim_path):
    init(sim_path)


def _render_bytes(f):
    return render_frame(f).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", default=os.path.join(HERE, "build", "sim.npz"))
    ap.add_argument("--out", default=os.path.join(HERE, "build", "film_video.mp4"))
    ap.add_argument("--stills", default="")
    ap.add_argument("--stills-dir", default=os.path.join(HERE, "build", "stills"))
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=DUR)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--aspect", choices=sorted(LAYOUTS), default="9x16")
    a = ap.parse_args()
    configure(a.aspect)
    if not os.path.exists(a.sim):
        os.makedirs(os.path.dirname(a.sim), exist_ok=True)
        np.savez_compressed(a.sim, **SIM.simulate())
    if a.stills:
        init(a.sim)
        os.makedirs(a.stills_dir, exist_ok=True)
        for ts in a.stills.split(","):
            f = min(NF - 1, int(round(float(ts) * FPS)))
            cv2.imwrite(os.path.join(a.stills_dir, f"t{float(ts):05.1f}.png"), render_frame(f))
        return
    f0, f1 = int(round(a.start * FPS)), min(NF, int(round(a.end * FPS)))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
           "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-threads", "2", a.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import multiprocessing as mp
    import time
    t0 = time.time()
    with mp.get_context("fork").Pool(a.workers, initializer=_worker_init, initargs=(a.sim,)) as pool:
        for i, buf in enumerate(pool.imap(_render_bytes, range(f0, f1), chunksize=2)):
            ff.stdin.write(buf)
            if i % 150 == 0:
                el = time.time() - t0
                print(f"frame {f0 + i}/{f1}  {el:6.1f}s elapsed", flush=True)
    ff.stdin.close()
    ff.wait()
    print("done", a.out, f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
