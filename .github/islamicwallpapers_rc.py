#!/usr/bin/env python3
"""islamicwallpapers products/RevenueCat audit+link. Guarded one app.
audit: read-only scan ALL RC projects for package/bundle, Play subs/onetime.
apply: create/link RC project apps/products/entitlement/offering if missing.
Never deletes, never reprices, never touches code/store versions.
Existing direct-IAP buyers preserved: code path unchanged by this tool."""
import base64, json, os, sys, time, urllib.error, urllib.request
PKG="com.roidnet.islamicwallpapers"; MODE=sys.argv[1] if len(sys.argv)>1 else "audit"
assert MODE in ("audit","apply","verify")
RC="https://api.revenuecat.com/v2"; KEY=os.environ["REVENUECAT_DEV_KEY"].strip()
def http(m,url,token=None,body=None):
 h={}
 if token: h["Authorization"]="Bearer "+token
 data=json.dumps(body).encode() if body is not None else None
 if data: h["Content-Type"]="application/json"
 req=urllib.request.Request(url,data=data,method=m,headers=h)
 try:
  with urllib.request.urlopen(req,timeout=60) as r:
   b=r.read(); return r.status,(json.loads(b or b"{}") if b else {})
 except urllib.error.HTTPError as e:
  raw=e.read().decode("utf-8","replace")
  if e.code==429: print("THROTTLE429"); raise SystemExit(2)
  try: return e.code,json.loads(raw or "{}")
  except Exception: return e.code,{"raw":raw[:500]}
def rc(m,p,b=None): return http(m,RC+p,KEY,b)
def items(p):
 out,url=[],p
 while url:
  st,d=rc("GET",url)
  if st>=400: print("RC_GET_FAIL",url,st,json.dumps(d)[:300]); break
  out+=d.get("items",[]); nxt=d.get("next_page"); url=nxt.replace(RC,"") if nxt else None
 return out
def play_token():
 from google.oauth2 import service_account
 from google.auth.transport.requests import Request as G
 raw=os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ["FIREBASE_SA_JSON"]
 c=service_account.Credentials.from_service_account_info(json.loads(raw),scopes=["https://www.googleapis.com/auth/androidpublisher"]); c.refresh(G()); return c.token
def play_read():
 pt=play_token(); base="https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"+PKG
 st,d=http("GET",base+"/subscriptions",pt); print("PLAY_SUBS",st)
 for s in d.get("subscriptions",[]):
  for bp in s.get("basePlans",[]):
   us=[c for c in bp.get("regionalConfigs",[]) if c.get("regionCode")=="US"]
   print(" PLAY_SUB",s.get("productId"),bp.get("basePlanId"),bp.get("state"),json.dumps(us)[:250])
 st,d=http("GET",base+"/oneTimeProducts",pt); print("PLAY_ONETIME",st)
 for p in d.get("oneTimeProducts",[]):
  for o in p.get("purchaseOptions",[]):
   us=[c for c in o.get("regionalPricingAndAvailabilityConfigs",[]) if c.get("regionCode")=="US"]
   print(" PLAY_OT",p.get("productId"),o.get("purchaseOptionId"),o.get("state"),json.dumps(us)[:250])
def find_project():
 matches=[]
 for p in items("/projects?limit=100"):
  for a in items(f"/projects/{p['id']}/apps?limit=100"):
   det=a.get("app_store") or a.get("play_store") or {}
   if det.get("bundle_id")==PKG or det.get("package_name")==PKG:
    matches.append((p,a)); print("RC_MATCH",p["id"],p.get("name"),a["id"],a.get("type"),a.get("name"))
 print("RC_MATCHES",len(matches)); return matches
def describe(pid):
 apps=items(f"/projects/{pid}/apps?limit=100"); types={a["id"]:a.get("type") for a in apps}
 for a in apps:
  det=a.get("app_store") or a.get("play_store") or {}
  print("RC_APP",a["id"],a.get("type"),a.get("name"),det.get("bundle_id") or det.get("package_name"),{k:v for k,v in det.items() if isinstance(v,bool)})
 prods=items(f"/projects/{pid}/products?limit=100")
 for p in prods: print("RC_PRODUCT",types.get(p.get("app_id")),p.get("store_identifier"),p.get("type"),p["id"],p.get("state"))
 for e in items(f"/projects/{pid}/entitlements?limit=100"):
  att=items(f"/projects/{pid}/entitlements/{e['id']}/products?limit=100")
  print("RC_ENT",e.get("lookup_key"),e["id"],sorted((types.get(x.get("app_id")),x.get("store_identifier")) for x in att))
 for o in items(f"/projects/{pid}/offerings?limit=100"):
  for pk in items(f"/projects/{pid}/offerings/{o['id']}/packages?limit=100"):
   att=items(f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
   def ref(x):
    i=x.get("product") or x; return (types.get(i.get("app_id")),i.get("store_identifier"))
   print("RC_PKG",o.get("lookup_key"),"current" if o.get("is_current") else "",pk.get("lookup_key"),sorted(ref(x) for x in att))
 # customers aggregate only, no ids/personal data printed
 cust=items(f"/projects/{pid}/customers?limit=100")
 print("RC_CUSTOMERS total",len(cust))
 if cust: print("RC_CUSTOMER_KEYS",sorted(cust[0].keys()))
 from collections import Counter
 active=Counter(); subs=Counter(); checked=0
 for c in cust[:200]:
  cid=c.get("id")
  if not cid: continue
  st,d=rc("GET",f"/projects/{pid}/customers/{cid}/active_entitlements?limit=100")
  if st<400:
   checked+=1
   for e in d.get("items",[]): active[e.get("entitlement_id") or e.get("lookup_key") or "?"]+=1
  st,d=rc("GET",f"/projects/{pid}/customers/{cid}/subscriptions?limit=100")
  if st<400:
   for s in d.get("items",[]): subs[(s.get("product_id") or s.get("store_identifier") or "?",s.get("status") or "?")]+=1
 print("RC_ACTIVE_ENT checked",checked,dict(active)); print("RC_CUST_SUBS",dict(subs))
 return apps,prods
# desired: (platform type, store_identifier, rc type, package lookup)
DESIRED=[("play_store","roidnet.wallpaper.monthly:premium-monthly-plan","subscription","$rc_monthly"),
("play_store","roidnet.wallpaper.yearly:premium-yearly-plan","subscription","$rc_annual"),
("play_store","com.roidnet.islamicwallpapers.remove_ads","one_time","remove_ads"),
("app_store","com.roidnet.islamicwallpapers.premium_monthly","subscription","$rc_monthly"),
("app_store","com.roidnet.islamicwallpapers.premium_yearly","subscription","$rc_annual"),
("app_store","com.roidnet.islamicwallpapers.remove_ads","one_time","remove_ads")]
def apply():
 matches=find_project()
 if matches:
  pid=matches[0][0]["id"]; print("APPLY existing project",pid)
 else:
  st,d=rc("POST","/projects",{"name":"islamicwallpapers"}); print("RC_CREATE_PROJECT",st,json.dumps(d)[:300]); assert st in (200,201),d
  pid=d["id"]
 apps=items(f"/projects/{pid}/apps?limit=100")
 def ensure_app(typ):
  for a in apps:
   det=a.get("app_store") or a.get("play_store") or {}
   if a.get("type")==typ and (det.get("bundle_id")==PKG or det.get("package_name")==PKG): return a
  body={"name":"islamicwallpapers "+("iOS" if typ=="app_store" else "Android"),"type":typ}
  body[typ]={"bundle_id":PKG} if typ=="app_store" else {"package_name":PKG}
  st,d=rc("POST",f"/projects/{pid}/apps",body); print("RC_CREATE_APP",typ,st,json.dumps(d)[:400]); assert st in (200,201),d
  apps.append(d); return d
 app_by={t:ensure_app(t) for t in ("play_store","app_store")}
 prods=items(f"/projects/{pid}/products?limit=100")
 prod_by={}
 for typ,sid,rtype,pkg in DESIRED:
  aid=app_by[typ]["id"]
  ex=[p for p in prods if p.get("app_id")==aid and p.get("store_identifier")==sid]
  if ex: prod_by[(typ,sid)]=ex[0]; print("RC_PRODUCT_EXISTS",typ,sid,ex[0]["id"]); continue
  body={"store_identifier":sid,"app_id":aid,"type":rtype}
  if rtype=="subscription" and typ=="play_store":
   # base plan id unknown here; try plain first, report failure
   pass
  st,d=rc("POST",f"/projects/{pid}/products",body); print("RC_CREATE_PRODUCT",typ,sid,st,json.dumps(d)[:400])
  if st in (200,201): prod_by[(typ,sid)]=d; prods.append(d)
 ents=items(f"/projects/{pid}/entitlements?limit=100")
 ent=[e for e in ents if e.get("lookup_key")=="pro"]
 if not ent:
  st,d=rc("POST",f"/projects/{pid}/entitlements",{"lookup_key":"pro","display_name":"Pro"}); print("RC_CREATE_ENT",st,json.dumps(d)[:300]); assert st in (200,201),d; ent=[d]
 ent=ent[0]
 att=items(f"/projects/{pid}/entitlements/{ent['id']}/products?limit=100"); att_ids={x["id"] for x in att}
 missing=[p["id"] for p in prod_by.values() if p["id"] not in att_ids]
 if missing:
  st,d=rc("POST",f"/projects/{pid}/entitlements/{ent['id']}/actions/attach_products",{"product_ids":missing})
  print("RC_ATTACH_ENT",st,json.dumps(d)[:400])
 offs=items(f"/projects/{pid}/offerings?limit=100")
 off=[o for o in offs if o.get("lookup_key")=="default"]
 if not off:
  st,d=rc("POST",f"/projects/{pid}/offerings",{"lookup_key":"default","display_name":"Default"}); print("RC_CREATE_OFF",st,json.dumps(d)[:300]); assert st in (200,201),d; off=[d]
 off=off[0]
 if not off.get("is_current"):
  st,d=rc("POST",f"/projects/{pid}/offerings/{off['id']}",{"is_current":True}); print("RC_SET_CURRENT",st,json.dumps(d)[:300])
 pkgs=items(f"/projects/{pid}/offerings/{off['id']}/packages?limit=100")
 for lookup in sorted({d[3] for d in DESIRED}):
  pk=[x for x in pkgs if x.get("lookup_key")==lookup]
  if not pk:
   st,d=rc("POST",f"/projects/{pid}/offerings/{off['id']}/packages",{"lookup_key":lookup,"display_name":lookup}); print("RC_CREATE_PKG",lookup,st,json.dumps(d)[:300])
   if st not in (200,201): continue
   pk=[d]; pkgs.append(d)
  pk=pk[0]
  att=items(f"/projects/{pid}/packages/{pk['id']}/products?limit=100")
  att_ids={(x.get("product") or x)["id"] for x in att}
  want=[prod_by[(t,s)]["id"] for t,s,r,l in DESIRED if l==lookup and (t,s) in prod_by]
  miss=[i for i in want if i not in att_ids]
  if miss:
   st,d=rc("POST",f"/projects/{pid}/packages/{pk['id']}/actions/attach_products",{"products":[{"product_id":i,"eligibility_criteria":"all"} for i in miss]})
   print("RC_ATTACH_PKG",lookup,st,json.dumps(d)[:400])

 # store credentials push (flags only in log)
 def pem(v):
  v=v.strip(); return v if "BEGIN" in v else "-----BEGIN PRIVATE KEY-----\n"+v+"\n-----END PRIVATE KEY-----"
 ios=app_by["app_store"]; play=app_by["play_store"]
 if os.environ.get("ASC_KEY_P8"):
  body={"app_store":{"bundle_id":PKG,"app_store_connect_api_key":pem(os.environ["ASC_KEY_P8"]),"app_store_connect_api_key_id":os.environ.get("ASC_KEY_ID","XNCL6YSP92"),"app_store_connect_api_key_issuer":os.environ.get("ASC_ISSUER_ID","b2ce6a35-e81a-49bf-8d70-71266b8ae739"),"app_store_connect_vendor_number":"91129713"}}
  if os.environ.get("ASC_SUBSCRIPTION_KEY_P8"):
   body["app_store"].update({"subscription_private_key":pem(os.environ["ASC_SUBSCRIPTION_KEY_P8"]),"subscription_key_id":os.environ.get("ASC_SUBSCRIPTION_KEY_ID"),"subscription_key_issuer":os.environ.get("ASC_SUBSCRIPTION_ISSUER_ID")})
  st,d=rc("POST",f"/projects/{pid}/apps/{ios['id']}",body); print("RC_IOS_CREDS",st,json.dumps(d)[:300])
 raw=os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON") or os.environ.get("FIREBASE_SA_JSON")
 if raw:
  st,d=rc("POST",f"/projects/{pid}/apps/{play['id']}",{"play_store":{"package_name":PKG,"play_service_account_credentials_json":raw}}); print("RC_PLAY_CREDS",st,json.dumps(d)[:300])
 print("APPLY_DONE project",pid); describe(pid)
play_read()
if MODE=="apply": apply()
else:
 m=find_project()
 if m: describe(m[0][0]["id"])
print("DONE",MODE)
