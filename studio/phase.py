"""Where a project is in its life, and whether it may move on.

  python phase.py status <project>    current phase and the file to read
  python phase.py check <project>     is the current phase's gate satisfied?
  python phase.py next <project>      move on, only if check passes
  python phase.py back <project> <n>  return to an earlier phase (a changed idea, a feedback round)

The gate runs the kit's copy of check.py, not the project's, and a tier never goes down without going back to
phase 0. A builder who edits docs/ by hand can still cheat: these rules stop shortcuts, not forgery.
This checks that the evidence exists. It cannot tell whether the game is fun, whether QA really played it or
whether the owner really said yes: an approval line must quote the owner, and only the owner's words count.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

STUDIO = Path(__file__).resolve().parent
PHASES = STUDIO / 'phases'
STAMP = '%Y%m%d-%H%M%S'
BRIEF_ROWS = ('Game', 'Player and platform', 'Look and reference', 'Stack and why', 'Tier', 'Not in scope')
LOCKED = {'stack': 'other', 'sim': 'src/sim', 'data': 'data'}     # check.json settings fixed when phase 0 is left
MAGIC = {'.png': b'\x89PNG', '.jpg': b'\xff\xd8\xff', '.jpeg': b'\xff\xd8\xff', '.webp': b'RIFF'}
APPROVAL = re.compile(r'^Owner:\s*approved\s+(\d{4}-\d\d-\d\d)\s*[-—:]\s*"(.{2,})"\s*$', re.M)
POLISH_AREAS = {2: ['clarity', 'motion', 'ui', 'performance', 'stability'],
                3: ['clarity', 'motion', 'ui', 'performance', 'stability', 'audio', 'soak', 'devices']}


def load():
    phases = {}
    for f in sorted(PHASES.glob('*.md')):
        _, front, _ = f.read_text(encoding='utf-8').split('---', 2)
        meta = dict(line.split(':', 1) for line in front.strip().splitlines())
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        meta['tiers'] = [int(x) for x in meta['tiers'].split()]
        meta['file'] = f
        phases[int(f.name.split('-')[0])] = meta
    return phases


def read(project, rel):
    path = project / rel
    return path.read_text(encoding='utf-8-sig', errors='replace') if path.is_file() else ''


def state(project):
    """(phase, tier, the phase record)."""
    try:
        record = json.loads(read(project, 'docs/phase.json'))
        phase = int(record['phase'])
        config = read(project, 'check.json')
        tier = int(json.loads(config).get('tier', 2)) if config else 2    # an older project has no check.json yet
        locked = int(record.get('tier', 0))
    except (ValueError, KeyError, TypeError, AttributeError):
        sys.exit(f'{project}: docs/phase.json is missing or invalid (or check.json is broken). Create projects with '
                 'studio/scaffold.py; for an older one add docs/phase.json containing {"phase": 0}.')
    if locked > tier:
        print(f'note: check.json says tier {tier} but tier {locked} was agreed; using {locked} '
              '(to lower it, go back to phase 0 and ask the owner)')
    return phase, max(tier, locked), record

def rows(text):
    """Markdown table rows without the header and separator."""
    lines = [l.strip() for l in text.splitlines() if l.strip().startswith('|')]
    cells = [[c.strip() for c in l.strip('|').split('|')] for l in lines if not re.fullmatch(r'[|:\-\s]+', l)]
    return cells[1:]


def passed(text):
    """True only when the first written line is exactly the pass verdict."""
    first = next((line.strip() for line in text.lstrip('\ufeff').splitlines() if line.strip()), '')
    return first == 'VERDICT: PASS'


def settings(project):
    try:
        return json.loads(read(project, 'check.json') or '{}')
    except ValueError:
        return {}


def misnamed_reports(project, milestone):
    """Reports that mention this milestone but would be skipped, so a failing one could hide."""
    good = re.compile(rf'm{re.escape(milestone)}-\d{{8}}-\d{{6}}(?:-[\w.-]+)?\.md', re.I)
    return sorted(f.name for f in (project / 'docs' / 'qa').glob('*.md')
                  if re.match(rf'm{re.escape(milestone)}(?![A-Za-z0-9])', f.name, re.I) and not good.fullmatch(f.name))


def newest_report(project, milestone):
    """(time stamp, path) of the newest QA report of one milestone, or None."""
    pattern = re.compile(rf'm{re.escape(milestone)}-(\d{{8}}-\d{{6}})(?:-[\w.-]+)?\.md')
    found = [(m.group(1), f) for f in (project / 'docs' / 'qa').glob('*.md') if (m := pattern.fullmatch(f.name))]
    return max(found) if found else None


def qa_gate(project, need, since=None):
    """Every milestone's newest report passes; with `since`, at least one of them was made after that time."""
    milestones = sorted(f.stem for f in (project / 'docs' / 'milestones').glob('*.md') if f.stem.lower() != 'readme')
    need(milestones, 'docs/milestones/: no milestone')
    newest = []
    for m in milestones:
        report = newest_report(project, m)
        ok = report and passed(report[1].read_text(encoding='utf-8-sig', errors='replace'))
        need(ok, f'docs/qa/: milestone {m} needs its newest report m{m}-YYYYMMDD-HHMMSS[-who].md to start with the '
                 f'line "VERDICT: PASS" (newest: {report[1].name if report else "none"})')
        if ok:
            newest.append(report[0])
        odd = misnamed_reports(project, m)
        need(not odd, f'docs/qa/: rename to m{m}-YYYYMMDD-HHMMSS[-who].md so it counts: ' + ', '.join(odd))
    if since is not None:
        need(since and any(stamp >= since for stamp in newest),
             'docs/qa/: needs a new QA pass made during this phase' +
             ('' if since else ' (docs/phase.json has no "entered" time: add "entered": "YYYYMMDD-HHMMSS")'))


def image(project, cell):
    """The image file named in a table cell, or None."""
    link = re.search(r'\]\(([^)]+)\)', cell)                       # ![alt](path) works too
    name = link.group(1) if link else cell.strip('` ')
    path = project / name
    magic = MAGIC.get(path.suffix.lower())
    if not name or not magic or not path.is_file() or path.stat().st_size < 1024:
        return None
    return path if path.read_bytes().startswith(magic) else None


def shots_gate(project, need, rel, sizes):
    """A table of screenshots, each beside the reference it is judged against."""
    good, bad, used = set(), [], {}
    for row in rows(read(project, rel)):
        shot, ref = (image(project, row[2]), image(project, row[3])) if len(row) >= 4 else (None, None)
        if not (shot and ref) or shot.read_bytes() == ref.read_bytes():
            bad.append(row[0] if row else '?')
            continue
        size = re.sub(r'\s+', '', row[1].lower().replace('×', 'x'))
        if used.setdefault(shot.read_bytes(), size) != size:
            bad.append(f'{row[0]} (the same screenshot cannot stand for two sizes)')
            continue
        good.add(size)
    need(not bad, f'{rel}: each row needs its own screenshot and a different reference image, png, jpg or webp, '
                  'paths from the project root: ' + ', '.join(bad))
    need(len(good) >= sizes, f'{rel}: needs "| screen | size | screenshot | reference |" rows for '
                             f'at least {sizes} screen size(s)')

def gate(project, number, meta, tier, record):
    """The list of things still missing."""
    missing = []

    def need(ok, message):
        if not ok:
            missing.append(message)

    def filled(rel, what, pattern=r'\S'):
        need(re.search(pattern, read(project, rel), re.M), f'{rel}: {what}')

    if number == 0:
        cells = [[c.strip() for c in l.strip().strip('|').split('|')]
                 for l in read(project, 'docs/BRIEF.md').splitlines() if l.strip().startswith('|')]
        brief = {c[0]: c[1] for c in cells if len(c) >= 2}
        empty = [name for name in BRIEF_ROWS if not brief.get(name)]
        need(not empty, 'docs/BRIEF.md: unfilled rows: ' + ', '.join(empty))
        stated = re.search(r'\d', brief.get('Tier', ''))
        need(not brief.get('Tier') or (stated and int(stated.group()) == tier),
             f'docs/BRIEF.md: the Tier row does not match tier {tier} in check.json')
    elif number == 1:
        need(len(rows(read(project, 'docs/art/REFERENCES.md'))) >= 2, 'docs/art/REFERENCES.md: at least 2 reference rows')
        filled('docs/art/DIRECTION.md', 'the chosen direction and the rejected ones')
        shots_gate(project, need, 'docs/art/UI-SHOTS.md', 1)
    elif number == 2:
        filled('docs/PROTOTYPE.md', 'how to run')
        for word in ('keep', 'discard'):
            need(re.search(word, read(project, 'docs/PROTOTYPE.md'), re.I), f'docs/PROTOTYPE.md: the {word} list')
    elif number == 3:
        filled('docs/DECISIONS.md', 'at least one "## " entry', r'^## ')
        filled('docs/BACKLOG.md', 'the ordered backlog', r'^\d+\.')
        filled('docs/milestones/1.md', 'acceptance criteria', r'^- \[.\] \S')
    elif number in (4, 5):
        need(list((project / 'docs' / 'milestones').glob('*.md')), 'docs/milestones/: no milestone')
    elif number == 6:
        m = re.search(r'^Artifact:\s*(\S.*)$', read(project, 'docs/RELEASE.md'), re.M)
        need(m and (project / m.group(1).strip()).exists(), 'docs/RELEASE.md: an "Artifact: <path>" line pointing at a file that exists')
        need((project / 'docs' / 'FEEDBACK.md').is_file(), 'docs/FEEDBACK.md')

    if tier == 1 and number == 2:
        qa_gate(project, need)                  # a spike is reviewed once, at its end
    if meta.get('qa') == 'yes':
        qa_gate(project, need, record.get('entered', '') if meta.get('polish') == 'yes' else None)
    if meta.get('polish') == 'yes':
        shots_gate(project, need, 'docs/qa/UI-SHOTS.md', 2)
        graded = {r[0].lower(): r[1:] for r in rows(read(project, 'docs/qa/POLISH.md')) if r}
        for area in POLISH_AREAS[3 if tier == 3 else 2]:
            row = graded.get(area)
            proof = row and row[0].lower() == 'pass' and len(row) > 1 and row[1] and (project / row[1].strip('`')).is_file()
            if area == 'ui':
                proof = proof and image(project, row[1])
            need(proof, f'docs/qa/POLISH.md: {area} needs "pass" and an evidence file that exists'
                        + (' (a screenshot)' if area == 'ui' else ''))
    if meta.get('owner') == 'yes':
        need(APPROVAL.search(read(project, f'docs/gates/phase-{number}.md')),
             f'docs/gates/phase-{number}.md: Owner: approved YYYY-MM-DD - "the owner\'s own words" (write it only when the owner said so)')
    if meta.get('check') == 'yes':
        config = settings(project)
        for key, default in LOCKED.items():
            if key in record:
                need(config.get(key, default) == record[key],
                     f'check.json: {key} is "{config.get(key, default)}" but "{record[key]}" was agreed '
                     '(to change it, go back to phase 0 and ask the owner)')
        if record.get('stack', config.get('stack')) == 'web':
            need(config.get('commands'), 'check.json: a web game needs a command that runs it (the scaffold uses '
                                         '"node tools/smoke.mjs")')
        done = subprocess.run([sys.executable, str(STUDIO / 'check.py')], cwd=project, capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=900)
        fails = [l for l in (done.stdout + done.stderr).splitlines() if l.startswith('FAIL')]
        need(done.returncode == 0, "the kit's check.py fails: " + '; '.join(fails)[:300])
    return missing


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('status', 'check', 'next', 'back'))
    ap.add_argument('project', type=Path)
    ap.add_argument('number', nargs='?', type=int)
    a = ap.parse_args()
    project = a.project.resolve()
    phases = load()
    number, tier, record = state(project)
    if number not in phases:
        sys.exit(f'Unknown phase {number}')
    meta = phases[number]
    path_of = [n for n, m in phases.items() if tier in m['tiers']]

    def move(to):
        new = {'phase': to, 'entered': datetime.now().strftime(STAMP)}
        if to:                                  # going back to phase 0 is the only way to agree a lower tier
            new['tier'] = tier                  # or different check settings
            config = settings(project)
            for key, default in LOCKED.items():
                new[key] = record.get(key, config.get(key, default))
        (project / 'docs' / 'phase.json').write_text(json.dumps(new) + '\n', encoding='utf-8')
        print(f'now in phase {to} {phases[to]["name"]}: read {phases[to]["file"]}')

    if a.cmd == 'back':
        if a.number not in path_of or a.number >= number:
            sys.exit(f'Choose an earlier phase of tier {tier}: {[n for n in path_of if n < number]}')
        # approvals from here on belong to the old plan
        for f in (project / 'docs' / 'gates').glob('phase-*.md'):
            if int(f.stem.split('-')[1]) >= a.number:
                f.rename(f.with_name(f.stem + f'.old{len(list(f.parent.glob(f.stem + ".old*")))}'))
        return move(a.number)

    print(f'phase {number} {meta["name"]} (tier {tier}; path {" -> ".join(map(str, path_of))}) — read {meta["file"]}')
    if a.cmd == 'status':
        return
    missing = gate(project, number, meta, tier, record)
    print('\n'.join('missing: ' + m for m in missing) or 'gate: PASS')
    if missing:
        sys.exit(1)
    if a.cmd == 'next':
        later = [n for n in path_of if n > number]
        if not later:
            print('this was the last phase of this tier')
        else:
            move(later[0])


if __name__ == '__main__':
    main()
