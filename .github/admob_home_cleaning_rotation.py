
# Create (idempotently) the AdMob apps + usual ad units for one app, then verify.
# Secrets come from environment variables only and are never printed.
import json, os, sys, urllib.error, urllib.parse, urllib.request

DISPLAY_NAME = "home.cleaning.rotation"
PLATFORMS = ["ANDROID", "IOS"]
UNITS = [("BANNER","Banner"),("INTERSTITIAL","Interstitial"),("REWARDED","Rewarded"),
         ("NATIVE","Native advanced"),("APP_OPEN","App open")]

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
    missing=[n for n in ("ADMOB_CLIENT_ID","ADMOB_CLIENT_SECRET","ADMOB_REFRESH_TOKEN") if not os.environ.get(n,"").strip()]
    if missing:
        print("RESULT missing_secrets", ",".join(missing)); return 1
    status, token = http("POST","https://oauth2.googleapis.com/token",data={
        "client_id":os.environ["ADMOB_CLIENT_ID"].strip(),
        "client_secret":os.environ["ADMOB_CLIENT_SECRET"].strip(),
        "refresh_token":os.environ["ADMOB_REFRESH_TOKEN"].strip(),
        "grant_type":"refresh_token"}, form=True)
    print("TOKEN_EXCHANGE", status)
    if status!=200 or "access_token" not in token:
        print("RESULT token_exchange_failed", token.get("error","unknown")); return 1
    auth={"Authorization":f"Bearer {token['access_token']}","Content-Type":"application/json"}
    status, accounts = http("GET","https://admob.googleapis.com/v1/accounts",headers=auth)
    print("ACCOUNTS", status)
    if status!=200 or not accounts.get("account"):
        print("RESULT accounts_failed", json.dumps(accounts)[:400]); return 1
    acct = accounts["account"][0]["name"]
    print("ACCOUNT", acct)

    def list_all(resource, key):
        items, page = [], None
        for _ in range(50):
            params={"pageSize":"100"}
            if page: params["pageToken"]=page
            url=f"https://admob.googleapis.com/v1/{acct}/{resource}?"+urllib.parse.urlencode(params)
            st,payload=http("GET",url,headers=auth)
            if st!=200:
                print(resource.upper(),st,json.dumps(payload)[:400]); return None
            items.extend(payload.get(key,[]))
            page=payload.get("nextPageToken")
            if not page: break
        return items

    apps=list_all("apps","apps")
    if apps is None: return 1
    print("APPS_COUNT_BEFORE", len(apps))
    mine={}
    for platform in PLATFORMS:
        found=[a for a in apps if a.get("platform")==platform and
               ((a.get("manualAppInfo") or {}).get("displayName")==DISPLAY_NAME or a.get("displayName")==DISPLAY_NAME)]
        if found:
            mine[platform]=found[0]
            print("APP_EXISTS",platform,found[0].get("appId"))
        else:
            st,payload=http("POST",f"https://admob.googleapis.com/v1beta/{acct}/apps",
                data={"platform":platform,"manualAppInfo":{"displayName":DISPLAY_NAME}},headers=auth)
            print("APP_CREATE",platform,st,json.dumps(payload)[:400])
            if st not in (200,201):
                print("RESULT app_create_failed",platform); return 1
            mine[platform]=payload
            print("APP_CREATED",platform,payload.get("appId"))

    units=list_all("adUnits","adUnits")
    if units is None: return 1
    print("ADUNITS_COUNT_BEFORE", len(units))
    for platform in PLATFORMS:
        app_id=mine[platform].get("appId")
        own=[u for u in units if u.get("appId")==app_id]
        have={u.get("adFormat") for u in own}
        for fmt,name in UNITS:
            if fmt in have:
                u=[x for x in own if x.get("adFormat")==fmt][0]
                print("UNIT_EXISTS",platform,fmt,u.get("adUnitId"))
            else:
                st,payload=http("POST",f"https://admob.googleapis.com/v1beta/{acct}/adUnits",
                    data={"appId":app_id,"displayName":name,"adFormat":fmt,
                          "adTypes":["RICH_MEDIA","VIDEO"]},headers=auth)
                print("UNIT_CREATE",platform,fmt,st,json.dumps(payload)[:400])
                if st not in (200,201):
                    print("RESULT unit_create_failed",platform,fmt); return 1
                print("UNIT_CREATED",platform,fmt,payload.get("adUnitId"))

    # Independent re-read verification.
    apps2=list_all("apps","apps"); units2=list_all("adUnits","adUnits")
    if apps2 is None or units2 is None: return 1
    print("APPS_COUNT_AFTER",len(apps2),"ADUNITS_COUNT_AFTER",len(units2))
    ok=True
    for platform in PLATFORMS:
        found=[a for a in apps2 if a.get("platform")==platform and
               ((a.get("manualAppInfo") or {}).get("displayName")==DISPLAY_NAME or a.get("displayName")==DISPLAY_NAME)]
        print("VERIFY_APP",platform,len(found),found[0].get("appId") if found else "-")
        if len(found)!=1: ok=False; continue
        own=[u for u in units2 if u.get("appId")==found[0].get("appId")]
        for fmt,name in UNITS:
            u=[x for x in own if x.get("adFormat")==fmt]
            print("VERIFY_UNIT",platform,fmt,len(u),u[0].get("adUnitId") if u else "-",
                  repr(u[0].get("displayName")) if u else "")
            if len(u)!=1: ok=False
        print("VERIFY_UNITS_COUNT",platform,len(own))
    print("RESULT","ok" if ok else "verify_failed")
    return 0 if ok else 1

if __name__=="__main__":
    sys.exit(main())
