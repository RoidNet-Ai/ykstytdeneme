
import os,sys,json,urllib.request,urllib.error,urllib.parse,collections
MODE=sys.argv[1] if len(sys.argv)>1 else "dry"
UNITS=[("BANNER","Banner"),("INTERSTITIAL","Interstitial"),("REWARDED","Rewarded"),("NATIVE","Native advanced"),("APP_OPEN","App open")]
data=urllib.parse.urlencode({"client_id":os.environ["ADMOB_CLIENT_ID"],"client_secret":os.environ["ADMOB_CLIENT_SECRET"],"refresh_token":os.environ["ADMOB_REFRESH_TOKEN"],"grant_type":"refresh_token"}).encode()
tok=json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token",data=data))["access_token"]
def http(m,path,body=None):
 r=urllib.request.Request("https://admob.googleapis.com"+path,data=json.dumps(body).encode() if body is not None else None,method=m,headers={"Authorization":"Bearer "+tok,"Content-Type":"application/json"})
 try:
  with urllib.request.urlopen(r,timeout=60) as x:return x.status,json.loads(x.read().decode() or "{}")
 except urllib.error.HTTPError as e:
  raw=e.read().decode(errors="replace")
  try:return e.code,json.loads(raw or "{}")
  except:return e.code,{"raw":raw[:400]}
acc=http("GET","/v1/accounts")[1]["account"][0]["name"]
def listall(kind,key):
 out=[];page=""
 while True:
  q="?pageSize=1000"+(("&pageToken="+urllib.parse.quote(page)) if page else "")
  st,d=http("GET",f"/v1/{acc}/{kind}{q}"); assert st==200,(kind,st,d)
  out+=d.get(key,[]);page=d.get("nextPageToken","")
  if not page:return out
def name(a):return (a.get("manualAppInfo",{}) or {}).get("displayName") or (a.get("linkedAppInfo",{}) or {}).get("displayName") or ""
apps=listall("apps","apps");units=listall("adUnits","adUnits")
by=collections.defaultdict(list)
for u in units:by[u.get("appId")].append(u)
print(f"REPAIR mode={MODE} apps={len(apps)} units={len(units)}")
print("REPAIR unit_names",collections.Counter(u.get("displayName") for u in units).most_common(20))
missing=[]
for a in sorted(apps,key=lambda x:(name(x).lower(),x.get("platform",""))):
 fmts=[u.get("adFormat") for u in by.get(a["appId"],[])]
 miss=[f for f,_ in UNITS if f not in fmts]
 extra=[f for f in fmts if f not in dict(UNITS) or fmts.count(f)>1]
 print(f"APP {a.get('platform')} linked={bool(a.get('linkedAppInfo'))} units={len(fmts)} missing={miss} extra={sorted(set(extra))} name={name(a)!r} manual={(a.get('manualAppInfo',{}) or {}).get('displayName')!r} store={(a.get('linkedAppInfo',{}) or {}).get('displayName')!r}")
 if miss and len(fmts)>0:missing.append((a,miss))
print("REPAIR missing_units_existing_apps",sum(len(m) for _,m in missing),"apps",len(missing))
if MODE=="rename-probe":
 u=next(x for x in units if x.get("displayName")=="Native")
 print("PATCH_UNIT_SAME_NAME",http("PATCH",f"/v1beta/{u['name']}?updateMask=displayName",{"displayName":"Native"})[0])
 a=next(x for x in apps if name(x)=="awscloudpractitioner")
 print("PATCH_APP_SAME_NAME",http("PATCH",f"/v1beta/{a['name']}?updateMask=manualAppInfo.displayName",{"manualAppInfo":{"displayName":"awscloudpractitioner"}})[0])
if MODE in ("probe","apply"):
 targets=missing[:1] if MODE=="probe" else missing
 created=0;failed=0
 for a,miss in targets:
  for fmt in miss[:1] if MODE=="probe" else miss:
   disp=dict(UNITS)[fmt]
   st,d=http("POST",f"/v1beta/{acc}/adUnits",{"appId":a["appId"],"displayName":disp,"adFormat":fmt,"adTypes":["RICH_MEDIA","VIDEO"]})
   print("CREATE",st,a.get("platform"),repr(name(a)),fmt,d.get("adUnitId",""),json.dumps(d.get("error",{}))[:300] if st>=400 else "")
   if st<400:created+=1
   else:failed+=1
   if MODE=="probe":break
 print("REPAIR created",created,"failed",failed)
 apps2=listall("apps","apps");units2=listall("adUnits","adUnits")
 print(f"VERIFY apps={len(apps2)} units={len(units2)}")
