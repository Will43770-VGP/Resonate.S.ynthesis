#!/usr/bin/env python3
"""
Narration for the 16:9 (YouTube) cut.

The takes in assets/voiceover/ were generated with ElevenLabs (see takes.json for the voice,
model and per-word timings). This script

  * tightens a few long pauses inside takes (only where the gap is actually silent),
  * nudges two long lines slightly faster (rubberband time-stretch, pitch untouched),
  * levels every line to the same speech loudness and places it on the film's timeline,
  * rebuilds the music bed with the label blips moved to the landscape labels,
  * ducks the music under the voice (mids/highs more than lows) and mixes,
  * writes the mix (WAV) and timed subtitles (SRT) built from the word timings.

The mix is brought to YouTube's -14 LUFS (linear gain + look-ahead peak limiter, -1.5 dBTP).

    python3 voiceover.py build/sim.npz build/soundtrack_16x9.wav build/narration_16x9.srt
"""
import json
import os
import subprocess
import sys

import numpy as np

import audio as A

HERE = os.path.dirname(os.path.abspath(__file__))
VO_DIR = os.path.join(os.path.dirname(HERE), "assets", "voiceover")
SR = A.SR
N = A.N

# the decode blips follow the landscape cut's labels (render.py SLOTS_16x9)
BLIPS_16x9 = [(29.0, 0.9, 1318.5), (34.9, 0.9, 1046.5), (40.9, 0.9, 1567.98)]

SCRIPT = {
    "L01": "Resonance Synthesis. A scalar manifold for adaptive compressors.",
    "L02": "Most systems today quietly eat themselves.",
    "L03": "AI loops on its own output. Feeds echo. Habits recycle… until everything feels flat.",
    "L04": "Resonance Synthesis is the fix.",
    "L05": "Treat any system — a brain, an AI, a team, a market, the cloud — as a tuned engine, with three knobs.",
    "L06": "Coupling. How tightly the parts connect. Not too loose… not too tight.",
    "L07": "Coherence. How cleanly the signal focuses. Sharp — but not rigid.",
    "L08": "Entropy injection. Controlled bursts of fresh data — the spark that keeps novelty alive.",
    "L09": "A tiny governor constantly nudges the system back to the sweet spot…",
    "L10": "so it stays usefully weird, predictive, and alive — instead of collapsing into repetition, or noise.",
    "L11": "Many agents. One meta-governor.",
    "L12": "Sharper decisions. Less wasted energy. Outputs that actually compound.",
    "L13": "Let's keep the basin widening.",
}

# take, start on the film timeline (s), tempo, pauses to tighten: word index after which the gap is cut,
# or (index, seconds of pause to keep)
CUES = [
    ("L01", 1.10, 1.00, []),
    ("L02", 6.60, 1.00, []),
    ("L03", 10.45, 1.00, [5]),       # "output. | Feeds"
    ("L04", 18.40, 1.00, []),
    ("L05", 21.25, 1.08, [2, 13]),   # "system | — a brain", "cloud | — as"
    ("L06", 29.42, 1.04, [5]),       # "connect. | Not"
    ("L07", 35.05, 1.00, [(0, 0.30), 6]),  # "Coherence. | How" (keep 0.3 s), "Sharp | — but"
    ("L08", 41.00, 1.04, [6]),       # "data | — the"
    ("L09", 49.20, 1.00, []),
    ("L10", 54.30, 1.00, [7]),       # "alive | — instead"
    ("L11", 63.40, 1.00, []),
    ("L12", 68.40, 1.04, []),
    ("L13", 74.60, 1.00, []),
]
KEEP_GAP = 0.24       # seconds of pause kept when a gap is tightened
SPEECH_RMS_DB = -16.0  # per-line target, active-speech RMS
DUCK_HI_DB, DUCK_LO_DB = -8.5, -4.0
MUSIC_GAIN_DB = -3.5   # the bed sits under the narration
TARGET_LUFS = -14.0


def decode(path, tempo=1.0, pre=None):
    """mp3 -> mono float32 at SR, high-passed; optional time-stretch."""
    if pre is None:
        cmd = ["ffmpeg", "-v", "error", "-i", path, "-af", "highpass=f=70", "-ac", "1", "-ar", str(SR),
               "-f", "f32le", "-"]
        x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()
    else:
        x = pre
    if abs(tempo - 1.0) > 1e-3:
        cmd = ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
               "-af", f"rubberband=tempo={tempo}", "-f", "f32le", "-"]
        x = np.frombuffer(subprocess.run(cmd, input=x.tobytes(), capture_output=True, check=True).stdout,
                          np.float32).copy()
    return x


def frame_db(x, hop=0.01):
    n = int(hop * SR)
    m = len(x) // n
    f = x[: m * n].reshape(m, n)
    return 20 * np.log10(np.sqrt((f ** 2).mean(axis=1)) + 1e-9)


def tighten(x, words, after_idx):
    """Shorten the pause after word `after_idx`, cutting only from its quiet middle. Returns x, removed spans."""
    removed = []
    db = frame_db(x)
    floor = db.max() - 38.0
    for i, keep in sorted(((g, KEEP_GAP) if isinstance(g, int) else g for g in after_idx), reverse=True):
        g0, g1 = words[i][2], words[i + 1][1]
        # the next "word" may be a dash: skip to the next real word
        j = i + 1
        while words[j][0] in ("—", "–") and j + 1 < len(words):
            j += 1
        g1 = words[j][1]
        if g1 - g0 <= keep + 0.04:
            continue
        c0, c1 = g0 + keep / 2, g1 - keep / 2
        seg = db[int(c0 / 0.01): int(c1 / 0.01)]
        if len(seg) and seg.max() > floor:
            print(f"    gap after '{words[i][0]}' is not silent ({seg.max():.0f} dB) — left alone")
            continue
        a, b = int(c0 * SR), int(c1 * SR)
        xf = int(0.012 * SR)
        r = np.linspace(0, 1, xf, dtype=np.float32)
        joint = x[a - xf:a] * (1 - r) + x[b - xf:b] * r
        x = np.concatenate([x[:a - xf], joint, x[b:]])
        removed.append((c0, c1 - c0))
    return x, sorted(removed)


def map_time(t, removed, tempo):
    for (c0, d) in removed:
        if t > c0:
            t -= min(d, t - c0)
    return t / tempo


def level(x):
    db = frame_db(x)
    act = db > db.max() - 30
    n = int(0.01 * SR)
    m = len(db)
    fr = x[: m * n].reshape(m, n)[act]
    rms = np.sqrt((fr ** 2).mean())
    g = 10 ** (SPEECH_RMS_DB / 20) / (rms + 1e-9)
    y = x * g
    fi, fo = int(0.004 * SR), int(0.03 * SR)
    y[:fi] *= np.linspace(0, 1, fi)
    y[-fo:] *= np.linspace(1, 0, fo)
    return y


def lowpass_split(x, fc=220.0):
    L = x.shape[0]
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(L, 1 / SR)
    g = 1.0 / np.sqrt(1.0 + (f / fc) ** 8)
    lo = np.fft.irfft(X * g[:, None], n=L, axis=0)
    return lo, x - lo


def duck_env(vo, pre=0.15, post=0.38, att=0.07, rel=0.45):
    hop = 0.01
    db = frame_db(vo, hop)
    act = (db > -48).astype(np.float32)
    k0, k1 = int(pre / hop), int(post / hop)
    dil = act.copy()
    idx = np.nonzero(act)[0]
    for i in idx:
        dil[max(0, i - k0): i + k1] = 1.0
    out = np.zeros_like(dil)
    a_att, a_rel = np.exp(-hop / att), np.exp(-hop / rel)
    y = 0.0
    for i, v in enumerate(dil):
        a = a_att if v > y else a_rel
        y = a * y + (1 - a) * v
        out[i] = y
    t = np.arange(len(out)) * hop
    return np.interp(A.T, t, out)


def measure(x):
    """EBU R128 integrated loudness (LUFS) and true peak (dBTP) via ffmpeg."""
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
           "-af", "ebur128=peak=true", "-f", "null", "-"]
    err = subprocess.run(cmd, input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    summ = err[err.rfind("Summary:"):]
    I = float(summ.split("I:")[1].split("LUFS")[0])
    tp = float(summ.split("Peak:")[1].split("dBFS")[0])
    return I, tp


def limit(x, ceiling_db=-1.6, look=0.004, rel=0.08):
    """Look-ahead peak limiter (block-wise gain computer, smooth release)."""
    c = 10 ** (ceiling_db / 20)
    blk = 32
    n = len(x) // blk * blk
    pk = np.abs(x[:n]).max(axis=1).reshape(-1, blk).max(axis=1)
    req = np.minimum(1.0, c / np.maximum(pk, 1e-9))
    k = max(1, int(look * SR / blk))
    pad = np.pad(req, k, constant_values=1.0)
    win = np.min(np.stack([pad[i:i + len(req)] for i in range(2 * k + 1)]), axis=0)
    g = np.empty_like(win)
    a = np.exp(-blk / (rel * SR))
    y = 1.0
    for i, v in enumerate(win):
        y = v if v < y else a * y + (1 - a) * v
        g[i] = y
    t_blk = (np.arange(len(g)) + 0.5) * blk
    gs = np.interp(np.arange(len(x)), t_blk, g)
    out = x * gs[:, None]
    return np.clip(out, -c, c)


def wrap(text, width=44):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return "\n".join(lines)


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def subtitle_blocks(cue_id, start, words, removed, tempo, max_chars=84):
    """Split a line at sentence/clause ends into blocks that fit two subtitle lines."""
    spoken = [w for w in words if not w[0].startswith("[")]
    blocks, cur = [], []
    for w in spoken:
        cur.append(w)
        text = " ".join(x[0] for x in cur)
        end_of_clause = w[0][-1] in ".…,?!" or w[0] in ("—",)
        if end_of_clause and len(text) > 28:
            blocks.append(cur)
            cur = []
    if cur:
        if blocks and len(" ".join(x[0] for x in blocks[-1] + cur)) <= max_chars:
            blocks[-1] += cur
        else:
            blocks.append(cur)
    out = []
    for b in blocks:
        t0 = start + map_time(b[0][1], removed, tempo)
        t1 = start + map_time(b[-1][2], removed, tempo)
        text = " ".join(x[0] for x in b)
        out.append((t0, t1 + 0.25, wrap(text)))
    return out


def main(sim_path, out_wav, out_srt):
    meta = json.load(open(os.path.join(VO_DIR, "takes.json")))
    vo = np.zeros(N, np.float32)
    subs, last_end = [], 0.0
    print("narration cues:")
    for cid, start, tempo, gaps in CUES:
        path = os.path.join(VO_DIR, f"{cid}.mp3")
        if not os.path.exists(path):
            print(f"  {cid}  MISSING — skipped")
            continue
        words = meta["words"][cid]
        x = decode(path)
        x, removed = tighten(x, words, gaps)
        x = decode(None, tempo, pre=x)
        x = level(x)
        a = int(start * SR)
        b = min(N, a + len(x))
        vo[a:b] += x[: b - a]
        end = start + len(x) / SR
        sp_end = start + map_time(words[-1][2], removed, tempo)
        flag = "  <-- overlaps previous line" if start < last_end - 0.05 else ""
        print(f"  {cid}  {start:6.2f} -> {sp_end:6.2f}  (tempo {tempo:.2f}, cut {sum(d for _, d in removed):.2f}s){flag}")
        last_end = sp_end
        subs += subtitle_blocks(cid, start, words, removed, tempo)
    # music bed, ducked under the voice
    music = A.mix_music(dict(np.load(sim_path)), blips=BLIPS_16x9)
    lo, hi = lowpass_split(music * 10 ** (MUSIC_GAIN_DB / 20))
    e = duck_env(vo)[:, None]
    g_hi = 10 ** (DUCK_HI_DB * e / 20)
    g_lo = 10 ** (DUCK_LO_DB * e / 20)
    bed = lo * g_lo + hi * g_hi
    vst = np.repeat(vo[:, None], 2, axis=1).astype(np.float64)
    room = A.reverb(vst, seconds=0.9, seed=9) * 0.07
    mix = bed + vst + room
    # loudness: YouTube plays everything at -14 LUFS; get there with linear gain + a peak limiter
    I0, _ = measure(mix)
    for _ in range(2):
        I, _ = measure(mix)
        mix = limit(mix * 10 ** ((TARGET_LUFS - I) / 20))
    I, tp = measure(mix)
    print(f"loudness {I0:.1f} -> {I:.1f} LUFS, true peak {tp:.1f} dBTP")
    A.write_wav(out_wav, mix)
    if os.environ.get("VO_STEMS"):
        A.write_wav(out_wav.replace(".wav", "_stem_vo.wav"), (vst + room) * (mix.max() and 1.0))
        A.write_wav(out_wav.replace(".wav", "_stem_bed.wav"), bed)
    subs.sort()
    for i in range(len(subs) - 1):  # no two subtitles on screen at once
        subs[i] = (subs[i][0], min(subs[i][1], subs[i + 1][0] - 0.04), subs[i][2])
    with open(out_srt, "w") as fh:
        for i, (t0, t1, text) in enumerate(subs, 1):
            fh.write(f"{i}\n{srt_time(t0)} --> {srt_time(t1)}\n{text}\n\n")
    print(f"wrote {out_wav} and {out_srt} ({len(subs)} subtitles)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "build", "sim.npz"),
         sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "build", "soundtrack_16x9.wav"),
         sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "build", "narration_16x9.srt"))
