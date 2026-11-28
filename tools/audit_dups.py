"""Run after build: flags same-subject pairs whose answers overlap and stems share tokens."""
import json, re, sys
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else '../assets/data/questions.json'))
tok = lambda s: set(w for w in re.findall(r'\w+', s.lower()) if len(w) > 3)
for i, a in enumerate(d):
    for b in d[i + 1:]:
        if a['subject'] != b['subject'] or a['subject'] == 'matematik':
            continue
        ca, cb = a['options'][a['answer']].lower(), b['options'][b['answer']].lower()
        if ca in cb or cb in ca:
            ta, tb = tok(a['q']), tok(b['q'])
            j = len(ta & tb) / max(1, len(ta | tb))
            if j >= 0.25:
                print(round(j, 2), a['id'], b['id'], a['q'][:50], '|', b['q'][:50])
