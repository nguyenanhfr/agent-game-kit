"""Game UI reference screens from the OpenGame Game UI Database (free, no key). Search words leave this machine.

  python ui_refs.py types                                    valid screen types, styles, genres
  python ui_refs.py sets [words] [--style s] [--genre g]     whole sets: pick ONE as the style anchor
  python ui_refs.py search [words] [--type hud,inventory]    single screens
  python ui_refs.py get <set> --out <project>/docs/art/refs  save that set's screens (960 px) to look at

The pictures are AI generated, "inspired by" released games: references for layout and mood, never game assets.
Licence: https://github.com/opengamehq/game-ui-database/blob/main/LICENSE.md
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = 'https://gui.opengame.io'


def fetch(url):
    if not url.startswith(BASE + '/'):
        sys.exit(f'Refusing to fetch outside {BASE}: {url}')
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'agent-game-kit'}), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code >= 500 and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            sys.exit(f'HTTP {e.code} from the UI database: {e.read()[:200].decode(errors="replace")}')
        except urllib.error.URLError as e:
            sys.exit(f'UI database unreachable: {e.reason}')


def api(path, **params):
    query = urllib.parse.urlencode({k: v for k, v in params.items() if v})
    data = json.loads(fetch(f'{BASE}/v1/{path}' + (f'?{query}' if query else '')))
    if data.get('not_understood'):
        print('not understood by the server:', data['not_understood'])
    return data


def safe(name):
    return re.sub(r'[^A-Za-z0-9._-]+', '-', name).strip('.-') or 'x'


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('types')
    for name in ('sets', 'search'):
        p = sub.add_parser(name)
        p.add_argument('words', nargs='*')
        for flag in ('--type', '--style', '--genre', '--view'):
            p.add_argument(flag)
        p.add_argument('--limit', type=int, default=8)
    g = sub.add_parser('get')
    g.add_argument('set')
    g.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()

    if a.cmd == 'types':
        data = api('types')
        for group in data['categories']:
            print(f'{group["category"]:10}', ', '.join(t['type'] for t in group['types']))
        for key, field in (('styles', 'style'), ('genres', 'genre')):
            print(f'{key:10}', ', '.join(x[field] for x in data[key]))
        print('views     ', ', '.join(data['views']))
    elif a.cmd in ('sets', 'search'):
        data = api(a.cmd, q=' '.join(a.words), type=a.type, style=a.style, genre=a.genre, view=a.view, limit=a.limit)
        for r in data.get('results', []):
            if a.cmd == 'sets':
                print(f'{r["set"]:34} {r.get("style", "")}, like {r.get("inspired_by", "?")}: {str(r.get("look", ""))[:80]}')
            else:
                print(f'{r["set"]:30} {r.get("type", ""):12} {r.get("label", "")[:44]:44} {r.get("image_960", "")}')
        print(data.get('total_sets', data.get('total_screens', 0)), 'match(es)')
    else:
        data = api('sets/' + urllib.parse.quote(a.set, safe=''))
        folder = a.out / safe(data['set'])
        folder.mkdir(parents=True, exist_ok=True)
        notes = [f'# {data["title"]}', '', f'Source: {data.get("page", "")}', f'Inspired by: {data.get("inspired_by", "?")}',
                 f'Look: {data.get("look", "")}', '', 'AI generated reference. Do not ship these pictures or copy a known game.', '']
        for i, screen in enumerate(data['screens'], 1):
            name = f'{i:02d}-{safe(screen["type"])}-{safe(screen["screen"])[:40]}.webp'
            path = folder / name
            if not path.exists():
                path.write_bytes(fetch(screen['image_960']))
            notes.append(f'- `{name}` {screen["type"]}: {screen.get("label", "")}')
        (folder / 'SOURCE.md').write_text('\n'.join(notes) + '\n', encoding='utf-8')
        print(f'{len(data["screens"])} screens in {folder}; open them and look')


if __name__ == '__main__':
    main()
