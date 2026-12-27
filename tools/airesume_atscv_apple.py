#!/usr/bin/env python3
"""airesumebuilder.atscv Apple inspect/submit, guarded to exact bundle.
inspect read-only; submit = combined submission (version+IAP versions+
subscription versions+group versions not APPROVED), AFTER_APPROVAL only,
verbatim ASC errors, independent read-back. No certificates."""
import os, sys, time, json
import jwt, requests
MODE=os.environ.get('MODE','inspect')
BUNDLE='com.roidnet.airesumebuilder.atscv'
API='https://api.appstoreconnect.apple.com'
EDITABLE={'PREPARE_FOR_SUBMISSION','DEVELOPER_REJECTED','REJECTED','METADATA_REJECTED','INVALID_BINARY','WAITING_FOR_EXPORT_COMPLIANCE'}
def token():
    now=int(time.time())
    return jwt.encode({'iss':os.environ['ASC_ISSUER_ID'],'iat':now,'exp':now+900,'aud':'appstoreconnect-v1'},
        os.environ['ASC_KEY_P8'],algorithm='ES256',headers={'kid':os.environ['ASC_KEY_ID'],'typ':'JWT'})
def call(method,path,body=None,**params):
    h={'Authorization':'Bearer '+token()}
    if body is not None: h['Content-Type']='application/json'
    r=requests.request(method,API+path,headers=h,params=params,json=body,timeout=60)
    try: d=r.json() if r.content else {}
    except Exception: d={'raw':r.text[:500]}
    print(method,path,'->',r.status_code,flush=True)
    if r.status_code>=300: print(json.dumps(d)[:4000],flush=True)
    if r.status_code==429: print('429 HARD STOP'); sys.exit(3)
    return r.status_code,d
def getall(path,**params):
    out,url,first=[],path,True
    while url:
        if first: _,d=call('GET',url,**params); first=False
        else: d=requests.get(url,headers={'Authorization':'Bearer '+token()},timeout=60).json()
        out+=d.get('data',[]) if isinstance(d.get('data'),list) else []
        url=(d.get('links') or {}).get('next')
    return out
apps=getall('/v1/apps',**{'filter[bundleId]':BUNDLE})
print('APP_LOOKUP count=',len(apps))
assert len(apps)==1,'identity guard: exactly one app for '+BUNDLE
app=apps[0]['id']; print('APP',app,apps[0]['attributes'].get('name'),'sku=',apps[0]['attributes'].get('sku'),'primaryLocale=',apps[0]['attributes'].get('primaryLocale'))
for ai in getall(f'/v1/apps/{app}/appInfos',**{'limit':10}):
    print('APPINFO',ai['id'],json.dumps(ai['attributes'])[:1200])
    st,cat=call('GET',f"/v1/appInfos/{ai['id']}/primaryCategory")
    print(' PRIMARY_CATEGORY',(cat.get('data') or {}).get('id'))
    st,ard=call('GET',f"/v1/appInfos/{ai['id']}/ageRatingDeclaration")
    print(' AGE_RATING',st,json.dumps((ard.get('data') or {}).get('attributes'))[:1500])
for ai in getall(f'/v1/apps/{app}/appInfos',**{'limit':10}):
    for loc in getall(f"/v1/appInfos/{ai['id']}/appInfoLocalizations",**{'limit':50}):
        la=loc['attributes']; print('APPINFO_LOC',la.get('locale'),'name=',repr(la.get('name')),'subtitle=',repr(la.get('subtitle')),'privacyUrl=',la.get('privacyPolicyUrl'),'privacyText_len=',len(la.get('privacyPolicyText') or ''))
versions=getall(f'/v1/apps/{app}/appStoreVersions',**{'filter[platform]':'IOS','limit':20})
ver=None
for v in versions:
    a=v['attributes']; print('VERSION',a.get('versionString'),a.get('appStoreState'),'releaseType=',a.get('releaseType'),'copyright=',a.get('copyright'),v['id'],'created=',a.get('createdDate'))
    if a.get('appStoreState') in EDITABLE and ver is None: ver=v
if ver is None:
    print('RESULT no-editable-version'); sys.exit(0)
va=ver['attributes']; print('TARGET',va.get('versionString'),va.get('appStoreState'),ver['id'])
st,bd=call('GET',f"/v1/appStoreVersions/{ver['id']}/build")
bdata=bd.get('data') or {}; ba=bdata.get('attributes') or {}
print('BUILD attached id=',bdata.get('id'),'version=',ba.get('version'),'processingState=',ba.get('processingState'),'expired=',ba.get('expired'),'uploaded=',ba.get('uploadedDate'),'minOs=',ba.get('minOsVersion'))
builds=getall(f'/v1/builds',**{'filter[app]':app,'limit':10,'sort':'-uploadedDate'})
for b in builds[:5]:
    x=b['attributes']; print(' BUILD_CANDIDATE',b['id'],'version=',x.get('version'),x.get('processingState'),'expired=',x.get('expired'),'uploaded=',x.get('uploadedDate'))
st,av=call('GET',f'/v1/apps/{app}/appAvailabilityV2')
if st<300:
    avid=(av.get('data') or {}).get('id')
    tas=getall(f'/v2/appAvailabilities/{avid}/territoryAvailabilities',**{'limit':200})
    avail=[t for t in tas if (t.get('attributes') or {}).get('available')]
    print('TERRITORIES total=',len(tas),'available=',len(avail),'newTerr=',((av.get('data') or {}).get('attributes') or {}).get('availableInNewTerritories'))
else: print('TERRITORIES read failed',st)
st,rd=call('GET',f"/v1/appStoreVersions/{ver['id']}/appStoreReviewDetail")
rda=(rd.get('data') or {}).get('attributes') or {}
print('REVIEW_DETAIL id=',(rd.get('data') or {}).get('id'),'notes_len=',len(rda.get('notes') or ''),'contact=',rda.get('contactFirstName'),rda.get('contactLastName'),rda.get('contactEmail'),rda.get('contactPhone'),'demoUser=',bool(rda.get('demoAccountName')))
print('REVIEW_NOTES_HEAD',repr((rda.get('notes') or '')[:600]))
for loc in getall(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",**{'limit':50}):
    la=loc['attributes']; locale=la.get('locale'); desc=la.get('description') or ''
    sets=getall(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets",**{'limit':50})
    summary=[]
    for sset in sets:
        shots=getall(f"/v1/appScreenshotSets/{sset['id']}/appScreenshots",**{'limit':50})
        complete=sum(1 for s in shots if ((s['attributes'].get('assetDeliveryState') or {}).get('state')=='COMPLETE'))
        for s in shots:
            ads=s['attributes'].get('assetDeliveryState') or {}
            if ads.get('state')!='COMPLETE': print(' SHOT_NOT_COMPLETE',locale,sset['attributes'].get('screenshotDisplayType'),s['id'],json.dumps(ads)[:600],s['attributes'].get('fileName'))
        summary.append(f"{sset['attributes'].get('screenshotDisplayType')}:{complete}/{len(shots)}")
    print('LOC',locale,'desc_len=',len(desc),'keywords=',repr(la.get('keywords')),'support=',la.get('supportUrl'),'marketing=',la.get('marketingUrl'),'promo_len=',len(la.get('promotionalText') or ''),'whatsnew_len=',len(la.get('whatsNew') or ''),'terms_in_desc=',('Terms of Use' in desc or 'EULA' in desc),'privacy_in_desc=',('Privacy' in desc),'shots=',summary)
items=[('appStoreVersion',ver['id'],va.get('versionString'))]
for iap in getall(f'/v1/apps/{app}/inAppPurchasesV2',**{'limit':50}):
    pid=iap['attributes']['productId']; print('IAP',pid,iap['attributes'].get('state'),iap['attributes'].get('inAppPurchaseType'),'name=',iap['attributes'].get('name'))
    for iv in getall(f"/v2/inAppPurchases/{iap['id']}/versions",**{'limit':50}):
        print(' IAPVERSION',iv['id'],iv['attributes'].get('state'),'ver=',iv['attributes'].get('version'))
        if iv['attributes'].get('state') not in ('APPROVED','REJECTED'): items.append(('inAppPurchaseVersion',iv['id'],pid))
for g in getall(f'/v1/apps/{app}/subscriptionGroups',**{'limit':50}):
    print('GROUP',g['id'],g['attributes'].get('referenceName'))
    for gv in getall(f"/v1/subscriptionGroups/{g['id']}/versions",**{'limit':50}):
        print(' GROUPVERSION',gv['id'],gv['attributes'].get('state'),'ver=',gv['attributes'].get('version'))
        if gv['attributes'].get('state') not in ('APPROVED','REJECTED'): items.append(('subscriptionGroupVersion',gv['id'],'group'))
    for sub in getall(f"/v1/subscriptionGroups/{g['id']}/subscriptions",**{'limit':50}):
        pid=sub['attributes']['productId']; print(' SUB',pid,sub['attributes'].get('state'),'period=',sub['attributes'].get('subscriptionPeriod'),'name=',sub['attributes'].get('name'))
        for sv in getall(f"/v1/subscriptions/{sub['id']}/versions",**{'limit':50}):
            print('  SUBVERSION',sv['id'],sv['attributes'].get('state'),'ver=',sv['attributes'].get('version'))
            if sv['attributes'].get('state') not in ('APPROVED','REJECTED'): items.append(('subscriptionVersion',sv['id'],pid))
draft_items={}
subs=getall(f'/v1/apps/{app}/reviewSubmissions',**{'filter[platform]':'IOS','limit':20})
for s in subs:
    print('REVIEW_SUBMISSION',s['id'],s['attributes'].get('state'),'submitted=',s['attributes'].get('submittedDate'))
    if s['attributes'].get('state') in ('READY_FOR_REVIEW','UNRESOLVED_ISSUES','WAITING_FOR_REVIEW'):
        st,d=call('GET',f"/v1/reviewSubmissions/{s['id']}/items",**{'limit':50,'include':'appStoreVersion,inAppPurchaseVersion,subscriptionVersion,subscriptionGroupVersion'})
        draft_items[s['id']]=[(i['type'],i['id']) for i in (d.get('included') or [])]
        print(' ITEMS',s['id'],draft_items[s['id']],'count=',len(d.get('data') or []))
print('ITEMS_TO_SUBMIT',items)
if MODE!='submit':
    print('RESULT inspected'); sys.exit(0)
# submit gates
assert ba.get('processingState')=='VALID' and not ba.get('expired'),'gate: attached build not VALID'
assert len(rda.get('notes') or '')>=300,'gate: review notes too short'
if va.get('releaseType')!='AFTER_APPROVAL':
    print('FIX releaseType -> AFTER_APPROVAL was',va.get('releaseType'))
    st,_=call('PATCH',f"/v1/appStoreVersions/{ver['id']}",{'data':{'type':'appStoreVersions','id':ver['id'],'attributes':{'releaseType':'AFTER_APPROVAL'}}})
    assert st<300,'releaseType patch failed'
drafts=[s for s in subs if s['attributes'].get('state')=='READY_FOR_REVIEW']
draft=max(drafts,key=lambda s:len(draft_items.get(s['id'],[])),default=None)
for s in drafts:
    if draft and s['id']!=draft['id'] and not draft_items.get(s['id']):
        st,_=call('DELETE',f"/v1/reviewSubmissions/{s['id']}"); print('DELETE_EMPTY_DRAFT',s['id'],st)
if draft: sub_id=draft['id']; print('REUSE_DRAFT',sub_id)
else:
    st,d=call('POST','/v1/reviewSubmissions',{'data':{'type':'reviewSubmissions','attributes':{'platform':'IOS'},'relationships':{'app':{'data':{'type':'apps','id':app}}}}})
    assert st<300,'create submission failed'
    sub_id=d['data']['id']; print('CREATED_SUBMISSION',sub_id)
for kind,rid,label in items:
    body={'data':{'type':'reviewSubmissionItems','relationships':{'reviewSubmission':{'data':{'type':'reviewSubmissions','id':sub_id}},kind:{'data':{'type':kind+'s','id':rid}}}}}
    st,d=call('POST','/v1/reviewSubmissionItems',body)
    print('ADD_ITEM',kind,label,rid,'->',st,json.dumps(d)[:1500] if st>=300 else '')
st,d=call('PATCH',f'/v1/reviewSubmissions/{sub_id}',{'data':{'type':'reviewSubmissions','id':sub_id,'attributes':{'submitted':True}}})
print('SUBMIT_PATCH',st,json.dumps(d)[:3000])
st,d=call('GET',f'/v1/reviewSubmissions/{sub_id}')
print('READBACK_SUBMISSION',sub_id,(d.get('data') or {}).get('attributes'))
st,d=call('GET',f"/v1/appStoreVersions/{ver['id']}")
a=(d.get('data') or {}).get('attributes') or {}
print('READBACK_VERSION',a.get('versionString'),a.get('appStoreState'),a.get('releaseType'))
print('RESULT submit-patch',st,'sub=',sub_id)
