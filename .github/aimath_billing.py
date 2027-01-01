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
  kid=os.environ.get('ASC_KEY_ID',''); iss=os.environ.get('ASC_ISSUER_ID','')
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
 target=[x for x in allsubs if x.get('productId')=='ai.math.yr']
 assert len(target)==1, target
 for bp in target[0].get('basePlans',[]):
  t=bp.get('autoRenewingBasePlanType') or {}
  if bp.get('state')=='ACTIVE' and t.get('billingPeriodDuration')!='P1Y':
   st,d=req('POST',PB+f"/subscriptions/ai.math.yr/basePlans/{bp['basePlanId']}:deactivate",{})
   print('DEACTIVATE',bp['basePlanId'],t.get('billingPeriodDuration'),st,json.dumps(d)[:500])
 print('READBACK'); subs()
