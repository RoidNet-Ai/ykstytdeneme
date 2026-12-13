# Idempotent AdMob setup for Photo to PDF & Compress (com.roidnet.photo.pdf.scan).
# Creates missing Android+iOS manual apps and the usual 5 ad units per platform,
# matching naming/adTypes of an existing reference app in the account.
# Secrets come from environment variables only and are never printed.
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

APP_NAME = "Photo to PDF & Compress"
PACKAGE = "com.roidnet.photo.pdf.scan"
FORMATS = ["APP_OPEN", "REWARDED", "NATIVE", "INTERSTITIAL", "BANNER"]
FALLBACK_TYPES = {
    "APP_OPEN": ["RICH_MEDIA", "VIDEO"],
    "REWARDED": ["RICH_MEDIA", "VIDEO"],
    "NATIVE": ["RICH_MEDIA", "VIDEO"],
    "INTERSTITIAL": ["RICH_MEDIA", "VIDEO"],
    "BANNER": ["RICH_MEDIA"],
}
LABEL = {"APP_OPEN": "app open", "REWARDED": "rewarded", "NATIVE": "native",
         "INTERSTITIAL": "interstitial", "BANNER": "banner"}


def http(method, url, data=None, headers=None, json_body=False):
    if data is None:
        body = None
    elif json_body:
        body = json.dumps(data).encode()
    else:
        body = urllib.parse.urlencode(data).encode()
    hdrs = dict(headers or {})
    if json_body:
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
            payload = {"raw": raw[:500]}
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
    })
    print("TOKEN_EXCHANGE", status)
    if status != 200 or "access_token" not in token:
        print("RESULT token_exchange_failed", token.get("error", "unknown"),
              str(token.get("error_description", ""))[:200])
        return 1
    q = urllib.parse.urlencode({"access_token": token["access_token"]})
    st, info = http("GET", "https://oauth2.googleapis.com/tokeninfo?" + q)
    scopes = (info.get("scope") or token.get("scope") or "").split()
    print("SCOPES", " ".join(scopes))
    print("SCOPE_MONETIZATION",
          "https://www.googleapis.com/auth/admob.monetization" in scopes)
    auth = {"Authorization": "Bearer " + token["access_token"]}

    status, accounts = http("GET", "https://admob.googleapis.com/v1/accounts", headers=auth)
    print("ACCOUNTS", status)
    if status != 200 or not accounts.get("account"):
        print("RESULT accounts_failed", json.dumps(accounts)[:400])
        return 1
    acct = accounts["account"][0]["name"]
    print("ACCOUNT", acct)

    def list_all(resource, key):
        items, page = [], None
        for _ in range(50):
            params = {"pageSize": "1000"}
            if page:
                params["pageToken"] = page
            url = ("https://admob.googleapis.com/v1/%s/%s?" % (acct, resource)
                   + urllib.parse.urlencode(params))
            st, payload = http("GET", url, headers=auth)
            if st != 200:
                print("LIST_FAILED", resource, st, json.dumps(payload)[:400])
                return None
            items.extend(payload.get(key, []))
            page = payload.get("nextPageToken")
            if not page:
                break
        return items

    def app_display(app):
        manual = app.get("manualAppInfo", {}) or {}
        linked = app.get("linkedAppInfo", {}) or {}
        return (app.get("displayName") or manual.get("displayName")
                or linked.get("displayName") or "")

    def is_target(app):
        linked = app.get("linkedAppInfo", {}) or {}
        if linked.get("platformAppId") == PACKAGE:
            return True
        name = app_display(app).strip().lower()
        return name == APP_NAME.lower() or "photo to pdf" in name

    apps = list_all("apps", "apps")
    units = list_all("adUnits", "adUnits")
    if apps is None or units is None:
        return 1
    print("APPS_COUNT", len(apps), "ADUNITS_COUNT", len(units))

    # Reference: an existing app with all 5 formats, to copy naming + adTypes.
    by_app = {}
    for u in units:
        by_app.setdefault(u.get("appId"), []).append(u)
    ref_units = {}
    ref_name = ""
    for app in apps:
        own = by_app.get(app.get("appId"), [])
        fmts = {u.get("adFormat") for u in own}
        if set(FORMATS) <= fmts and not is_target(app):
            ref_units = {u["adFormat"]: u for u in own if u.get("adFormat") in FORMATS}
            ref_name = app_display(app)
            print("REFERENCE_APP", app.get("platform"), repr(ref_name),
                  app.get("appId"))
            for f in FORMATS:
                u = ref_units[f]
                print("REFERENCE_UNIT", f, repr(u.get("displayName")),
                      "types=" + ",".join(u.get("adTypes", []) or []),
                      "reward=" + json.dumps(u.get("rewardSettings") or {}))
            break
    if not ref_units:
        print("REFERENCE none_found_using_fallbacks")

    def unit_name(platform, fmt):
        return ("%s %s" % (APP_NAME, LABEL[fmt]))[:80]

    failures = []
    created_apps, created_units = [], []
    for platform in ("ANDROID", "IOS"):
        matches = [a for a in apps if is_target(a) and a.get("platform") == platform]
        if matches:
            app = matches[0]
            print("APP_EXISTS", platform, app.get("appId"), repr(app_display(app)),
                  "matches=" + str(len(matches)))
        else:
            body = {"platform": platform,
                    "manualAppInfo": {"displayName": APP_NAME}}
            st, payload = http("POST",
                               "https://admob.googleapis.com/v1beta/%s/apps" % acct,
                               data=body, headers=auth, json_body=True)
            print("APP_CREATE", platform, st, json.dumps(payload)[:400])
            if st not in (200, 201) or not payload.get("appId"):
                failures.append("app_" + platform)
                continue
            app = payload
            apps.append(app)
            created_apps.append(platform)
        app_id = app["appId"]
        own = [u for u in units if u.get("appId") == app_id]
        have = {u.get("adFormat") for u in own}
        for fmt in FORMATS:
            if fmt in have:
                u = next(x for x in own if x.get("adFormat") == fmt)
                print("UNIT_EXISTS", platform, fmt, u.get("adUnitId"),
                      repr(u.get("displayName")))
                continue
            types = (ref_units.get(fmt, {}).get("adTypes")
                     or FALLBACK_TYPES[fmt])
            body = {"appId": app_id, "displayName": unit_name(platform, fmt),
                    "adFormat": fmt, "adTypes": types}
            if fmt == "REWARDED" and ref_units.get(fmt, {}).get("rewardSettings"):
                body["rewardSettings"] = ref_units[fmt]["rewardSettings"]
            st, payload = http("POST",
                               "https://admob.googleapis.com/v1beta/%s/adUnits" % acct,
                               data=body, headers=auth, json_body=True)
            print("UNIT_CREATE", platform, fmt, st, json.dumps(payload)[:400])
            if st not in (200, 201) or not payload.get("adUnitId"):
                failures.append("unit_%s_%s" % (platform, fmt))
            else:
                units.append(payload)
                created_units.append("%s:%s" % (platform, fmt))

    # Independent re-read verification.
    apps2 = list_all("apps", "apps") or []
    units2 = list_all("adUnits", "adUnits") or []
    print("VERIFY_APPS_COUNT", len(apps2), "VERIFY_ADUNITS_COUNT", len(units2))
    ok = True
    for platform in ("ANDROID", "IOS"):
        matches = [a for a in apps2 if is_target(a) and a.get("platform") == platform]
        if not matches:
            print("VERIFY_MISSING_APP", platform)
            ok = False
            continue
        app = matches[0]
        print("FINAL_APP", platform, app.get("appId"), repr(app_display(app)),
              "created_now=" + str(platform in created_apps))
        own = [u for u in units2 if u.get("appId") == app.get("appId")]
        for fmt in FORMATS:
            us = [u for u in own if u.get("adFormat") == fmt]
            if not us:
                print("VERIFY_MISSING_UNIT", platform, fmt)
                ok = False
            for u in us:
                print("FINAL_UNIT", platform, fmt, u.get("adUnitId"),
                      repr(u.get("displayName")),
                      "types=" + ",".join(u.get("adTypes", []) or []))
    print("CREATED_APPS", ",".join(created_apps) or "none")
    print("CREATED_UNITS", ",".join(created_units) or "none")
    print("FAILURES", ",".join(failures) or "none")
    print("RESULT", "ok" if ok and not failures else "incomplete")
    return 0 if ok and not failures else 1


if __name__ == "__main__":
    sys.exit(main())
