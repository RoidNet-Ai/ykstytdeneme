import os,json,urllib.request,urllib.parse,urllib.error,collections
from datetime import date,timedelta,datetime,timezone
data=urllib.parse.urlencode({"client_id":os.environ["ADMOB_CLIENT_ID"].strip(),"client_secret":os.environ["ADMOB_CLIENT_SECRET"].strip(),"refresh_token":os.environ["ADMOB_REFRESH_TOKEN"].strip(),"grant_type":"refresh_token"}).encode()
tok=json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token",data=data,timeout=60))["access_token"]
H={"Authorization":"Bearer "+tok}
def http(m,url,body=None):
 r=urllib.request.Request(url,data=json.dumps(body).encode() if body else None,method=m,headers={**H,"Content-Type":"application/json"})
 try:
  with urllib.request.urlopen(r,timeout=180) as x: return x.status,json.loads(x.read() or b"{}")
 except urllib.error.HTTPError as e:
  raw=e.read().decode('utf-8','replace')
  try:return e.code,json.loads(raw)
  except:return e.code,{"raw":raw[:500]}
s,d=http("GET","https://admob.googleapis.com/v1/accounts");acc=d["account"][0]["name"];cur=d["account"][0].get("currencyCode")
def listall(k,key):
 out=[];page=""
 while True:
  q="?pageSize=1000"+(("&pageToken="+urllib.parse.quote(page)) if page else "")
  s,d=http("GET",f"https://admob.googleapis.com/v1/{acc}/{k}{q}");assert s==200,(k,s,d)
  out+=d.get(key,[]);page=d.get("nextPageToken","")
  if not page:return out
apps=listall("apps","apps");units=listall("adUnits","adUnits")
byapp=collections.defaultdict(list)
for u in units:byapp[u.get("appId")].append(u)
info={}
for a in apps:
 lnk=a.get("linkedAppInfo") or {};man=a.get("manualAppInfo") or {}
 sid=lnk.get("appStoreId") or ""
 name=a.get("displayName") or lnk.get("displayName") or man.get("displayName") or ""
 ours = sid.startswith("com.roidnet.") if a.get("platform")=="ANDROID" else bool(lnk)  # iOS numeric id, ownership checked vs name list in analysis
 info[a["appId"]]=dict(platform=a.get("platform"),name=name,store_id=sid,approval=a.get("appApprovalState"),linked=bool(lnk),manual=bool(man),units=len(byapp[a["appId"]]),formats=dict(collections.Counter(u.get("adFormat") for u in byapp[a["appId"]])),ours_android=sid.startswith("com.roidnet."))
print(f"TOTAL apps={len(apps)} units={len(units)} currency={cur}")
print("ANDROID_OURS",sum(1 for v in info.values() if v['ours_android']),"ANDROID_OTHER",[v for v in info.values() if v['platform']=='ANDROID' and v['store_id'] and not v['ours_android']])
today=datetime.now(timezone.utc).date();end=today-timedelta(days=1)
def dt(x):return {"year":x.year,"month":x.month,"day":x.day}
MET=["ESTIMATED_EARNINGS","IMPRESSIONS","CLICKS","AD_REQUESTS","MATCHED_REQUESTS"]
def report(days):
 d0=end-timedelta(days=days-1)
 spec={"dateRange":{"startDate":dt(d0),"endDate":dt(end)},"dimensions":["APP","FORMAT"],"metrics":MET,"localizationSettings":{"currencyCode":cur or "TRY","languageCode":"en-US"}}
 s,stream=http("POST",f"https://admob.googleapis.com/v1/{acc}/networkReport:generate",{"reportSpec":spec})
 print(f"REPORT{days} status={s} window={d0}..{end} rows={len(stream) if isinstance(stream,list) else stream}")
 rows=[]
 if s==200 and isinstance(stream,list):
  for item in stream:
   row=item.get("row") if isinstance(item,dict) else None
   if not row:continue
   dv,mv=row["dimensionValues"],row["metricValues"]
   def mic(k):return int(mv[k].get("microsValue",0))/1e6 if k in mv else 0
   def integ(k):return int(mv[k].get("integerValue",0)) if k in mv else 0
   rows.append(dict(app=dv["APP"]["value"],fmt=dv["FORMAT"]["value"],earn=mic("ESTIMATED_EARNINGS"),imp=integ("IMPRESSIONS"),clk=integ("CLICKS"),req=integ("AD_REQUESTS"),matched=integ("MATCHED_REQUESTS")))
 return rows
for days in (7,28):
 rows=report(days)
 agg={}
 for r in rows:
  a=agg.setdefault(r['app'],dict(earn=0,imp=0,clk=0,req=0,matched=0,formats={}))
  for k in ("earn","imp","clk","req","matched"):a[k]+=r[k]
  a['formats'][r['fmt']]={k:r[k] for k in ("earn","imp","clk","req","matched")}
 out=[]
 for aid,a in agg.items():
  v=info.get(aid,dict(platform='?',name='?unknown',store_id='',approval='',linked=False,manual=False,units=0,formats={},ours_android=False))
  req,mat,imp=a['req'],a['matched'],a['imp']
  out.append(dict(days=days,**v,earn=round(a['earn'],2),imp=imp,clk=a['clk'],req=req,matched=mat,
   req_per_imp=round(req/imp,1) if imp else None,match_rate=round(mat/req*100,1) if req else None,
   show_rate=round(imp/mat*100,1) if mat else None,ecpm=round(a['earn']/imp*1000,2) if imp else None,
   ctr=round(a['clk']/imp*100,2) if imp else None,fmt=a['formats']))
 out.sort(key=lambda x:-(x['req_per_imp'] or 0))
 print(f"===RANKED{days} by req_per_imp (req>=1000)===")
 for o in out:
  if o['req']>=1000:print("ROW",json.dumps(o,ensure_ascii=False))
 print(f"===TOP_EARN{days}===")
 for o in sorted(out,key=lambda x:-x['earn'])[:25]:print("EARN",json.dumps({k:o[k] for k in ('platform','name','store_id','earn','imp','req','req_per_imp','match_rate','show_rate','ecpm','approval','linked','units')},ensure_ascii=False))
 print(f"===ZERO_IMP_HIGH_REQ{days}===")
 for o in out:
  if o['req']>=1000 and o['imp']==0:print("ZERO",json.dumps(o,ensure_ascii=False))
# structural issues all records
print("===STRUCTURE===")
for aid,v in sorted(info.items(),key=lambda kv:(kv[1]['platform'] or '',kv[1]['name'].lower())):
 exp={"BANNER","INTERSTITIAL","REWARDED","NATIVE","APP_OPEN"}
 have=set(v['formats'])
 if v['units']!=5 or have!=exp or not v['linked'] or v['approval'] not in ("APPROVED",None,""):
  print("STRUCT",json.dumps(v,ensure_ascii=False))
