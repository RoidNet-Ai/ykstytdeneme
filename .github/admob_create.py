# Create (idempotently) an AdMob app on Android+iOS with the usual 5 ad units
# per platform, then re-list and verify. Secrets from env only, never printed.
# Usage: admob_create.py <display_name>
import json, os, sys, urllib.error, urllib.parse, urllib.request

APP_NAME = sys.argv[1] if len(sys.argv) > 1 else "awscloudpractitioner"
UNITS = [("BANNER", "Banner"), ("INTERSTITIAL", "Interstitial"),
         ("REWARDED", "Rewarded"), ("NATIVE", "Native advanced"),
         ("APP_OPEN", "App open")]

def http(method, url, data=None, headers=None, form=False):
    if data is None:
        body = None
    elif form:
        body = urllib.parse.urlencode(data).encode()
    else:
        body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode(errors="replace")
        try:
            return exc.code, json.loads(raw or "{}")
        except json.JSONDecodeError:
            return exc.code, {"raw": raw[:500]}

def main():
    missing = [n for n in ("ADMOB_CLIENT_ID", "ADMOB_CLIENT_SECRET", "ADMOB_REFRESH_TOKEN")
               if not os.environ.get(n, "").strip()]
    if missing:
        print("RESULT missing_secrets", ",".join(missing)); return 1
    status, token = http("POST", "https://oauth2.googleapis.com/token", form=True, data={
        "client_id": os.environ["ADMOB_CLIENT_ID"].strip(),
        "client_secret": os.environ["ADMOB_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token"})
    print("TOKEN_EXCHANGE", status)
    if status != 200 or "access_token" not in token:
        print("RESULT token_exchange_failed", token.get("error", "unknown")); return 1
    auth = {"Authorization": f"Bearer {token['access_token']}",
            "Content-Type": "application/json"}
    status, accounts = http("GET", "https://admob.googleapis.com/v1/accounts", headers=auth)
    print("ACCOUNTS", status)
    if status != 200 or not accounts.get("account"):
        print("RESULT accounts_failed", json.dumps(accounts)[:400]); return 1
    acct = accounts["account"][0]["name"]
    print("ACCOUNT", acct)

    def list_all(resource, key):
        items, page = [], None
        for _ in range(50):
            params = {"pageSize": "1000"}
            if page: params["pageToken"] = page
            st, payload = http("GET", f"https://admob.googleapis.com/v1/{acct}/{resource}?"
                               + urllib.parse.urlencode(params), headers=auth)
            if st != 200:
                print("LIST_FAILED", resource, st, json.dumps(payload)[:400]); return None
            items.extend(payload.get(key, []))
            page = payload.get("nextPageToken")
            if not page: break
        return items

    def find_app(apps, platform):
        for app in apps:
            manual = app.get("manualAppInfo", {}) or {}
            name = app.get("displayName", "") or manual.get("displayName", "")
            if app.get("platform") == platform and name == APP_NAME:
                return app
        return None

    apps = list_all("apps", "apps")
    if apps is None: return 1
    print("APPS_BEFORE", len(apps))
    targets = {}
    for platform in ("ANDROID", "IOS"):
        app = find_app(apps, platform)
        if app:
            print("APP_EXISTS", platform, app.get("appId", ""))
        else:
            st, created = http("POST", f"https://admob.googleapis.com/v1beta/{acct}/apps",
                               headers=auth, data={"platform": platform,
                               "manualAppInfo": {"displayName": APP_NAME}})
            if st == 403:
                st2, created2 = http("POST", f"https://admob.googleapis.com/v1/{acct}/apps",
                                   headers=auth, data={"platform": platform,
                                   "manualAppInfo": {"displayName": APP_NAME}})
                print("APP_CREATE_V1_FALLBACK", platform, st2,
                      json.dumps(created2.get("error", {}))[:300] if st2 >= 400 else created2.get("appId", ""))
                if st2 < 400:
                    st, created = st2, created2
            print("APP_CREATE", platform, st, created.get("appId", ""),
                  json.dumps(created.get("error", {}))[:400] if st >= 400 else "")
            if st >= 400:
                print("RESULT app_create_failed", platform, st); return 1
            app = created
        targets[platform] = app

    units = list_all("adUnits", "adUnits")
    if units is None: return 1
    print("ADUNITS_BEFORE", len(units))
    for platform, app in targets.items():
        own = {u.get("adFormat"): u for u in units if u.get("appId") == app.get("appId")}
        for fmt, display in UNITS:
            if fmt in own:
                print("UNIT_EXISTS", platform, fmt, own[fmt].get("adUnitId", "")); continue
            st, created = http("POST", f"https://admob.googleapis.com/v1beta/{acct}/adUnits",
                               headers=auth, data={"appId": app.get("appId"),
                               "displayName": display, "adFormat": fmt,
                               "adTypes": ["RICH_MEDIA", "VIDEO"]})
            print("UNIT_CREATE", platform, fmt, st, created.get("adUnitId", ""),
                  json.dumps(created.get("error", {}))[:400] if st >= 400 else "")
            if st >= 400:
                print("RESULT unit_create_failed", platform, fmt, st); return 1

    # Independent verification: fresh lists.
    apps = list_all("apps", "apps"); units = list_all("adUnits", "adUnits")
    if apps is None or units is None: return 1
    print("APPS_AFTER", len(apps), "ADUNITS_AFTER", len(units))
    ok = True
    for platform in ("ANDROID", "IOS"):
        app = find_app(apps, platform)
        if not app:
            print("VERIFY_MISSING_APP", platform); ok = False; continue
        print("VERIFY_APP", platform, app.get("appId", ""), repr(APP_NAME))
        own = {u.get("adFormat"): u for u in units if u.get("appId") == app.get("appId")}
        for fmt, display in UNITS:
            u = own.get(fmt)
            print("VERIFY_UNIT", platform, fmt, u.get("adUnitId", "") if u else "MISSING",
                  repr(u.get("displayName", "")) if u else "")
            if not u: ok = False
    print("RESULT", "ok" if ok else "incomplete")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
