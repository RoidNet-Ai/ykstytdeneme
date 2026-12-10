# -*- coding: utf-8 -*-
"""Gate: every CFR section the rendered text asserts must appear in the sources line.
Option strings count only when they are the question's correct answer (a distractor is not a claim)."""
import io, re, sys

def main(app):
    app = app.rstrip('/')
    s = io.open(app + '/lib/core/strings.dart', encoding='utf-8').read()
    pairs = re.findall(r"'([A-Za-z0-9_]+)':\s*'((?:[^'\\]|\\.)*)'", s)
    src = [v for k, v in pairs if k == 'sources']
    if not src:
        print('SKIP %s: sources value not single-quoted here' % app); return 0
    cd = io.open(app + '/lib/core/course_data.dart', encoding='utf-8').read()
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

rc = 0
for a in sys.argv[1:]:
    rc |= main(a)
sys.exit(rc)
