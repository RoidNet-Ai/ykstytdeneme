#!/usr/bin/env python3
"""Upload+place Apple header/search creative assets. Env: BUNDLE_ID (must be
com.roidnet.*), ASC_KEY_P8/ID/ISSUER, ASSET_MAP JSON {locale:{header:path,search:path}}.
--probe read-only; --force replaces existing placements. Read-back at end."""
import argparse, json, os, sys, time
import jwt, requests
API="https://api.appstoreconnect.apple.com"
EDITABLE={"PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","METADATA_REJECTED","INVALID_BINARY"}
class C:
    def __init__(s):
        s.key=os.environ["ASC_KEY_P8"]; s.kid=os.environ["ASC_KEY_ID"]; s.iss=os.environ["ASC_ISSUER_ID"]
    def tok(s):
        now=int(time.time())
        if getattr(s,"_t",None) and now<s._exp-60: return s._t
        s._exp=now+780
        s._t=jwt.encode({"iss":s.iss,"iat":now,"exp":s._exp,"aud":"appstoreconnect-v1"},s.key,algorithm="ES256",headers={"kid":s.kid,"typ":"JWT"})
        return s._t
    def call(s,m,path,body=None,ok=(200,201,204),**p):
        h={"Authorization":"Bearer "+s.tok()}
        if body is not None: h["Content-Type"]="application/json"
        r=requests.request(m,API+path,headers=h,params=p,data=None if body is None else json.dumps(body),timeout=120)
        if r.status_code not in ok: raise RuntimeError(f"{m} {path} -> {r.status_code} {r.text[:600]}")
        return r.json() if r.content else {}
    def all(s,path,**p):
        out,url,first=[],path,True
        while url:
            if first: b=s.call("GET",url,**p); first=False
            else: b=requests.get(url,headers={"Authorization":"Bearer "+s.tok()},timeout=120).json()
            out+=b.get("data",[]); url=(b.get("links") or {}).get("next")
        return out
def say(k,m): print(f"{k:9} {m}",flush=True)
def placements(c,loc):
    try: return c.all(f"/v1/appStoreVersionLocalizations/{loc}/placements",limit=50)
    except RuntimeError as e: say("probe",f"placements read failed {e}"); return []
def upload(c,lib,path):
    data=open(path,"rb").read()
    body={"data":{"type":"appAssetLibraryImages","attributes":{"fileName":path.replace("/","_"),"fileSize":len(data),"category":"CREATIVE_ASSETS"},"relationships":{"assetLibrary":{"data":{"type":"appAssetLibraries","id":lib}}}}}
    created=c.call("POST","/v1/appAssetLibraryImages",body)["data"]; iid=created["id"]
    for op in created["attributes"].get("uploadOperations") or []:
        off,ln=op["offset"],op["length"]
        h={x["name"]:x["value"] for x in op.get("requestHeaders") or []}
        r=requests.request(op["method"],op["url"],data=data[off:off+ln],headers=h,timeout=300)
        if r.status_code>=300: raise RuntimeError(f"upload part {r.status_code} {r.text[:300]}")
    c.call("PATCH",f"/v1/appAssetLibraryImages/{iid}",{"data":{"type":"appAssetLibraryImages","id":iid,"attributes":{"uploaded":True}}})
    state=None
    for _ in range(30):
        got=c.call("GET",f"/v1/appAssetLibraryImages/{iid}")["data"]; state=got["attributes"].get("state")
        say("image",f"{os.path.basename(path)} {iid} state={state}")
        if state in ("PREPARE_FOR_SUBMISSION","APPROVED","READY_FOR_REVIEW","WAITING_FOR_REVIEW","IN_REVIEW"): return iid,state
        if state in ("UPLOAD_FAILED","REJECTED","INVALID"): raise RuntimeError(f"image state {state}")
        time.sleep(10)
    return iid,state
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--probe",action="store_true"); ap.add_argument("--force",action="store_true"); a=ap.parse_args()
    bundle=os.environ["BUNDLE_ID"]
    assert bundle.startswith("com.roidnet."), f"not our app: {bundle}"
    amap=json.loads(os.environ["ASSET_MAP"]); c=C()
    apps=c.all("/v1/apps",**{"filter[bundleId]":bundle,"limit":5})
    assert len(apps)==1, f"apps found {len(apps)}"
    app=apps[0]["id"]; say("app",f"{bundle} {app} name={apps[0]['attributes'].get('name')}")
    versions=c.all(f"/v1/apps/{app}/appStoreVersions",**{"filter[platform]":"IOS","limit":50})
    for v in versions: say("version",f"{v['attributes']['versionString']} {v['attributes'].get('appStoreState')} {v['id']}")
    ed=[v for v in versions if v["attributes"].get("appStoreState") in EDITABLE]
    v=ed[0] if ed else versions[0]
    say("selected",f"{v['attributes']['versionString']} {v['attributes'].get('appStoreState')}")
    locs={l["attributes"]["locale"]:l["id"] for l in c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations",limit=50)}
    say("locales",", ".join(sorted(locs)))
    lib=c.call("GET",f"/v1/apps/{app}/assetLibrary")["data"]["id"]; say("library",lib)
    if a.probe:
        for locale,loc in sorted(locs.items()):
            ps=placements(c,loc)
            say("placed",f"{locale}: "+(", ".join(p['attributes'].get('placementType','?')+'='+p['id'] for p in ps) or "none"))
        return 0
    slots={"PRODUCT_PAGE_HEADER_ASSET":"header","APP_STORE_SEARCH_RESULTS_ASSET":"search"}
    failures=0
    for locale,files in sorted(amap.items()):
        if locale not in locs: say("skip",f"{locale} no localization"); failures+=1; continue
        existing={p["attributes"].get("placementType"):p for p in placements(c,locs[locale])}
        for ptype,key in slots.items():
            path=files[key]
            if ptype in existing and not a.force:
                say("exists",f"{locale} {ptype} {existing[ptype]['id']}"); continue
            if not os.path.exists(path): say("missing",path); failures+=1; continue
            iid,state=upload(c,lib,path)
            if ptype in existing and a.force:
                try:
                    c.call("DELETE",f"/v1/appAssetLibraryPlacements/{existing[ptype]['id']}")
                    say("deleted",f"{locale} {ptype} old {existing[ptype]['id']}")
                except RuntimeError as e:
                    say("blocked",f"{locale} {ptype} delete {e}"); failures+=1; continue
            try:
                body={"data":{"type":"appAssetLibraryPlacements","attributes":{"placementType":ptype},"relationships":{"appStoreVersionLocalization":{"data":{"type":"appStoreVersionLocalizations","id":locs[locale]}},"image":{"data":{"type":"appAssetLibraryImages","id":iid}}}}}
                pid=c.call("POST","/v1/appAssetLibraryPlacements",body)["data"]["id"]
                say("placed",f"{locale} {ptype} image={iid} state={state} placement={pid}")
            except RuntimeError as e:
                say("blocked",f"{locale} {ptype} image={iid} state={state} {e}"); failures+=1
    say("verify","re-reading placements")
    for locale,loc in sorted(locs.items()):
        types=sorted(p["attributes"].get("placementType") for p in placements(c,loc))
        say("verify",f"{locale}: {', '.join(types) or 'none'}")
    say("result",f"failures={failures}")
    return 1 if failures else 0
if __name__=="__main__": sys.exit(main())
