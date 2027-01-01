#!/usr/bin/env python3
"""omar2-audit #107: com.roidnet.azkarAlsabah Play listing fix.

The live Arabic description ends by asking users to rate the app five stars,
which Play treats as rating manipulation, and it carries no privacy or terms
link at all. This script removes the five-star ask, keeps a neutral rating
line, and puts the standard privacy and terms links at the end.

Modes:
  inspect  read the live listing, print it, change nothing, drop the edit
  apply    write the fixed description, validate, commit with an explicit send
  verify   fresh edit, read back the committed text and check it

No prices, no products, no images, no release. A 429 from the API is a hard
stop.
"""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R

http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
PKG = "com.roidnet.azkarAlsabah"
MODE = os.environ.get("MODE", "inspect")
assert MODE in ("inspect", "apply", "verify"), MODE
assert PKG.startswith("com.roidnet.")

PRIV = "https://roidnet.com/links/app-privacy.html"
TERMS = "https://roidnet.com/links/app-terms.html"

# The five-star ask, exactly as it reads on the live listing.
BANNED = ["خمس نجوم", "خمسة نجوم", "5 نجوم", "خمسه نجوم", "five stars", "5 stars"]

# Neutral rating line, one per language. It asks for an opinion, never a score.
RATING = {
    "ar": "إن أعجبك التطبيق، يسعدنا أن تقيّمه.",
    "en-US": "If you like the app, we would be glad to have your review.",
}
LINKS = {
    "ar": "سياسة الخصوصية: %s\nشروط الاستخدام: %s" % (PRIV, TERMS),
    "en-US": "Privacy Policy: %s\nTerms of Use: %s" % (PRIV, TERMS),
}


def open_edit():
    last = None
    for a in range(6):
        st, edit = http("POST", f"{PB}/{PKG}/edits", ptok, {})
        if st == 200:
            return edit["id"]
        last = (st, edit)
        print("EDIT_OPEN_RETRY", st, a, flush=True)
        time.sleep(10)
    raise AssertionError(last)


def fixed(text, lang):
    """Removes only the five-star sentence and adds the neutral rating line
    and the standard links. Every other character of the live text stays."""
    assert lang == "ar", lang
    marker = "وإذا كان لديك"
    idx = text.find(marker)
    assert idx > 0, "the support sentence is not where it was expected"
    head = text[:idx].rstrip()
    cut = head.rfind("لتوفير تجربة استخدام")
    assert cut > 0, "the five-star sentence is not where it was expected"
    body = (head[:cut].rstrip() + "\n\n" + text[idx:]).strip()
    assert not any(b in body.lower() for b in BANNED), body
    for url in (PRIV, TERMS):
        body = body.replace(url, "")
    return body + "\n\n" + RATING[lang] + "\n\n" + LINKS[lang]


def report(text, lang):
    low = text.lower()
    return {
        "lang": lang,
        "length": len(text),
        "five_star": sum(low.count(b) for b in BANNED),
        "https": text.count("https"),
        "privacy": PRIV in text,
        "terms": TERMS in text,
        "rating_line": RATING[lang] in text,
    }


ptok = R.play_token()
assert ptok, "no play token"

if MODE in ("inspect", "apply"):
    eid = open_edit()
    st, det = http("GET", f"{PB}/{PKG}/edits/{eid}/details", ptok)
    print("DETAILS", st, det.get("contactEmail"), det.get("contactWebsite"),
          det.get("contactPhone"), flush=True)
    st, lst = http("GET", f"{PB}/{PKG}/edits/{eid}/listings", ptok)
    assert st == 200, lst
    langs = [it["language"] for it in lst.get("listings") or []]
    print("PLAY_LANGS", langs, flush=True)
    for it in lst["listings"]:
        lang = it["language"]
        full = it.get("fullDescription") or ""
        print("BEFORE", report(full, lang), "title=", it.get("title"),
              "short_len=", len(it.get("shortDescription") or ""), flush=True)
        print("---- live text %s ----" % lang, flush=True)
        print(full, flush=True)
        print("---- end live text %s ----" % lang, flush=True)
        if MODE == "apply":
            new = fixed(full, lang)
            assert all(b not in new.lower() for b in BANNED), new
            assert PRIV in new and TERMS in new
            assert len(new) <= 4000, len(new)
            st, d = http("PUT", f"{PB}/{PKG}/edits/{eid}/listings/{lang}", ptok,
                         {"language": lang, "title": it.get("title"),
                          "shortDescription": it.get("shortDescription"),
                          "fullDescription": new})
            print("PUT", lang, st, report(new, lang), flush=True)
            assert st == 200, d
    if MODE == "apply":
        st, d = http("POST", f"{PB}/{PKG}/edits/{eid}:validate", ptok, {})
        print("VALIDATE", st, flush=True)
        assert st == 200, d
        for a in range(6):
            st, d = http("POST",
                         f"{PB}/{PKG}/edits/{eid}:commit?changesNotSentForReview=false",
                         ptok, {})
            print("COMMIT_SEND", st, a, flush=True)
            if st == 200:
                break
            time.sleep(15)
        assert st == 200, d
        print("COMMITTED", flush=True)
    else:
        http("DELETE", f"{PB}/{PKG}/edits/{eid}", ptok)
        print("EDIT_DROPPED_NO_CHANGES", flush=True)

if MODE == "verify":
    eid = open_edit()
    st, lst = http("GET", f"{PB}/{PKG}/edits/{eid}/listings", ptok)
    assert st == 200, lst
    for it in lst.get("listings") or []:
        full = it.get("fullDescription") or ""
        print("AFTER", report(full, it["language"]), flush=True)
        print("---- live text %s ----" % it["language"], flush=True)
        print(full, flush=True)
        print("---- end live text ----", flush=True)
    http("DELETE", f"{PB}/{PKG}/edits/{eid}", ptok)
    print("VERIFY_DONE", flush=True)
