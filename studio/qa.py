"""Ask a fresh agent to try to break the build. It reports; it does not fix.

  python qa.py <project> --milestone 1 [--reviewer codex|claude] [--image shot.png ...] [--timeout 1200] [--dry-run]

The reviewer works on a throwaway copy of the project. Codex is sandboxed to that copy. Claude has a shell and
is not sandboxed, so the original is fingerprinted before and after and a change voids the review.
Uses the reviewer's subscription quota. The report is written to <project>/docs/qa/.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from phase import passed

KIT_CHECK = Path(__file__).resolve().parent / 'check.py'
# the builder's own account of the work: the reviewer must not see it
HIDDEN = {'docs/handoff', 'docs/STATE.md', 'docs/qa', 'docs/gates'}

PROMPT = '''You are the independent QA for a game project in the current folder. You did not build it.
Judge only what you can run and see. Do not trust notes, reports or claims in the repository about quality.

Read docs/BRIEF.md and docs/milestones/{milestone}.md. Those acceptance criteria are what you test.
If docs/art/REFERENCES.md names references, compare what you see with them. For anything that moves, check feet
sliding, gait, arm swing, turning, clipping and placeholder characters or UI.

Do:
1. Run `python check.py` and record the result.
2. Run the game or its tests yourself. Exercise the failure paths that apply to this game (for example lose,
   retry, odd input, the edges of the play area, save and load if it saves).
3. Open screenshots or captured frames for anything visual and describe what you actually see.
4. Look for architecture damage: rules mixed with rendering, numbers hard-coded outside data, long files,
   duplicated logic. The script gate only catches simple cases.

This is a throwaway copy. Do not fix anything.

Answer with this report only:
The first line is exactly "VERDICT: PASS" or exactly "VERDICT: FAIL", with nothing else on it.
FAIL if there is any blocking or major finding, or if a criterion could not be tested.
CRITERIA: one line each: met / not met / not tested, with the evidence
FINDINGS: severity (blocking, major, minor), how to reproduce, expected, actual, file if known
NOT COVERED: what you did not or could not check
'''
IGNORED = {'.git', 'node_modules', 'out', '__pycache__'}
EVIDENCE = '''
The runner already ran `python check.py` on this copy, outside your sandbox. Its output is below, and
screenshots it produced are in out/ (attached when the reviewer supports images). Your sandbox may be unable to
start a browser or engine: then judge boot and looks from this evidence and list live play under NOT COVERED.
A browser or engine that fails to start only inside your sandbox is not a finding and not a reason to fail.

--- check.py (exit {code}) ---
{output}
'''


def gather(work, timeout):
    """Run the gate on the copy. Returns (text for the prompt, screenshots)."""
    if not (work / 'check.py').exists():
        return '', []
    try:
        done = subprocess.run([sys.executable, 'check.py'], cwd=work, capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=timeout)
        code, output = done.returncode, (done.stdout + done.stderr)[-4000:]
    except subprocess.TimeoutExpired:
        code, output = 'timeout', f'check.py did not finish within {timeout} s'
    shots = sorted((work / 'out').rglob('*.png'))[:4] if (work / 'out').exists() else []
    return EVIDENCE.format(code=code, output=output), shots


def blind_copy(project, work):
    """Copy what a reviewer may see, with the kit's own gate and an empty git repository (no history)."""
    def ignore(folder, names):
        here = Path(folder).relative_to(project)
        return {n for n in names if n in ('.git', '__pycache__') or (here / n).as_posix() in HIDDEN | {'out'}}
    shutil.copytree(project, work, ignore=ignore)
    if (work / 'check.json').exists():
        shutil.copy2(KIT_CHECK, work / 'check.py')
    subprocess.run(['git', 'init', '-q'], cwd=work, capture_output=True)


def fingerprint(project):
    digest = hashlib.sha256()
    for base, dirs, names in os.walk(project):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED and Path(base, d) != project / 'docs' / 'qa')
        for name in sorted(names):
            path = Path(base, name)
            digest.update(path.relative_to(project).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project', type=Path)
    ap.add_argument('--milestone', required=True)
    ap.add_argument('--reviewer', choices=('codex', 'claude'), default='codex')
    ap.add_argument('--image', action='append', default=[], help='screenshot to attach (codex only)')
    ap.add_argument('--timeout', type=int, default=1200)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    project = a.project.resolve()
    brief = project / 'docs' / 'milestones' / f'{a.milestone}.md'
    if not brief.exists():
        sys.exit(f'Write the acceptance criteria first: {brief}')
    exe = shutil.which(a.reviewer)
    if not exe:
        sys.exit(f'{a.reviewer} is not installed or not on PATH')
    report = project / 'docs' / 'qa' / f'm{a.milestone}-{datetime.now():%Y%m%d-%H%M%S}-{a.reviewer}.md'
    work = Path(tempfile.mkdtemp(prefix='qa-')) / project.name
    print('reviewer:', a.reviewer, '| copy:', work, '| report:', report)
    if a.dry_run:
        print('would copy the project without the builder\'s notes, run check.py on the copy, then start', a.reviewer)
        return
    blind_copy(project, work)
    report.parent.mkdir(parents=True, exist_ok=True)
    evidence, shots = gather(work, a.timeout)
    if a.reviewer == 'codex':
        command = [exe, 'exec']
        for image in [Path(i).resolve() for i in a.image] + shots:
            command += ['-i', str(image)]          # before the other flags: -i takes several values
        command += ['-C', str(work), '-s', 'workspace-write', '--skip-git-repo-check', '--ephemeral',
                    '-o', str(report), '-']
    else:
        command = [exe, '-p', '--output-format', 'text', '--allowedTools', 'Read,Glob,Grep,Bash']
    before = fingerprint(project)
    try:
        done = subprocess.run(command, input=PROMPT.format(milestone=a.milestone) + evidence, cwd=work, capture_output=True,
                              text=True, encoding='utf-8', errors='replace', timeout=a.timeout)
    except subprocess.TimeoutExpired:
        sys.exit(f'No report: timed out after {a.timeout} s. Treat this milestone as not reviewed.')
    if fingerprint(project) != before:
        sys.exit('The project changed while QA ran. Treat this review as void; check `git status`.')
    if a.reviewer == 'claude' and done.returncode == 0:
        report.write_text(done.stdout, encoding='utf-8')
    if done.returncode or not report.exists() or not report.stat().st_size:
        sys.exit(f'No report (exit {done.returncode}). Treat this milestone as not reviewed.\n{done.stderr[-1500:]}')
    text = report.read_text(encoding='utf-8')
    shutil.rmtree(work.parent, ignore_errors=True)
    print(text)
    sys.exit(0 if passed(text) else 2)


if __name__ == '__main__':
    main()
