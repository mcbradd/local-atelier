"""Generate emitter parameters and independent Gaussian perturbations, never positions."""
from pathlib import Path
import numpy as np

out = Path(__file__).resolve().parents[3] / 'portfolio/realtime/data/salt-circuit/sim'
rng = np.random.default_rng(347)
n = 2300
phase = rng.uniform(-np.pi, np.pi, n)
speed = rng.weibull(2, n) * 4.6
initial = np.stack([
    speed * np.cos(phase) + .6,
    np.minimum(8, rng.gamma(2., 1.38, n)),
    speed * np.sin(phase),
    rng.exponential(.09, n) + .32,
    rng.uniform(.41, 1.49, n),
    rng.uniform(.38, 1.8, n),
], axis=1)
initial.astype('<f8').tofile(out / 'sparks.bin')
# Consume noise in the order of the 30 Hz simulation, including dropped frames.
with (out / 'noise.bin').open('wb') as f:
    for frame in range(48):
        rng.normal(0, .012, 6200).astype('<f4').tofile(f)
        if frame / 30 - .32 < .2:
            rng.normal(0, .012, 6200).astype('<f4').tofile(f)
