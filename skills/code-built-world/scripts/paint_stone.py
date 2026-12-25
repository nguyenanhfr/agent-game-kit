"""Tileable stone painted by code: colour, normal and roughness maps. No source images.
usage: python paint_stone.py [out_dir] [stones] [seed]   (needs NumPy and Pillow)"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'textures')
STONES = int(sys.argv[2]) if len(sys.argv) > 2 else 60
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 7
N = 1024


def noise(beta, seed):
    """Tileable fractal noise in 0..1. Higher beta is smoother."""
    g = np.random.default_rng(seed)
    f = np.sqrt(np.fft.fftfreq(N)[None, :] ** 2 + np.fft.fftfreq(N)[:, None] ** 2)
    f[0, 0] = 1
    spectrum = np.fft.fft2(g.standard_normal((N, N))) / f ** beta
    spectrum[0, 0] = 0
    a = np.real(np.fft.ifft2(spectrum))
    low, high = np.percentile(a, (1, 99))
    return np.clip((a - low) / (high - low), 0, 1)


def cells(count, seed):
    """Wrapped Voronoi: distance to the nearest joint, and a random shade per stone."""
    g = np.random.default_rng(seed)
    points = g.random((count, 2)) * N
    y, x = np.mgrid[0:N, 0:N].astype(float)
    x = (x + (noise(1.6, seed + 1) - .5) * 46) % N          # warp so the joints are not straight
    y = (y + (noise(1.6, seed + 2) - .5) * 46) % N
    first, second = np.full((N, N), 1e9), np.full((N, N), 1e9)
    owner = np.zeros((N, N), int)
    for k, (px, py) in enumerate(points):
        dx = np.minimum(np.abs(x - px), N - np.abs(x - px))
        dy = np.minimum(np.abs(y - py), N - np.abs(y - py))
        d = np.hypot(dx, dy)
        closer = d < first
        second = np.where(closer, first, np.minimum(second, d))
        owner = np.where(closer, k, owner)
        first = np.where(closer, d, first)
    return second - first, g.random(count)[owner]


def save(name, array):
    Image.fromarray(np.clip(array, 0, 255).astype(np.uint8)).save(OUT / name, quality=92)


edge, shade = cells(STONES, SEED)
big, mid, fine = noise(2.0, SEED + 3), noise(1.3, SEED + 4), noise(.55, SEED + 5)
joint = np.clip(1 - edge / 12, 0, 1)
pits = np.clip((noise(.3, SEED + 6) - .72) * 5, 0, 1)

colour = np.array((120, 122, 130), float) * (.62 + .7 * shade)[..., None]
colour *= ((.72 + .56 * mid) * (.86 + .28 * fine) * (1 - .72 * joint - .4 * pits))[..., None]
colour += ((big - .5) * 36)[..., None] * np.array((1.0, .7, .4))

height = np.clip(edge / 36, 0, 1) * 1.6 + mid * 1.1 + fine * .45 - pits * .7
dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 2.4
dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 2.4
normal = np.stack([-dx, dy, np.ones_like(dx)], -1)
normal /= np.linalg.norm(normal, axis=-1, keepdims=True)

OUT.mkdir(parents=True, exist_ok=True)
save('stone.jpg', colour)
save('stone_n.jpg', (normal * .5 + .5) * 255)
save('stone_r.jpg', (.62 + .3 * big + .25 * joint - .25 * (shade > .8)) * 255)
print('painted stone.jpg, stone_n.jpg, stone_r.jpg in', OUT)
