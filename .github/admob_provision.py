# Idempotent AdMob provisioning: create manual Android+iOS apps for a slug and
# the usual 5 ad units per platform (banner, interstitial, rewarded, native,
# app open) when missing. Secrets from env only, never printed.
# Usage: admob_provision.py <slug> [state|apply]
import json, os, sys, urllib.error, urllib.parse, urllib.request

SLUG = sys.argv[1]
MODE = sys.argv[2] if len(sys.argv) > 2 else "state"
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
    h = dict(headers or {})
    if body is not None and not form:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=h)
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
    status, token = http("POST", "https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["ADMOB_CLIENT_ID"].strip(),
        "client_secret": os.environ["ADMOB_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["ADMOB_REFRESH_TOKEN"].strip(),
        "grant_type": "refresh_token"}, form=True)
    print("TOKEN_EXCHANGE", status)
    if status != 200 or "access_token" not in token:
        print("RESULT token_exchange_failed", token.get("error", "unknown")); return 1
    auth = {"Authorization": "Bearer " + token["access_token"]}
    access = token["access_token"]

    def mcp_call(tool, args):
        # Official AdMob MCP read-write endpoint; REST create is allowlist-gated (403).
        headers = {"Authorization": "Bearer " + access,
                   "Accept": "application/json, text/event-stream",
                   "Content-Type": "application/json"}
        def rpc(method, params, rid):
            req = urllib.request.Request("https://admob.googleapis.com/mcp/all",
                data=json.dumps({"jsonrpc": "2.0", "id": rid, "method": method,
                                 "params": params}).encode(),
                method="POST", headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    raw = resp.read().decode(errors="replace"); st = resp.status
            except urllib.error.HTTPError as exc:
                raw = exc.read().decode(errors="replace"); st = exc.code
            try:
                return st, json.loads(raw)
            except Exception:
                out = None
                for line in raw.splitlines():
                    if line.startswith("data:"):
                        try: out = json.loads(line[5:].strip())
                        except Exception: pass
                return st, out
        rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
             "clientInfo": {"name": "roidnet-admob-provision", "version": "1.0"}}, 1)
        req = urllib.request.Request("https://admob.googleapis.com/mcp/all",
            data=json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}).encode(),
            method="POST", headers=headers)
        try: urllib.request.urlopen(req, timeout=30).read()
        except Exception: pass
        st, data = rpc("tools/call", {"name": tool, "arguments": args}, 2)
        print("MCP_CALL", tool, st, json.dumps(data)[:700] if data else None)
        result = (data or {}).get("result") or {}
        if (data or {}).get("error") or result.get("isError"):
            return None
        if result.get("structuredContent"):
            return result["structuredContent"]
        for item in result.get("content", []) or []:
            if item.get("type") == "text":
                try: return json.loads(item["text"])
                except Exception: return {"text": item["text"]}
        return result
    status, accounts = http("GET", "https://admob.googleapis.com/v1/accounts", headers=auth)
    if status != 200 or not accounts.get("account"):
        print("RESULT accounts_failed", status, json.dumps(accounts)[:300]); return 1
    acct = accounts["account"][0]["name"]
    print("ACCOUNT", acct)
    base = f"https://admob.googleapis.com/v1/{acct}"

    def list_all(resource, key):
        items, page = [], None
        for _ in range(50):
            params = {"pageSize": "100"}
            if page: params["pageToken"] = page
            st, payload = http("GET", f"{base}/{resource}?" + urllib.parse.urlencode(params), headers=auth)
            if st != 200:
                print(resource.upper(), st, json.dumps(payload)[:400]); return None
            items.extend(payload.get(key, []))
            page = payload.get("nextPageToken")
            if not page: break
        return items

    def display(app):
        manual = app.get("manualAppInfo", {}) or {}
        linked = app.get("linkedAppInfo", {}) or {}
        return (app.get("displayName") or manual.get("displayName")
                or linked.get("displayName") or "")

    apps = list_all("apps", "apps")
    units = list_all("adUnits", "adUnits")
    if apps is None or units is None: return 1
    print("APPS_COUNT", len(apps), "ADUNITS_COUNT", len(units), "MODE", MODE, "SLUG", SLUG)

    for platform in ("ANDROID", "IOS"):
        match = [a for a in apps if a.get("platform") == platform
                 and display(a).strip().lower() == SLUG.lower()]
        if match:
            app = match[0]
            print("APP_EXISTS", platform, app.get("appId"), repr(display(app)))
        elif MODE == "apply":
            app = mcp_call("create_app", {"parent": acct, "platform": platform,
                                          "displayName": SLUG}) or {}
            print("APP_CREATE", platform, app.get("appId", ""), json.dumps(app)[:300])
            if not app.get("appId"): return 1
            apps.append(app)
        else:
            print("APP_MISSING", platform); continue
        own = {u.get("adFormat"): u for u in units if u.get("appId") == app.get("appId")}
        for fmt, name in UNITS:
            if fmt in own:
                print("UNIT_EXISTS", platform, fmt, own[fmt].get("adUnitId"), repr(own[fmt].get("displayName")))
            elif MODE == "apply":
                body = {"parent": acct, "appId": app.get("appId"), "displayName": name,
                        "format": fmt, "adTypes": ["RICH_MEDIA", "VIDEO"]}
                if fmt == "REWARDED":
                    body["rewardAmount"] = 1; body["rewardType"] = "reward"
                unit = mcp_call("create_ad_unit", body) or {}
                print("UNIT_CREATE", platform, fmt, unit.get("adUnitId", ""),
                      json.dumps(unit)[:400])
                if not unit.get("adUnitId"): return 1
                units.append(unit)
            else:
                print("UNIT_MISSING", platform, fmt)

    # Independent read-back.
    apps2 = list_all("apps", "apps"); units2 = list_all("adUnits", "adUnits")
    if apps2 is None or units2 is None: return 1
    print("READBACK_APPS_COUNT", len(apps2), "READBACK_ADUNITS_COUNT", len(units2))
    for platform in ("ANDROID", "IOS"):
        match = [a for a in apps2 if a.get("platform") == platform
                 and display(a).strip().lower() == SLUG.lower()]
        for app in match:
            print("FINAL_APP", platform, app.get("appId"), repr(display(app)), "name=" + str(app.get("name")))
            own = [u for u in units2 if u.get("appId") == app.get("appId")]
            for u in sorted(own, key=lambda x: x.get("adFormat", "")):
                print("FINAL_UNIT", platform, u.get("adFormat"), u.get("adUnitId"),
                      repr(u.get("displayName")), "types=" + ",".join(u.get("adTypes", []) or []))
            print("FINAL_UNITS_COUNT", platform, len(own))
    print("RESULT ok")
    return 0

if __name__ == "__main__":
    sys.exit(main())
