
# Create (idempotently) AdMob apps + usual ad units via official AdMob MCP
# read-write endpoint, then verify by re-listing. Secrets from env, never printed.
import json, os, sys, urllib.error, urllib.parse, urllib.request

DISPLAY_NAME="home.cleaning.rotation"
PARENT="accounts/pub-1953373847953177"
PLATFORMS=["ANDROID","IOS"]
UNITS=[("BANNER","Banner"),("INTERSTITIAL","Interstitial"),("REWARDED","Rewarded"),
       ("NATIVE","Native advanced"),("APP_OPEN","App open")]

def http(method,url,data=None,headers=None,form=False):
    body=None
    if data is not None:
        body=urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    req=urllib.request.Request(url,data=body,method=method,headers=headers or {})
    try:
        with urllib.request.urlopen(req,timeout=60) as resp:
            return resp.status, resp.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")

def main():
    missing=[n for n in ("ADMOB_CLIENT_ID","ADMOB_CLIENT_SECRET","ADMOB_REFRESH_TOKEN") if not os.environ.get(n,"").strip()]
    if missing:
        print("RESULT missing_secrets",",".join(missing)); return 1
    st,raw=http("POST","https://oauth2.googleapis.com/token",data={
        "client_id":os.environ["ADMOB_CLIENT_ID"].strip(),
        "client_secret":os.environ["ADMOB_CLIENT_SECRET"].strip(),
        "refresh_token":os.environ["ADMOB_REFRESH_TOKEN"].strip(),
        "grant_type":"refresh_token"},form=True)
    print("TOKEN_EXCHANGE",st)
    if st!=200:
        print("RESULT token_exchange_failed"); return 1
    token=json.loads(raw)["access_token"]
    headers={"Authorization":f"Bearer {token}","Content-Type":"application/json",
             "Accept":"application/json, text/event-stream"}
    counter=[0]
    def rpc(method,params=None):
        counter[0]+=1
        st,raw=http("POST","https://admob.googleapis.com/mcp/all",
            data={"jsonrpc":"2.0","id":counter[0],"method":method,"params":params or {}},
            headers=headers)
        print("RPC",method,st)
        try:
            return st,json.loads(raw)
        except json.JSONDecodeError:
            print("RPC_RAW",raw[:500]); return st,{}
    def call(name,args):
        st,res=rpc("tools/call",{"name":name,"arguments":args})
        result=res.get("result",{})
        # MCP tools return structuredContent and/or text content.
        data=result.get("structuredContent")
        if data is None:
            for item in result.get("content",[]) or []:
                if item.get("type")=="text":
                    try:
                        data=json.loads(item.get("text",""))
                    except json.JSONDecodeError:
                        data={"text":item.get("text","")[:500]}
                    break
        if res.get("error") or result.get("isError"):
            print("TOOL_ERROR",name,json.dumps(res)[:800])
        return st,(data or {}),bool(res.get("error") or result.get("isError"))

    rpc("initialize",{"protocolVersion":"2025-03-26","capabilities":{},
        "clientInfo":{"name":"roidnet-admob","version":"1.0"}})

    def list_apps():
        st,data,err=call("list_apps",{"parent":PARENT,"pageSize":1000})
        return None if err else data.get("apps",[])
    def list_units():
        st,data,err=call("list_ad_units",{"parent":PARENT,"pageSize":1000})
        return None if err else data.get("adUnits",[])

    apps=list_apps()
    if apps is None:
        print("RESULT list_apps_failed"); return 1
    print("APPS_COUNT_BEFORE",len(apps))
    def find_app(apps,platform):
        found=[a for a in apps if a.get("platform")==platform and
               ((a.get("manualAppInfo") or {}).get("displayName")==DISPLAY_NAME
                or a.get("displayName")==DISPLAY_NAME)]
        return found
    mine={}
    for platform in PLATFORMS:
        found=find_app(apps,platform)
        if found:
            mine[platform]=found[0]
            print("APP_EXISTS",platform,found[0].get("appId"))
        else:
            st,data,err=call("create_app",{"parent":PARENT,"platform":platform,
                                           "displayName":DISPLAY_NAME})
            print("APP_CREATE",platform,st,json.dumps(data)[:400])
            if err or not data.get("appId"):
                print("RESULT app_create_failed",platform); return 1
            mine[platform]=data
            print("APP_CREATED",platform,data.get("appId"))

    units=list_units()
    if units is None:
        print("RESULT list_units_failed"); return 1
    print("ADUNITS_COUNT_BEFORE",len(units))
    for platform in PLATFORMS:
        app_id=mine[platform].get("appId")
        own=[u for u in units if u.get("appId")==app_id]
        have={u.get("adFormat") or u.get("format") for u in own}
        for fmt,name in UNITS:
            if fmt in have:
                u=[x for x in own if (x.get("adFormat") or x.get("format"))==fmt][0]
                print("UNIT_EXISTS",platform,fmt,u.get("adUnitId"))
            else:
                st,data,err=call("create_ad_unit",{"parent":PARENT,"appId":app_id,
                    "format":fmt,"displayName":name,"adTypes":["RICH_MEDIA","VIDEO"]})
                print("UNIT_CREATE",platform,fmt,st,json.dumps(data)[:400])
                if err or not data.get("adUnitId"):
                    print("RESULT unit_create_failed",platform,fmt); return 1
                print("UNIT_CREATED",platform,fmt,data.get("adUnitId"))

    apps2=list_apps(); units2=list_units()
    if apps2 is None or units2 is None:
        print("RESULT verify_list_failed"); return 1
    print("APPS_COUNT_AFTER",len(apps2),"ADUNITS_COUNT_AFTER",len(units2))
    ok=True
    for platform in PLATFORMS:
        found=find_app(apps2,platform)
        print("VERIFY_APP",platform,len(found),found[0].get("appId") if found else "-")
        if len(found)!=1:
            ok=False; continue
        own=[u for u in units2 if u.get("appId")==found[0].get("appId")]
        for fmt,name in UNITS:
            u=[x for x in own if (x.get("adFormat") or x.get("format"))==fmt]
            print("VERIFY_UNIT",platform,fmt,len(u),u[0].get("adUnitId") if u else "-",
                  repr(u[0].get("displayName")) if u else "")
            if len(u)!=1: ok=False
        print("VERIFY_UNITS_COUNT",platform,len(own))
    print("RESULT","ok" if ok else "verify_failed")
    return 0 if ok else 1

if __name__=="__main__":
    sys.exit(main())
