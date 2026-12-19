#!/usr/bin/env python3
"""AdMob earnings per app and per platform, read-only.

Same auth as the collector. Requests dimensions [APP, PLATFORM] over the board's
period so the app page can show Android and iOS separately. Prints only counts
and writes the numbers encrypted with the board key.
"""
import base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

CID, SEC, REF = os.environ.get("ADMOB_CLIENT_ID"), os.environ.get("ADMOB_CLIENT_SECRET"), os.environ.get("ADMOB_REFRESH_TOKEN")
DAYS = int(os.environ.get("DAYS") or 30)


def http(method, url, headers, body=None):
    data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    h = dict(headers)
    if data is not None and "Content-Type" not in h:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:300]}


form = urllib.parse.urlencode({"client_id": CID, "client_secret": SEC, "refresh_token": REF,
                               "grant_type": "refresh_token"}).encode()
s, tok = http("POST", "https://oauth2.googleapis.com/token", {"Content-Type": "application/x-www-form-urlencoded"}, form)
if s != 200 or "access_token" not in (tok or {}):
    print("oauth failed", s); sys.exit(1)
H = {"Authorization": "Bearer " + tok["access_token"]}
s, accs = http("GET", "https://admob.googleapis.com/v1/accounts", H)
acc = ((accs or {}).get("account") or [{}])[0].get("name")
print("account", bool(acc), "status", s)
if not acc:
    sys.exit(1)

end = date.today() - timedelta(days=1)
start = end - timedelta(days=DAYS - 1)
spec = dict(dateRange={"startDate": dict(year=start.year, month=start.month, day=start.day),
                       "endDate": dict(year=end.year, month=end.month, day=end.day)},
            dimensions=["APP", "PLATFORM"],
            metrics=["ESTIMATED_EARNINGS", "IMPRESSIONS"],
            localizationSettings={"currencyCode": "USD", "languageCode": "en-US"})
s, stream = http("POST", f"https://admob.googleapis.com/v1/{acc}/networkReport:generate", H, {"reportSpec": spec})
print("report status", s, "rows", len(stream) if isinstance(stream, list) else type(stream).__name__)
if s != 200:
    print("REPORT ERROR", json.dumps(stream, ensure_ascii=False)[:400]); sys.exit(1)

out, total = {}, 0.0
first = (stream[0] if stream else None)
print("RAW_FIRST", json.dumps(first, ensure_ascii=False)[:600])


def _dims(row):
    dv = row.get("dimensionValues") or []
    vals = {}
    for d in dv:
        if isinstance(d, dict):
            vals[(d.get("displayLabel") or "").lower()] = d.get("value") or ""
        else:
            vals[str(len(vals))] = str(d)
    return vals


for item in stream:
    if not isinstance(item, dict):
        continue
    row = item.get("row") or {}
    if not isinstance(row, dict):
        continue
    dims = _dims(row)
    app_id = ""
    plat = ""
    for k, v in dims.items():
        if "app" in k:
            app_id = v
        if "platform" in k:
            plat = v
    mv = {}
    for m in (row.get("metricValues") or []):
        if isinstance(m, dict):
            mv[(m.get("displayLabel") or "").lower()] = m.get("microsValue") or m.get("integerValue") or "0"
    earn = 0.0
    for k, v in mv.items():
        if "earn" in k:
            try:
                earn = float(v) / 1_000_000
            except Exception:
                earn = 0.0
    key = "Android" if "ANDROID" in plat.upper() else ("iOS" if "IOS" in plat.upper() else (plat or "Unknown"))
    out.setdefault(app_id, {}).setdefault(key, 0.0)
    out[app_id][key] += earn
    total += earn

print("apps", len(out), "total", round(total, 2))
sample = list(out.items())[:3]
print("sample", json.dumps(sample, ensure_ascii=False)[:300])

payload = dict(generated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               window=[start.isoformat(), end.isoformat()], days=DAYS,
               by_app=out, total=round(total, 2))
raw = json.dumps(payload, ensure_ascii=False).encode()
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
key = bytes.fromhex(os.environ["OMAR2_BOARD_KEY"])
nonce = os.urandom(12)
enc = json.dumps(dict(v=1, nonce=base64.b64encode(nonce).decode(),
                      ct=base64.b64encode(AESGCM(key).encrypt(nonce, raw, None)).decode()))
print("ADMOB_SPLIT_ENC", base64.b64encode(enc.encode()).decode())
