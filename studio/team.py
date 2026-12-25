"""Roles of the studio team.

  python team.py roles
  python team.py prompt <role> --project <folder> --task "..."
  python team.py install <folder>           write Claude Code subagents into <folder>/.claude/agents/
  python team.py start <folder>             remember the current commit before a role begins work
  python team.py scope <folder> <role[,role]> [--since REF]
                                            fail if anything changed since the start falls outside the roles' folders
  python team.py check                      every skill exists and no file has two owners
"""
import argparse
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
ROLES = KIT / 'studio' / 'roles'


def load(name):
    path = ROLES / f'{name}.md'
    if not path.exists():
        sys.exit(f'No role "{name}". Roles: {", ".join(sorted(p.stem for p in ROLES.glob("*.md")))}')
    _, front, body = path.read_text(encoding='utf-8').split('---', 2)
    meta = dict(line.split(':', 1) for line in front.strip().splitlines())
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    for key in ('owns', 'skills'):
        meta[key] = [x.strip() for x in meta.get(key, '').split(',') if x.strip()]
    meta['when'] = [tuple(p.strip() for p in x.split('=', 1)) for x in meta.get('when', '').split(';') if x.strip()]
    meta['body'] = body.strip()
    return meta


def skill_path(ref):
    path = KIT / ref
    if path.is_dir():
        path = path / 'SKILL.md'
    return path


# files every role may append to
SHARED = ['docs/handoff/*', 'docs/art/REFERENCES.md', 'assets/REGISTER.md']


def owns(role, path):
    included = any(fnmatch(path, p) for p in role['owns'] if not p.startswith('!'))
    return included and not any(fnmatch(path, p[1:]) for p in role['owns'] if p.startswith('!'))


def git(project, *args):
    done = subprocess.run(['git', *args], cwd=project, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if done.returncode:
        sys.exit(f'git {args[0]} failed: {done.stderr.strip().splitlines()[0] if done.stderr.strip() else done.returncode}')
    return done.stdout


def base_file(project):
    # asks git, because in a worktree .git is a pointer file and each worktree needs its own baseline
    path = Path(git(project, 'rev-parse', '--git-path', 'team-base').strip())
    return path if path.is_absolute() else Path(project) / path


def baseline(project):
    path = base_file(project)
    return path.read_text().strip() if path.exists() else None


def start(project):
    head = git(project, 'rev-parse', 'HEAD').strip()
    base_file(project).write_text(head)
    return head


def rewritten(project, since, path):
    """True when lines that existed at `since` are gone from a shared file."""
    old = subprocess.run(['git', 'show', f'{since}:{path}'], cwd=project, capture_output=True)
    if old.returncode:
        return False          # the file is new
    now = Path(project) / path
    if not now.is_file():
        return True
    left = now.read_bytes().replace(b'\r\n', b'\n').split(b'\n')
    for line in old.stdout.replace(b'\r\n', b'\n').split(b'\n'):
        if line.strip():
            if line not in left:
                return True
            left.remove(line)
    return False


def brief(role, project=None):
    skills = '\n'.join(f'- {skill_path(s)}' for s in role['skills'])
    if role['when']:
        skills += '\nOnly when the task needs it:\n' + '\n'.join(f'- {why}: {skill_path(s)}' for s, why in role['when'])
    mine = ', '.join(p for p in role['owns'] if not p.startswith('!'))
    others = ', '.join(p[1:] for p in role['owns'] if p.startswith('!'))
    return (f'You are the **{role["name"]}** of a small game studio.\n\n{role["body"]}\n\n'
            f'Read these before working (only the parts the task needs):\n{skills}\n'
            f'Studio rules: {KIT / "studio" / "STANDARD.md"}, team: {KIT / "studio" / "TEAM.md"}\n\n'
            f'You may write only in: {mine}' + (f' (not {others})' if others else '') + f'; shared: {", ".join(SHARED)}.\n'
            'End with docs/handoff/<milestone>-' + role['name'] + '.md: done, proof, open problems, next.\n'
            + (f'Project: {project}\n' if project else ''))


def changed(project, since):
    """Everything that differs from `since`: commits made after it plus the working tree."""
    files = set(git(project, 'diff', '--name-only', '--no-renames', '-z', since, 'HEAD', '--').split('\0'))
    status = git(project, 'status', '--porcelain', '-uall', '--no-renames', '-z').split('\0')
    files |= {entry[3:] for entry in status if len(entry) > 3}
    return sorted(f for f in files if f)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('roles')
    sub.add_parser('check')
    p = sub.add_parser('prompt')
    p.add_argument('role')
    p.add_argument('--project', type=Path)
    p.add_argument('--task', required=True)
    sub.add_parser('install').add_argument('project', type=Path)
    sub.add_parser('start').add_argument('project', type=Path)
    s = sub.add_parser('scope')
    s.add_argument('project', type=Path)
    s.add_argument('role', help='one role, or several separated by commas when one agent plays them')
    s.add_argument('--since', help='commit to compare with; default is the one saved by start')
    a = ap.parse_args()
    names = sorted(p.stem for p in ROLES.glob('*.md'))

    if a.cmd == 'roles':
        for n in names:
            print(f'{n:17} {load(n)["description"]}')
    elif a.cmd == 'check':
        cards = {n: load(n) for n in names}
        wrong = [f'{n}: missing skill {s}' for n, c in cards.items()
                 for s in c['skills'] + [w[0] for w in c['when']] if not skill_path(s).is_file()]
        for n, c in cards.items():
            for pattern in c['owns']:
                if not pattern.startswith('!'):
                    sample = pattern.replace('*', 'x/y.z')
                    owners = [m for m, other in cards.items() if owns(other, sample)]
                    if len(owners) > 1:
                        wrong.append(f'{sample}: owned by {", ".join(owners)}')
        print('\n'.join(sorted(set(wrong))) or f'ok: {len(names)} roles, all skills found, one owner per path')
        sys.exit(1 if wrong else 0)
    elif a.cmd == 'prompt':
        project = a.project and a.project.resolve()
        if project and (project / '.git').exists():
            start(project)          # .git is a folder, or a file in a worktree
        print(brief(load(a.role), project) + f'\nTask: {a.task}')
    elif a.cmd == 'start':
        print('baseline', start(a.project.resolve()))
    elif a.cmd == 'install':
        target = a.project.resolve() / '.claude' / 'agents'
        target.mkdir(parents=True, exist_ok=True)
        for n in names:
            role = load(n)
            tools = 'tools: Read, Glob, Grep, Bash\n' if n == 'qa' else ''
            (target / f'{n}.md').write_text(f'---\nname: {n}\ndescription: {role["description"]}\n{tools}---\n\n{brief(role)}',
                                            encoding='utf-8', newline='\n')
        print(f'wrote {len(names)} agents to {target}')
    elif a.cmd == 'scope':
        project = a.project.resolve()
        if not (project / '.git').exists():
            sys.exit(f'Not a git project root: {project}')
        since = a.since or baseline(project)
        if not since:
            sys.exit('No baseline. Run `team.py start <folder>` before the role works, or pass --since <commit>.')
        since = git(project, 'rev-parse', '--verify', f'{since}^{{commit}}').strip()
        cards = [load(r) for r in a.role.split(',')]
        problems = []
        for f in changed(project, since):
            if any(owns(c, f) for c in cards):
                continue
            if not any(fnmatch(f, p) for p in SHARED):
                problems.append(f'outside {a.role}: {f}')
            elif not fnmatch(f, 'docs/handoff/*') and rewritten(project, since, f):
                problems.append(f'shared file is append-only, but lines were changed or removed: {f}')
        print('\n'.join(problems) or f'ok: all changes since {since[:7]} are inside {a.role}')
        sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
