"""Create a new game project with the studio layout, a passing check and git.

  python scaffold.py <folder> --stack web|godot|other --tier 1|2|3 --name "Title"
"""
import argparse
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]

COMMON = {
    # .claude/agents holds paths on this machine: every clone writes its own with team.py install
    '.gitignore': '.claude/agents/\nnode_modules/\ndist/\nbuild/\nout/\n__pycache__/\n.env*\n.godot/\n*.blend1\n',
    'AGENTS.md': '''# {name}

Read first: the studio rules (`studio/` in agent-game-kit), then `docs/STATE.md`. The current phase: `python <kit>/studio/phase.py status .`

- Stack: {stack}. Tier: {tier}. Created {today}.
- Verify with `python check.py`. Do not report done on a red check.
- Rules and numbers: simulation in `{sim}`, content in `{data}`. Simulation imports no rendering or assets.
- QA is a different agent: `python <kit>/studio/qa.py . --milestone <n>`.
- Ask before spending, publishing, installing or deleting.
''',
    'docs/BRIEF.md': '''# {name}

| | |
|---|---|
| Game | |
| Player and platform | |
| Look and reference | |
| Stack and why | {stack} |
| Tier | {tier} |
| Not in scope | |
''',
    'docs/DECISIONS.md': '# Decisions\n\nWhat was decided, why, what was rejected. Newest last.\n',
    'docs/milestones/1.md': '''# Milestone 1: the smallest loop

Acceptance criteria (visible or measurable, written before building):

- [ ] Start, win, lose and retry work from a cold start.
- [ ] Movement starts, stops and turns without jumps or jitter.
- [ ] A screenshot shows player, goal and threat clearly. Art level: simple shapes are fine.
- [ ] HUD and result screen use one theme: readable on the smallest target screen, no default controls, emoji or placeholders.
''',
    'docs/gates/README.md': '# Gates\n\nOne file per owner gate: `Owner: approved YYYY-MM-DD - "their words"`.\n',
    'docs/phase.json': '{{"phase": 0}}\n',
    'docs/STATE.md': '# State\n\nUpdated {today}. Any agent reads this first.\n\n- Works:\n- Broken:\n- Next: milestone 1\n',
    'docs/BACKLOG.md': '# Backlog\n\nOrdered. Core quality before new content.\n\n1. Milestone 1: the smallest loop\n',
    'docs/art/REFERENCES.md': '# References\n\nImage or clip, and what makes it good as visible behaviour.\n\n| Reference | What to match |\n|---|---|\n',
    'assets/REGISTER.md': '# Asset register\n\n| File | Made with | Prompt or script | Date | Licence |\n|---|---|---|---|---|\n',
}

WEB = {
    'package.json': '''{{
  "name": "{slug}",
  "private": true,
  "type": "module",
  "scripts": {{ "test": "node --test" }}
}}
''',
    'index.html': '''<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name}</title>
<link rel="stylesheet" href="./assets/ui/font.css">
<link rel="stylesheet" href="./src/ui/theme.css">
<body>
<canvas id="c" width="640" height="360"></canvas>
<div id="ui"></div>
<script>addEventListener("error", (e) => (document.body.dataset.error = e.message || "load failed"), true)</script>
<script type="module" src="./src/app/main.mjs"></script>
</body>
''',
    'src/app/main.mjs': '''// Boot and input. Wires the simulation to the view and the UI.
import {{ create, step }} from "../sim/game.mjs";
import {{ createHud }} from "../ui/hud.mjs";
import {{ draw }} from "../view/draw.mjs";

const canvas = document.querySelector("canvas");
let game = create();
let move = 0;
const restart = () => (game = create());
const hud = createHud(document.querySelector("#ui"), {{ onRestart: restart, onMove: (direction) => (move = direction) }});
addEventListener("keydown", (e) => {{
  if (e.key === "ArrowRight" || e.key === "d") move = 1;
  if (e.key === "ArrowLeft" || e.key === "a") move = -1;
  if (e.key === "r") restart();
}});
addEventListener("keyup", () => (move = 0));

// fixed 60 Hz simulation, drawn once per frame
let last = performance.now();
let owed = 0;
draw(canvas, game);
hud(game);
document.body.dataset.ready = "ok";
requestAnimationFrame(function frame(now) {{
  owed = Math.min(owed + now - last, 250);
  last = now;
  for (; owed >= 1000 / 60; owed -= 1000 / 60) step(game, {{ move }});
  draw(canvas, game);
  hud(game);
  requestAnimationFrame(frame);
}});
''',
    'src/view/draw.mjs': '''// Reads the simulation state and never changes it.
import rules from "../../data/rules.json" with {{ type: "json" }};

export function draw(canvas, g) {{
  const c = canvas.getContext("2d");
  const scale = (canvas.width - 80) / rules.goal;
  c.fillStyle = "#12161f";
  c.fillRect(0, 0, canvas.width, canvas.height);
  c.fillStyle = "#3a7d5c";
  c.fillRect(40 + rules.goal * scale - 6, 120, 12, 120);
  c.fillStyle = "#e8b04b";
  c.fillRect(40 + g.x * scale - 12, 168, 24, 24);
}}
''',
    'tools/serve.mjs': '''// Local static server: node tools/serve.mjs
import {{ createServer }} from "node:http";
import {{ readFile }} from "node:fs/promises";
import {{ extname, join, normalize, sep }} from "node:path";
import {{ fileURLToPath }} from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const types = {{ ".html": "text/html", ".css": "text/css", ".mjs": "text/javascript", ".js": "text/javascript", ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml", ".ttf": "font/ttf" }};

export function serve(port = 0) {{
  const server = createServer(async (req, res) => {{
    try {{
      const path = normalize(join(root, decodeURIComponent(new URL(req.url, "http://local").pathname)));
      const file = path.endsWith(sep) ? join(path, "index.html") : path;
      if (!file.startsWith(root)) throw new Error("outside the project");
      const body = await readFile(file);
      res.writeHead(200, {{ "content-type": types[extname(file)] || "application/octet-stream" }}).end(body);
    }} catch {{
      res.writeHead(404).end();
    }}
  }});
  return new Promise((ok) => server.listen(port, "127.0.0.1", () => ok(server)));
}}

if (process.argv[1] === fileURLToPath(import.meta.url)) {{
  const server = await serve(5173);
  console.log(`http://127.0.0.1:${{server.address().port}}/`);
}}
''',
    'tools/smoke.mjs': '''// Opens the game in a headless browser: fails if it does not boot, saves one screenshot per screen size in out/ui/.
import {{ execFile }} from "node:child_process";
import {{ existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync }} from "node:fs";
import {{ tmpdir }} from "node:os";
import {{ join }} from "node:path";
import {{ promisify }} from "node:util";
import {{ serve }} from "./serve.mjs";

const browser = [
  process.env.BROWSER_PATH,
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
].find((p) => p && existsSync(p));
if (!browser) throw new Error("No Edge or Chrome found: set BROWSER_PATH");

const server = await serve();
const url = `http://127.0.0.1:${{server.address().port}}/`;
const profile = mkdtempSync(join(tmpdir(), "smoke-"));
const run = (page, ...extra) =>
  promisify(execFile)(browser, ["--headless=new", "--disable-gpu", "--no-first-run", `--user-data-dir=${{profile}}`,
    "--virtual-time-budget=3000", ...extra, page], {{ timeout: 45000 }});
// headless browsers will not open a window narrower than about 500 px: show the game in a frame of the exact size
const framed = (width, height) => {{
  writeFileSync("out/frame.html",
    `<body style="margin:0;background:#000"><iframe src="/" width="${{width}}" height="${{height}}" style="display:block;border:0"></iframe>`);
  return `${{url}}out/frame.html`;
}};
const sizes = [["desktop", 1280, 720], ["phone", 390, 844]];       // change to the screens this game targets
rmSync("out/ui", {{ recursive: true, force: true }});
mkdirSync("out/ui", {{ recursive: true }});
try {{
  const {{ stdout }} = await run(url, "--dump-dom");
  if (!stdout.includes('data-ready="ok"') || stdout.includes("data-error=")) throw new Error("the game did not boot cleanly");
  for (const [name, width, height] of sizes) {{
    await run(framed(width, height), `--screenshot=${{join(process.cwd(), "out", "ui", `${{name}}.png`)}}`,
      `--window-size=${{Math.max(width, 600)}},${{height}}`);
    if (!existsSync(`out/ui/${{name}}.png`)) throw new Error(`no screenshot was written for ${{name}}`);
  }}
  console.log("booted; open the pictures in out/ui/ and look at them (the black margin is not part of the game)");
}} finally {{
  rmSync("out/frame.html", {{ force: true }});
  server.close();
  rmSync(profile, {{ recursive: true, force: true, maxRetries: 5 }});
}}
''',
    'src/sim/game.mjs': '''// Simulation only: no DOM, no rendering, no assets. Same commands give the same game.
import rules from "../../data/rules.json" with {{ type: "json" }};

export const create = () => ({{ tick: 0, x: 0, won: false, events: [] }});

export function step(g, cmd = {{}}) {{
  g.events = [];
  if (g.won) return g;
  g.tick++;
  g.x += (Number.isFinite(cmd.move) ? Math.max(-1, Math.min(1, cmd.move)) : 0) * rules.speed;
  if (g.x >= rules.goal) {{
    g.won = true;
    g.events.push({{ kind: "won", tick: g.tick }});
  }}
  return g;
}}
''',
    'data/rules.json': '{{ "speed": 0.25, "goal": 10 }}\n',
    'tests/game.test.mjs': '''import test from "node:test";
import assert from "node:assert/strict";
import {{ create, step }} from "../src/sim/game.mjs";

test("walking right wins, and the run repeats exactly", () => {{
  const play = () => {{
    const g = create();
    while (!g.won && g.tick < 1000) step(g, {{ move: 1 }});
    return g;
  }};
  assert.equal(play().tick, 40);
  assert.deepEqual(play(), play());
}});

test("bad input cannot corrupt the state", () => {{
  const g = create();
  for (const move of ["bad", NaN, Infinity, {{}}]) step(g, {{ move }});
  assert.equal(g.x, 0);
}});
''',
}

GODOT = {
    'project.godot': '; Engine configuration file.\nconfig_version=5\n\n[application]\n\nconfig/name="{name}"\n',
    'sim/game.gd': '''class_name Game
extends RefCounted
## Simulation only: no Node, no scene tree, no assets. Same commands give the same game.

var tick := 0
var x := 0.0
var won := false
var speed := 0.25
var goal := 10.0

func step(move: float) -> void:
\tif won:
\t\treturn
\ttick += 1
\tx += move * speed
\twon = x >= goal
''',
    'tests/run.gd': '''extends SceneTree
## godot --headless --path . -s tests/run.gd

func _init() -> void:
\tvar game = load("res://sim/game.gd").new()
\twhile not game.won and game.tick < 1000:
\t\tgame.step(1.0)
\tvar ok: bool = game.tick == 40
\tprint("tests: ", "PASS" if ok else "FAIL tick=%d" % game.tick)
\tquit(0 if ok else 1)
''',
    'data/README.md': 'Numbers, moves, levels and text. One place each.\n',
    'scenes/README.md': 'Views. Read simulation state; never change rules.\n',
}

STACKS = {
    'web': (WEB, 'src/sim', 'data'),
    'godot': (GODOT, 'sim', 'data'),
    'other': ({'src/sim/README.md': 'Simulation only: no rendering, no assets.\n', 'data/README.md': 'Content as data.\n'}, 'src/sim', 'data'),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder', type=Path)
    ap.add_argument('--stack', choices=STACKS, required=True)
    ap.add_argument('--tier', type=int, choices=(1, 2, 3), default=2)
    ap.add_argument('--name')
    a = ap.parse_args()
    target = a.folder.resolve()
    if target.exists() and any(target.iterdir()):
        sys.exit(f'Not empty: {target}')
    name = a.name or target.name
    files, sim, data = STACKS[a.stack]
    values = dict(name=name, slug=''.join(c if c.isalnum() else '-' for c in name.lower()), stack=a.stack,
                  tier=a.tier, today=date.today().isoformat(), sim=sim, data=data)
    for rel, text in {**COMMON, **files}.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text.format(**values) if rel != '.gitignore' else text, encoding='utf-8', newline='\n')
    if a.stack == 'web':                                      # theme, HUD, result screen, font and icons
        starter = KIT / 'studio' / 'starter'
        shutil.copytree(starter / 'web', target, dirs_exist_ok=True)
        with open(target / 'assets' / 'REGISTER.md', 'a', encoding='utf-8', newline='\n') as register:
            register.write((starter / 'web.register.md').read_text(encoding='utf-8'))
    shutil.copy2(KIT / 'studio' / 'check.py', target / 'check.py')
    (target / 'check.json').write_text(
        '{\n  "tier": %d,\n  "stack": "%s",\n  "sim": "%s",\n  "soft_lines": 500,\n  "hard_lines": 800,\n'
        '  "commands": %s\n}\n' % (a.tier, a.stack, sim,
                                    '[{"name": "browser boot", "run": "node tools/smoke.mjs", "timeout": 150}]' if a.stack == 'web' else '[]'),
        encoding='utf-8', newline='\n')
    subprocess.run([sys.executable, str(KIT / 'studio' / 'team.py'), 'install', str(target)], check=True, capture_output=True)
    for args in (['init', '-q', '-b', 'main'], ['add', '-A'], ['commit', '-q', '-m', f'Start {name} from agent-game-kit']):
        done = subprocess.run(['git', *args], cwd=target, capture_output=True, text=True)
        if done.returncode:
            print('git', args[0], 'failed:', done.stderr.strip())
            break
    print(f'Created {target} ({a.stack}, tier {a.tier}). Next: phase 0, fill docs/BRIEF.md (python studio/phase.py status <folder>)')


if __name__ == '__main__':
    main()
