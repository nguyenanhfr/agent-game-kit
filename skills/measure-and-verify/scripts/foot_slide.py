"""How far does a planted foot slide?
usage: python foot_slide.py track.json        python foot_slide.py --test
track.json: {"points": {"left_toe": [[x, y, z, ground_y], ...], "left_heel": [...]}}
One row per simulation tick, metres, y up. Track toe and heel separately: a toe can drag while the heel lifts."""
import json
import math
import sys


def slides(rows, near=0.010, ticks=3):
    """Yield (first_tick, last_tick, furthest horizontal distance) for each ground contact."""
    start = None
    for i, row in enumerate(rows + [None]):
        down = row is not None and row[1] - row[3] <= near
        if down and start is None:
            start = i
        elif not down and start is not None:
            if i - start >= ticks:
                x0, _, z0, _ = rows[start]
                yield start, i - 1, max(math.hypot(x - x0, z - z0) for x, _, z, _ in rows[start:i])
            start = None


def report(points, near=0.010):
    worst = []
    for name, rows in points.items():
        for first, last, far in slides(rows, near):
            worst.append((far, name, first, last))
    worst.sort(reverse=True)
    if not worst:
        print('no ground contact of 3 ticks or more: check ground heights and units')
    for far, name, first, last in worst[:5]:
        print(f'{name:12} ticks {first}-{last}  slid {far * 1000:8.2f} mm')
    return worst[0][0] if worst else None


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        planted = [[1.0, 0.0, 2.0, 0.0]] * 10
        dragging = [[1.0 + .05 * i, 0.0, 2.0, 0.0] for i in range(10)]
        lifted = [[1.0 + .05 * i, 0.2, 2.0, 0.0] for i in range(10)]
        assert report({'planted': planted}) == 0
        assert abs(report({'dragging': dragging}) - .45) < 1e-9
        assert list(slides(lifted)) == []
        print('ok')
    elif len(sys.argv) == 2:
        with open(sys.argv[1], encoding='utf-8') as f:
            report(json.load(f)['points'])
    else:
        sys.exit(__doc__)
