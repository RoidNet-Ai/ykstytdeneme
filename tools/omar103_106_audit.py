#!/usr/bin/env python3
"""omar2-audit #103-106 read-only live audit. Guarded to 4 worked pkgs."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import regional_prices_standard as R
http=R.http; PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
A="https://api.appstoreconnect.apple.com/v1"
ptok=R.play_token(); assert ptok
PKGS=["com.roidnet.realestateprep","com.roidnet.asvabprep","com.roidnet.securityplusprep","com.roidnet.ekpssprep"]
def open_edit(pkg):
    for a in range(6):
        st,edit=http("POST",f"{PB}/{pkg}/edits",ptok,{})
        if st==200: return edit["id"]
        print("EDIT_RETRY",pkg,st,flush=True); time.sleep(10)
    raise AssertionError(edit)
for pkg in PKGS:
    print("===PKG",pkg,flush=True)
    st,subs=http("GET",f"{PB}/{pkg}/subscriptions?pageSize=50",ptok)
    print("SUBS",pkg,st,flush=True)
    for s in (subs.get("subscriptions") or []) if isinstance(subs,dict) else []:
        states=[bp.get("state") for bp in s.get("basePlans") or []]
        print("PRODUCT_SUB",pkg,s["productId"],states,json.dumps(s.get("listings") or [],ensure_ascii=False),flush=True)
    st,otps=http("GET",f"{PB}/{pkg}/oneTimeProducts?pageSize=50",ptok)
    print("OTPS",pkg,st,flush=True)
    for p in (otps.get("oneTimeProducts") or []) if isinstance(otps,dict) else []:
        print("PRODUCT_OTP",pkg,p["productId"],json.dumps(p.get("listings") or [],ensure_ascii=False),flush=True)
    eid=open_edit(pkg)
    st,det=http("GET",f"{PB}/{pkg}/edits/{eid}/details",ptok)
    print("DETAILS",pkg,det.get("contactEmail"),det.get("contactWebsite"),det.get("contactPhone"),det.get("defaultLanguage"),flush=True)
    st,tr=http("GET",f"{PB}/{pkg}/edits/{eid}/tracks",ptok)
    for t in tr.get("tracks") or []:
        if t.get("track")=="production":
            print("TRACK",pkg,[(r.get("status"),r.get("name"),r.get("versionCodes")) for r in t.get("releases") or []],flush=True)
    st,lst=http("GET",f"{PB}/{pkg}/edits/{eid}/listings",ptok); assert st==200,lst
    for it in lst["listings"]:
        full=it.get("fullDescription") or ""; short=it.get("shortDescription") or ""
        print("LISTING",pkg,it["language"],repr(it.get("title")),"shortlen",len(short),repr(short),"fulllen",len(full),
              "sub",full.lower().count("subscription"),"renew",full.lower().count("renew"),"cancel",full.lower().count("cancel"),
              "اشتراك",full.count("اشتراك"),"تجديد",full.count("تجديد"),"suscri",full.lower().count("suscripci"),
              "gov",full.lower().count("government entity"),"officialsrc",full.lower().count("official source"),flush=True)
        # print disclosure-ish lines and gov lines
        for line in full.splitlines():
            low=line.lower()
            if any(k in low for k in ["subscription","renew","cancel","official source","government entity","osym","pro (","pro unlock","pro is","pro "]) or any(k in line for k in ["اشتراك","تجدد","تجديد","المصدر الرسمي","جهة حكومية","suscripci","renuev","cancel","fuente oficial","entidad gubernamental","abonelik","yenilen","iptal","resmî kaynak","resmi kaynak","devlet"]):
                print("LINE",pkg,it["language"],repr(line[:500]),flush=True)
    http("DELETE",f"{PB}/{pkg}/edits/{eid}",ptok)
# Apple
atok=R.fresh_tok()
for pkg in PKGS:
    st,d=http("GET",f"{A}/apps?filter[bundleId]={pkg}&limit=5",atok)
    print("APPLE_APP",pkg,st,len(d.get("data") or []) if isinstance(d,dict) else d,flush=True)
    if not d.get("data"): continue
    aid=d["data"][0]["id"]; print("APPLE_ID",pkg,aid,flush=True)
    st,vers=http("GET",f"{A}/apps/{aid}/appStoreVersions?limit=10",atok)
    for v in vers.get("data") or []:
        at=v.get("attributes") or {}
        print("APPLE_VERSION",pkg,at.get("versionString"),at.get("appStoreState"),at.get("releaseType"),v["id"],flush=True)
        st,locs=http("GET",f"{A}/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20",atok)
        for loc in locs.get("data") or []:
            la=loc.get("attributes") or {}; full=la.get("description") or ""
            print("APPLE_LISTING",pkg,at.get("versionString"),at.get("appStoreState"),la.get("locale"),"len",len(full),
                  "sub",full.lower().count("subscription"),"renew",full.lower().count("renew"),"cancel",full.lower().count("cancel"),
                  "اشتراك",full.count("اشتراك"),"suscri",full.lower().count("suscripci"),"govEN",full.count("does not represent a government entity"),flush=True)
            for line in full.splitlines():
                low=line.lower()
                if any(k in low for k in ["subscription","renew","cancel","official source","government entity"]) or any(k in line for k in ["اشتراك","تجدد","suscripci","renuev"]):
                    print("APPLE_LINE",pkg,la.get("locale"),repr(line[:500]),flush=True)
print("AUDIT_OK",flush=True)
