import os,sys,time,json,hashlib,urllib.request,urllib.error
import jwt
KEY=os.environ['ASC_KEY_P8']; KID='XNCL6YSP92'; ISS='b2ce6a35-e81a-49bf-8d70-71266b8ae739'
APPS=['asvabprep','ielts','nclexrn','realestateprep','satprep','pmpprep']
mode=sys.argv[1] if len(sys.argv)>1 else 'state'
def tok():
    now=int(time.time())
    return jwt.encode({'iss':ISS,'iat':now,'exp':now+900,'aud':'appstoreconnect-v1'},KEY,algorithm='ES256',headers={'kid':KID,'typ':'JWT'})
def req(m,path,body=None):
    r=urllib.request.Request('https://api.appstoreconnect.apple.com'+path,data=json.dumps(body).encode() if body else None,method=m,headers={'Authorization':'Bearer '+tok(),'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(r,timeout=60) as x:
            raw=x.read().decode(); return x.status,json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw=e.read().decode(); 
        try: return e.code,json.loads(raw)
        except: return e.code,{'raw':raw[:400]}
for a in APPS:
    bundle=f'com.roidnet.{a}'
    s,d=req('GET',f'/v1/apps?filter[bundleId]={bundle}&limit=5')
    if not d.get('data'): print(a,'NO_APP',s); continue
    app=d['data'][0]; aid=app['id']
    s,v=req('GET',f'/v1/apps/{aid}/appStoreVersions?limit=10')
    vers=v.get('data',[])
    print(f"APP {a} id={aid} name={app['attributes'].get('name')}")
    for ver in vers:
        at=ver['attributes']
        print(f"  VER {at.get('versionString')} state={at.get('appStoreState')} release={at.get('releaseType')} id={ver['id']}")
    # pick editable-ish: first not READY_FOR_SALE
    cand=[x for x in vers if x['attributes'].get('appStoreState') not in ('READY_FOR_SALE',)] or vers
    if not cand: continue
    ver=cand[0]; vid=ver['id']
    s,bl=req('GET',f'/v1/builds?filter[app]={aid}&limit=10&sort=-uploadedDate')
    for bb in bl.get('data',[]):
        ba=bb['attributes']; print(f"  BUILD {ba.get('version')} state={ba.get('processingState')} expired={ba.get('expired')} uploaded={ba.get('uploadedDate')}")
    s,b=req('GET',f'/v1/appStoreVersions/{vid}/build')
    print('  build',s,(b.get('data') or {}).get('attributes',{}).get('version'))
    s,loc=req('GET',f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations?limit=50')
    for l in loc.get('data',[]):
        s2,ss=req('GET',f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=50")
        sets=[(x['attributes'].get('screenshotDisplayType')) for x in ss.get('data',[])]
        counts=[]
        for x in ss.get('data',[]):
            s3,shots=req('GET',f"/v1/appScreenshotSets/{x['id']}/appScreenshots?limit=20")
            counts.append(f"{x['attributes'].get('screenshotDisplayType')}={len(shots.get('data',[]))}")
        print(f"  LOC {l['attributes'].get('locale')} shots {counts} desc_len={len(l['attributes'].get('description') or '')}")
    s,rd=req('GET',f'/v1/appStoreVersions/{vid}/appStoreReviewDetail')
    data=rd.get('data')
    if not data:
        print('  REVIEW_DETAIL none',s)
        if mode=='apply':
            notes=urllib.request.urlopen(f'https://raw.githubusercontent.com/RoidNet-Ai/{a}/main/docs/store/app-review-notes.txt',timeout=30).read().decode()
            body={'data':{'type':'appStoreReviewDetails','attributes':{'contactFirstName':'Muhammad','contactLastName':'RoidNet','contactPhone':'+905510185488','contactEmail':'info@roidnet.com','demoAccountRequired':False,'notes':notes},'relationships':{'appStoreVersion':{'data':{'type':'appStoreVersions','id':vid}}}}}
            s2,d2=req('POST','/v1/appStoreReviewDetails',body); print('  REVIEW_CREATE',s2,json.dumps(d2)[:300])
        continue
    notes=data['attributes'].get('notes') or ''
    print(f"  REVIEW notes_len={len(notes)} sha={hashlib.sha256(notes.encode()).hexdigest()[:12]} contact={data['attributes'].get('contactEmail')} phone_set={bool(data['attributes'].get('contactPhone'))}")
    if mode=='apply':
        want=urllib.request.urlopen(f'https://raw.githubusercontent.com/RoidNet-Ai/{a}/main/docs/store/app-review-notes.txt',timeout=30).read().decode()
        if notes.strip()!=want.strip():
            body={'data':{'type':'appStoreReviewDetails','id':data['id'],'attributes':{'notes':want,'demoAccountRequired':False}}}
            s2,d2=req('PATCH',f"/v1/appStoreReviewDetails/{data['id']}",body)
            print('  REVIEW_PATCH',s2)
            s3,d3=req('GET',f'/v1/appStoreVersions/{vid}/appStoreReviewDetail')
            n3=(d3.get('data') or {}).get('attributes',{}).get('notes') or ''
            print(f"  REVIEW_READBACK len={len(n3)} match={n3.strip()==want.strip()}")
        else: print('  REVIEW already matches repo')
