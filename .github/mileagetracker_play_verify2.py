#!/usr/bin/env python3
# mileagetracker deep read-only verify: Play state/images/products, ASC IAP
# state+price schedule, RevenueCat products/entitlement/offering linkage.
# MODE=rc_cleanup additionally deletes RC products that are on the Android
# app with an Apple-style store id and linked to neither entitlement nor
# offering. No secrets printed.
import os, json, time, urllib.request, urllib.error
MODE=os.environ.get("MODE","audit"); PKG="com.roidnet.mileagetracker"
LOCALES=["en-US","ar","tr-TR","de-DE"]
IMG=["icon","featureGraphic","phoneScreenshots","sevenInchScreenshots","tenInchScreenshots"]
def log(*a): print(*a,flush=True)
def http(m,url,H=None,data=None):
    h=dict(H or {}); body=None
    if data is not None: body=json.dumps(data).encode(); h.setdefault("Content-Type","application/json")
    r=urllib.request.Request(url,data=body,method=m,headers=h)
    try:
        with urllib.request.urlopen(r,timeout=120) as x:
            t=x.read().decode("utf-8","replace"); return x.status,(json.loads(t) if t.strip() else {})
    except urllib.error.HTTPError as e:
        t=e.read().decode("utf-8","replace")
        try: return e.code,json.loads(t)
        except Exception: return e.code,{"raw":t[:600]}
def play():
    from google.oauth2 import service_account
    import google.auth.transport.requests as gr
    info=json.loads(os.environ["PLAY_SA_JSON"])
    c=service_account.Credentials.from_service_account_info(info,scopes=["https://www.googleapis.com/auth/androidpublisher"])
    c.refresh(gr.Request()); H={"Authorization":"Bearer "+c.token}
    base=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
    s,d=http("POST",base+"/edits",H,{}); log("EDIT_INSERT",s)
    eid=d["id"]
    s,d=http("GET",f"{base}/edits/{eid}/details",H); log("DETAILS",s,json.dumps(d,ensure_ascii=False))
    s,d=http("GET",f"{base}/edits/{eid}/listings",H)
    for l in d.get("listings",[]):
        full=l.get("fullDescription") or ""
        log("LISTING",l.get("language"),repr(l.get("title")),len(l.get("shortDescription") or ""),len(full),
            "footer",("app-terms" in full and "app-privacy" in full and "info@roidnet.com" in full))
    s,d=http("GET",f"{base}/edits/{eid}/tracks",H); log("TRACKS",s,json.dumps(d,ensure_ascii=False)[:3000])
    s,d=http("GET",f"{base}/edits/{eid}/bundles",H); log("BUNDLES",s,[b.get("versionCode") for b in d.get("bundles",[])])
    for loc in LOCALES:
        counts={}
        for t in IMG:
            s,d=http("GET",f"{base}/edits/{eid}/listings/{loc}/{t}",H)
            counts[t]=len(d.get("images",[])) if s==200 else f"err{s}"
        log("IMAGES",loc,json.dumps(counts))
    http("DELETE",f"{base}/edits/{eid}",H); log("EDIT_DELETED")
    s,d=http("GET",base+"/oneTimeProducts?pageSize=100",H); log("PLAY_PRODUCTS_STATUS",s)
    for p in d.get("oneTimeProducts",[]):
        for o in p.get("purchaseOptions",[]):
            regs=o.get("regionalPricingAndAvailabilityConfigs",[])
            us=[r for r in regs if r.get("regionCode")=="US"]
            log("PLAY_PRODUCT",p.get("productId"),o.get("purchaseOptionId"),o.get("state"),"regions",len(regs),
                "US",json.dumps(us[0]["price"]) if us else None,
                "listings",[l.get("languageCode") for l in p.get("listings",[])])
def asc():
    import jwt
    now=int(time.time())
    tok=jwt.encode({"iss":"b2ce6a35-e81a-49bf-8d70-71266b8ae739","iat":now,"exp":now+1200,"aud":"appstoreconnect-v1"},
                   os.environ["ASC_KEY_P8"],algorithm="ES256",headers={"kid":"XNCL6YSP92","typ":"JWT"})
    H={"Authorization":"Bearer "+tok}; B="https://api.appstoreconnect.apple.com"
    s,d=http("GET",B+f"/v1/apps?filter[bundleId]={PKG}&limit=10",H)
    if s!=200 or not d.get("data"): log("ASC_APP_FAIL",s,json.dumps(d)[:400]); return
    aid=d["data"][0]["id"]; log("ASC_APP",aid,d["data"][0]["attributes"].get("name"))
    s,d=http("GET",B+f"/v1/apps/{aid}/inAppPurchasesV2?limit=50",H)
    for x in d.get("data",[]):
        a=x["attributes"]; log("ASC_IAP",a.get("productId"),a.get("state"),a.get("name"),"id",x["id"])
        s2,d2=http("GET",B+f"/v2/inAppPurchases/{x['id']}/iapPriceSchedule?include=manualPrices,automaticPrices,baseTerritory",H)
        sch=(d2.get("data") or {}).get("id")
        rel=((d2.get("data") or {}).get("relationships") or {})
        log("ASC_IAP_PRICE_SCHEDULE",a.get("productId"),s2,"schedule",sch,
            "manual_total",(((rel.get("manualPrices") or {}).get("meta") or {}).get("paging") or {}).get("total"),
            "automatic_total",(((rel.get("automaticPrices") or {}).get("meta") or {}).get("paging") or {}).get("total"))
        if sch:
            s3,d3=http("GET",B+f"/v1/inAppPurchasePriceSchedules/{sch}/manualPrices?include=inAppPurchasePricePoint,territory&limit=10",H)
            inc={(i["type"],i["id"]):i.get("attributes",{}) for i in d3.get("included",[])}
            for mp in d3.get("data",[]):
                pp=((mp.get("relationships") or {}).get("inAppPurchasePricePoint") or {}).get("data") or {}
                log("ASC_IAP_MANUAL_PRICE",a.get("productId"),s3,inc.get((pp.get("type"),pp.get("id"))))
    s,d=http("GET",B+f"/v1/apps/{aid}/appStoreVersions?limit=10",H)
    for x in d.get("data",[]):
        a=x["attributes"]; log("ASC_VERSION",a.get("versionString"),a.get("appStoreState"),a.get("releaseType"))
def rc():
    H={"Authorization":"Bearer "+os.environ.get("REVENUECAT_DEV_KEY",""),"Content-Type":"application/json"}
    B="https://api.revenuecat.com/v2"; pid="projc5b595e9"
    s,d=http("GET",B+f"/projects/{pid}/products?limit=100",H); log("RC_PRODUCTS_STATUS",s)
    prods=d.get("items",[])
    for p in prods:
        app=p.get("app") or {}
        log("RC_PRODUCT",p.get("id"),p.get("store_identifier"),p.get("type"),"app_id",p.get("app_id"))
    s,d=http("GET",B+f"/projects/{pid}/apps?limit=50",H)
    for a in d.get("items",[]):
        extra=a.get("app_store") or a.get("play_store") or {}
        log("RC_APP",a.get("id"),a.get("type"),a.get("name"),
            "asc_key",extra.get("app_store_connect_api_key_configured"),
            "sub_key",extra.get("subscription_key_configured"),
            "vendor",extra.get("app_store_connect_vendor_number"),
            "play_sa",extra.get("play_service_account_credentials_configured"),
            "bundle",extra.get("bundle_id"),"package",extra.get("package_name"))
    linked=set()
    s,d=http("GET",B+f"/projects/{pid}/entitlements?limit=50",H)
    for e in d.get("items",[]):
        log("RC_ENTITLEMENT",e.get("id"),e.get("lookup_key"),e.get("state"))
        s2,d2=http("GET",B+f"/projects/{pid}/entitlements/{e['id']}/products?limit=100",H)
        ids=[p.get("id") for p in d2.get("items",[])]
        linked.update(ids)
        log("RC_ENTITLEMENT_PRODUCTS",e.get("lookup_key"),s2,[(p.get("id"),p.get("store_identifier")) for p in d2.get("items",[])])
    s,d=http("GET",B+f"/projects/{pid}/offerings?limit=50",H)
    for o in d.get("items",[]):
        log("RC_OFFERING",o.get("id"),o.get("lookup_key"),o.get("is_current"),o.get("state"))
        s2,d2=http("GET",B+f"/projects/{pid}/offerings/{o['id']}/packages?limit=100",H)
        for pk in d2.get("items",[]):
            pids=[p.get("id") for p in (pk.get("products") or [])] if isinstance(pk.get("products"),list) else []
            # package shape may nest product ids differently; print compact raw
            log("RC_PACKAGE",pk.get("id"),pk.get("lookup_key"),json.dumps(pk)[:700])
            linked.update(pids)
            s3,d3=http("GET",B+f"/projects/{pid}/packages/{pk["id"]}/products?limit=100",H)
            refs=[((p.get("product") or p).get("id"),(p.get("product") or p).get("store_identifier"),(p.get("product") or p).get("app_id")) for p in d3.get("items",[])]
            log("RC_PACKAGE_PRODUCTS",pk.get("lookup_key"),s3,refs,json.dumps(d3)[:300] if s3!=200 else "")
            linked.update(r[0] for r in refs if r[0])
    log("RC_LINKED_PRODUCT_IDS",sorted(linked))
    if MODE=="rc_cleanup":
        for p in prods:
            app=p.get("app") or {}
            if p.get("app_id")=="appcfd6be74b0" and (p.get("store_identifier") or "").startswith("com.roidnet.") and p.get("id") not in linked:
                s,d=http("DELETE",B+f"/projects/{pid}/products/{p['id']}",H)
                log("RC_DELETE_ORPHAN",p.get("id"),p.get("store_identifier"),s,json.dumps(d)[:300])
        s,d=http("GET",B+f"/projects/{pid}/products?limit=100",H)
        log("RC_PRODUCTS_AFTER",s,[(p.get("store_identifier"),p.get("app_id")) for p in d.get("items",[])])
play(); asc(); rc(); log("MILEAGE_VERIFY2_DONE",MODE)
