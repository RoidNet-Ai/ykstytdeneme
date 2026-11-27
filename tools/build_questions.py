import json, random, sys
sys.path.insert(0, '.')
from content_tr import TR
from content_math import MATH
from content_math2 import M2
from content_tr2 import TR2
from content_sos import SOS
from content_fen import FEN
from gen_bulk import MB, FB
from content_tr3 import TR3
from content_sos2 import SOS2
from content_sos3 import SOS3
from content_sos4 import SOS4
from content_sos5 import SOS5
from content_sos6 import SOS6
from content_math3 import M3
from content_math4 import M4
from content_math5 import M5
from content_tr4 import TR4
from content_fen2 import FEN2
from content_fen3 import FEN3
from content_fen4 import FEN4
from content_tr5 import TR5
from content_tr6 import TR6
from content_tr7 import TR7
from content_tr8 import TR8
MATH = MATH + M2 + MB + M3 + M4 + M5
TR = TR + TR2 + TR3 + TR4 + TR5 + TR6 + TR7 + TR8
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
for key, pre, bank in (("sosyal","sb",SOS + SOS2 + SOS3 + SOS4 + SOS5 + SOS6),("fen","fn",FEN + FEN2 + FEN3 + FEN4)):
    for i, (topic, stem, ok, wrong, expl) in enumerate(bank, 1):
        assert len(wrong) == 4 and ok not in wrong and len(set(wrong)) == 4, stem
        opts = [ok] + wrong
        random.Random(i * 6151 + len(key)).shuffle(opts)
        out.append(dict(id=f"{pre}{i:03d}", subject=key, topic=topic, q=stem, options=opts, answer=opts.index(ok), explanation=expl))
for i, (topic, stem, opts, val, expl) in enumerate(FB, 1):
    assert val in opts and len(opts) == 5 and len(set(opts)) == 5, stem
    out.append(dict(id=f"fg{i:03d}", subject="fen", topic=topic, q=stem, options=opts, answer=opts.index(val), explanation=expl))
ids = [q['id'] for q in out]; assert len(ids) == len(set(ids))
json.dump(out, open('../assets/data/questions.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(out), Counter(q['subject'] for q in out), Counter(q['answer'] for q in out))
