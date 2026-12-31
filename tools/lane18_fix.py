#!/usr/bin/env python3
"""Lane18 fixes: iPad sets from phone frames, pregnancy TR feature, citation distinct replace.
Guarded slugs only. API/CI only. 429 hard stop via asc_creative_generic C."""
import hashlib, io, json, os, sys, time, glob
sys.path.insert(0, os.path.dirname(__file__))
import requests
from PIL import Image
MODE=os.environ.get('MODE','')
SLUG=os.environ.get('SLUG','')
ALLOWED={'renovationledger','attendance','renewalguard','homevault','coparenting','citation','movingday'}
EDITABLE={'PREPARE_FOR_SUBMISSION','DEVELOPER_REJECTED','REJECTED','METADATA_REJECTED','INVALID_BINARY'}

def asc():
    from asc_creative_generic import C, say
    return C(), say

def upload_bytes(c, reserve_path, body, patch_type, data, label):
    created=c.call('POST',reserve_path,body)['data']; rid=created['id']
    for op in created['attributes'].get('uploadOperations') or []:
        h={x['name']:x['value'] for x in op.get('requestHeaders') or []}
        r=requests.request(op['method'],op['url'],data=data[op['offset']:op['offset']+op['length']],headers=h,timeout=300)
        assert r.status_code<300,(label,r.status_code,r.text[:300])
    c.call('PATCH',f'{reserve_path}/{rid}',{'data':{'type':patch_type,'id':rid,'attributes':{'uploaded':True,'sourceFileChecksum':hashlib.md5(data).hexdigest()}}})
    print('uploaded',label,rid,flush=True); return rid

def editable_version(c,bundle):
    apps=c.all('/v1/apps',**{'filter[bundleId]':bundle,'limit':5})
    assert len(apps)==1,apps
    app=apps[0]['id']
    vers=c.all(f'/v1/apps/{app}/appStoreVersions',**{'filter[platform]':'IOS','limit':20})
    for v in vers:
        print('VERSION',v['attributes'].get('versionString'),v['attributes'].get('appStoreState'),v['attributes'].get('releaseType'),flush=True)
        if v['attributes'].get('appStoreState') in EDITABLE:
            return app,v
    raise SystemExit('NO_EDITABLE_VERSION')

def replace_set(c,loc_id,dtype,files_data,label):
    sets={s['attributes'].get('screenshotDisplayType'):s for s in c.all(f'/v1/appStoreVersionLocalizations/{loc_id}/appScreenshotSets',limit=50)}
    if dtype in sets:
        set_id=sets[dtype]['id']
        for sh in c.all(f'/v1/appScreenshotSets/{set_id}/appScreenshots',limit=50):
            c.call('DELETE',f"/v1/appScreenshots/{sh['id']}")
            print('deleted old',label,sh['id'],flush=True)
    else:
        d=c.call('POST','/v1/appScreenshotSets',{'data':{'type':'appScreenshotSets','attributes':{'screenshotDisplayType':dtype},'relationships':{'appStoreVersionLocalization':{'data':{'type':'appStoreVersionLocalizations','id':loc_id}}}}})
        set_id=d['data']['id']; print('set created',label,dtype,set_id,flush=True)
    ids=[]
    for name,data in files_data:
        ids.append(upload_bytes(c,'/v1/appScreenshots',{'data':{'type':'appScreenshots','attributes':{'fileName':name,'fileSize':len(data)},'relationships':{'appScreenshotSet':{'data':{'type':'appScreenshotSets','id':set_id}}}}},'appScreenshots',data,f'{label} {name}'))
    try:
        c.call('PATCH',f'/v1/appScreenshotSets/{set_id}/relationships/appScreenshots',{'data':[{'type':'appScreenshots','id':i} for i in ids]})
    except Exception as e:
        print('order-skip',e,flush=True)
    for _ in range(30):
        shots=c.all(f'/v1/appScreenshotSets/{set_id}/appScreenshots',limit=50)
        states=[(s['attributes'].get('assetDeliveryState') or {}).get('state') for s in shots]
        if len(shots)==len(files_data) and all(s=='COMPLETE' for s in states): break
        time.sleep(10)
    shots=c.all(f'/v1/appScreenshotSets/{set_id}/appScreenshots',limit=50)
    states=[(s['attributes'].get('assetDeliveryState') or {}).get('state') for s in shots]
    dims=sorted({f"{(s['attributes'].get('imageAsset') or {}).get('width')}x{(s['attributes'].get('imageAsset') or {}).get('height')}" for s in shots})
    print('VERIFY',label,dtype,'count',len(shots),'states',states,'dims',dims,flush=True)
    assert len(shots)==len(files_data) and all(s=='COMPLETE' for s in states)
    return set_id

def compose_ipad(src_path):
    im=Image.open(src_path).convert('RGB')
    # background: top-left pixel (frame bg)
    bg=im.getpixel((5,5))
    W,H=2048,2732
    canvas=Image.new('RGB',(W,H),bg)
    # scale phone frame to height 2450
    h=2450; w=int(im.width*h/im.height)
    frame=im.resize((w,h),Image.LANCZOS)
    canvas.paste(frame,((W-w)//2,(H-h)//2))
    buf=io.BytesIO(); canvas.save(buf,'PNG'); return buf.getvalue()

def do_ipad():
    assert SLUG in ALLOWED,SLUG
    c,say=asc()
    app,ver=editable_version(c,f'com.roidnet.{SLUG}')
    locs={l['attributes']['locale']:l for l in c.all(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",limit=50)}
    for locale,lang in (('en-US','en'),('ar-SA','ar')):
        assert locale in locs,locs.keys()
        # prefer committed ipad art, else compose from phone frames (distinct dir for citation if present)
        files=sorted(glob.glob(f'app-src/store/screenshots/ipad/{lang}/[0-9][0-9].png'))
        if len(files)==10:
            data=[(os.path.basename(f),open(f,'rb').read()) for f in files]
            print('ipad source committed',locale,files,flush=True)
        else:
            src_dir=os.environ.get('SRC_DIR','app-src/store/screenshots/app-store')
            files=sorted(glob.glob(f'{src_dir}/{lang}/[0-9][0-9].png'))
            assert len(files)==10,(src_dir,lang,files)
            data=[(os.path.basename(f),compose_ipad(f)) for f in files]
            print('ipad source composed-from-phone',locale,src_dir,flush=True)
        replace_set(c,locs[locale]['id'],'APP_IPAD_PRO_3GEN_129',data,f'{SLUG} ipad {locale}')
    print('IPAD_OK',SLUG,flush=True)

def do_replace_phone():
    # citation distinct: SRC_DIR contains en/ar 01-10 at 1320x2868 (or 1290x2796)
    assert SLUG in ALLOWED,SLUG
    c,say=asc()
    app,ver=editable_version(c,f'com.roidnet.{SLUG}')
    locs={l['attributes']['locale']:l for l in c.all(f"/v1/appStoreVersions/{ver['id']}/appStoreVersionLocalizations",limit=50)}
    src_dir=os.environ['SRC_DIR']
    for locale,lang in (('en-US','en'),('ar-SA','ar')):
        files=sorted(glob.glob(f'{src_dir}/{lang}/[0-9][0-9].png'))
        assert len(files)==10,(src_dir,lang,files)
        for f in files: print('file',f,Image.open(f).size,flush=True)
        data=[(os.path.basename(f),open(f,'rb').read()) for f in files]
        replace_set(c,locs[locale]['id'],'APP_IPHONE_67',data,f'{SLUG} iphone {locale}')
    print('PHONE_REPLACE_OK',SLUG,flush=True)

def play_token():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    raw=os.environ.get('FIREBASE_SA_JSON') or os.environ.get('GOOGLE_PLAY_SERVICE_ACCOUNT_JSON') or ''
    assert raw,'SA missing'
    creds=service_account.Credentials.from_service_account_info(json.loads(raw),scopes=['https://www.googleapis.com/auth/androidpublisher'])
    creds.refresh(Request()); return creds.token

def do_pregnancy_tr():
    pkg='com.roidnet.pregnancytrackerdaybydaycalculator'
    base=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}'
    up=f'https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{pkg}'
    h={'Authorization':f'Bearer {play_token()}'}
    def call(m,url,**kw):
        r=requests.request(m,url,headers=h,timeout=300,**kw)
        print(m,url.split(pkg)[-1],r.status_code,r.text[:600] if r.status_code>=400 else '',flush=True)
        if r.status_code==429: raise SystemExit('PLAY 429 hard stop')
        return r
    data=open('assets/pregnancy/feature-tr.png','rb').read()
    print('feature file',len(data),Image.open(io.BytesIO(data)).size,hashlib.sha256(data).hexdigest(),flush=True)
    r=call('POST',f'{base}/edits',json={}); assert r.status_code<400
    edit=r.json()['id']
    listings=call('GET',f'{base}/edits/{edit}/listings').json().get('listings',[])
    print('LOCALES',[(l.get('language'),l.get('title')) for l in listings],flush=True)
    def imgs(ed,lang,typ):
        rr=call('GET',f'{base}/edits/{ed}/listings/{lang}/{typ}')
        return rr.json().get('images',[]) if rr.status_code<400 else []
    before={l['language']:{t:len(imgs(edit,l['language'],t)) for t in ('icon','featureGraphic','phoneScreenshots')} for l in listings}
    print('BEFORE',before,flush=True)
    if before.get('tr-TR',{}).get('featureGraphic',0)>0:
        print('TR_FEATURE_ALREADY_PRESENT'); return
    assert 'tr-TR' in before,'tr-TR listing missing'
    r=requests.post(f'{up}/edits/{edit}/listings/tr-TR/featureGraphic?uploadType=media',headers={**h,'Content-Type':'image/png'},data=data,timeout=300)
    print('UPLOAD tr-TR',r.status_code,r.text[:600],flush=True); assert r.status_code<400
    r=call('POST',f'{base}/edits/{edit}:validate',json={}); assert r.status_code<400,'validate failed no commit'
    r=call('POST',f'{base}/edits/{edit}:commit',json={}); assert r.status_code<400,'commit failed'
    print('COMMITTED',flush=True)
    r=call('POST',f'{base}/edits',json={}); edit2=r.json()['id']
    after={l['language']:{t:len(imgs(edit2,l['language'],t)) for t in ('icon','featureGraphic','phoneScreenshots')} for l in listings}
    print('AFTER',after,flush=True)
    assert after['tr-TR']['featureGraphic']==1
    print('PREGNANCY_TR_FEATURE_OK',flush=True)

def do_play_replace():
    # citation distinct Play phone screenshots replace en-US/ar 8 each from SRC_DIR play/en|ar
    assert SLUG=='citation'
    pkg='com.roidnet.citation'
    base=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}'
    up=f'https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{pkg}'
    h={'Authorization':f'Bearer {play_token()}'}
    def call(m,url,**kw):
        r=requests.request(m,url,headers=h,timeout=300,**kw)
        print(m,url.split(pkg)[-1],r.status_code,r.text[:800] if r.status_code>=400 else '',flush=True)
        if r.status_code==429: raise SystemExit('PLAY 429 hard stop')
        return r
    src=os.environ['SRC_DIR']
    r=call('POST',f'{base}/edits',json={}); assert r.status_code<400
    edit=r.json()['id']
    listings=call('GET',f'{base}/edits/{edit}/listings').json().get('listings',[])
    print('LOCALES',[(l.get('language'),l.get('title')) for l in listings],flush=True)
    for lang,sub in (('en-US','en'),('ar','ar')):
        files=sorted(glob.glob(f'{src}/{sub}/[0-9][0-9].png'))[:8]
        assert len(files)==8,files
        # delete existing phone screenshots
        rr=call('GET',f'{base}/edits/{edit}/listings/{lang}/phoneScreenshots')
        for im in rr.json().get('images',[]):
            call('DELETE',f"{base}/edits/{edit}/listings/{lang}/phoneScreenshots/{im['id']}")
        for f in files:
            data=open(f,'rb').read()
            rr=requests.post(f'{up}/edits/{edit}/listings/{lang}/phoneScreenshots?uploadType=media',headers={**h,'Content-Type':'image/png'},data=data,timeout=300)
            print('UPLOAD',lang,f,rr.status_code,rr.text[:300],flush=True); assert rr.status_code<400
    r=call('POST',f'{base}/edits/{edit}:validate',json={})
    print('VALIDATE',r.status_code,flush=True)
    if r.status_code>=400:
        print('VALIDATE_FAILED no commit (draft app declarations may block)'); return
    r=call('POST',f'{base}/edits/{edit}:commit',json={})
    print('COMMIT',r.status_code,flush=True)
    if r.status_code>=400:
        print('COMMIT_FAILED'); return
    r=call('POST',f'{base}/edits',json={}); edit2=r.json()['id']
    for lang in ('en-US','ar'):
        rr=call('GET',f'{base}/edits/{edit2}/listings/{lang}/phoneScreenshots')
        print('AFTER',lang,len(rr.json().get('images',[])),flush=True)
    print('PLAY_REPLACE_OK',flush=True)

if __name__=='__main__':
    print('MODE',MODE,'SLUG',SLUG,flush=True)
    {'ipad':do_ipad,'replace-phone':do_replace_phone,'pregnancy-tr':do_pregnancy_tr,'play-replace':do_play_replace}[MODE]()
