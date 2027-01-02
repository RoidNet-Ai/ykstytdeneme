#!/usr/bin/env python3
import sys, json, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
# pkg -> add Turkish too (store page has tr-TR)
PKGS = {
 "com.roidnet.virtualsim.tempnumber.american": False,
 "com.roidnet.ykstytdeneme": True,
 "com.roidnet.dgsprep": True,
 "com.roidnet.kpssales": True,
 "com.roidnet.learnarabic": True,
 "com.roidnet.nooraniqaida.learnquran": True,
 "com.roidnet.series7series63": False,
 "com.roidnet.yds": True,
 "com.roidnet.ehliyetsinav": True,
 "com.roidnet.percentagediscount.calculator": True,
}
NO_ADS_PKG = "com.roidnet.nooraniqaida.learnquran"  # no ads at all in this app

def texts(pkg, pid):
    """(ar_title, ar_desc, tr_title, tr_desc, en_desc_fix_or_None)"""
    if pid.endswith("pro_lifetime_discount"):
        if pkg == NO_ADS_PKG:
            return ("النسخة الكاملة مدى الحياة (عرض خاص)", "يفتح كل المحتوى.",
                    "Pro Ömür Boyu (Özel Teklif)", "Tüm içeriği açar.", "Unlocks all content.")
        return ("النسخة الكاملة مدى الحياة (عرض خاص)", "يفتح كل المحتوى ويزيل كل الإعلانات.",
                "Pro Ömür Boyu (Özel Teklif)", "Tüm içeriği açar ve tüm reklamları kaldırır.", None)
    if pid.endswith("pro_lifetime"):
        if pkg == NO_ADS_PKG:
            return ("النسخة الكاملة مدى الحياة", "يفتح كل المحتوى.",
                    "Pro Ömür Boyu", "Tüm içeriği açar.", "Unlocks all content.")
        return ("النسخة الكاملة مدى الحياة", "يفتح كل المحتوى ويزيل كل الإعلانات.",
                "Pro Ömür Boyu", "Tüm içeriği açar ve tüm reklamları kaldırır.", None)
    if pid.endswith("remove_ads") or pid == "removeads":
        if pkg == "com.roidnet.percentagediscount.calculator":
            return ("إزالة الإعلانات", "استخدم حاسبة الخصم دون إعلانات ودون مقاطعة.",
                    "Reklamları Kaldır", "İndirim Hesaplayıcı uygulamasını reklamsız ve kesintisiz kullanın.", None)
        return ("إزالة الإعلانات", "يزيل كل الإعلانات.",
                "Reklamları Kaldır", "Tüm reklamları kaldırır.", None)
    m = re.search(r"coins(\d+)$", pid)
    if m:
        n = int(m.group(1))
        word = {1: "عملة واحدة", 2: "عملتان"}.get(n, f"{n} عملات" if n in (3, 5, 10) else f"{n} عملة")
        desc_word = "عملتين" if n == 2 else word
        return (word, f"احصل على {desc_word}.", None, None, None)
    raise AssertionError(f"unmapped {pkg} {pid}")

ptok = R.play_token(); assert ptok
total = 0
for pkg, add_tr in PKGS.items():
    st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts", ptok)
    assert st == 200, (pkg, st, d)
    reqs = []
    for s in d.get("oneTimeProducts", []):
        pid = s["productId"]
        ar_t, ar_d, tr_t, tr_d, en_fix = texts(pkg, pid)
        listings = []
        for l in s.get("listings", []):
            if l.get("languageCode") in ("ar", "tr-TR"):
                continue
            l = dict(l)
            if en_fix and l.get("languageCode", "").startswith("en"):
                l["description"] = en_fix
            listings.append(l)
        listings.append({"languageCode": "ar", "title": ar_t, "description": ar_d})
        if add_tr:
            assert tr_t, (pkg, pid)
            listings.append({"languageCode": "tr-TR", "title": tr_t, "description": tr_d})
        rv = (s.get("regionsVersion") or {}).get("version", "2026/01")
        reqs.append({"oneTimeProduct": {"packageName": pkg, "productId": pid, "listings": listings},
                     "updateMask": "listings", "regionsVersion": {"version": rv},
                     "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"})
        total += 1
    st2, r = http("POST", f"{PB}/{pkg}/oneTimeProducts:batchUpdate", ptok, {"requests": reqs})
    print("BATCH", pkg, len(reqs), st2, flush=True)
    assert st2 == 200, (pkg, r)
print("TOTAL_UPDATED", total, flush=True)
assert total == 25, total

# independent readback
for pkg, add_tr in PKGS.items():
    st, d = http("GET", f"{PB}/{pkg}/oneTimeProducts", ptok)
    assert st == 200
    for s in d.get("oneTimeProducts", []):
        langs = sorted(l["languageCode"] for l in s.get("listings", []))
        print("READBACK", pkg, s["productId"], langs, json.dumps(s.get("listings", []), ensure_ascii=False), flush=True)
        assert "ar" in langs, (pkg, s["productId"], langs)
        if add_tr:
            assert "tr-TR" in langs, (pkg, s["productId"], langs)
        if pkg == NO_ADS_PKG:
            for l in s.get("listings", []):
                assert "ad" not in l["description"].lower() or "aç" in l["description"], l
                assert "إعلان" not in l["description"] and "reklam" not in l["description"].lower(), l
print("FIX_OK", flush=True)
