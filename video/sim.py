"""
Resonance governor simulation that drives every frame and every sound in the film.

This is an *illustrative analogue* of the three scalars from the README, built on
the Kuramoto model of coupled oscillators (a standard toy model for synchrony):

    dθ_i = [ω_i + K · r · sin(ψ − θ_i)] dt + sqrt(2D) dW_i

    κ  (coupling)          -> K, the coupling strength
    C  (coherence)         -> r = |mean(e^{iθ})|, the Kuramoto order parameter
                              (the README's C_int is a participation ratio; r is
                              used here because it is visible as clustering)
    H  (entropy flux)      -> normalised Shannon entropy of the phase histogram
    entropy injection      -> D, phase-noise intensity

Ungoverned, rising coupling drives the population into rigid lock (r -> 1,
H -> 0): the "collapse into repetition". The governor is a feedback controller
shaped like the README's loss  λ1(κ-κ*)² + λ2(C-C*)² - λ3·H :
it pulls K toward κ*, pulls r toward C*, and raises D (injects entropy)
whenever H falls too low or r overshoots.
"""
import numpy as np

FPS = 30
DURATION = 78.0
N_OSC = 72

# scene boundaries (seconds)
T_S1, T_S2, T_S3, T_S4, T_S5 = 7.0, 20.0, 33.0, 48.0, 62.0
T_GOV_ON = 17.5


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def phase_entropy(theta, bins=24):
    h, _ = np.histogram(np.mod(theta, 2 * np.pi), bins=bins, range=(0, 2 * np.pi))
    p = h[h > 0] / h.sum()
    return float(-(p * np.log(p)).sum() / np.log(bins))


def simulate(seed=7):
    rng = np.random.default_rng(seed)
    n_frames = int(round(DURATION * FPS))
    sub = 8
    dt = 1.0 / (FPS * sub)

    half = N_OSC // 2
    omega = 0.9 + 0.15 * rng.standard_normal(N_OSC)
    omega[:half] += 0.35          # population A (upper eye / "order")
    omega[half:] -= 0.35          # population B (lower eye / "chaos")
    theta = rng.uniform(0, 2 * np.pi, N_OSC)

    K, D = 0.15, 0.02
    k_star, r_star, h_min, r_hi = 1.1, 0.62, 0.55, 0.80
    burst_t, last_burst = 0.0, -99.0
    H_ema = phase_entropy(theta)

    out = {k: np.zeros(n_frames) for k in
           ("K", "D", "r", "psi", "rA", "psiA", "rB", "psiB", "H", "gov", "burst", "inject")}
    out["theta"] = np.zeros((n_frames, N_OSC))

    for f in range(n_frames):
        t = f / FPS
        gov = t >= T_GOV_ON
        for s in range(sub):
            ts = t + s * dt
            z = np.exp(1j * theta).mean()
            r, psi = np.abs(z), np.angle(z)
            if not gov:
                # ungoverned: drift toward ever-tighter coupling (autophagy)
                K = 0.15 + 3.05 * smoothstep(8.0, 15.0, ts)
                D = 0.02 - 0.015 * smoothstep(8.0, 14.0, ts)
            else:
                drift = 0.0
                if 39.5 <= ts < 45.5:      # the world drifts toward repetition again
                    drift = 0.9
                if ts >= T_S5:             # finale: the horde settles a little tighter
                    r_star_now = 0.72
                else:
                    r_star_now = r_star
                dK = -0.35 * (K - k_star) - 2.2 * (r - r_star_now) + drift
                K = float(np.clip(K + dK * dt, 0.0, 4.0))
                # entropy injection: proportional to entropy deficit, plus bursts on overshoot
                if r > r_hi and ts - last_burst > 1.6:
                    last_burst = ts
                if ts - last_burst < 0.7:
                    burst_t = np.exp(-(ts - last_burst) / 0.25)
                else:
                    burst_t = 0.0
                D = 0.03 + 0.9 * max(0.0, h_min - H_ema) + 1.6 * burst_t
            # force the opening governor kick (the "fix" arriving)
            if gov and ts - T_GOV_ON < 0.05 and last_burst < T_GOV_ON:
                last_burst = ts
            dtheta = omega + K * r * np.sin(psi - theta)
            theta = theta + dtheta * dt + np.sqrt(2 * D * dt) * rng.standard_normal(N_OSC)

        z = np.exp(1j * theta).mean()
        zA = np.exp(1j * theta[:half]).mean()
        zB = np.exp(1j * theta[half:]).mean()
        H_inst = phase_entropy(theta)
        H_ema += (H_inst - H_ema) * 0.15
        out["theta"][f] = theta
        out["K"][f], out["D"][f] = K, D
        out["r"][f], out["psi"][f] = np.abs(z), np.angle(z)
        out["rA"][f], out["psiA"][f] = np.abs(zA), np.angle(zA)
        out["rB"][f], out["psiB"][f] = np.abs(zB), np.angle(zB)
        out["H"][f] = H_ema
        out["gov"][f] = 1.0 if gov else 0.0
        out["burst"][f] = burst_t if gov else 0.0
    out["omega"] = omega
    # smoothed injection envelope for visuals/audio
    b = out["burst"].copy()
    env = np.zeros_like(b)
    acc = 0.0
    for i, v in enumerate(b):
        acc = max(v, acc * 0.86)
        env[i] = acc
    out["inject"] = env
    return out


if __name__ == "__main__":
    import sys
    s = simulate()
    path = sys.argv[1] if len(sys.argv) > 1 else "sim.npz"
    np.savez_compressed(path, **s)
    for sec in range(0, int(DURATION), 2):
        f = sec * FPS
        print(f"t={sec:3d}s K={s['K'][f]:.2f} D={s['D'][f]:.2f} r={s['r'][f]:.2f} "
              f"rA={s['rA'][f]:.2f} rB={s['rB'][f]:.2f} H={s['H'][f]:.2f} gov={int(s['gov'][f])} inj={s['inject'][f]:.2f}")
    nb = int(((s["burst"][1:] > 0.95) & (s["burst"][:-1] <= 0.95)).sum())
    print("bursts:", nb, " burst times:", [round(i / FPS, 1) for i in np.where((s["burst"][1:] > 0.9) & (s["burst"][:-1] <= 0.9))[0]])
