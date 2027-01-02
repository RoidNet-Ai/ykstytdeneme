#!/usr/bin/env python3
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http = R.http
PB = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
# pkg -> (add_ar, add_tr)
PKGS = {
 "com.roidnet.dgsprep": (True, True),
 "com.roidnet.ehliyetsinav": (True, True),
 "com.roidnet.kpssales": (True, True),
 "com.roidnet.yds": (True, True),
 "com.roidnet.ykstytdeneme": (True, True),
 "com.roidnet.series7series63": (True, False),
 "com.roidnet.learnarabic": (True, True),
 "com.roidnet.nooraniqaida.learnquran": (True, True),
 "com.roidnet.Size.Comparison": (True, False),
 "com.roidnet.ielts": (False, True),
 "com.roidnet.phonewallpaper": (False, True),
 "com.roidnet.pregnancytrackerdaybydaycalculator": (False, True),
}
NO_ADS = "com.roidnet.nooraniqaida.learnquran"

def kind(pid):
    if pid.endswith("pro_yrdisc") or pid.endswith("pro_yearly_discount") or pid.endswith("yr.discount"):
        return "yrdisc"
    if pid.endswith("pro_weekly"):
        return "weekly"
    if pid.endswith("pro_monthly") or pid.endswith("mo.discount"):
        return "monthly"
    if pid.endswith("pro_yearly") or pid.endswith("yr"):
        return "yearly"
    return None

def listing(pkg, pid, lang):
    if pkg == "com.roidnet.Size.Comparison":
        if "ultimate" in pid:
            return {"languageCode": "ar", "title": "الخطة القصوى شهريًا",
                    "description": "مقارنات حجم غير محدودة بالذكاء الاصطناعي، دون إعلانات.",
                    "benefits": ["مقارنات غير محدودة بالذكاء الاصطناعي", "تجربة دون إعلانات",
                                 "كل حاسبات المقارنة مفتوحة", "معالجة ذكاء اصطناعي بأولوية"]}
        return {"languageCode": "ar", "title": "الخطة الاحترافية شهريًا",
                "description": "20 مقارنة حجم بالذكاء الاصطناعي يوميًا، دون إعلانات.",
                "benefits": ["20 مقارنة حجم بالذكاء الاصطناعي يوميًا", "تجربة دون إعلانات",
                             "تحليلات مقارنة متقدمة", "معالجة ذكاء اصطناعي بأولوية"]}
    k = kind(pid)
    assert k, (pkg, pid)
    if lang == "ar":
        title = {"weekly": "النسخة الكاملة أسبوعيًا", "monthly": "النسخة الكاملة شهريًا",
                 "yearly": "النسخة الكاملة سنويًا",
                 "yrdisc": "النسخة الكاملة سنويًا (عرض خاص)"}[k]
        desc = "يفتح كل المحتوى." if pkg == NO_ADS else "يفتح كل المحتوى ويزيل كل الإعلانات."
        return {"languageCode": "ar", "title": title, "description": desc}
    # tr-TR
    if pkg == "com.roidnet.phonewallpaper":
        title = "Premium Aylık Teklif" if k == "monthly" else "Premium Yıllık Teklif"
        return {"languageCode": "tr-TR", "title": title,
                "benefits": ["Tüm Premium açık, reklamlar kaldırıldı."]}
    title = {"weekly": "Pro Haftalık", "monthly": "Pro Aylık", "yearly": "Pro Yıllık",
             "yrdisc": "Pro Yıllık (Özel Teklif)"}[k]
    if pkg == "com.roidnet.ielts":
        renew = {"weekly": "Haftalık", "monthly": "Aylık", "yearly": "Yıllık", "yrdisc": "Yıllık"}[k]
        return {"languageCode": "tr-TR", "title": title,
                "description": f"Tüm sorular açık, reklamsız. {renew} yenilenir.",
                "benefits": ["Tüm soruları açar"]}
    if pkg == "com.roidnet.pregnancytrackerdaybydaycalculator":
        return {"languageCode": "tr-TR", "title": title,
                "description": "Reklamsız, her zaman yapay zeka asistanı, her şey açık."}
    desc = "Tüm içeriği açar." if pkg == NO_ADS else "Tüm içeriği açar ve tüm reklamları kaldırır."
    return {"languageCode": "tr-TR", "title": title, "description": desc}

ptok = R.play_token(); assert ptok
total = ar_added = tr_added = 0
for pkg, (add_ar, add_tr) in PKGS.items():
    st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok)
    assert st == 200, (pkg, st, d)
    reqs = []
    for s in d.get("subscriptions", []):
        pid = s["productId"]
        langs = [l.get("languageCode") for l in s.get("listings", [])]
        want = []
        if add_ar and "ar" not in langs:
            want.append("ar")
        if add_tr and "tr-TR" not in langs:
            want.append("tr-TR")
        if not want:
            continue
        listings = []
        for l in s.get("listings", []):
            l = dict(l)
            if pkg == NO_ADS and l.get("languageCode", "").startswith("en"):
                l["description"] = "Unlocks all content."
            listings.append(l)
        for lang in want:
            listings.append(listing(pkg, pid, lang))
            if lang == "ar":
                ar_added += 1
            else:
                tr_added += 1
        rv = (s.get("regionsVersion") or {}).get("version", "2026/01")
        reqs.append({"subscription": {"packageName": pkg, "productId": pid, "listings": listings},
                     "updateMask": "listings", "regionsVersion": {"version": rv},
                     "latencyTolerance": "PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"})
        total += 1
    if reqs:
        st2, r = http("POST", f"{PB}/{pkg}/subscriptions:batchUpdate", ptok, {"requests": reqs})
        print("BATCH", pkg, len(reqs), st2, flush=True)
        assert st2 == 200, (pkg, r)
print("TOTAL_UPDATED", total, "AR_ADDED", ar_added, "TR_ADDED", tr_added, flush=True)
assert (total, ar_added, tr_added) == (40, 31, 34), (total, ar_added, tr_added)

for pkg, (add_ar, add_tr) in PKGS.items():
    st, d = http("GET", f"{PB}/{pkg}/subscriptions", ptok)
    assert st == 200
    for s in d.get("subscriptions", []):
        langs = sorted(l["languageCode"] for l in s.get("listings", []))
        print("READBACK", pkg, s["productId"], langs, flush=True)
        if add_ar:
            assert "ar" in langs, (pkg, s["productId"], langs)
        if add_tr:
            assert "tr-TR" in langs, (pkg, s["productId"], langs)
        if pkg == NO_ADS:
            for l in s.get("listings", []):
                assert "إعلان" not in l.get("description", ""), l
                assert "reklam" not in l.get("description", "").lower(), l
                assert "ads" not in l.get("description", "").lower(), l
print("FIX_OK", flush=True)
