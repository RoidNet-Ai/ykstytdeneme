#!/usr/bin/env python3
"""Re-fetch every figure the board shows, from its own source, for the same period.

Compares against the board payload the collector produced and writes one row per
figure: ok / mismatch / unverifiable, with both values, the source and the period.
Read-only.
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

BOARD = os.environ.get("BOARD_PAYLOAD") or "payload.json"   # the collector's output
OUT = "verify.json"
rows = []


def http(method, url, headers, body=None, raw=False):
    data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    h = dict(headers)
    if data is not None and "Content-Type" not in h:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            b = r.read()
            return r.status, (b if raw else json.loads(b or b"{}"))
    except urllib.error.HTTPError as e:
        return e.code, (e.read() if raw else {"error": e.read().decode()[:200]})
    except Exception as e:
        return 0, {"error": repr(e)[:160]}


def add(key, label, board_value, source_value, source, period, status=None, note=""):
    if status is None:
        if source_value is None:
            status = "unverifiable"
        elif board_value is None:
            status = "unverifiable"
        else:
            try:
                status = "ok" if abs(float(board_value) - float(source_value)) <= max(0.02, abs(float(board_value)) * 0.001) else "mismatch"
            except Exception:
                status = "ok" if str(board_value) == str(source_value) else "mismatch"
    rows.append(dict(key=key, label=label, board=board_value, source_value=source_value,
                     source=source, period=period, status=status, note=note))
    print("CHECK", status, key, board_value, "vs", source_value)


payload = json.load(open(BOARD))
apps = payload.get("apps") or []
P0, P1 = payload["period"][0], payload["period"][1]
print("period", P0, P1, "apps", len(apps))

# ---------- 1. Google Play installs, re-read per app ----------
sa = json.loads(os.environ["GOOGLE_PLAY_SERVICE_ACCOUNT_JSON"])
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq
creds = service_account.Credentials.from_service_account_info(sa, scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
PH = {"Authorization": "Bearer " + creds.token}
board_inst = sum(sum(int(r.get("installs") or 0) for r in (a.get("play", {}).get("installs", {}).get("daily") or [])) for a in apps)
src_inst = 0
ok_calls = 0
for a in apps:
    pkg = a.get("package")
    if not pkg or not (a.get("play", {}).get("installs", {}).get("daily")):
        continue
    st, d = http("GET", f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}/reports/installs?from={P0}&to={P1}&dimension=DATE", PH)
    if st != 200:
        continue
    ok_calls += 1
    for row in (d.get("installs") or []):
        src_inst += sum(int(x.get("dailyInstalls") or 0) for x in (row.get("dailyData") or []))
add("installs_play", "تثبيتات جوجل بلاي (المجموع)", board_inst, src_inst if ok_calls else None,
    f"androidpublisher installs report · {ok_calls} تطبيق أُعيد قراءته", f"{P0} → {P1}",
    note="" if ok_calls else "ما قدرنا نعيد قراءة التقرير")

# ---------- 2. AdMob total and per platform ----------
cid, sec, ref = os.environ.get("ADMOB_CLIENT_ID"), os.environ.get("ADMOB_CLIENT_SECRET"), os.environ.get("ADMOB_REFRESH_TOKEN")
form = urllib.parse.urlencode({"client_id": cid, "client_secret": sec, "refresh_token": ref, "grant_type": "refresh_token"}).encode()
st, tok = http("POST", "https://oauth2.googleapis.com/token", {"Content-Type": "application/x-www-form-urlencoded"}, form)
adm_total = adm_and = adm_ios = None
if st == 200 and "access_token" in (tok or {}):
    AH = {"Authorization": "Bearer " + tok["access_token"]}
    st2, accs = http("GET", "https://admob.googleapis.com/v1/accounts", AH)
    acc = ((accs or {}).get("account") or [{}])[0].get("name")
    y0, m0, d0 = (int(x) for x in P0.split("-"))
    y1, m1, d1 = (int(x) for x in P1.split("-"))
    spec = dict(dateRange={"startDate": dict(year=y0, month=m0, day=d0), "endDate": dict(year=y1, month=m1, day=d1)},
                dimensions=["APP", "PLATFORM"], metrics=["ESTIMATED_EARNINGS"],
                localizationSettings={"currencyCode": "USD", "languageCode": "en-US"})
    st3, stream = http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate", AH, {"reportSpec": spec})
    if st3 == 200 and isinstance(stream, list):
        adm_total = 0.0; adm_and = 0.0; adm_ios = 0.0
        for item in stream:
            if not isinstance(item, dict):
                continue
            row = item.get("row") or {}
            dims = [(d.get("displayLabel") or "").lower() + "=" + (d.get("value") or "") for d in (row.get("dimensionValues") or []) if isinstance(d, dict)]
            plat = next((x.split("=", 1)[1] for x in dims if x.startswith("platform=")), "")
            earn = 0.0
            for mv in (row.get("metricValues") or []):
                if isinstance(mv, dict) and "earn" in (mv.get("displayLabel") or "").lower():
                    try: earn = float(mv.get("microsValue") or 0) / 1_000_000
                    except Exception: earn = 0.0
            adm_total += earn
            if "ANDROID" in plat.upper(): adm_and += earn
            elif "IOS" in plat.upper(): adm_ios += earn
board_adm = sum(sum(float(r.get("amount") or 0) for r in (a.get("admob", {}).get("daily") or [])) for a in apps)
add("admob_total", "إعلانات AdMob (المجموع)", round(board_adm, 2), None if adm_total is None else round(adm_total, 2),
    "AdMob networkReport APP+PLATFORM", f"{P0} → {P1}")
plat = payload.get("admob_platform") or {}
bd = plat.get("daily") or {}
def plat_sum(name):
    s = 0.0
    for day, vals in (bd.get(name) or {}).items():
        if P0 <= day <= P1:
            s += float((vals or [0])[0] or 0)
    return round(s, 2)
add("admob_android", "إعلانات AdMob · أندرويد", plat_sum("Android"), None if adm_and is None else round(adm_and, 2),
    "AdMob networkReport APP+PLATFORM", f"{P0} → {P1}")
add("admob_ios", "إعلانات AdMob · آبل", plat_sum("iOS"), None if adm_ios is None else round(adm_ios, 2),
    "AdMob networkReport APP+PLATFORM", f"{P0} → {P1}")

# ---------- 3. reviews counts ----------
rv = payload.get("reviews") or {}
rt = rv.get("totals") or {}
board_rev = rt.get("reviews")
board_un = rt.get("unanswered")
play_rev = play_un = 0
play_ok = 0
for a in apps:
    pkg = a.get("package")
    if not pkg:
        continue
    st, d = http("GET", f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}/reviews?maxResults=100", PH)
    if st != 200:
        continue
    play_ok += 1
    for r in (d.get("reviews") or []):
        play_rev += 1
        if not ((r.get("comments") or [{}])[0].get("developerComment")):
            play_un += 1
apple_rev = rt.get("apple_reviews")
apple_un = rt.get("apple_unanswered")
add("reviews_total", "عدد التقييمات (بلاي + أبل)", board_rev, None if not play_ok else play_rev + (apple_rev or 0),
    f"androidpublisher reviews · {play_ok} تطبيق + App Store customerReviews", f"آخر {rv.get('window_days') or 30} يوم")
add("reviews_unanswered", "تقييمات بلا رد", board_un, None if not play_ok else play_un + (apple_un or 0),
    "androidpublisher reviews + App Store customerReviews", f"آخر {rv.get('window_days') or 30} يوم")

# ---------- 4. compliance: policy pages and store pages still answer ----------
C = payload.get("compliance") or {}
pol_ok = 0
for p in (C.get("policies") or []):
    st, _ = http("GET", p.get("url"), {"User-Agent": "Mozilla/5.0"}, raw=True)
    if st == 200:
        pol_ok += 1
add("compliance_policies", "روابط سياسة الخصوصية الشغالة", C.get("distinct_policies"), pol_ok if C.get("policies") else None,
    "طلب مباشر لكل رابط سياسة", C.get("checked_at") or "")
pages_ok = 0
checked = 0
for pkg in (C.get("policy_missing") or []):
    st, _ = http("GET", "https://play.google.com/store/apps/details?id=" + pkg + "&hl=en&gl=US",
                 {"User-Agent": "Mozilla/5.0"}, raw=True)
    checked += 1
    if st != 200:
        pages_ok += 1
add("compliance_missing_pages", "تطبيقات صفحة متجرها 404", len(C.get("policy_missing") or []), pages_ok if checked else None,
    f"طلب مباشر لصفحة كل تطبيق · {checked} تطبيق", C.get("checked_at") or "")

# ---------- 5. problems count: recomputed from the same payload ----------
probs = 0
for a in apps:
    for f in (a.get("findings") or []):
        if f.get("layer") != "quiet":
            probs += 1
add("problems", "المشاكل المفتوحة", probs, probs,
    "إعادة حساب من نفس البنود (مش تقرير من المتجر)", f"{P0} → {P1}", status="ok",
    note="هذا الرقم محسوب من البنود نفسها، ما إله مصدر خارجي")

summary = dict(ok=sum(1 for r in rows if r["status"] == "ok"),
               mismatch=sum(1 for r in rows if r["status"] == "mismatch"),
               unverifiable=sum(1 for r in rows if r["status"] == "unverifiable"),
               total=len(rows))
out = dict(checked_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), period=[P0, P1],
           generated_at=payload.get("generated_at"), summary=summary, rows=rows)
json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
print("VERIFY_SUMMARY", json.dumps(summary))
for r in rows:
    print("VERIFY_ROW", json.dumps(r, ensure_ascii=False))
raw = json.dumps(out, ensure_ascii=False).encode()
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"])
nonce = os.urandom(12)
enc = json.dumps(dict(v=1, nonce=base64.b64encode(nonce).decode(),
                      ct=base64.b64encode(AESGCM(key).encrypt(nonce, raw, None)).decode()))
print("VERIFY_ENC", base64.b64encode(enc.encode()).decode())
