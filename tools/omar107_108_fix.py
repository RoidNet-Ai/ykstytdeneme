#!/usr/bin/env python3
"""omar2-audit #107/#108 fix, guarded on live-audited values (run 53160435379).
#107 azkarAlsabah: description already neutral-rating + privacy/terms live;
remaining = contact email on other domain -> info@roidnet.com (details + body).
#108 agecalculatorbydob: no products (204/204); tr title drops 'pro',
en title grammar/case fixed, body grammar fixed. Explicit send + read-back."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok

def open_edit(pkg):
    for a in range(6):
        st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200:
            return edit["id"]
        time.sleep(10)
    raise AssertionError(edit)

def commit_send(pkg, eid):
    st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
    print("VALIDATE", pkg, st, flush=True); assert st == 200, d
    for a in range(6):
        st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
        print("COMMIT_SEND", pkg, st, a, flush=True)
        if st == 200:
            return
        time.sleep(15)
    raise AssertionError(d)

# ---- #107 ----
pkg = "com.roidnet.azkarAlsabah"
eid = open_edit(pkg)
st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
assert det.get("contactEmail") == "app@spothope.com", det
assert det.get("contactPhone") == "+905510185488", det
st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
items = lst.get("listings") or []
assert len(items) == 1 and items[0]["language"] == "ar", items
full = items[0].get("fullDescription") or ""
assert "خمس نجوم" not in full and full.count("https") >= 2, "description regressed"
assert "app@spothope.com" in full
new_full = full.replace("app@spothope.com", "info@roidnet.com")
det2 = dict(det); det2["contactEmail"] = "info@roidnet.com"
st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/details", ptok, det2)
print("PUT details", pkg, st, flush=True); assert st == 200, d
st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/ar", ptok,
             {"language": "ar", "title": items[0].get("title"),
              "shortDescription": items[0].get("shortDescription"), "fullDescription": new_full})
print("PUT listing", pkg, "ar", st, "len", len(new_full), flush=True); assert st == 200, d
commit_send(pkg, eid)
eid = open_edit(pkg)
st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
assert det.get("contactEmail") == "info@roidnet.com", det
st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
rb = (lst["listings"][0].get("fullDescription") or "")
assert rb == new_full and "spothope" not in rb and "خمس نجوم" not in rb
print("READBACK_OK", pkg, det.get("contactEmail"), "len", len(rb), flush=True)
http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)

# ---- #108 ----
pkg = "com.roidnet.agecalculatorbydob"
st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok); assert st == 204, (st, d)
st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts", ptok); assert st == 204, (st, d)
print("NO_PRODUCTS", pkg, flush=True)
eid = open_edit(pkg)
st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
assert det.get("contactEmail") == "info@roidnet.com", det
st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
new = {}
for it in lst.get("listings") or []:
    lang, title, full = it["language"], it.get("title"), it.get("fullDescription") or ""
    if lang == "en-GB":
        assert title == "age calculator by date birth", title
        title = "Date of Birth Age Calculator"
        full = full.replace("Age calculator by date birth", "Age calculator by date of birth")
        full = full.replace("age calculator by date birth", "age calculator by date of birth")
        assert "by date birth" not in full
    elif lang == "tr-TR":
        assert title == "yaş hesaplama programı pro", title
        title = "yaş hesaplama programı"
    assert len(title) <= 30, title
    new[lang] = (title, full)
    st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{lang}", ptok,
                 {"language": lang, "title": title,
                  "shortDescription": it.get("shortDescription"), "fullDescription": full})
    print("PUT listing", pkg, lang, st, repr(title), flush=True); assert st == 200, d
commit_send(pkg, eid)
eid = open_edit(pkg)
st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
for it in lst.get("listings") or []:
    assert (it.get("title"), it.get("fullDescription") or "") == new[it["language"]], it["language"]
    print("READBACK_OK", pkg, it["language"], repr(it.get("title")), flush=True)
http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
print("FIX_OK", flush=True)
