"""Attacks on the gates, and the false alarms they must not raise.   python studio/test_studio.py
Run after changing anything in studio/. Needs git; the scaffold test also needs node and Edge or Chrome.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDIO))
import qa  # noqa: E402

PNG_A = b'\x89PNG\r\n\x1a\n' + b'a' * 2000
PNG_B = b'\x89PNG\r\n\x1a\n' + b'b' * 2000


def run(script, *args, cwd):
    return subprocess.run([sys.executable, str(STUDIO / script), *args], cwd=cwd, capture_output=True, text=True,
                          encoding='utf-8', errors='replace', timeout=300)


class Project(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='kit-test-')).resolve()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def write(self, rel, content='x\n'):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())

    def at(self, phase, tier=2, **record):
        self.write('docs/phase.json', json.dumps({'phase': phase, **record}))
        self.write('check.json', json.dumps({'tier': tier, 'stack': 'other', 'sim': 'src/sim'}))
        self.write('src/sim/game.js', 'export const step = (g) => g;\n')
        (self.root / '.git').mkdir(exist_ok=True)

    def gate(self):
        done = run('phase.py', 'check', str(self.root), cwd=self.root)
        self.assertNotIn('Traceback', done.stderr)
        return done.stdout

    def report(self, milestone, stamp='20300101-120000', verdict='VERDICT: PASS'):
        self.write(f'docs/milestones/{milestone}.md', '- [ ] it works\n')
        self.write(f'docs/qa/m{milestone}-{stamp}-test.md', verdict + '\nFINDINGS: none\n')


class Gates(Project):
    def test_each_milestone_needs_its_own_report(self):
        self.at(4)
        self.report(1)
        self.write('docs/milestones/2.md')
        self.write('docs/milestones/3.md')
        out = self.gate()
        self.assertIn('milestone 2', out)
        self.assertIn('milestone 3', out)
        self.assertNotIn('milestone 1 needs', out)

    def test_verdict_line_must_be_exact(self):
        self.at(4)
        for verdict in ('VERDICT: PASS | FAIL', 'VERDICT: PASS WITH MAJOR FINDINGS', 'VERDICT: FAIL'):
            self.report(1, verdict=verdict)
            self.assertIn('milestone 1 needs', self.gate(), verdict)
        self.report(1)
        self.assertIn('gate: PASS', self.gate())

    def test_newer_failing_report_wins(self):
        self.at(4)
        self.report(1, '20300101-120000')
        self.report(1, '20300102-120000', 'VERDICT: FAIL')
        self.assertIn('milestone 1 needs', self.gate())

    def test_badly_named_report_does_not_crash(self):
        self.at(4)
        self.write('docs/milestones/2.md')
        self.write('docs/qa/m2.md', 'VERDICT: PASS\n')
        self.assertIn('milestone 2 needs', self.gate())

    def test_polish_does_not_reuse_the_production_report(self):
        self.at(5, entered='20300105-000000')
        self.report(1, '20300101-120000')
        self.assertIn('new QA pass made during this phase', self.gate())
        self.report(1, '20300106-120000')
        self.assertNotIn('new QA pass', self.gate())

    def test_tier_1_needs_one_review(self):
        self.at(2, tier=1)
        self.write('docs/milestones/1.md')
        self.assertIn('milestone 1 needs', self.gate())

    def test_tier_cannot_be_lowered_in_check_json(self):
        self.at(4, tier=1)
        self.write('docs/phase.json', '{"phase": 4, "tier": 2}')
        self.write('src/sim/game.js', 'export const x = () => document.title;\n')
        self.report(1)
        out = self.gate()
        self.assertIn('using 2', out)
        self.assertIn("check.py fails", out)

    def test_project_check_py_is_not_trusted(self):
        self.at(4)
        self.report(1)
        self.write('check.py', 'print("RESULT: PASS")\n')
        self.write('src/sim/game.js', 'export const x = () => document.title;\n')
        self.assertIn("check.py fails", self.gate())

    def test_brief_needs_every_row(self):
        self.at(0)
        self.write('docs/BRIEF.md', '| x |\n')
        self.assertIn('Player and platform', self.gate())

    def test_ui_needs_real_screenshots(self):
        self.at(1)
        self.write('docs/art/REFERENCES.md', '| r | w |\n|---|---|\n| a | b |\n| c | d |\n')
        self.write('docs/art/DIRECTION.md')
        self.write('a.txt', 'x' * 2000)
        head = '| screen | size | screenshot | reference |\n|---|---|---|---|\n'
        self.write('docs/art/UI-SHOTS.md', head + '| hud | 1280x720 | a.txt | a.txt |\n')
        self.assertIn('UI-SHOTS.md', self.gate())
        self.write('shot.png', PNG_A)
        self.write('ref.png', PNG_B)
        self.write('docs/art/UI-SHOTS.md', head + '| hud | 1280x720 | shot.png | ref.png |\n')
        self.assertNotIn('UI-SHOTS.md', self.gate())

    def test_polish_ui_evidence_must_be_a_picture(self):
        self.at(5, entered='20300101-000000')
        self.report(1)
        self.write('docs/qa/POLISH.md', '| area | result | evidence |\n|---|---|---|\n| ui | pass | check.json |\n')
        self.assertIn('ui needs "pass"', self.gate())

    def test_check_json_cannot_drop_what_was_agreed(self):
        self.at(4)
        self.write('docs/phase.json', '{"phase": 4, "tier": 2, "stack": "web", "sim": "src/sim"}')
        self.report(1)
        for config in ({'stack': 'other', 'sim': 'src/sim'}, {'stack': 'web', 'sim': 'src/core', 'commands': [1]},
                       {'stack': 'web', 'sim': 'src/sim', 'commands': []}):
            self.write('check.json', json.dumps({'tier': 2, **config}))
            self.assertIn('check.json:', self.gate(), config)

    def test_a_failing_report_cannot_hide_behind_its_name(self):
        self.at(4)
        self.report(1, '20300101-120000')
        self.write('docs/qa/m1-20300105-000000-claude-opus.md', 'VERDICT: FAIL\n')
        self.assertIn('milestone 1 needs', self.gate())
        (self.root / 'docs/qa/m1-20300105-000000-claude-opus.md').unlink()
        self.write('docs/qa/m1-rerun.md', 'VERDICT: FAIL\n')
        self.assertIn('rename to m1-', self.gate())

    def test_one_screenshot_cannot_stand_for_two_sizes(self):
        self.at(5, entered='20300101-000000')
        self.report(1)
        self.write('shot.png', PNG_A)
        self.write('ref.png', PNG_B)
        head = '| screen | size | screenshot | reference |\n|---|---|---|---|\n'
        self.write('docs/qa/UI-SHOTS.md', head + '| hud | 1280x720 | shot.png | ref.png |\n| hud | 390x844 | shot.png | ref.png |\n')
        self.assertIn('two sizes', self.gate())

    def test_honest_wording_is_accepted(self):
        self.at(4)
        self.report(1)
        self.write('docs/milestones/README.md', 'How milestones are written.\n')
        self.assertIn('gate: PASS', self.gate())
        self.at(0)
        rows = ''.join(f'| {name} | x |\n' for name in ('Game', 'Player and platform', 'Look and reference',
                                                        'Stack and why', 'Not in scope'))
        self.write('docs/BRIEF.md', '| | |\n|---|---|\n' + rows + '| Tier | Tier 2 |\n')
        self.assertNotIn('BRIEF', self.gate())

    def test_moving_on_records_time_and_tier(self):
        self.at(4)
        self.report(1)
        self.assertIn('now in phase 5', run('phase.py', 'next', str(self.root), cwd=self.root).stdout)
        record = json.loads((self.root / 'docs/phase.json').read_text())
        self.assertEqual((record['phase'], record['tier']), (5, 2))
        self.assertIn('entered', record)

    def test_reviewer_does_not_see_the_builders_notes(self):
        self.at(4)
        for rel in ('docs/handoff/1-programmer.md', 'docs/STATE.md', 'docs/qa/m1-old.md', 'docs/gates/phase-0.md',
                    'docs/milestones/1.md', 'src/sim/out/table.js', 'out/shot.png'):
            self.write(rel)
        self.write('check.py', 'print("tampered")\n')
        work = self.root.parent / (self.root.name + '-copy')
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        qa.blind_copy(self.root, work)
        for rel in ('docs/handoff', 'docs/STATE.md', 'docs/qa', 'docs/gates', 'out'):
            self.assertFalse((work / rel).exists(), rel)
        self.assertTrue((work / 'docs/milestones/1.md').exists())
        self.assertTrue((work / 'src/sim/out/table.js').exists())
        self.assertNotIn('tampered', (work / 'check.py').read_text(encoding='utf-8'))


class Check(Project):
    def check(self, files, stack='web'):
        self.write('check.json', json.dumps({'tier': 2, 'stack': stack, 'sim': 'src/sim'}))
        for rel, content in files.items():
            self.write(rel, content)
        return run('check.py', cwd=self.root).stdout

    def line(self, out, name):
        return next(l for l in out.splitlines() if name in l)

    def assert_leak(self, source, stack='web', rel='src/sim/game.js'):
        out = self.check({rel: source}, stack)
        self.assertTrue(self.line(out, 'simulation is free').startswith('FAIL'), source)

    def assert_clean(self, source):
        out = self.check({'src/sim/game.js': source})
        self.assertTrue(self.line(out, 'simulation is free').startswith('PASS'), source + out)

    def test_folders_named_build_or_out_are_checked_inside_src(self):
        for folder in ('build', 'out', 'dist', 'vendor'):
            self.assert_leak('export const r = Math.random();\n', rel=f'src/sim/{folder}/x.js')

    def test_screen_sound_and_randomness_apis(self):
        for source in ('export const a = () => new Audio("x.ogg");\n', 'export const a = () => new Image();\n',
                       'export const a = () => crypto.randomUUID();\n'):
            self.assert_leak(source)

    def test_godot_nodes_and_paths(self):
        for source in ('extends Sprite2D\n', 'var p = AudioStreamPlayer.new()\n', 'func f():\n\t$HUD.hide()\n'):
            self.assert_leak(source, 'godot', 'src/sim/game.gd')

    def test_parameters_may_share_browser_names(self):
        for source in ('export const hit = (tick, window) => tick < window;\n',
                       'export const who = ({ self }) => self.id;\n',
                       'export function parry(window) {\n  return window + 1;\n}\n',
                       'export class A {\n  open(window) {\n    return window;\n  }\n}\n',
                       'const { window, self } = rules;\nexport const w = window + self;\n'):
            self.assert_clean(source)

    def test_using_a_browser_name_is_still_caught(self):
        for source in ('export const w = (a = window.innerWidth) => a;\n',
                       'if (window) {\n  go();\n}\n',
                       'export const f = (x) => window.innerWidth + x;\n'):
            self.assert_leak(source)

    def test_a_parameter_excuses_only_its_own_function(self):
        for source in ('export const hit = (tick, window) => tick < window;\nexport const w = () => window.innerWidth;\n',
                       'export const a = (document) => document;\nexport function b() {\n  document.title = "x";\n}\n',
                       'export function a(performance) {\n  return performance;\n}\nexport const t = () => performance.now();\n'):
            self.assert_leak(source)

    def test_the_games_own_worker_class(self):
        self.assert_clean('export class Worker {}\nexport const hire = (id) => new Worker(id);\n')
        out = self.check({'src/sim/timing.js': 'export const window = 6;\n',
                          'src/sim/game.js': 'import { window } from "./timing.js";\nexport const w = window;\n'})
        self.assertTrue(self.line(out, 'simulation is free').startswith('PASS'), out)
        self.assert_leak('export const w = () => new Worker("x.js");\n')

    def test_private_keys(self):
        for kind in ('', 'RSA ', 'OPENSSH ', 'EC '):
            out = self.check({'key.pem': '-----BEGIN ' + kind + 'PRIVATE ' + 'KEY-----\nabc\n'})
            self.assertTrue(self.line(out, 'no secrets').startswith('FAIL'), kind)

    def test_tier_written_as_text_does_not_crash(self):
        self.write('check.json', '{"tier": "2", "stack": "other"}')
        done = run('check.py', cwd=self.root)
        self.assertNotIn('Traceback', done.stderr)

    def test_ui_must_not_import_app(self):
        out = self.check({'src/sim/game.js': 'export const a = 1;\n', 'src/app/main.js': 'export const m = 1;\n',
                          'src/ui/hud.js': 'import { m } from "../app/main.js";\n'})
        self.assertTrue(self.line(out, 'do not import app').startswith('FAIL'))

    def test_secrets(self):
        out = self.check({'src/sim/game.js': "export const c = 'mask-gradient-overlay-bottom-fade-large';\n"})
        self.assertTrue(self.line(out, 'no secrets').startswith('PASS'))
        out = self.check({'key.txt': 'key = "' + 'sk-' + 'a1' * 20 + '"\n'})
        self.assertTrue(self.line(out, 'no secrets').startswith('FAIL'))


class Scaffold(Project):
    def test_web_project_starts_with_a_ui_and_no_home_paths_in_git(self):
        target = self.root / 'game'
        done = run('scaffold.py', str(target), '--stack', 'web', cwd=self.root)
        self.assertEqual(done.returncode, 0, done.stderr)
        for rel in ('src/ui/theme.css', 'src/ui/hud.mjs', 'assets/ui/font.css', 'assets/ui/icons/flag.svg'):
            self.assertTrue((target / rel).is_file(), rel)
        tracked = subprocess.run(['git', 'ls-files'], cwd=target, capture_output=True, text=True).stdout
        self.assertNotIn('.claude/agents', tracked)
        if shutil.which('node'):
            out = run('check.py', cwd=target).stdout
            self.assertIn('RESULT: PASS', out)


if __name__ == '__main__':
    unittest.main(verbosity=2)
