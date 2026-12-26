#!/usr/bin/env python3
"""asvabprep Apple phone+iPad screenshots. Guarded com.roidnet.asvabprep.
Locales en-US/ar-SA/es-MX, folders en-US/ar/es-ES, 10+10 each."""
import argparse,hashlib,os,sys,time
sys.path.insert(0,os.path.join(os.path.dirname(__file__)))
from asc_creative_generic import C,say
import requests
from PIL import Image
BUNDLE="com.roidnet.asvabprep"
ROOT=os.environ.get("ART_ROOT","art/fastlane/screenshots")
SETS=[("en-US","en-US"),("ar-SA","ar"),("es-MX","es-ES")]
TYPES=[("APP_IPHONE_67","designed",(1290,2796)),("APP_IPAD_PRO_3GEN_129","designed-ipad",(2064,2752))]
def files_for(folder,sub,size):
 p=os.path.join(ROOT,folder,sub); fs=[os.path.join(p,f"{i:02d}.png") for i in range(1,11)]
 for f in fs:
  im=Image.open(f); assert im.size==size,(f,im.size)
  print("LOCAL",f,im.size,hashlib.sha256(open(f,"rb").read()).hexdigest()[:16],flush=True)
 return fs
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--probe",action="store_true"); a=ap.parse_args()
 local={(loc,d):files_for(folder,sub,size) for loc,folder in SETS for d,sub,size in TYPES}
 c=C(); apps=c.all("/v1/apps",**{"filter[bundleId]":BUNDLE,"limit":5}); assert len(apps)==1
 app=apps[0]["id"]; say("app",f"{BUNDLE} {app} {apps[0]['attributes'].get('name')}")
 versions=c.all(f"/v1/apps/{app}/appStoreVersions",**{"filter[platform]":"IOS","limit":50})
 for v in versions: say("version",f"{v['attributes']['versionString']} {v['attributes'].get('appStoreState')} releaseType={v['attributes'].get('releaseType')}")
 ed=[v for v in versions if v["attributes"].get("appStoreState")=="PREPARE_FOR_SUBMISSION"]; assert ed
 v=ed[0]; assert v["attributes"].get("releaseType")=="AFTER_APPROVAL",v["attributes"]
 locs={l["attributes"]["locale"]:l["id"] for l in c.all(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations",limit=50)}
 say("locales",", ".join(sorted(locs))); assert all(l in locs for l,_ in SETS)
 def sets(loc): return {s["attributes"].get("screenshotDisplayType"):s for s in c.all(f"/v1/appStoreVersionLocalizations/{locs[loc]}/appScreenshotSets",limit=50)}
 for loc,_ in SETS:
  for dtype,s in sorted(sets(loc).items()):
   shots=c.all(f"/v1/appScreenshotSets/{s['id']}/appScreenshots",limit=50)
   say("set-before",f"{loc} {dtype} count={len(shots)}")
 if a.probe: print("RESULT OK probe=True"); return 0
 for locale,folder in SETS:
  for dtype,sub,size in TYPES:
   fs=local[(locale,dtype)]; existing=sets(locale).get(dtype)
   if existing:
    set_id=existing["id"]
    for sh in c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots",limit=50):
     c.call("DELETE",f"/v1/appScreenshots/{sh['id']}"); say("deleted",f"{locale} {dtype} {sh['id']}")
   else:
    set_id=c.call("POST","/v1/appScreenshotSets",{"data":{"type":"appScreenshotSets","attributes":{"screenshotDisplayType":dtype},"relationships":{"appStoreVersionLocalization":{"data":{"type":"appStoreVersionLocalizations","id":locs[locale]}}}}})["data"]["id"]
    say("set-created",f"{locale} {dtype} {set_id}")
   ids=[]
   for f in fs:
    data=open(f,"rb").read()
    shot=c.call("POST","/v1/appScreenshots",{"data":{"type":"appScreenshots","attributes":{"fileName":os.path.basename(f),"fileSize":len(data)},"relationships":{"appScreenshotSet":{"data":{"type":"appScreenshotSets","id":set_id}}}}})["data"]
    for op in shot["attributes"].get("uploadOperations") or []:
     h={x["name"]:x["value"] for x in op.get("requestHeaders") or []}
     r=requests.request(op["method"],op["url"],data=data[op["offset"]:op["offset"]+op["length"]],headers=h,timeout=300)
     assert r.status_code<300,r.text[:300]
    c.call("PATCH",f"/v1/appScreenshots/{shot['id']}",{"data":{"type":"appScreenshots","id":shot["id"],"attributes":{"uploaded":True,"sourceFileChecksum":hashlib.md5(data).hexdigest()}}})
    ids.append(shot["id"]); say("shot",f"{locale} {dtype} {os.path.basename(f)} {shot['id']}")
   c.call("PATCH",f"/v1/appScreenshotSets/{set_id}/relationships/appScreenshots",{"data":[{"type":"appScreenshots","id":i} for i in ids]})
   for _ in range(30):
    shots=c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots",limit=50)
    states=[(s["attributes"].get("assetDeliveryState") or {}).get("state") for s in shots]
    if len(shots)==10 and all(s=="COMPLETE" for s in states): break
    time.sleep(10)
   shots=c.all(f"/v1/appScreenshotSets/{set_id}/appScreenshots",limit=50)
   states=[(s["attributes"].get("assetDeliveryState") or {}).get("state") for s in shots]
   names=[s["attributes"].get("fileName") for s in shots]
   say("verify",f"{locale} {dtype} count={len(shots)} states={states} names={names}")
   assert len(shots)==10 and all(s=="COMPLETE" for s in states),(locale,dtype,states)
 print("RESULT OK probe=False"); return 0
if __name__=="__main__": sys.exit(main())
