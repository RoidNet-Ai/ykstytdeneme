"""Read-only probe: can this service account read Play Developer Reporting vitals?

Asks the crash-rate and ANR-rate metric sets for one app, last 7 days, split by
versionCode. Prints only status codes, metric names and numbers. No secrets.
"""
import json, os, sys, urllib.request, urllib.error
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

SCOPE = "https://www.googleapis.com/auth/playdeveloperreporting"
BASE = "https://playdeveloperreporting.googleapis.com/v1beta1"
APPS = [p.strip() for p in (os.environ.get("VITALS_APPS") or "com.roidnet.islamicwallpapers,com.roidnet.azkarAlsabah,com.roidnet.hifzalquranalkareem").split(",") if p.strip()]

creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["PLAY_SA_JSON"]), scopes=[SCOPE])
creds.refresh(GReq())
H = {"Authorization": "Bearer " + creds.token, "Content-Type": "application/json"}


def call(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=H, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        txt = e.read().decode()[:400]
        return e.code, {"error": txt}
    except Exception as e:
        return 0, {"error": repr(e)[:200]}


for pkg in APPS:
    for ms in ("crashRateMetricSet", "anrRateMetricSet"):
        st, d = call("GET", f"{BASE}/apps/{pkg}/{ms}")
        fresh = (d or {}).get("freshnessInfo") or {}
        print(f"DESCRIBE {pkg} {ms} -> {st}",
              "fresh:", json.dumps(fresh, ensure_ascii=False)[:200],
              "err:", (d or {}).get("error", "")[:160])
        body = {
            "timelineSpec": {"aggregationPeriod": "DAILY",
                             "startTime": {"year": 2026, "month": 12, "day": 11},
                             "endTime": {"year": 2026, "month": 12, "day": 18}},
            "dimensions": ["versionCode", "apiLevel"],
            "metrics": (["crashRate", "userPerceivedCrashRate", "distinctUsers"]
                        if ms.startswith("crash") else
                        ["anrRate", "userPerceivedAnrRate", "distinctUsers"]),
            "pageSize": 50,
        }
        st2, d2 = call("POST", f"{BASE}/apps/{pkg}/{ms}:query", body)
        rows = (d2 or {}).get("rows") or []
        print(f"QUERY    {pkg} {ms} -> {st2} rows={len(rows)} err: {(d2 or {}).get('error','')[:200]}")
        for row in rows[:5]:
            print("   ", json.dumps(row, ensure_ascii=False)[:300])
