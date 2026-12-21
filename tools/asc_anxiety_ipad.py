#!/usr/bin/env python3
"""anxietytoolkit iPad frames from verified commit 67e7e41.
Editable version: replace ipad13 sets en-US/ar-SA (01-10) + read back.
In review: upload changed frames to asset library only, never withdraw."""
import argparse, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from asc_creative_generic import C, upload, say
import requests
BUNDLE="com.roidnet.anxietytoolkit"
EDITABLE={"PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","METADATA_REJECTED","INVALID_BINARY"}
CHANGED=[("en-US","01"),("en-US","05"),("en-US","08"),("en-US","09"),
         ("ar-SA","01"),("ar-SA","07"),("ar-SA","08"),("ar-SA","09")]
def path(loc,n): return f"art/fastlane/screenshots/{loc}/ipad13/{n}.png"
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--probe",action="store_true"); a=ap.parse_args()
    c=C()
    apps=c.all("/v1/apps",**{"filter[bundleId]":BUNDLE,"limit":5})
    assert len(apps)==1, len(apps)
    app=apps[0]["id"]; say("app",f"{BUNDLE} {app}")
    versions=c.all(f"/v1/apps/{app}/appStoreVersions",**{"filter[platform]":"IOS","limit":50})
    for v in versions: say("version",f"{v['attributes']['versionString']} {v['attributes'].get('appStoreState')} {v['id']}")
    ed=[v for v in versions if v["attributes"].get("appStoreState") in EDITABLE]
    v=ed[0] if ed else versions[0]
    state=v["attributes"].get("appStoreState"); say("selected",f"{v['attributes']['versionString']} {state}")
    locs={l["attributes"]["locale"]:l["id"] for l in c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations",limit=50)}
    say("locales",", ".join(sorted(locs)))
    lib=c.call("GET",f"/v1/apps/{app}/assetLibrary")["data"]["id"]; say("library",lib)
    for loc in ("en-US","ar-SA"):
        if loc not in locs: continue
        for st in c.all(f"/v1/appStoreVersionLocalizations/{locs[loc]}/appScreenshotSets",limit=50):
            shots=c.all(f"/v1/appScreenshotSets/{st['id']}/appScreenshots",limit=50)
            say("set",f"{loc} {st['attributes'].get('screenshotDisplayType')} count={len(shots)} id={st['id']}")
    if a.probe: return 0
    if state not in EDITABLE:
        say("mode",f"version {state}: library upload only, no withdraw")
        ids=[]
        for loc,n in CHANGED:
            p=path(loc,n); assert os.path.exists(p), p
            iid,stt=upload(c,lib,p); ids.append(iid)
            say("uploaded",f"{loc} ipad13/{n} image={iid} state={stt}")
        imgs={im["id"]:im for im in c.all(f"/v1/appAssetLibraries/{lib}/images",limit=200)}
        ok=0
        for iid in ids:
            im=imgs.get(iid)
            if im: ok+=1; say("verify",f"{iid} {im['attributes'].get('fileName')} {im['attributes'].get('width')}x{im['attributes'].get('height')} state={im['attributes'].get('state')}")
        say("result",f"library {ok}/{len(ids)} read back")
        return 0 if ok==len(ids) else 1
    # editable: replace ipad13 sets
    for loc in ("en-US","ar-SA"):
        sets=c.all(f"/v1/appStoreVersionLocalizations/{locs[loc]}/appScreenshotSets",limit=50)
        ipad=[s for s in sets if s["attributes"].get("screenshotDisplayType")=="APP_IPAD_PRO_3GEN_129"]
        if ipad:
            set_id=ipad[0]["id"]
            for sh in c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots",limit=50):
                c.call("DELETE",f"/v1/appScreenshots/{sh['id']}"); say("deleted",f"{loc} {sh['id']}")
        else:
            set_id=c.call("POST","/v1/appScreenshotSets",{"data":{"type":"appScreenshotSets","attributes":{"screenshotDisplayType":"APP_IPAD_PRO_3GEN_129"},"relationships":{"appStoreVersionLocalization":{"data":{"type":"appStoreVersionLocalizations","id":locs[loc]}}}}})["data"]["id"]
        for i in range(1,11):
            p=path(loc,f"{i:02d}"); data=open(p,"rb").read()
            shot=c.call("POST","/v1/appScreenshots",{"data":{"type":"appScreenshots","attributes":{"fileName":os.path.basename(p),"fileSize":len(data)},"relationships":{"appScreenshotSet":{"data":{"type":"appScreenshotSets","id":set_id}}}}})["data"]
            for op in shot["attributes"].get("uploadOperations") or []:
                h={x["name"]:x["value"] for x in op.get("requestHeaders") or []}
                r=requests.request(op["method"],op["url"],data=data[op["offset"]:op["offset"]+op["length"]],headers=h,timeout=300)
                assert r.status_code<300, r.text[:300]
            c.call("PATCH",f"/v1/appScreenshots/{shot['id']}",{"data":{"type":"appScreenshots","id":shot["id"],"attributes":{"uploaded":True}}})
            say("shot",f"{loc} {i:02d} {shot['id']}")
        shots=c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots",limit=50)
        say("verify",f"{loc} ipad13 count={len(shots)} states={[s['attributes'].get('assetDeliveryState',{}).get('state') for s in shots]}")
    return 0
if __name__=="__main__": sys.exit(main())
