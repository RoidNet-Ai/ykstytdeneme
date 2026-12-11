# -*- coding: utf-8 -*-
"""Gate: a shipped question bank is internally sound before a build or a commit.

What it fails on, exit 1, one line per finding:
  key             answer is an int that indexes an option
  option-count    the row has the bank's own option count, 2 to 5, none empty
  duplicate       no two options in a row are identical. Compared exactly after
                  collapsing whitespace, and deliberately NOT case-folded: in a
                  spelling question "TDK" and "tdk" are two different answers.
                  Case-folding this bank reported 49 duplicate rows and every one
                  was a good capitalization question.
  dangling-token  no option ends in a template's dangling qualifier, " yalnız"
                  by default. Rows whose stem is about the token are whitelisted.

What it only warns on, exit 0, because the measurement does not justify a failure:
  sibling-shape   four or more options are years, ranges or numbers and the fifth
                  contains no digit. On this bank that is 11 rows: 7 are real
                  template bleed and 4 are legitimate options of another kind
                  ("Sonsuz" in "kaç görüntü oluşur", "Resmi olarak girmedi" in a
                  year question). 7 of 8 precision on the distractor case is a
                  warning, not a commit blocker; a gate that cries wolf once per
                  eleven runs is one people learn to skip.

What it does not check, on purpose:
  - the longest-option cue. That is a habit to fix by editing, not a condition to
    fail a commit on.
  - an option naming someone absent from the stem. That needs name recognition,
    and the cheap version flags "Geldi." in a mood question.

Usage: python3 tool/bank_content_gate.py <repo-root> [--strict]
Exit 0 clean (warnings allowed), 1 findings, 2 unmeasured: no bank file, which is
a real answer for a repo that ships no authored bank rather than a failure.
"""
import json
import os
import re
import sys

OPTION_MIN, OPTION_MAX = 2, 5
DANGLING = (' yalnız',)
NUMERIC = (
    re.compile(r'^\d{4}\s*[-\u2013]\s*\d{4}$'),
    re.compile(r'^\d{3,4}$'),
    re.compile(r'^[\d.,]+$'),
)


def flat(o):
    return re.sub(r'\s+', ' ', str(o)).strip()


def is_numeric(o):
    t = flat(o)
    return any(rx.match(t) for rx in NUMERIC)


def check_row(q, token_whitelist):
    """Return (failures, warnings) for one row, each a string."""
    fails, warns = [], []
    qid = q.get('id', '?')
    opts = q.get('options')
    ans = q.get('answer')
    stem = flat(q.get('q') or q.get('question') or '')
    if not isinstance(opts, list) or not (OPTION_MIN <= len(opts) <= OPTION_MAX):
        fails.append('option-count %s: %s options' % (qid, len(opts) if isinstance(opts, list) else 'no'))
        return fails, warns
    if any(not flat(o) for o in opts):
        fails.append('option-count %s: an empty option' % qid)
    if not isinstance(ans, int) or isinstance(ans, bool) or not (0 <= ans < len(opts)):
        fails.append('key %s: answer=%r with %d options' % (qid, ans, len(opts)))
        return fails, warns
    seen = {}
    for i, o in enumerate(opts):
        seen.setdefault(flat(o), []).append(i)
    for text, idx in seen.items():
        if len(idx) > 1:
            fails.append('duplicate %s: options %s are the same text' % (qid, idx))
    for i, o in enumerate(opts):
        for tail in DANGLING:
            if flat(o).endswith(tail.strip()):
                if any(w in stem for w in token_whitelist):
                    continue
                fails.append('dangling-token %s: option %d ends in "%s"' % (qid, i, tail.strip()))
    numeric = [is_numeric(o) for o in opts]
    if len(opts) >= 4 and sum(numeric) == len(opts) - 1:
        odd = numeric.index(False)
        if not re.search(r'\d', flat(opts[odd])):
            where = 'the key' if odd == ans else 'a distractor'
            warns.append('sibling-shape %s: "%s" is %s among %d numeric options'
                         % (qid, flat(opts[odd]), where, len(opts) - 1))
    return fails, warns


def main(argv):
    root = (argv[1] if len(argv) > 1 else '.').rstrip('/')
    strict = '--strict' in argv
    path = os.path.join(root, 'assets/data/questions.json')
    if not os.path.isfile(path):
        print('UNMEASURED %s: no assets/data/questions.json, so this repo ships no authored bank'
              % root)
        return 2
    try:
        bank = json.load(open(path, encoding='utf-8'))
    except ValueError as exc:
        print('FAIL %s: %s is not readable JSON: %s' % (root, path, exc))
        return 1
    rows = bank if isinstance(bank, list) else bank.get('questions', [])
    whitelist = tuple(w for w in os.environ.get('DANGLING_WHITELIST', 'yalnız').split(',') if w)
    fails, warns = [], []
    for q in rows:
        f, w = check_row(q, whitelist)
        fails += f
        warns += w
    for line in fails:
        print('FAIL ' + line)
    for line in warns:
        print('warn ' + line)
    print('%s: %d rows, %d failure(s), %d warning(s)'
          % (root, len(rows), len(fails), len(warns)))
    if fails or (strict and warns):
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
