import os,json,time,urllib.request,urllib.error,urllib.parse
PKG="com.roidnet.currency.syria.usd"; BUNDLE=PKG
def http(method,url,headers=None,body=None):
    data=json.dumps(body).encode() if body is not None else None
    r=urllib.request.Request(url,data=data,method=method,headers={**(headers or {}),"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r,timeout=90) as x:
            raw=x.read(); return x.status,(json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw=e.read().decode('utf-8','replace')
        try:return e.code,json.loads(raw)
        except:return e.code,{"raw":raw[:600]}
# ---- Play ----
print("===PLAY===")
try:
    from google.oauth2 import service_account
    import google.auth.transport.requests as gtr
    sa=json.loads(os.environ["PLAY_SA_JSON"])
    creds=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(gtr.Request()); H={"Authorization":"Bearer "+creds.token}
    B=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    s,d=http("POST",B+"/edits",H,{}); print("edit insert",s)
    eid=d.get("id")
    if eid:
        for name,path in [("tracks","tracks"),("listings","listings"),("details","details"),("inappproducts","inappproducts")]:
            s,d=http("GET",f"{B}/edits/{eid}/{path}",H); print(name,s,json.dumps(d)[:3500])
        s,d=http("GET",f"{B}/subscriptions?pageSize=50",H); print("subscriptions",s,json.dumps(d)[:5000])
        s,d=http("DELETE",f"{B}/edits/{eid}",H); print("edit delete",s)
except Exception as e: print("PLAY_ERROR",repr(e)[:500])
# ---- ASC ----
print("===APPLE===")
try:
    import jwt,base64
    key=os.environ["ASC_KEY_P8"].strip()
    if "BEGIN" not in key: key=base64.b64decode(key).decode()
    tok=jwt.encode({"iss":"b2ce6a35-e81a-49bf-8d70-71266b8ae739","iat":int(time.time()),"exp":int(time.time())+900,"aud":"appstoreconnect-v1"},key,algorithm="ES256",headers={"kid":"XNCL6YSP92","typ":"JWT"})
    H={"Authorization":"Bearer "+tok}; A="https://api.appstoreconnect.apple.com/v1"
    s,d=http("GET",f"{A}/apps?filter[bundleId]={BUNDLE}&limit=5",H); print("apps",s,json.dumps(d)[:2000])
    app=(d.get("data") or [{}])[0]; aid=app.get("id"); print("APP_ID",aid,app.get("attributes"))
    if aid:
        for name,path in [("versions",f"/apps/{aid}/appStoreVersions?limit=10"),("builds",f"/builds?filter[app]={aid}&limit=10&sort=-uploadedDate"),("iap",f"/apps/{aid}/inAppPurchasesV2?limit=50"),("subs",f"/apps/{aid}/subscriptionGroups?limit=10"),("availability",f"/apps/{aid}/appAvailabilityV2"),("infos",f"/apps/{aid}/appInfos?limit=5")]:
            s,d=http("GET",A+path,H); print(name,s,json.dumps(d)[:4500])
            if name=="versions":
                for v in d.get("data",[])[:3]:
                    vid=v["id"]; print("VERSION",vid,v["attributes"])
                    for n2,p2 in [("locs",f"/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=20"),("build",f"/appStoreVersions/{vid}/build"),("reviewDetail",f"/appStoreVersions/{vid}/appStoreReviewDetail"),("phased",f"/appStoreVersions/{vid}/appStoreVersionPhasedRelease")]:
                        s2,d2=http("GET",A+p2,H); print(" ",n2,s2,json.dumps(d2)[:3000])
            if name=="subs":
                for g in d.get("data",[]):
                    s2,d2=http("GET",f"{A}/subscriptionGroups/{g['id']}/subscriptions?limit=50",H); print(" group subs",s2,json.dumps(d2)[:4500])
                    for sub in d2.get("data",[]):
                        s3,d3=http("GET",f"{A}/subscriptions/{sub['id']}/prices?limit=20&include=subscriptionPricePoint",H); print("  sub prices",sub["attributes"].get("productId"),s3,json.dumps(d3)[:2500])
except Exception as e: print("APPLE_ERROR",repr(e)[:500])
# ---- RevenueCat ----
print("===REVENUECAT===")
try:
    rc=os.environ.get("RC_KEY","").strip(); print("rc key present",bool(rc))
    if rc:
        H={"Authorization":"Bearer "+rc}; API="https://api.revenuecat.com/v2"
        projects=[]; url="/projects?limit=100"
        while url:
            s,d=http("GET",API+url,H); print("projects page",s)
            if s>=300: print(json.dumps(d)[:600]); break
            projects+=d.get("items",[]); url=d.get("next_page")
            if url and url.startswith("http"): url=url.replace(API,"")
        print("PROJECTS",len(projects),[p.get("name") for p in projects if "curr" in (p.get("name") or "").lower() or "syria" in (p.get("name") or "").lower()])
        found=0
        for p in projects:
            s,d=http("GET",f"{API}/projects/{p['id']}/apps?limit=20",H)
            for a in d.get("items",[]):
                if PKG in json.dumps(a):
                    found+=1; print("RC_APP",p["id"],p.get("name"),json.dumps(a)[:1200])
                    for res in ("products","entitlements","offerings"):
                        s2,d2=http("GET",f"{API}/projects/{p['id']}/{res}?limit=100",H); print(" RC",res,s2,json.dumps(d2)[:3500])
        print("RC_FOUND",found)
except Exception as e: print("RC_ERROR",repr(e)[:500])
print("INSPECT_DONE")
