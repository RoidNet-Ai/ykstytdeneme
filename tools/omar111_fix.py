#!/usr/bin/env python3
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
pkg = "com.roidnet.turkishforarabic"
ptok = R.play_token(); assert ptok

AR_DESC = "يفتح كل المحتوى ويزيل كل الإعلانات."
TR_DESC = "Tüm içeriği açar ve tüm reklamları kaldırır."
TITLES = {
    "pro_weekly": ("النسخة الكاملة أسبوعيًا", "Pro Haftalık"),
    "pro_monthly": ("النسخة الكاملة شهريًا", "Pro Aylık"),
    "pro_yearly": ("النسخة الكاملة سنويًا", "Pro Yıllık"),
    "pro_yrdisc": ("النسخة الكاملة سنويًا (عرض خاص)", "Pro Yıllık (Özel Teklif)"),
    "pro_lifetime": ("النسخة الكاملة مدى الحياة", "Pro Ömür Boyu"),
    "pro_lifetime_discount": ("النسخة الكاملة مدى الحياة (عرض خاص)", "Pro Ömür Boyu (Özel Teklif)"),
}

def suffix(pid):
    return pid.rsplit(".", 1)[1] if pid.startswith(pkg + ".") else pid

def new_listings(existing, pid):
    ar_t, tr_t = TITLES[suffix(pid)]
    out = [l for l in existing if l.get("languageCode") not in ("ar", "tr-TR")]
    out.append({"languageCode": "ar", "title": ar_t, "description": AR_DESC})
    out.append({"languageCode": "tr-TR", "title": tr_t, "description": TR_DESC})
    return out

st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok)
assert st == 200, (st, d)
for s in d.get("subscriptions", []):
    pid = s["productId"]
    body = {"packageName": pkg, "productId": pid, "listings": new_listings(s.get("listings", []), pid)}
    st2, r = http("PATCH", f"{PB}/{pkg}/subscriptions/{pid}?updateMask=listings&regionsVersion.version={(s.get('regionsVersion') or {}).get('version','2026/01')}", ptok, body)
    print("PATCH_SUB", pid, st2, flush=True)
    assert st2 == 200, r

st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts", ptok)
assert st == 200, (st, d)
reqs = []
for s in d.get("oneTimeProducts", []):
    pid = s["productId"]
    rv = (s.get("regionsVersion") or {}).get("version", "2026/01")
    reqs.append({"oneTimeProduct": {"packageName": pkg, "productId": pid, "listings": new_listings(s.get("listings", []), pid)},
                 "updateMask": "listings", "regionsVersion": {"version": rv},
                 "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"})
st2, r = http("POST", f"{PB}/{pkg}/oneTimeProducts:batchUpdate", ptok, {"requests": reqs})
print("BATCH_OTP", st2, flush=True)
assert st2 == 200, r

# independent readback
for kind in ("subscriptions", "oneTimeProducts"):
    st, d = http("GET", f"{PB}/{pkg}/{kind}", ptok)
    assert st == 200
    items = d.get(kind, [])
    for s in items:
        langs = sorted(l["languageCode"] for l in s.get("listings", []))
        print("READBACK", kind, s["productId"], langs, json.dumps(s.get("listings", []), ensure_ascii=False), flush=True)
        assert langs == ["ar", "en-US", "tr-TR"], (s["productId"], langs)
print("FIX_OK", flush=True)
