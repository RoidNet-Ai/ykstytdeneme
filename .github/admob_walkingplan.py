# AdMob setup for walkingplan only: inspect or idempotently create the
# Android+iOS manual apps and the usual five ad units per platform.
# Secrets come from environment variables only and are never printed.
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

MODE = sys.argv[1] if len(sys.argv) > 1 else "inspect"
SUFFIX = "walkingplan"
PACKAGE = "com.roidnet.walkingplan"
PUBLISHER = "pub-1953373847953177"
FORMATS = ["APP_OPEN", "REWARDED", "NATIVE", "INTERSTITIAL", "BANNER"]
# Existing pattern (verified live): every unit has adTypes RICH_MEDIA+VIDEO.
DEFAULT_AD_TYPES = {fmt: ["RICH_MEDIA", "VIDEO"] for fmt in FORMATS}
UNIT_NAMES = {
    "APP_OPEN": "App open",
    "REWARDED": "Rewarded",
    "NATIVE": "Native advanced",
    "INTERSTITIAL": "Interstitial",
    "BANNER": "Banner",
}
# Naming is set after the inspect run confirms Muhammad's existing pattern.
APP_NAME = os.environ.get("ADMOB_APP_NAME", SUFFIX)
UNIT_NAME = os.environ.get("ADMOB_UNIT_NAME", "{suffix}-{platform}-{format}")


def http(method, url, data=None, headers=None, form=False):
    body = None
    hdrs = dict(headers or {})
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
        else:
            body = json.dumps(data).encode()
            hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode(errors="replace")
        try:
            payload = json.loads(raw or "{}")
        except json.JSONDecodeError:
            payload = {"raw": raw[:300]}
        return exc.code, payload


def main():
    missing = [n for n in ("ADMOB_CLIENT_ID", "ADMOB_CLIENT_SECRET", "ADMOB_REFRESH_TOKEN")
               if not os.environ.get(n, "").strip()]
    if missing:
        print("RESULT missing_secrets", ",".join(missing))
        return 1
    status, token = http("POST", "https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["ADMOB_CLIENT_ID"].strip(),
        "client_secret": os.environ["ADMOB_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token",
    }, form=True)
    print("TOKEN_EXCHANGE", status)
    if status != 200 or "access_token" not in token:
        print("RESULT token_exchange_failed", token.get("error", "unknown"))
        return 1
    auth = {"Authorization": "Bearer " + token["access_token"]}
    print("SCOPES", token.get("scope", "(none reported)"))

    status, accounts = http("GET", "https://admob.googleapis.com/v1/accounts", headers=auth)
    print("ACCOUNTS", status)
    if status != 200:
        print("RESULT accounts_failed", json.dumps(accounts)[:300])
        return 1
    acct = None
    for a in accounts.get("account", []):
        print("ACCOUNT", a.get("name"), a.get("publisherId"))
        if a.get("publisherId") == PUBLISHER:
            acct = a
    if not acct:
        print("RESULT publisher_not_found")
        return 1
    parent = acct["name"]  # accounts/pub-...

    def list_all(resource, key):
        items, page = [], None
        for _ in range(50):
            params = {"pageSize": "100"}
            if page:
                params["pageToken"] = page
            url = f"https://admob.googleapis.com/v1/{parent}/{resource}?" + urllib.parse.urlencode(params)
            st, payload = http("GET", url, headers=auth)
            if st != 200:
                print(resource.upper(), st, json.dumps(payload)[:400])
                return None
            items.extend(payload.get(key, []))
            page = payload.get("nextPageToken")
            if not page:
                break
        return items

    def app_display(app):
        manual = app.get("manualAppInfo") or {}
        linked = app.get("linkedAppInfo") or {}
        return app.get("displayName") or manual.get("displayName") or linked.get("displayName") or ""

    def is_target(app):
        linked = app.get("linkedAppInfo") or {}
        hay = " ".join([app_display(app), str(linked.get("platformAppId", ""))]).lower()
        return SUFFIX in hay.replace(" ", "").replace("-", "").replace("_", "") or PACKAGE in hay

    apps = list_all("apps", "apps")
    units = list_all("adUnits", "adUnits")
    if apps is None or units is None:
        return 1
    print("APPS_COUNT", len(apps), "ADUNITS_COUNT", len(units))

    if MODE == "inspect":
        # Naming pattern samples from known existing apps + any walkingplan match.
        samples = ("ykstytdeneme", "ehliyetsinav", "kpssales", "yds", SUFFIX)
        for app in apps:
            disp = app_display(app)
            if any(s in disp.lower().replace(" ", "") for s in samples) or is_target(app):
                print("SAMPLE_APP", json.dumps(app, ensure_ascii=False))
                for u in units:
                    if u.get("appId") == app.get("appId"):
                        print("SAMPLE_UNIT", json.dumps(u, ensure_ascii=False))
        print("TARGET_APPS", sum(1 for a in apps if is_target(a)))
        print("RESULT inspect_done")
        return 0

    if MODE != "create":
        print("RESULT unknown_mode", MODE)
        return 1

    created_apps, created_units = [], []
    for platform in ("ANDROID", "IOS"):
        match = next((a for a in apps if is_target(a) and a.get("platform") == platform), None)
        if match:
            print("APP_EXISTS", platform, match.get("appId"), repr(app_display(match)))
        else:
            body = {"platform": platform, "manualAppInfo": {"displayName": APP_NAME}}
            st, payload = http("POST", f"https://admob.googleapis.com/v1beta/{parent}/apps",
                               data=body, headers=auth)
            print("APP_CREATE", platform, st, json.dumps(payload, ensure_ascii=False)[:500])
            if st not in (200, 201):
                print("RESULT app_create_failed", platform)
                return 1
            match = payload
            apps.append(match)
            created_apps.append(platform)
        app_id = match.get("appId")
        existing = {u.get("adFormat"): u for u in units if u.get("appId") == app_id}
        for fmt in FORMATS:
            if fmt in existing:
                print("UNIT_EXISTS", platform, fmt, existing[fmt].get("adUnitId"),
                      repr(existing[fmt].get("displayName")))
                continue
            name = UNIT_NAMES[fmt]
            body = {"appId": app_id, "displayName": name, "adFormat": fmt,
                    "adTypes": DEFAULT_AD_TYPES[fmt]}
            st, payload = http("POST", f"https://admob.googleapis.com/v1beta/{parent}/adUnits",
                               data=body, headers=auth)
            print("UNIT_CREATE", platform, fmt, st, json.dumps(payload, ensure_ascii=False)[:500])
            if st not in (200, 201):
                print("RESULT unit_create_failed", platform, fmt)
                return 1
            units.append(payload)
            created_units.append(f"{platform}:{fmt}")

    # Live re-read verification.
    apps2 = list_all("apps", "apps")
    units2 = list_all("adUnits", "adUnits")
    if apps2 is None or units2 is None:
        return 1
    print("VERIFY_APPS_COUNT", len(apps2), "VERIFY_ADUNITS_COUNT", len(units2))
    ok = True
    for platform in ("ANDROID", "IOS"):
        match = next((a for a in apps2 if is_target(a) and a.get("platform") == platform), None)
        if not match:
            print("VERIFY_MISSING_APP", platform)
            ok = False
            continue
        print("FINAL_APP", platform, match.get("appId"), repr(app_display(match)),
              "manual=" + str(bool(match.get("manualAppInfo"))))
        mine = [u for u in units2 if u.get("appId") == match.get("appId")]
        for fmt in FORMATS:
            u = next((x for x in mine if x.get("adFormat") == fmt), None)
            if not u:
                print("VERIFY_MISSING_UNIT", platform, fmt)
                ok = False
            else:
                print("FINAL_UNIT", platform, fmt, u.get("adUnitId"),
                      repr(u.get("displayName")), "adTypes=" + ",".join(u.get("adTypes", [])))
    print("CREATED_APPS", ",".join(created_apps) or "none")
    print("CREATED_UNITS", ",".join(created_units) or "none")
    print("RESULT", "create_verified" if ok else "verify_failed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
