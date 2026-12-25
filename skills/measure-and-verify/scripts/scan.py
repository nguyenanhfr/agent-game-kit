# usage: python scripts/scan.py <frames dir> [share]  -> runs of frames where too much of the picture is blown out
import sys, glob, os
from PIL import Image
limit = float(sys.argv[2]) if len(sys.argv) > 2 else 0.14
bad = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], "0*.jpg"))):
    h = Image.open(f).convert("L").resize((192, 108)).histogram()
    share = sum(h[225:]) / (192 * 108)
    if share > limit:
        bad.append((int(os.path.basename(f)[:-4]), share))
runs = []
for i, s in bad:
    if runs and i - runs[-1][1] <= 2:
        runs[-1][1], runs[-1][2] = i, max(runs[-1][2], s)
    else:
        runs.append([i, i, s])
for a, b, s in runs:
    print(f"{a}-{b} ({b - a + 1} frames) peak {s:.0%}")
