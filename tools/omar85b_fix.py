#!/usr/bin/env python3
"""omar2-audit #85 follow-up (Omar Work re-read 2027-01-01 06:41):
dua.hajjumrah only. Fix title/short hamza (العمره/الاسود), remove duplicate
أدعية العمرة, move Nusuk non-affiliation disclaimer near top.
Feature claims NOT touched (unverified in live 1.4.3). Explicit send + read-back."""
import re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok
DIS = "تنبيه: التصاريح الرسمية من منصة نسك https://www.nusuk.sa وهذا التطبيق غير تابع لمنصة نسك ولا لوزارة الحج والعمرة ولا لأي جهة رسمية. قد تختلف بعض الأحكام بين المذاهب."

def open_edit(pkg):
    for a in range(6):
        st, e = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200: return e["id"]
        print("EDIT_RETRY", pkg, st, a, flush=True); time.sleep(10)
    raise AssertionError((pkg, e))

pkg = "com.roidnet.dua.hajjumrah"
eid = open_edit(pkg)
st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
print("DETAILS", st, det.get("contactEmail"), det.get("contactPhone"), flush=True)
assert det.get("contactEmail") == "info@roidnet.com", det
st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
items = {x["language"]: x for x in (lst.get("listings") or [])}
print("LANGS", sorted(items), flush=True)
ar = items.get("ar"); assert ar, sorted(items)
title = ar.get("title") or ""; short = ar.get("shortDescription") or ""; full = ar.get("fullDescription") or ""
print("BEFORE title=", title, "short=", short, "full_len", len(full), "dis_pos", full.find("غير تابع لمنصة نسك"), flush=True)
new_title = title.replace("العمره", "العمرة").replace("عمره", "عمرة").replace("الاسود", "الأسود")
new_short = short.replace("العمره", "العمرة").replace("وعمره", "وعمرة").replace("عمره", "عمرة").replace("الاسود", "الأسود")
new_full = re.sub(r"أدعية العمرة\s*و\s*أدعية العمرة", "أدعية العمرة", full)
# move disclaimer near top
assert DIS in new_full, "disclaimer missing"
new_full = new_full.replace("\n\n" + DIS, "").replace(DIS, "").rstrip()
anchor = "هذا التطبيق دليل مساعد للحج والعمرة في جيبك."
if anchor in new_full:
    new_full = new_full.replace(anchor, anchor + "\n\n" + DIS, 1)
else:
    idx = new_full.find("\n\n")
    assert idx > 0
    new_full = new_full[:idx] + "\n\n" + DIS + new_full[idx:]
print("AFTER title=", new_title, "short=", new_short, "full_len", len(new_full), "dis_pos", new_full.find("غير تابع لمنصة نسك"), "dup", new_full.count("أدعية العمرة و أدعية العمرة"), flush=True)
assert len(new_title) <= 30 and len(new_short) <= 80 and len(new_full) <= 4000
assert "العمره" not in new_title and "الاسود" not in new_short and "عمره" not in new_short
assert new_full.find("غير تابع لمنصة نسك") < 600
if (new_title, new_short, new_full) == (title, short, full):
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok); print("NOCHANGE", flush=True); raise SystemExit(0)
st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/ar", ptok,
             {"language": "ar", "title": new_title, "shortDescription": new_short, "fullDescription": new_full})
print("PUT", st, flush=True); assert st == 200, d
st, tr = http("GET", f"{PB}/{pkg}/edits/{eid}/tracks", ptok)
draft = any(t.get("track") == "production" and r.get("status") == "draft"
            for t in (tr.get("tracks") or []) for r in t.get("releases", []))
st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
print("VALIDATE", st, "draft", draft, flush=True); assert st == 200, d
st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview={'true' if draft else 'false'}", ptok, {})
if st == 400 and "must not be set" in str(d):
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit", ptok, {}); draft = False
print("COMMIT", st, "not_sent", draft, flush=True); assert st == 200, d
eid2 = open_edit(pkg)
st, lst2 = http("GET", f"{PB}/{pkg}/edits/{eid2}/listings", ptok)
langs = {x["language"]: x for x in (lst2.get("listings") or [])}
http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
rb = langs["ar"]
print("READBACK title=", rb.get("title"), "short=", rb.get("shortDescription"),
      "full_len", len(rb.get("fullDescription") or ""),
      "dis_pos", (rb.get("fullDescription") or "").find("غير تابع لمنصة نسك"), flush=True)
assert rb.get("title") == new_title and rb.get("shortDescription") == new_short
assert (rb.get("fullDescription") or "") == new_full
print("FIX_OK", flush=True)
