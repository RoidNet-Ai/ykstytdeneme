#!/usr/bin/env python3
"""Read-only probe v2: Play products + ASC IAP price + RC package products."""
import os, json, time
import requests
PKG="com.roidnet.bedtimestories"
def play():
    print("=== PLAY v2 ===")
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request as GReq
    creds=service_account.Credentials.from_service_account_info(json.loads(os.environ["PLAY_SA_JSON"]),
        scopes=["https://www.googleapis.com/auth/androidpublisher"])
    creds.refresh(GReq()); h={"Authorization":f"Bearer {creds.token}"}
    base=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    r=requests.post(f"{base}/edits",headers=h,json={},timeout=60); print("edits.insert",r.status_code)
    edit=r.json()["id"]
    try:
        for path in ["/bundles","/apks","/tracks/internal"]:
            rr=requests.get(f"{base}/edits/{edit}{path}",headers=h,timeout=60)
            print("PLAY GET",path,rr.status_code,rr.text[:900])
    finally:
        print("edits.delete",requests.delete(f"{base}/edits/{edit}",headers=h,timeout=60).status_code)
    for path in ["/subscriptions","/inappproducts","/monetization/onetimeproducts","/monetization/subscriptions"]:
        rr=requests.get(base+path,headers=h,timeout=60)
        print("PLAY GET",path,rr.status_code,rr.text[:2500])
def apple():
    print("=== APPLE v2 ===")
    key=os.environ["ASC_KEY_P8"]
    if "BEGIN" not in key: key="-----BEGIN PRIVATE KEY-----\n"+key.strip()+"\n-----END PRIVATE KEY-----\n"
    import jwt; now=int(time.time())
    tok=jwt.encode({"iss":os.environ["ASC_ISSUER_ID"],"iat":now,"exp":now+900,"aud":"appstoreconnect-v1"},
        key,algorithm="ES256",headers={"kid":os.environ["ASC_KEY_ID"],"typ":"JWT"})
    h={"Authorization":f"Bearer {tok}"}; ASC="https://api.appstoreconnect.apple.com"
    def g(path,**p):
        rr=requests.get(ASC+path,headers=h,params=p,timeout=60)
        print("ASC GET",path,rr.status_code)
        if rr.status_code>=400: print(rr.text[:300]); return {}
        return rr.json()
    aid="6847137332"; iap="6847144169"
    b=g("/v1/builds",**{"filter[app]":aid,"limit":10}); print("ASC builds count",len(b.get("data",[])))
    mp=g(f"/v1/inAppPurchasePriceSchedules/{iap}/manualPrices",limit=50,
         include="inAppPurchasePricePoint,territory")
    print("ASC manualPrices",json.dumps(mp)[:2500])
    bt=g(f"/v1/inAppPurchasePriceSchedules/{iap}/baseTerritory")
    print("ASC baseTerritory",json.dumps(bt)[:400])
    loc=g(f"/v2/inAppPurchases/{iap}/inAppPurchaseLocalizations",limit=20)
    for l in loc.get("data",[]): print("ASC iapLoc",json.dumps(l.get("attributes",{}))[:300])
    # creative assets / header search placements probe
    for path in [f"/v1/apps/{aid}/appCustomProductPages", f"/v1/apps/{aid}/appStoreVersionExperimentsV2"]:
        d=g(path,limit=10); print(path,"count",len(d.get("data",[])))
def rc():
    print("=== RC v2 ===")
    h={"Authorization":f"Bearer {os.environ['REVENUECAT_DEV_KEY']}"}
    base="https://api.revenuecat.com/v2/projects/proj887309d9"
    def g(path):
        rr=requests.get(base+path,headers=h,timeout=60); print("RC GET",path,rr.status_code)
        if rr.status_code>=400: print(rr.text[:300]); return {}
        return rr.json()
    for oid in ["ofrng1ad60e619f","ofrng1f2d754cc6"]:
        pkgs=g(f"/offerings/{oid}/packages?limit=50").get("items",[])
        print("RC offering",oid,"packages",len(pkgs))
        for pk in pkgs:
            pp=g(f"/offerings/{oid}/packages/{pk['id']}/products?limit=50")
            print("RC package products",pk.get("lookup_key"),json.dumps(pp.get("items",[]))[:900])
for fn in (play,apple,rc):
    try: fn()
    except Exception as e: print(fn.__name__,"EXCEPTION",type(e).__name__,str(e)[:300])
print("PROBE2_DONE")
