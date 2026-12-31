import os, json, time, sys
import requests, jwt
from google.oauth2 import service_account
import google.auth.transport.requests as gtr
APPS={
 "giftplanner":("proja30411c0",[("pro_lifetime",6.99),("pro_lifetime_discount",4.99)]),
 "coparenting":("proj171c7585",[("pro_lifetime",9.99),("pro_lifetime_discount",6.99)]),
 "citation":("proj36a263d5",[("pro_weekly",1.99),("pro_monthly",4.99),("pro_yearly",24.99),("pro_lifetime",39.99),("pro_yearly_discount",14.99),("pro_lifetime_discount",24.99)]),
 "kneerehab":("projf01ba7df",[("pro_weekly",2.99),("pro_monthly",5.99),("pro_yearly",29.99),("pro_lifetime",49.99),("pro_yearly_discount",19.99),("pro_lifetime_discount",34.99)]),
}
def log(*a): print(*a,flush=True)
# Play token
sa=json.loads(os.environ["PLAY_SA_JSON"])
creds=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(gtr.Request()); PH={"Authorization":"Bearer "+creds.token}
PB="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
def play(method,path,body=None):
 r=requests.request(method,PB+path,headers=PH,json=body,timeout=60)
 try: d=r.json()
 except: d={"raw":r.text[:400]}
 return r.status_code,d
# ASC token
now=int(time.time())
tok=jwt.encode({"iss":os.environ.get("ASC_ISSUER_ID","b2ce6a35-e81a-49bf-8d70-71266b8ae739"),"iat":now,"exp":now+900,"aud":"appstoreconnect-v1"},os.environ["ASC_KEY_P8"],algorithm="ES256",headers={"kid":os.environ.get("ASC_KEY_ID","XNCL6YSP92"),"typ":"JWT"})
AH={"Authorization":"Bearer "+tok}
AB="https://api.appstoreconnect.apple.com/v1"
def asc(path):
 r=requests.get(AB+path,headers=AH,timeout=60)
 try: d=r.json()
 except: d={"raw":r.text[:400]}
 return r.status_code,d
def asc_all(path):
 out=[]; url=AB+path
 while url:
  r=requests.get(url,headers=AH,timeout=60)
  if r.status_code!=200: return r.status_code,out,r.text[:400]
  d=r.json(); out+=d.get("data",[]); url=d.get("links",{}).get("next")
 return 200,out,""
RH={"Authorization":"Bearer "+os.environ["REVENUECAT_DEV_KEY"]}
def rc(path):
 r=requests.get("https://api.revenuecat.com/v2"+path,headers=RH,timeout=60)
 try: d=r.json()
 except: d={"raw":r.text[:400]}
 return r.status_code,d
for slug,(proj,prods) in APPS.items():
 pkg=f"com.roidnet.{slug}"; log(f"\n===== {slug} {pkg} =====")
 s,d=play("POST",f"/{pkg}/edits",{})
 log("PLAY edit",s, d.get("id") if s<300 else json.dumps(d)[:500])
 if s<300:
  eid=d["id"]
  for name,path in [("details",f"/{pkg}/edits/{eid}/details"),("listings",f"/{pkg}/edits/{eid}/listings"),("tracks",f"/{pkg}/edits/{eid}/tracks"),("bundles",f"/{pkg}/edits/{eid}/bundles"),("apks",f"/{pkg}/edits/{eid}/apks")]:
   s2,d2=play("GET",path); log("PLAY",name,s2,json.dumps(d2)[:1800])
  for loc in ["en-US","ar"]:
   s2,d2=play("GET",f"/{pkg}/edits/{eid}/listings/{loc}/phoneScreenshots")
   log("PLAY images",loc,"phone",s2,len(d2.get("images",[])) if isinstance(d2,dict) else d2)
   for t in ["icon","featureGraphic","sevenInchScreenshots","tenInchScreenshots"]:
    s2,d2=play("GET",f"/{pkg}/edits/{eid}/listings/{loc}/{t}")
    log("PLAY images",loc,t,s2,len(d2.get("images",[])) if isinstance(d2,dict) else "")
  play("DELETE",f"/{pkg}/edits/{eid}")
 for name,path in [("subs",f"/{pkg}/subscriptions"),("onetime",f"/{pkg}/oneTimeProducts")]:
  s,d=play("GET",path); log("PLAY",name,s,json.dumps(d)[:2500])
 # ASC
 s,d=asc(f"/apps?filter[bundleId]={pkg}&limit=5")
 log("ASC apps",s,[(a["id"],a["attributes"].get("name"),a["attributes"].get("sku")) for a in d.get("data",[])] if s==200 else json.dumps(d)[:500])
 if s==200 and d.get("data"):
  aid=d["data"][0]["id"]
  s2,vers,e=asc_all(f"/apps/{aid}/appStoreVersions?limit=10")
  for v in vers: log("ASC version",v["id"],v["attributes"])
  s2,infos,e=asc_all(f"/apps/{aid}/appInfos?limit=10")
  for i in infos:
   log("ASC appInfo",i["id"],i["attributes"])
   s3,locs,e=asc_all(f"/appInfos/{i['id']}/appInfoLocalizations?limit=20")
   for l in locs: log("ASC appInfoLoc",l["attributes"])
  for v in vers:
   if v["attributes"].get("appStoreState") in ("PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","WAITING_FOR_REVIEW","IN_REVIEW","READY_FOR_SALE","PENDING_DEVELOPER_RELEASE"):
    s3,locs,e=asc_all(f"/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=20")
    for l in locs:
     a=l["attributes"]; log("ASC verLoc",a.get("locale"),"desc",len(a.get("description") or ""),"kw",a.get("keywords"),"promo",bool(a.get("promotionalText")),"support",a.get("supportUrl"),"marketing",a.get("marketingUrl"))
     s4,sets,e=asc_all(f"/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=20")
     for st in sets:
      s5,shots,e=asc_all(f"/appScreenshotSets/{st['id']}/appScreenshots?limit=20")
      log("ASC shots",a.get("locale"),st["attributes"].get("screenshotDisplayType"),len(shots),[x["attributes"].get("assetDeliveryState",{}).get("state") for x in shots])
    s3,d3=asc(f"/appStoreVersions/{v['id']}/appStoreReviewDetail")
    log("ASC reviewDetail",s3,json.dumps((d3.get("data") or {}).get("attributes",d3))[:900])
    s3,d3=asc(f"/appStoreVersions/{v['id']}/build")
    log("ASC build",s3,json.dumps((d3.get("data") or {}).get("attributes",d3))[:500])
  s2,groups,e=asc_all(f"/apps/{aid}/subscriptionGroups?limit=10")
  for g in groups:
   s3,subs,e=asc_all(f"/subscriptionGroups/{g['id']}/subscriptions?limit=50")
   for x in subs: log("ASC sub",x["id"],x["attributes"])
  s2,iaps,e=asc_all(f"/apps/{aid}/inAppPurchasesV2?limit=50")
  for x in iaps: log("ASC iap",x["id"],x["attributes"])
  s2,d2=asc(f"/apps/{aid}/appAvailabilityV2")
  log("ASC availability",s2,json.dumps(d2)[:600])
 # RC
 s,d=rc(f"/projects/{proj}/apps?limit=20"); log("RC apps",s,[(a.get("id"),a.get("name"),a.get("type")) for a in d.get("items",[])] if s==200 else json.dumps(d)[:400])
 s,d=rc(f"/projects/{proj}/products?limit=100"); log("RC products",s,[(p.get("id"),p.get("store_identifier"),p.get("app_id")) for p in d.get("items",[])] if s==200 else json.dumps(d)[:400])
 s,d=rc(f"/projects/{proj}/entitlements?limit=20"); log("RC entitlements",s,[(p.get("id"),p.get("lookup_key")) for p in d.get("items",[])] if s==200 else "")
 s,d=rc(f"/projects/{proj}/offerings?limit=20")
 offs=d.get("items",[]) if s==200 else []
 log("RC offerings",s,[(o.get("id"),o.get("lookup_key"),o.get("is_current")) for o in offs])
 for o in offs:
  s2,d2=rc(f"/projects/{proj}/offerings/{o['id']}/packages?limit=50")
  log("RC packages",o.get("lookup_key"),s2,[(p.get("lookup_key"),p.get("id")) for p in d2.get("items",[])])
log("FOUR_AUDIT_DONE")
