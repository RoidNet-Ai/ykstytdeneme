import json, random, sys
sys.path.insert(0, '.')
from content_tr import TR
from content_math import MATH
L = "ABCDE"
out = []
for i, (topic, stem, ok, wrong, expl) in enumerate(TR, 1):
    assert len(wrong) == 4 and ok not in wrong and len(set(wrong)) == 4, stem
    opts = [ok] + wrong
    random.Random(i * 7919).shuffle(opts)
    out.append(dict(id=f"tr{i:03d}", subject="turkce", topic=topic, q=stem, options=opts, answer=opts.index(ok), explanation=expl))
for i, (topic, stem, opts, val, expl) in enumerate(MATH, 1):
    assert val in opts, (stem, val, opts)
    assert len(opts) == 5 and len(set(opts)) == 5
    out.append(dict(id=f"mt{i:03d}", subject="matematik", topic=topic, q=stem, options=opts, answer=opts.index(val), explanation=expl))
json.dump(out, open('../assets/data/questions.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(out), Counter(q['subject'] for q in out), Counter(q['answer'] for q in out))
