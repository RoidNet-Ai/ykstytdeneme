import os,json,time,sys
import requests
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
PKG='com.roidnet.ai.math.solver.tutor.camera.exercise'
PB=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}'
MODE=sys.argv[1] if len(sys.argv)>1 else 'audit'
info=json.loads(os.environ['PLAY_SA_JSON'])
creds=service_account.Credentials.from_service_account_info(info,scopes=['https://www.googleapis.com/auth/androidpublisher'])
s=AuthorizedSession(creds)
def req(m,url,body=None):
 r=s.request(m,url,json=body,timeout=60)
 try:d=r.json() if r.text else {}
 except:d={'raw':r.text[:300]}
 print(m,url.split('/applications/')[-1],r.status_code,flush=True)
 if r.status_code==429: print('HARD_STOP_429');sys.exit(2)
 return r.status_code,d
def subs():
 st,d=req('GET',PB+'/subscriptions?pageSize=100')
 out=[]
 for x in d.get('subscriptions',[]):
  bps=[]
  for bp in x.get('basePlans',[]):
   t=bp.get('autoRenewingBasePlanType') or bp.get('prepaidBasePlanType') or {}
   us=[c for c in bp.get('regionalConfigs',[]) if c.get('regionCode')=='US']
   bps.append({'id':bp.get('basePlanId'),'state':bp.get('state'),'period':t.get('billingPeriodDuration'),'legacy':t.get('legacyCompatible'),'us':us[0].get('price') if us else None,'regions':len(bp.get('regionalConfigs',[]))})
  out.append({'productId':x.get('productId'),'listings':x.get('listings'),'basePlans':bps,'tax':x.get('taxAndComplianceSettings')})
 print('PLAY_SUBS',json.dumps(out,ensure_ascii=False))
 return d.get('subscriptions',[])
def voided():
 now=int(time.time()*1000); st,d=req('GET',PB+f'/purchases/voidedpurchases?type=1&startTime={now-29*86400000}&endTime={now}')
 items=d.get('voidedPurchases',[])
 from collections import Counter
 print('VOIDED_30D',st,len(items),Counter(x.get('productId') for x in items))
# Apple
def apple():
 try:
  import jwt
  key=os.environ['ASC_KEY_P8']; 
  # issuer/key ids are public identifiers already in fleet workflows; discover from env if present
  kid=os.environ.get('ASC_KEY_ID') or 'XNCL6YSP92'; iss=os.environ.get('ASC_ISSUER_ID') or 'b2ce6a35-e81a-49bf-8d70-71266b8ae739'
  print('ASC_ENV',bool(key),bool(kid),bool(iss))
  if not(kid and iss): return
  tok=jwt.encode({'iss':iss,'iat':int(time.time()),'exp':int(time.time())+900,'aud':'appstoreconnect-v1'},key,algorithm='ES256',headers={'kid':kid})
  h={'Authorization':'Bearer '+tok}
  B='https://api.appstoreconnect.apple.com/v1'
  r=requests.get(B+'/apps',params={'filter[bundleId]':PKG},headers=h,timeout=60); print('ASC_APP',r.status_code,r.text[:1000])
  if r.status_code>=400 or not r.json().get('data'):return
  app=r.json()['data'][0]['id']
  r=requests.get(f'{B}/apps/{app}/subscriptionGroups',params={'include':'subscriptions','limit':50},headers=h,timeout=60)
  print('ASC_SUBS',r.status_code,r.text[:8000])
 except Exception as e: print('ASC_ERR',type(e).__name__,str(e)[:200])
def rc():
 key=os.environ.get('RC_KEY','')
 if not key:return
 h={'Authorization':'Bearer '+key}
 r=requests.get('https://api.revenuecat.com/v2/projects',params={'limit':100},headers=h,timeout=60)
 print('RC_PROJECTS',r.status_code)
 if r.status_code<400:
  items=r.json().get('items',[])
  print('RC_MATCH',[x for x in items if 'math' in json.dumps(x).lower()])
 else: print(r.text[:300])
allsubs=subs(); voided(); apple(); rc()
if MODE=='apply':
 import copy,datetime
 target=[x for x in allsubs if x.get('productId')=='ai.math.yr']
 assert len(target)==1
 sub=copy.deepcopy(target[0]); wrong=[bp for bp in sub['basePlans'] if bp.get('state')=='ACTIVE' and (bp.get('autoRenewingBasePlanType') or {}).get('billingPeriodDuration')!='P1Y']
 assert len(wrong)==1, wrong
 wrong=wrong[0]; orig_configs=copy.deepcopy(wrong['regionalConfigs']); orig_other=copy.deepcopy(wrong.get('otherRegionsConfig'))
 # correct yearly base plan at same 11.99, copied regional prices
 correct={'basePlanId':'premium-yearly-plan-p1y','autoRenewingBasePlanType':{'billingPeriodDuration':'P1Y','gracePeriodDuration':'P3D','resubscribeState':'RESUBSCRIBE_STATE_ACTIVE','legacyCompatible':True},'regionalConfigs':orig_configs}
 if orig_other: correct['otherRegionsConfig']=orig_other
 if not any(bp['basePlanId']==correct['basePlanId'] for bp in sub['basePlans']): sub['basePlans'].append(correct)
 # existing wrong-plan subscribers: cut monthly price to ~11.99/12
 st,conv=req('POST',PB+'/pricing:convertRegionPrices',{'price':{'currencyCode':'USD','units':'0','nanos':990000000}})
 cmap=conv.get('convertedRegionPrices',{}) if st<400 else {}
 for c in wrong['regionalConfigs']:
  v=cmap.get(c['regionCode'])
  if v: c['price']=v.get('price',v)
  c['newSubscriberAvailability']=False
 if wrong.get('otherRegionsConfig'):
  o=conv.get('convertedOtherRegionsPrice',{})
  if o: wrong['otherRegionsConfig'].update(o)
  wrong['otherRegionsConfig']['newSubscriberAvailability']=False
 (wrong.get('autoRenewingBasePlanType') or {}).pop('legacyCompatible',None)
 patch_ok=False
 try:
  st,d=req('PATCH',PB+'/subscriptions/ai.math.yr?updateMask=basePlans&regionsVersion.version=2026/01',sub)
  print('PATCH',st,json.dumps(d)[:1000]); patch_ok=st<400
 finally:
  if not patch_ok:
   st,d=req('POST',PB+f"/subscriptions/ai.math.yr/basePlans/{wrong['basePlanId']}:deactivate",{})
   print('FALLBACK_DEACTIVATE_WRONG',st,json.dumps(d)[:500])
 if patch_ok:
  now=datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00','Z')
  mig=[{'regionCode':c['regionCode'],'oldestAllowedPriceVersionTime':now} for c in wrong['regionalConfigs']]
  st,d=req('POST',PB+f"/subscriptions/ai.math.yr/basePlans/{wrong['basePlanId']}:migratePrices",{'regionalPriceMigrations':mig,'regionsVersion':{'version':'2026/01'}})
  print('MIGRATE_DECREASE',st,json.dumps(d)[:1000])
  st,d=req('POST',PB+'/subscriptions/ai.math.yr/basePlans/premium-yearly-plan-p1y:activate',{})
  print('ACTIVATE_CORRECT',st,json.dumps(d)[:500])
  st,d=req('POST',PB+f"/subscriptions/ai.math.yr/basePlans/{wrong['basePlanId']}:deactivate",{})
  print('DEACTIVATE_WRONG',st,json.dumps(d)[:500])
 print('READBACK'); subs()
