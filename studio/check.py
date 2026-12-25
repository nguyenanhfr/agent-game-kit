"""The gate. Run from the project root: python check.py   (exit code 1 means not done)

The architecture checks are static heuristics: they catch ordinary mistakes, not a determined bypass.
They do not replace QA reading the code and playing the game.

Settings are in check.json:
  "tier": 1|2|3   "stack": "web"|"godot"|"other"   "sim": "src/sim"   "data": "data"
  "sim_allow": []  packages the simulation may import
  "commands": [{"name": "bot", "run": "node tools/bot.cjs", "timeout": 300}]
Commands and tests run code from this project: do not run check.py on a project you do not trust.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd().resolve()
SKIP = {'.git', 'node_modules', '.godot', '__pycache__'}                  # never ours, at any depth
SKIP_AT_ROOT = {'dist', 'build', 'out', 'addons', 'archive', 'vendor'}    # deeper down these are ordinary folder names
CODE = {'.js', '.mjs', '.cjs', '.ts', '.tsx', '.py', '.gd', '.cs', '.cpp', '.h', '.lua', '.rs', '.go'}
SECRET = re.compile(r'(?<![A-Za-z0-9_-])(?:sk_[A-Za-z0-9]{24,}|sk-[A-Za-z0-9_-]{24,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})'
                    r'|BEGIN (?:RSA |OPENSSH |EC |ENCRYPTED )?PRIVATE KEY')   # follows dashes: no boundary here
# names a simulation has no business using: the screen, the browser, the clock and unseeded randomness
FORBIDDEN = {
    'web': r'(?<![\w$.])(document|window|globalThis|self|navigator|localStorage|sessionStorage|requestAnimationFrame|setTimeout|setInterval|fetch|XMLHttpRequest|performance|eval|Function)\b|\bMath\s*\.\s*random\b|\bDate\s*\.\s*now\b|\bnew\s+(Date|Audio|AudioContext|Image|OffscreenCanvas|Worker|WebSocket)\b|\bcrypto\s*\.\s*(randomUUID|getRandomValues)\b',
    'godot': r'\b(Node|Node2D|Node3D|Control|SceneTree|Input|get_tree|get_node|randomize|randf|randi|randf_range|randi_range|CanvasItem|CanvasLayer|Sprite2D|Sprite3D|AnimatedSprite2D|AnimatedSprite3D|AnimationPlayer|AudioStreamPlayer|AudioStreamPlayer2D|AudioStreamPlayer3D|Camera2D|Camera3D|MeshInstance3D|Label|Button|Tween|PackedScene|Texture2D)\b|\bTime\s*\.\s*get_|\$(?=["A-Za-z_])',
    'other': r'\b(document|window|requestAnimationFrame)\b',
}
IMPORT = re.compile(r'''(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\s*\(\s*)(["'])([^"'\n]+)\1''')
results = []


def report(name, ok, detail='', warn=False):
    results.append(ok or warn)
    print(f'{"PASS" if ok else ("WARN" if warn else "FAIL")}  {name}' + (f'  {detail}' if detail else ''))


def blank(chunk):
    return re.sub(r'[^\n]', ' ', chunk)


def strip(text, hash_comments):
    """Return (code without comments, code without comments and string contents). Line numbers are kept."""
    keep, bare, depth = [], [], []
    n, i, last = len(text), 0, ''

    def emit(chunk, inside=False):
        keep.append(chunk)
        bare.append(blank(chunk) if inside else chunk)

    def template(j):
        while j < n:
            if text[j] == '\\':
                emit(text[j:j + 2], True)
                j += 2
            elif text[j] == '`':
                emit('`')
                return j + 1
            elif text.startswith('${', j):
                emit('${')
                depth.append(0)
                return j + 2
            else:
                emit(text[j], True)
                j += 1
        return j

    while i < n:
        c = text[i]
        if (hash_comments and c == '#') or (not hash_comments and text.startswith('//', i)):
            j = text.find('\n', i)
            j = n if j < 0 else j
            keep.append(blank(text[i:j]))
            bare.append(blank(text[i:j]))
            i = j
            continue
        if not hash_comments and text.startswith('/*', i):
            j = text.find('*/', i + 2)
            j = n if j < 0 else j + 2
            keep.append(blank(text[i:j]))
            bare.append(blank(text[i:j]))
            i = j
            continue
        if c == '`' and not hash_comments:
            emit('`')
            i = template(i + 1)
            last = '`'
            continue
        regex = c == '/' and not hash_comments and (last in '(,=:[!&|?{};+-*%<>~^' or re.search(r'\breturn\s*$', text[max(0, i - 8):i]))
        if c in '"\'' or regex:
            quote = text[i:i + 3] if hash_comments and text.startswith(c * 3, i) else c
            j, in_class = i + len(quote), False
            while j < n and not (text.startswith(quote, j) and not in_class):
                if text[j] == '\\':
                    j += 1
                elif text[j] == '\n' and len(quote) == 1:
                    break
                elif regex:
                    in_class = text[j] == '[' or (in_class and text[j] != ']')
                j += 1
            emit(quote)
            emit(text[i + len(quote):j], True)
            emit(text[j:j + len(quote)])
            i, last = j + len(quote), c
            continue
        if depth and c == '{':
            depth[-1] += 1
        if depth and c == '}':
            if depth[-1] == 0:
                depth.pop()
                emit('}')
                i = template(i + 1)
                continue
            depth[-1] -= 1
        emit(c)
        if not c.isspace():
            last = c
        i += 1
    return ''.join(keep), ''.join(bare)


def files():
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP and not (Path(base) == ROOT and d in SKIP_AT_ROOT)]
        for name in names:
            yield Path(base) / name


def rel(f):
    return f.relative_to(ROOT).as_posix()


# where JavaScript binds a name in a narrower scope than the file
ARROW = re.compile(r'(?:\(((?:[^()]|\([^()]*\))*)\)(?:\s*:\s*[^=;{}()]+)?|(?<![\w$.])([A-Za-z_$][\w$]*))\s*=>')
FUNCTION = re.compile(r'\bfunction\b[^(\n]*\(([^)]*)\)'
                      r'|^[ \t]*(?:(?:async|static|get|set)\s+)*(?!(?:if|for|while|switch|catch|with)\b)[A-Za-z_$][\w$]*\s*\(([^()]*)\)\s*(?=\{)', re.M)
DECLARED = re.compile(r'\b(?:const|let|var|function|class)\s+([A-Za-z_$][\w$]*)|\b(?:const|let|var)\s*[{\[]([^=;]*)[}\]]\s*(?:=|of\b|in\b)')


def closing(bare, start):
    """Index of the bracket that closes the one opened at `start`."""
    depth = 0
    for i in range(start, len(bare)):
        if bare[i] in '([{':
            depth += 1
        elif bare[i] in ')]}':
            depth -= 1
            if depth == 0:
                return i
    return len(bare)


def expression_end(bare, start):
    """End of an arrow function written without a block."""
    depth = 0
    for i in range(start, len(bare)):
        c = bare[i]
        if c in '([{':
            depth += 1
        elif c in ')]}':
            if depth == 0:
                return i
            depth -= 1
        elif depth == 0 and (c in ',;' or (c == '\n' and re.match(r'\s*(export|const|let|var|function|class)\b', bare[i:i + 80]))):
            return i
    return len(bare)


def enclosing(bare, pos):
    """(start, end) of the block around `pos`; the whole file at top level."""
    depth = 0
    for i in range(pos - 1, -1, -1):
        if bare[i] == '}':
            depth += 1
        elif bare[i] == '{':
            if depth == 0:
                return i, closing(bare, i)
            depth -= 1
    return 0, len(bare)


def names_in(text):
    text = re.sub(r'=[^,}\]]*', '', text)                 # a default value uses a name, it does not bind it
    return re.findall(r'[A-Za-z_$][\w$]*', text)


def bindings(bare):
    """{name: [(start, end)]} where the file's own meaning of a name holds. A parameter called window is
    gameplay inside its function, and says nothing about `window` elsewhere."""
    spans = {}

    def bind(names, start, end):
        for name in names:
            spans.setdefault(name, []).append((start, end))

    for m in ARROW.finditer(bare):
        after = m.end() + len(bare[m.end():]) - len(bare[m.end():].lstrip())
        end = closing(bare, after) if bare[after:after + 1] == '{' else expression_end(bare, after)
        bind(names_in(m.group(1) or m.group(2) or ''), m.start(), end)
    for m in FUNCTION.finditer(bare):
        body = bare.find('{', m.end())
        bind(names_in(m.group(1) or m.group(2) or ''), m.start(), closing(bare, body) if body >= 0 else len(bare))
    for m in DECLARED.finditer(bare):
        bind([m.group(1)] if m.group(1) else names_in(m.group(2)), *enclosing(bare, m.start()))
    for m in re.finditer(r'\bimport\s+([\w$*{}\s,]+?)\s+from\b', bare):
        bind(names_in(re.sub(r'[\w$*]+\s+as\s+', '', m.group(1))), 0, len(bare))
    return spans

def architecture(code, cfg, stack):
    """Simulation boundaries, dependency direction and numbers that belong in data."""
    sim = (ROOT / cfg.get('sim', 'src/sim')).resolve()
    data = (ROOT / cfg.get('data', 'data')).resolve()
    allow = set(cfg.get('sim_allow', []))
    pattern = re.compile(FORBIDDEN.get(stack, FORBIDDEN['other']))
    inside = [f for f in code if sim in f.parents]
    report('simulation folder has code', bool(inside), '' if inside else f'nothing under {cfg.get("sim", "src/sim")}',
           warn=cfg.get('tier', 2) == 1)
    leaks, numbers, upward = [], [], []
    for f in code:
        text = f.read_text(encoding='utf-8', errors='replace')
        kept, bare = strip(text, f.suffix in ('.py', '.gd'))
        line = lambda pos: kept.count('\n', 0, pos) + 1
        web = f.suffix in ('.js', '.mjs', '.cjs', '.ts', '.tsx')
        if f in inside:
            own = bindings(bare) if web else {}
            for m in pattern.finditer(bare):
                name = m.group(0).split()[-1]             # "new Worker" may be the game's own class
                excused = any(start <= m.start() <= end for start, end in own.get(name, ()))
                if web and (excused or bare[m.end():].lstrip().startswith(':')):
                    continue
                leaks.append(f'{rel(f)}:{line(m.start())} {m.group(0)}')
            if web:
                for m in IMPORT.finditer(kept):
                    spec = m.group(2)
                    target = (f.parent / spec).resolve() if spec.startswith('.') else None
                    if target is None and spec in allow:
                        continue
                    if target is None or not any(folder in target.parents for folder in (sim, data)):
                        leaks.append(f'{rel(f)}:{line(m.start())} imports {spec}')
                for m in re.finditer(r'\bimport\s*\(\s*(?![\s"\'])', kept):
                    leaks.append(f'{rel(f)}:{line(m.start())} computed import()')
            if f.suffix == '.gd':
                for m in re.finditer(r'"res://([^"/]+)/', kept):
                    if m.group(1) not in (sim.name, data.name):
                        leaks.append(f'{rel(f)}:{line(m.start())} loads res://{m.group(1)}/')
            for m in re.finditer(r'(?<![\w.])(\d+(?:\.\d+)?)(?![\w.])', bare):
                if float(m.group(1)) not in (0, 0.5, 1, 2):
                    numbers.append(f'{rel(f)}:{line(m.start())} {m.group(1)}')
        elif web and any(ROOT / 'src' / layer in f.parents for layer in ('view', 'ui')):
            for m in IMPORT.finditer(kept):
                if m.group(2).startswith('.') and (ROOT / 'src' / 'app') in (f.parent / m.group(2)).resolve().parents:
                    upward.append(f'{rel(f)}:{line(m.start())}')
    report('simulation is free of rendering, clock and unseeded random', not leaks, ', '.join(leaks[:6]))
    report('view and ui do not import app', not upward, ', '.join(upward[:6]))
    if numbers:
        report('numbers in the simulation that may belong in data', False, f'{len(numbers)}: ' + ', '.join(numbers[:5]), warn=True)


def run(name, command, timeout=600):
    print(f'      running: {command}', flush=True)
    try:
        done = subprocess.run(command, shell=isinstance(command, str), cwd=ROOT, capture_output=True, text=True,
                              timeout=timeout, encoding='utf-8', errors='replace')
    except subprocess.TimeoutExpired:
        return report(name, False, f'timeout after {timeout} s')
    except OSError as e:
        return report(name, False, str(e))
    tail = '\n      '.join((done.stdout + done.stderr).strip().splitlines()[-12:])
    report(name, done.returncode == 0, '' if done.returncode == 0 else f'exit {done.returncode}\n      {tail}')


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    try:
        cfg = json.loads((ROOT / 'check.json').read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as e:
        sys.exit(f'FAIL  check.json is missing or invalid: {e}\n\nRESULT: FAIL')
    stack, soft = cfg.get('stack', 'other'), cfg.get('soft_lines', 500)
    hard = min(cfg.get('hard_lines', 800), 800)                  # check.json may tighten the limit, not lift it
    try:
        agreed = int(json.loads((ROOT / 'docs' / 'phase.json').read_text(encoding='utf-8-sig')).get('tier', 0))
    except (OSError, ValueError, TypeError, AttributeError):
        agreed = 0
    tier = cfg['tier'] = max(int(cfg.get('tier', 2)), agreed)         # the tier agreed with the owner cannot be lowered here
    all_files = list(files())
    code = [f for f in all_files if f.suffix in CODE and rel(f) != 'check.py']

    sim = (ROOT / cfg.get('sim', 'src/sim')).resolve()
    # libraries copied into a vendor folder are not ours to split, unless they sit in the simulation
    lengths = {f: f.read_text(encoding='utf-8', errors='replace').count('\n') for f in code
               if 'vendor' not in f.relative_to(ROOT).parts[:-1] or sim in f.parents}
    over = [f'{rel(f)} {n}' for f, n in lengths.items() if n > hard]
    near = [f'{rel(f)} {n}' for f, n in lengths.items() if soft < n <= hard]
    report('file length', not over, ', '.join(over), warn=tier == 1)
    if near:
        report('files to split soon', False, ', '.join(near), warn=True)
    loose = [f.name for f in code if f.parent == ROOT]
    report('source files in the root', len(loose) <= 3, f'{len(loose)}: move them into folders', warn=tier == 1)
    architecture(code, cfg, stack)

    secrets, big = [], []
    for f in all_files:
        if f.name.startswith('.env'):
            continue
        size = f.stat().st_size
        if size > 50 * 1024 * 1024:
            big.append(f.name)
        elif size < 1024 * 1024 and SECRET.search(f.read_text(encoding='utf-8', errors='ignore')):
            secrets.append(rel(f))
    report('no secrets in files', not secrets, ', '.join(secrets))
    report('no file over 50 MB', not big, ', '.join(big))
    report('git repository', (ROOT / '.git').exists(), '', warn=tier == 1)

    if stack == 'web':
        if any(f.name.endswith(('.test.mjs', '.test.js')) for f in code):
            run('tests', 'node --test')
        else:
            report('tests', False, 'no *.test.mjs found', warn=tier == 1)
    elif stack == 'godot':
        godot = os.environ.get('GODOT') or shutil.which('godot')
        if godot and (ROOT / 'tests' / 'run.gd').exists():
            run('tests', [godot, '--headless', '--path', '.', '-s', 'tests/run.gd'], 300)
        else:
            report('tests', False, 'set the GODOT environment variable to the Godot executable', warn=tier == 1)
    commands = cfg.get('commands', [])
    if not commands:
        report('playthrough or screenshot command', False, 'none in check.json: nothing runs the game itself', warn=tier < 3)
    for c in commands:
        run(c['name'], c['run'], c.get('timeout', 600))

    ok = all(results)
    print('\nRESULT:', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
