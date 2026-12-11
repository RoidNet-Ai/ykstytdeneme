# -*- coding: utf-8 -*-
"""Gate: every CFR section the rendered text asserts must appear in the sources line.
Option strings count only when they are the question's correct answer (a distractor is not a claim)."""
import glob, io, os, re, sys

# Where this app keeps its strings table. The gate used to assume the first path
# and died with a FileNotFoundError on every app that keeps them anywhere else,
# which is worse than no gate: a red line nobody can fix teaches everyone to read
# red as normal. The candidates are ordered preference, not a guess - if more than
# one exists the gate says which and stops rather than picking one.
STRING_PATHS = ('lib/core/strings.dart', 'lib/core/l10n/strings.dart')

def resolve_strings(app):
    found = [rel for rel in STRING_PATHS if os.path.isfile(os.path.join(app, rel))]
    if len(found) > 1:
        return None, found, 'more than one strings table, so this gate will not choose: %s' % ', '.join(found)
    if found:
        return os.path.join(app, found[0]), found, None
    others = sorted(os.path.relpath(p, app) for p in glob.glob(os.path.join(app, 'lib', '**', 'strings.dart'), recursive=True))
    msg = 'no strings table at %s' % ' or '.join(STRING_PATHS)
    if others:
        msg += '; found %s instead, so add it to STRING_PATHS if it is the one' % ', '.join(others)
    return None, list(STRING_PATHS), msg

def main(app):
    app = app.rstrip('/')
    path, tried, problem = resolve_strings(app)
    if path is None:
        print('FAIL %s: %s' % (app, problem)); return 1
    s = io.open(path, encoding='utf-8').read()
    pairs = re.findall(r"'([A-Za-z0-9_]+)':\s*'((?:[^'\\]|\\.)*)'", s)
    src = [v for k, v in pairs if k == 'sources']
    if not src:
        print('SKIP %s: no sources table in %s, so this app makes no citation claim to check'
              % (app, path)); return 0
    cd_path = app + '/lib/core/course_data.dart'
    if not os.path.isfile(cd_path):
        print('SKIP %s: no lib/core/course_data.dart, so there are no quiz keys to match' % app); return 0
    cd = io.open(cd_path, encoding='utf-8').read()
    m = re.search(r'quizCorrect\s*=\s*\[([^\]]*)\]', cd)
    qc = [int(x) for x in m.group(1).replace('\n', ' ').split(',') if x.strip()] if m else []
    cited, other, skipped = {}, set(), 0
    for k, v in pairs:
        if k == 'sources':
            continue
        mo = re.match(r'q(\d+)_a(\d+)$', k)
        if mo:
            n, i = int(mo.group(1)), int(mo.group(2))
            if n < len(qc) and qc[n] != i:
                skipped += 1
                continue
        for mm in re.finditer(r'\b(1910|1926)\.(\d+)', v):
            sec = '%s.%s' % (mm.group(1), mm.group(2))
            cited[sec] = cited.get(sec, 0) + 1
        for mm in re.finditer(r'\b(NFPA|ANSI|ISO)\s+[A-Z0-9][A-Z0-9.\-/]*', v):
            other.add(mm.group(0).rstrip('.'))
    missing = ['%s (cited %dx)' % (sec, n) for sec, n in sorted(cited.items())
               if not any(re.search(r'(?<![\d.])' + re.escape(sec) + r'(?!\d)', x) for x in src)]
    if other:
        print('  note %s: consensus refs, not enforced: %s' % (app, ', '.join(sorted(other))))
    if missing:
        print('FAIL %s: sources line omits %s' % (app, '; '.join(missing))); return 1
    print('OK %s: names all %d cited CFR sections (%d distractor strings ignored)' % (app, len(cited), skipped))
    return 0

# A checker that checks nothing must never say green: no app argument is a
# misinvocation, not a pass, and it exits 2 so it cannot be read as one.
if len(sys.argv) < 2:
    print('FAIL: no app given, so nothing was checked')
    sys.exit(2)

rc = 0
for a in sys.argv[1:]:
    rc |= main(a)
sys.exit(rc)
