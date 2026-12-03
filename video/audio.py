#!/usr/bin/env python3
"""
Soundtrack for the Resonate.S.ynthesis film, synthesised from the same governor
simulation that drives the picture.

  * drone        — one chord per artwork; it goes flat and beatless during the collapse
  * plucks       — every oscillator plays a note each time its phase crosses 0 or π, so
                   coherence is audible: scattered rain (incoherent) -> one hammering
                   chord (rigid lock) -> clustered, living rhythm (governed)
  * sparkle      — entropy injection is heard as bright grains and filtered noise
  * transitions  — risers into each pupil, a sub drop on every cut

    python3 audio.py build/sim.npz build/soundtrack.wav
"""
import sys
import wave

import numpy as np

import sim as SIM

SR = 44100
DUR = SIM.DURATION
FPS = SIM.FPS
N = int(DUR * SR)
T = np.arange(N) / SR
RNG = np.random.default_rng(11)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def frames_to_audio(v):
    ft = np.arange(len(v)) / FPS
    return np.interp(T, ft, v)


def onepole_lp(x, fc):
    """Cheap low-pass via FFT brick-wall with a soft knee (offline, zero-phase)."""
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(x.shape[0], 1 / SR)
    g = 1.0 / np.sqrt(1.0 + (f / fc) ** 4)
    return np.fft.irfft(X * (g[:, None] if x.ndim == 2 else g), n=x.shape[0], axis=0)


def highpass(x, fc):
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(x.shape[0], 1 / SR)
    g = 1.0 / np.sqrt(1.0 + (fc / np.maximum(f, 1e-3)) ** 4)
    return np.fft.irfft(X * (g[:, None] if x.ndim == 2 else g), n=x.shape[0], axis=0)


def reverb(x, seconds=2.8, seed=5):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    tt = np.arange(n) / SR
    out = np.zeros_like(x)
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-tt / (seconds / 6.9))
        ir = onepole_lp(ir, 5500)
        ir[: int(0.012 * SR)] = 0  # pre-delay
        ir /= np.sqrt((ir ** 2).sum())
        L = 1 << int(np.ceil(np.log2(len(x) + n)))
        y = np.fft.irfft(np.fft.rfft(x[:, ch], L) * np.fft.rfft(ir, L), L)[: len(x)]
        out[:, ch] = y
    return out


# ----------------------------------------------------------------------------- drone
CHORDS = [  # (start, end, freqs)
    (0.0, SIM.T_S2, [55.0, 82.41, 110.0, 123.47, 164.81]),            # A  E  A  B  E   (Asus2)
    (SIM.T_S2, SIM.T_S3, [43.65, 87.31, 130.81, 164.81, 220.0]),      # F  F  C  E  A   (Fmaj7)
    (SIM.T_S3, SIM.T_S4, [65.41, 98.0, 130.81, 146.83, 196.0]),       # C  G  C  D  G   (Csus2)
    (SIM.T_S4, SIM.T_S5, [73.42, 110.0, 146.83, 164.81, 220.0]),      # D  A  D  E  A   (Dsus2)
    (SIM.T_S5, DUR, [55.0, 82.41, 110.0, 138.59, 164.81, 220.0]),     # A  E  A  C# E A (A major)
]


def drone(sim):
    out = np.zeros((N, 2))
    H = frames_to_audio(sim["H"])
    r = frames_to_audio(sim["r"])
    gov = frames_to_audio(sim["gov"])
    collapse = sstep(11.5, 15.0, T) * (1 - sstep(17.3, 17.9, T))   # flattening during autophagy
    bright = np.clip(0.35 + 0.55 * H - 0.35 * collapse + 0.15 * gov, 0.05, 1.0)
    detune = 1.0 - 0.95 * collapse
    xf = 0.9
    for (t0, t1, freqs) in CHORDS:
        a, b = max(0, t0 - xf), min(DUR, t1 + xf)
        i0, i1 = int(a * SR), int(b * SR)
        tt = T[i0:i1]
        w = sstep(t0 - xf, t0 + xf, tt) * (1 - sstep(t1 - xf, t1 + xf, tt)) if t0 > 0 else (1 - sstep(t1 - xf, t1 + xf, tt))
        if t1 >= DUR:
            w = sstep(t0 - xf, t0 + xf, tt)
        br = bright[i0:i1]
        dt = detune[i0:i1]
        seg = np.zeros((i1 - i0, 2))
        for vi, f0 in enumerate(freqs):
            vamp = 1.0 / (1 + 0.35 * vi)
            lfo = 0.75 + 0.25 * np.sin(2 * np.pi * (0.05 + 0.017 * vi) * tt + vi)
            for d, pan in ((-1, 0.25), (0, 0.5), (1, 0.75)):
                cents = d * (6 + 2 * vi) * dt
                f = f0 * 2 ** (cents / 1200)
                ph = RNG.uniform(0, 2 * np.pi)
                base_phase = 2 * np.pi * np.cumsum(f) / SR + ph
                v = np.zeros_like(tt)
                for k in range(1, 7):
                    if f0 * k > 6000:
                        break
                    v += np.sin(base_phase * k) * (1.0 / k) ** (2.6 - 1.6 * br)
                v *= vamp * lfo
                seg[:, 0] += v * np.sqrt(1 - pan)
                seg[:, 1] += v * np.sqrt(pan)
        out[i0:i1] += seg * w[:, None]
    env = sstep(0.0, 4.0, T) * (1 - sstep(DUR - 3.0, DUR - 0.1, T))
    # the drone dips under each dive and swells back
    for tc in (SIM.T_S2, SIM.T_S3, SIM.T_S4):
        env *= 1 - 0.55 * np.exp(-((T - tc) / 0.45) ** 2)
    return out * env[:, None] * 0.055


# ----------------------------------------------------------------------------- plucks
A_MIN_PENT = [220.0, 261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
A_MAJ_PENT = [220.0, 246.94, 277.18, 329.63, 369.99, 440.0, 493.88, 554.37, 659.25, 739.99, 880.0, 987.77]


def plucks(sim):
    th = sim["theta"]
    omega = sim["omega"]
    n_f, n_o = th.shape
    rank = np.argsort(np.argsort(omega))           # slow -> low, fast -> high
    note_idx = (rank * len(A_MIN_PENT)) // n_o
    out = np.zeros((N, 2))
    L = int(1.6 * SR)
    tt = np.arange(L) / SR
    count = 0
    half = n_o // 2
    for i in range(n_o):
        k = np.floor(th[:, i] / np.pi)                # crossings of 0 and π
        idx = np.where(np.diff(k) != 0)[0]
        for f in idx:
            # sub-frame crossing time
            a, b = th[f, i], th[f + 1, i]
            target = (k[f + 1] if b > a else k[f]) * np.pi
            frac = np.clip((target - a) / (b - a + 1e-9), 0, 1)
            t0 = (f + frac) / FPS
            s0 = int(t0 * SR)
            if s0 >= N:
                continue
            scale = A_MAJ_PENT if t0 >= SIM.T_S5 - 0.5 else A_MIN_PENT
            fr = scale[note_idx[i]]
            amp = 0.030 * (0.6 + 0.4 * (i % 3) / 2)
            dec = 0.22 + 0.25 * (1 - note_idx[i] / len(scale))
            e = np.exp(-tt / dec) * (1 - np.exp(-tt / 0.003))
            v = (np.sin(2 * np.pi * fr * tt) + 0.35 * np.sin(2 * np.pi * 2 * fr * tt) * np.exp(-tt / 0.08)
                 + 0.12 * np.sin(2 * np.pi * 3.01 * fr * tt) * np.exp(-tt / 0.05)) * e * amp
            pan = 0.3 if i < half else 0.7
            pan = np.clip(pan + 0.25 * np.cos(th[f, i]), 0.05, 0.95)
            n = min(L, N - s0)
            out[s0:s0 + n, 0] += v[:n] * np.sqrt(1 - pan)
            out[s0:s0 + n, 1] += v[:n] * np.sqrt(pan)
            count += 1
    # plucks fade in with the particles, and are compressed so a full lock hits hard but clean
    env = sstep(0.4, 2.0, T) * (1 - sstep(DUR - 2.5, DUR - 0.1, T))
    out = np.tanh(out * 3.0) / 3.0
    print(f"plucks: {count}")
    return out * env[:, None]


# ----------------------------------------------------------------------------- entropy sparkle
def sparkle(sim):
    inj = frames_to_audio(sim["inject"])
    inj = inj * (1 - 0.65 * sstep(SIM.T_S5 - 0.5, SIM.T_S5 + 0.5, T))   # finale: sparks stay subtle
    out = np.zeros((N, 2))
    noise = RNG.standard_normal((N, 2))
    hiss = highpass(noise, 3500) * inj[:, None] * 0.035
    out += hiss
    # grains
    L = int(0.25 * SR)
    tt = np.arange(L) / SR
    dens = inj * 60.0  # grains per second
    p = dens / SR
    starts = np.where(RNG.random(N) < p)[0]
    for s0 in starts:
        fr = RNG.choice([1046.5, 1174.66, 1318.51, 1567.98, 1760.0, 2093.0, 2349.32, 2637.0])
        e = np.exp(-tt / RNG.uniform(0.03, 0.09)) * (1 - np.exp(-tt / 0.001))
        v = np.sin(2 * np.pi * fr * tt) * e * 0.05
        pan = RNG.uniform(0.1, 0.9)
        n = min(L, N - s0)
        out[s0:s0 + n, 0] += v[:n] * np.sqrt(1 - pan)
        out[s0:s0 + n, 1] += v[:n] * np.sqrt(pan)
    print(f"sparkle grains: {len(starts)}")
    return out


def decode_blips(cues):
    """Digital chatter while a label decodes, landing on one clean tone."""
    out = np.zeros((N, 2))
    L = int(0.06 * SR)
    tt = np.arange(L) / SR
    for (t0, dur, final) in cues:
        for j in range(int(dur * 22)):
            ts = t0 + j / 22.0
            s0 = int(ts * SR)
            fr = RNG.choice([1318.5, 1568.0, 1760.0, 2093.0, 2637.0])
            v = np.sign(np.sin(2 * np.pi * fr * tt)) * np.exp(-tt / 0.012) * 0.010
            pan = RNG.uniform(0.3, 0.7)
            out[s0:s0 + L, 0] += v * np.sqrt(1 - pan)
            out[s0:s0 + L, 1] += v * np.sqrt(pan)
        s0 = int((t0 + dur) * SR)
        L2 = int(1.2 * SR)
        t2 = np.arange(L2) / SR
        v = np.sin(2 * np.pi * final * t2) * np.exp(-t2 / 0.35) * (1 - np.exp(-t2 / 0.004)) * 0.05
        out[s0:s0 + L2] += v[:, None] * 0.7
    return out


# ----------------------------------------------------------------------------- transitions
def transitions():
    out = np.zeros((N, 2))
    # risers into each pupil (dive windows) + the governor's arrival
    risers = [(18.45, SIM.T_S2), (31.4, SIM.T_S3), (46.5, SIM.T_S4), (15.9, SIM.T_GOV_ON)]
    noise = RNG.standard_normal((N, 2))
    for (a, b) in risers:
        i0, i1 = int(a * SR), int(b * SR)
        seg = noise[i0:i1].copy()
        u = np.linspace(0, 1, i1 - i0)
        # crude rising filter: blend of progressively less-smoothed noise
        lo = onepole_lp(seg, 300)
        hi = highpass(seg, 2000)
        seg = lo * (1 - u[:, None]) + hi * u[:, None]
        out[i0:i1] += seg * (u ** 2.2)[:, None] * 0.09
    # sub drop on every cut
    L = int(2.2 * SR)
    tt = np.arange(L) / SR
    for tc, g in ((SIM.T_GOV_ON, 0.6), (SIM.T_S2, 1.0), (SIM.T_S3, 1.0), (SIM.T_S4, 1.0), (SIM.T_S5, 0.8)):
        s0 = int(tc * SR)
        f = 38 + 40 * np.exp(-tt / 0.09)
        ph = 2 * np.pi * np.cumsum(f) / SR
        v = np.sin(ph) * np.exp(-tt / 0.65) * (1 - np.exp(-tt / 0.004)) * 0.42 * g
        click = RNG.standard_normal(L) * np.exp(-tt / 0.01) * 0.08 * g
        n = min(L, N - s0)
        out[s0:s0 + n] += (v[:n] + click[:n])[:, None]
    # the governor's arrival: a bright swell
    s0, L3 = int(SIM.T_GOV_ON * SR), int(3.0 * SR)
    t3 = np.arange(L3) / SR
    sw = sum(np.sin(2 * np.pi * f * t3) for f in (440.0, 659.25, 880.0, 1318.5)) / 4
    out[s0:s0 + L3] += (sw * np.exp(-t3 / 0.9) * (1 - np.exp(-t3 / 0.05)) * 0.10)[:, None]
    return out


# label "decode" blips: (time, length, pitch) — one per on-screen label (κ, C, H)
BLIPS_9x16 = [(26.0, 0.9, 1318.5), (34.9, 0.9, 1046.5), (40.3, 0.9, 1567.98)]


def mix_music(sim, blips=BLIPS_9x16):
    """The full music bed (stereo float, peak 0.89, faded in/out)."""
    dry_d = drone(sim)
    dry_p = plucks(sim)
    dry_s = sparkle(sim)
    dry_b = decode_blips(blips)
    dry_t = transitions()
    wet = reverb(dry_p * 1.0 + dry_s * 1.2 + dry_b * 0.8 + dry_d * 0.35 + dry_t * 0.15)
    mix = dry_d + dry_p + dry_s + dry_b + dry_t + wet * 0.42
    mix = highpass(mix, 28)
    mix = np.tanh(mix * 1.6) / 1.6
    peak = np.abs(mix).max()
    mix *= 0.89 / peak
    fade = sstep(0.0, 0.3, T) * (1 - sstep(DUR - 1.3, DUR - 0.05, T))
    mix *= fade[:, None]
    return mix


def write_wav(path, mix):
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main(sim_path, out_path):
    mix = mix_music(dict(np.load(sim_path)))
    write_wav(out_path, mix)
    rms = np.sqrt((mix ** 2).mean())
    print(f"wrote {out_path}  peak-norm 0.89  rms {20 * np.log10(rms):.1f} dBFS")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/sim.npz",
         sys.argv[2] if len(sys.argv) > 2 else "build/soundtrack.wav")
