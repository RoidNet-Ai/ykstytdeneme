"""Refuse to overwrite a shipped question bank with a build that would lose questions.

What it proves: a builder cannot replace a bank with fewer questions than that bank
holds, and cannot replace a question's text under an id the bank already uses.
What it cannot prove: that the built questions are correct, or that a question
added under a new id is good content.

Run it from a builder, immediately before the write:

    from bank_guard import guard
    guard(path, built_questions)

`built_questions` may be a list of question dicts or a dict with a "questions" list.
A refusal is a non-zero exit naming both counts and the ids it refused on. There is
no flag that turns it off: a shipped question is what a student has already seen, so
a build that disagrees with it is either wrong or needs a new id, and both are
decisions a person makes in the committed bank, not a builder makes by overwriting.
"""
import json
import os
import re
import sys

TEXT_KEYS = ('q', 'question', 'text', 'prompt')
ID_KEYS = ('id', 'qid', 'key')
SHOW = 20


def _questions(obj):
    if isinstance(obj, dict):
        qs = obj.get('questions')
        return qs if isinstance(qs, list) else []
    return obj if isinstance(obj, list) else []


def _pick(q, keys):
    for k in keys:
        v = q.get(k)
        if isinstance(v, str):
            return v
    return None


def guard(path, built):
    """Refuse when writing `built` over the bank at `path` would lose or rewrite a question."""
    built = _questions(built)
    if not built:
        raise SystemExit(f'bank_guard: refusing to write {path}: the build produced no questions')
    if not os.path.exists(path):
        print(f'bank_guard: {path}: no committed bank yet, writing {len(built)} questions',
              file=sys.stderr)
        return
    with open(path, encoding='utf-8') as f:
        committed = _questions(json.load(f))
    have = {str(_pick(q, ID_KEYS)): _pick(q, TEXT_KEYS) for q in committed
            if _pick(q, ID_KEYS) is not None}
    new = {str(_pick(q, ID_KEYS)): _pick(q, TEXT_KEYS) for q in built
           if _pick(q, ID_KEYS) is not None}
    print(f'bank_guard: {path}: committed {len(have)} questions, build emits {len(new)}',
          file=sys.stderr)
    lost = [i for i in have if i not in new]
    changed = [i for i in have if i in new and have[i] != new[i]]
    if not lost and not changed:
        return
    lines = [f'bank_guard: REFUSING to write {path}',
             f'  committed bank holds {len(have)} questions, the build emits {len(new)}']
    if lost:
        lines.append(f'  {len(lost)} question(s) in the bank would be deleted: '
                     + ', '.join(lost[:SHOW]) + (' ...' if len(lost) > SHOW else ''))
    if changed:
        lines.append(f'  {len(changed)} question(s) would have their text rewritten under an id '
                     f'the bank already uses: ' + ', '.join(changed[:SHOW])
                     + (' ...' if len(changed) > SHOW else ''))
    lines.append('  The bank was not written. A shipped question is what a student has seen: '
                 'either make the builder emit it, or give the built question a new id.')
    raise SystemExit('\n'.join(lines))

def stable_options(path, questions):
    """Give each built question the option order the committed bank already uses for that
    question's text, when the build offers the same set of options.

    What it proves: inserting a question cannot reorder the options a student already saw.
    The builder seeds its shuffle from the question text, so a row keeps one order forever;
    this makes the committed bank that order for every row it already holds, the way
    stable_ids makes it the id. A row whose built options are not the bank's set is left
    alone: that is a content difference for a person to settle, not an order to impose.
    What it cannot prove: that the order is good, or that the option text is right.
    """
    qs = _questions(questions)
    if not qs or not os.path.exists(path):
        return qs
    with open(path, encoding='utf-8') as f:
        committed = _questions(json.load(f))
    prior = {}
    for q in committed:
        prior.setdefault(_pick(q, TEXT_KEYS), []).append(q)
    kept = 0
    for q in qs:
        cands = prior.get(_pick(q, TEXT_KEYS))
        if not cands:
            continue
        # Pair a repeated question text the way stable_ids pairs it: the first built row
        # with that text takes the first committed row with that text, so a bank that asks
        # the same stem under two ids keeps each of them on its own order.
        b = cands.pop(0)
        bopts = b.get('options') if isinstance(b.get('options'), list) else b.get('choices')
        oopts = q.get('options')
        if not isinstance(bopts, list) or not isinstance(oopts, list):
            continue
        if sorted(map(str, bopts)) != sorted(map(str, oopts)):
            continue
        ai = b.get('answer')
        if not isinstance(ai, int) or not 0 <= ai < len(bopts):
            continue
        key = bopts[ai]
        q['options'] = list(bopts)
        q['answer'] = q['options'].index(key)
        kept += 1
    print(f'bank_guard: {path}: kept the committed option order on {kept} question(s)')
    return qs


def _split_id(i):
    m = re.match(r'^(.*?)([0-9]+)$', i or '')
    return (m.group(1), m.group(2)) if m else (i or 'q', '')


def stable_ids(path, questions):
    """Give each built question the id the committed bank already uses for that exact
    question text. A question the bank does not have keeps a fresh id above the highest
    number that bank uses for its prefix. Ids are never reused for different text.

    What it proves: a question inserted or removed upstream cannot renumber the questions
    that already shipped, because an id follows the question's text, not its position.
    What it cannot prove: that the text is right, or that a fresh id is good content.

    Why ids moved at all, recorded here so a later reader does not mistake it for a
    content change: an id used to be the question's position in the bank text, so
    inserting one question renumbered every question after it and the rebuild reported
    each of them as rewritten. A rebuild that renumbers is a rebuild that lies about
    what changed, and a bank it rewrites cannot be audited. Keying the id to the
    committed question text is what makes a rebuild safe to run at all.
    """
    qs = _questions(questions)
    if not qs or not os.path.exists(path):
        return qs
    with open(path, encoding='utf-8') as f:
        committed = _questions(json.load(f))
    prior = {}
    used = set()
    for q in committed:
        i = str(_pick(q, ID_KEYS))
        used.add(i)
        prior.setdefault(_pick(q, TEXT_KEYS), []).append(i)
    for q in qs:
        t = _pick(q, TEXT_KEYS)
        cands = prior.get(t)
        if cands:
            q['id'] = cands.pop(0)
            continue
        prefix, digits = _split_id(str(_pick(q, ID_KEYS)))
        nums = [int(d) for i in used for p, d in [_split_id(i)] if p == prefix and d]
        n = (max(nums) if nums else 0) + 1
        while f'{prefix}{n}' in used:
            n += 1
        q['id'] = f'{prefix}{n}'
        used.add(q['id'])
    # A shipped question the build no longer emits is kept, not dropped: the bank is what
    # a student has seen. It is named on stderr so a removal upstream is visible in the
    # build log rather than silently deleting a question.
    claimed = {str(_pick(q, ID_KEYS)) for q in qs}
    kept = [q for q in committed if str(_pick(q, ID_KEYS)) not in claimed
            and _pick(q, TEXT_KEYS) not in {_pick(x, TEXT_KEYS) for x in qs}]
    if kept:
        print('bank_guard: preserving %d shipped question(s) the build no longer emits: %s'
              % (len(kept), ', '.join(str(_pick(q, ID_KEYS)) for q in kept[:SHOW])
                 + (' ...' if len(kept) > SHOW else '')), file=sys.stderr)
        qs.extend(kept)
    return qs
