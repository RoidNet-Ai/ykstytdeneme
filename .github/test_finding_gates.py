#!/usr/bin/env python3
"""What an absent record and an absent set are allowed to mean.

Three sentences the board used to say that were not true, and the rule each one broke:

1. "No AdMob record for a live app" was said about every live app without a matched
   AdMob record, including apps that carry no ads at all. It reddened the three apps
   added to the catalogue on 26 December the same night they were added. The listing
   says in its own words whether the app contains ads, so the item now fires on that
   declaration: ads declared and no record is a gap, ads not declared is silence, and
   a page that could not be read is silence too - never a finding.

2. A 404 from the US storefront was read as "cannot be read". For a regional app it is
   far more often a country restriction, so it is recorded as exactly that.

3. An Apple locale with no screenshot set of its own was counted as 0 and reported as a
   shortfall. The store shows the primary language's screenshots in that locale, so the
   0 was invented: mental.math.battle was flagged in de-DE, tr and fr-FR where each
   storefront shows 10. Only a set that exists and is under target is a shortfall.

Runs the real functions out of omar2_board.py, extracted with ast because the module
collects at import time.

    python3 .github/test_finding_gates.py
"""
import ast
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = (HERE / 'omar2_board.py').read_text()

WANT_FN = {'page_ads_declaration', 'admob_record_verdict', 'apple_shot_shortfall'}
WANT_CONST = {'ADS_DECLARATIONS', 'ADS_OWNED', 'NO_ADS_SDK'}

tree = ast.parse(SRC)
body = []
for n in tree.body:
    if isinstance(n, ast.FunctionDef) and n.name in WANT_FN:
        body.append(n)
    elif isinstance(n, ast.Assign) and any(getattr(t, 'id', None) in WANT_CONST for t in n.targets):
        body.append(n)
mod = ast.Module(body=body, type_ignores=[])
g = {'re': re}
exec(compile(mod, '<omar2_board>', 'exec'), g)

page_ads_declaration = g['page_ads_declaration']
admob_record_verdict = g['admob_record_verdict']
apple_shot_shortfall = g['apple_shot_shortfall']

FAILS = []


def check(label, ok, got=None):
    print(('PASS ' if ok else 'FAIL ') + label + ('' if ok else '  got=%r' % (got,)))
    if not ok:
        FAILS.append(label)


# ---- 1. the listing's own ads declaration ------------------------------------
EN_WITH_ADS = '<span class="UIuSk">Contains ads</span><span>In-app purchases</span>'
EN_NO_ADS = '<span class="UIuSk">In-app purchases</span>'
TR_WITH_ADS = '<span class="UIuSk">Reklam i\u00e7erir</span>'
AR_WITH_ADS = '<span class="UIuSk">\u064a\u062d\u062a\u0648\u064a \u0639\u0644\u0649 \u0625\u0639\u0644\u0627\u0646\u0627\u062a</span>'

check('an English page that says it contains ads reads True', page_ads_declaration(EN_WITH_ADS) is True,
      page_ads_declaration(EN_WITH_ADS))
check('an English page that does not say it reads False', page_ads_declaration(EN_NO_ADS) is False,
      page_ads_declaration(EN_NO_ADS))
check('no page at all reads None, not False', page_ads_declaration('') is None, page_ads_declaration(''))
check('the Turkish declaration is recognised', page_ads_declaration(TR_WITH_ADS) is True,
      page_ads_declaration(TR_WITH_ADS))
check('the Arabic declaration is recognised', page_ads_declaration(AR_WITH_ADS) is True,
      page_ads_declaration(AR_WITH_ADS))

# ---- 2. what the absence of an AdMob record means ----------------------------
v = admob_record_verdict(True, owned=True)
check('ads declared and no record on one of his apps is a problem item', v and v['kind'] == 'admob_missing'
      and v['severity'] == 'high' and v['layer'] == 'problem', v)
check('and it says something is serving that is not this account',
      v and 'another network' in v['detail'] and 'deleted' in v['detail'], v)

check('ads not declared and no record is not an item at all', admob_record_verdict(False, owned=True) is None,
      admob_record_verdict(False, owned=True))

# an app that is not his: the same facts are a question, never a problem
v = admob_record_verdict(True, owned=False)
check('ads declared, no record, not his app: quiet', v and v['layer'] == 'quiet' and v['severity'] == 'low', v)
check('and it asks him whether the app is his', v and 'if it is yours' in v['title'], v)
check('and it says an answer brings it back', v and 'comes back as a problem' in v['detail'], v)
check('a client app with no ads declared stays silent',
      admob_record_verdict(False, owned=False) is None, admob_record_verdict(False, owned=False))
v = admob_record_verdict(True, 404, owned=False)
check('and a 404 is still named as a likely country restriction', v and 'country restriction' in v['detail'], v)

v = admob_record_verdict(None, owned=True)
check('an unread page is quiet, not a problem', v and v['layer'] == 'quiet' and v['severity'] == 'low', v)
check('and it says the question is unknown', v and 'unknown' in v['detail'], v)

v = admob_record_verdict(None, 404, owned=True)
check('a 404 from the US storefront says exactly that', v and 'US storefront' in v['title'], v)
check('and calls it a likely country restriction, not a missing app',
      v and 'country restriction' in v['detail'], v)

# ---- 3. an absent Apple set is inheritance, not zero -------------------------
def st(kind, n):
    return {'type': kind, 'count': n}


check('a locale with no set of its own is not a shortfall', apple_shot_shortfall([]) is None,
      apple_shot_shortfall([]))
check('a locale with a set of zero is not a shortfall either',
      apple_shot_shortfall([st('APP_IPHONE_65', 0)]) is None, apple_shot_shortfall([st('APP_IPHONE_65', 0)]))
check('mental.math.battle as it stood is silent',
      apple_shot_shortfall([st('APP_IPHONE_65', 0), st('APP_IPAD_PRO_3GEN_129', 0)]) is None)
check('a set at the target is silent', apple_shot_shortfall([st('APP_IPHONE_65', 10)]) is None,
      apple_shot_shortfall([st('APP_IPHONE_65', 10)]))
check('a set under the target is the count', apple_shot_shortfall([st('APP_IPHONE_65', 7)]) == 7,
      apple_shot_shortfall([st('APP_IPHONE_65', 7)]))
check('the largest iPhone set is the one reported',
      apple_shot_shortfall([st('APP_IPHONE_65', 5), st('APP_IPHONE_67', 9)]) == 9,
      apple_shot_shortfall([st('APP_IPHONE_65', 5), st('APP_IPHONE_67', 9)]))
check('an iPad set alone is not an iPhone shortfall',
      apple_shot_shortfall([st('APP_IPAD_PRO_3GEN_129', 4)]) is None,
      apple_shot_shortfall([st('APP_IPAD_PRO_3GEN_129', 4)]))

# ---- 4. the feature-graphic family stays quiet until the console is readable --
fg = re.search(r'add\(f"play_feature_\{lst\[\'locale\'\]\}", (\S+),', SRC)
check('the feature-graphic family is still in the code', fg is not None, fg)
check('and it is marked info, not medium', fg and fg.group(1) == '"info"', fg and fg.group(1))
check('and it is layered quiet so it is out of the problem count',
      'evidence={"locale": lst["locale"], "verifiable": False}, layer="quiet"' in SRC)

# ---- 5. a listing that declares ads for a build with none is a listing error -------
check('virtualsim is recorded as a build with no ads SDK',
      'com.roidnet.virtualsim.tempnumber.american' in g['NO_ADS_SDK'], g['NO_ADS_SDK'])
check('and the source routes it to a listing item, not to the AdMob family',
      'play_ads_declaration_wrong' in SRC and 'NO_ADS_SDK' in SRC)

print()
print('%d failure(s)' % len(FAILS))
sys.exit(1 if FAILS else 0)
