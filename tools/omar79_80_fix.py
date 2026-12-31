#!/usr/bin/env python3
"""omar2-audit #79 + #80 (guarded, exact packages).
audit: print identity, listings (title/short/full), keyword counts, products+prices.
fix80: insert subscription/renewal/cancel paragraph EN+AR into
com.roidnet.Size.Comparison listings, explicit send, independent read-back.
Never reprices, deactivates, deletes, or submits a version."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ptok = R.play_token(); assert ptok
MODE = os.environ.get("MODE", "audit")

SIZE_EN = ("Pro and Ultimate subscriptions\n"
 "Pro is a monthly subscription at US $1.99 a month and Ultimate is a monthly "
 "subscription at US $3.99 a month (your store shows the price in your country). "
 "Both subscriptions renew automatically every month until you cancel in Google Play. "
 "You can cancel at any time, and you keep the plan until the end of the paid month.")
SIZE_AR = ("اشتراكا Pro وUltimate\n"
 "خطة Pro اشتراك شهري بسعر 1.99 دولار في الشهر، وخطة Ultimate اشتراك شهري بسعر "
 "3.99 دولار في الشهر، وهي أسعار أمريكا ويظهر لك المتجر السعر في بلدك. "
 "يتجدد الاشتراكان تلقائيًا كل شهر حتى تلغيهما من Google Play. "
 "يمكنك الإلغاء في أي وقت، وتبقى الخطة فعالة حتى نهاية الشهر المدفوع.")

def listings(pkg):
    for attempt in range(6):
        st, edit = http("POST", f"{PB}/{pkg}/edits", ptok, {})
        if st == 200:
            break
        print("EDIT_RETRY", pkg, st, attempt, flush=True); time.sleep(10)
    assert st == 200, (pkg, edit)
    eid = edit["id"]
    st, det = http("GET", f"{PB}/{pkg}/edits/{eid}/details", ptok)
    st, lst = http("GET", f"{PB}/{pkg}/edits/{eid}/listings", ptok)
    return eid, det, lst.get("listings") or []

def money(m):
    if not m: return None
    return f"{m.get('currencyCode')} {float(m.get('units',0)) + m.get('nanos',0)/1e9:.2f}"

def audit(pkg):
    eid, det, items = listings(pkg)
    print("PKG", pkg, "email", det.get("contactEmail"), "website", det.get("contactWebsite"),
          "phone", det.get("contactPhone"), "locales", [x["language"] for x in items], flush=True)
    assert det.get("contactEmail") == "info@roidnet.com", (pkg, det.get("contactEmail"))
    for it in items:
        full = it.get("fullDescription") or ""
        print("LISTING", pkg, it["language"], "title=", repr(it.get("title")),
              "short_len", len(it.get("shortDescription") or ""), "full_len", len(full), flush=True)
        print(" COUNTS", pkg, it["language"],
              "subscription", full.lower().count("subscription"),
              "renew", full.lower().count("renew"),
              "cancel", full.lower().count("cancel"),
              "اشتراك", full.count("اشتراك"), "تجديد", full.count("تجديد"),
              "يتجدد", full.count("يتجدد"), "إلغاء", full.count("إلغاء"),
              "مقارنة", full.count("مقارنة"),
              "support_email", full.count("info@roidnet.com"), flush=True)
        print("FULL_BEGIN", pkg, it["language"], flush=True)
        print(full, flush=True)
        print("FULL_END", pkg, it["language"], flush=True)
    http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
    st, d = http("GET", f"{PB}/{pkg}/subscriptions?pageSize=100", ptok)
    print("SUBS", pkg, st, flush=True)
    for s in (d.get("subscriptions") or []):
        for bp in s.get("basePlans") or []:
            prices = {rc.get("regionCode"): money(rc.get("price"))
                      for rc in bp.get("regionalConfigs") or []
                      if rc.get("regionCode") in ("US", "TR", "SA", "EG")}
            print(" SUB", s.get("productId"), bp.get("basePlanId"), bp.get("state"), prices, flush=True)
    st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts?pageSize=100", ptok)
    print("OTP_LIST", pkg, st, flush=True)
    for p in (d.get("oneTimeProducts") or []):
        for po in p.get("purchaseOptions") or []:
            prices = {c.get("regionCode"): money(c.get("price"))
                      for c in po.get("regionalPricingAndAvailabilityConfigs") or []
                      if c.get("regionCode") in ("US", "TR", "SA", "EG")}
            print(" OTP", p.get("productId"), po.get("purchaseOptionId"), po.get("state"), prices,
                  "listings", [(l.get("languageCode"), l.get("title")) for l in p.get("listings") or []], flush=True)

def insert_para(full, para):
    if para.split("\n")[0] in full:
        return full
    for marker in ("Support:", "للدعم", "الدعم:", "Privacy Policy", "سياسة الخصوصية"):
        if marker in full:
            head, sep, tail = full.partition(marker)
            return head.rstrip() + "\n\n" + para + "\n\n" + sep + tail
    return full.rstrip() + "\n\n" + para

def fix80():
    pkg = "com.roidnet.Size.Comparison"
    eid, det, items = listings(pkg)
    print("PKG", pkg, "email", det.get("contactEmail"), "locales", [x["language"] for x in items], flush=True)
    assert det.get("contactEmail") == "info@roidnet.com", det.get("contactEmail")
    changed = []
    for it in items:
        full = it.get("fullDescription") or ""
        para = SIZE_AR if it["language"].startswith("ar") else SIZE_EN
        new = insert_para(full, para)
        if new != full:
            assert len(new) <= 4000, (it["language"], len(new))
            body = {"language": it["language"], "title": it.get("title"),
                    "shortDescription": it.get("shortDescription"), "fullDescription": new}
            st, d = http("PUT", f"{PB}/{pkg}/edits/{eid}/listings/{it['language']}", ptok, body)
            print(" PUT", it["language"], st, len(full), "->", len(new), flush=True)
            assert st == 200, d
            changed.append(it["language"])
    print("CHANGED", pkg, changed, flush=True)
    if changed:
        st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:validate", ptok, {})
        print("VALIDATE", pkg, st, flush=True); assert st == 200, d
        st, d = http("POST", f"{PB}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false", ptok, {})
        print("COMMIT_SEND", pkg, st, flush=True); assert st == 200, d
    else:
        http("DELETE", f"{PB}/{pkg}/edits/{eid}", ptok)
    eid2, det2, items2 = listings(pkg)
    for it in items2:
        full = it.get("fullDescription") or ""
        print("READBACK", pkg, it["language"], "len", len(full), flush=True)
        if it["language"].startswith("ar"):
            assert "اشتراك" in full and "يتجدد" in full and "1.99" in full and "3.99" in full, it["language"]
        else:
            assert "subscription" in full.lower() and "renew automatically" in full.lower() \
                and "1.99" in full and "3.99" in full, it["language"]
    http("DELETE", f"{PB}/{pkg}/edits/{eid2}", ptok)
    print("SIZE80_FIX_OK", flush=True)

if MODE == "audit":
    audit("com.roidnet.agecalculator.hijri")
    audit("com.roidnet.Size.Comparison")
    print("AUDIT_DONE_OK", flush=True)
elif MODE == "fix80":
    fix80()
else:
    raise SystemExit(f"unknown MODE {MODE}")
