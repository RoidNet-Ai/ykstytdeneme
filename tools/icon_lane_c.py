#!/usr/bin/env python3
"""Lane C icon store ops. Guarded slugs. Modes: inspect, play-icon.
inspect: ASC versions+attached builds, Play listings icon counts + tracks.
play-icon: replace Play listing icon (512 from app-src/store/icon-512.png)
for every locale, validate, commit, independent read-back with sha1.
Editable apps only for play-icon. 429 = hard stop."""
import hashlib, io, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import requests
from PIL import Image
MODE=os.environ.get('MODE',''); SLUG=os.environ.get('SLUG','')
ALLOWED={'coparenting','citation','kneerehab','menopausetracker','pregnancytrackerdaybydaycalculator'}
PLAY_ICON={'coparenting','citation','kneerehab'}
assert SLUG in ALLOWED, SLUG
PKG=f'com.roidnet.{SLUG}'

def play():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    raw=os.environ.get('FIREBASE_SA_JSON') or os.environ.get('GOOGLE_PLAY_SERVICE_ACCOUNT_JSON') or ''
    assert raw,'SA missing'
    creds=service_account.Credentials.from_service_account_info(json.loads(raw),scopes=['https://www.googleapis.com/auth/androidpublisher'])
    creds.refresh(Request())
    base=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}'
    up=f'https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}'
    h={'Authorization':f'Bearer {creds.token}'}
    def call(m,url,**kw):
        r=requests.request(m,url,headers=h,timeout=300,**kw)
        print(m,url.split(PKG)[-1],r.status_code,r.text[:700] if r.status_code>=400 else '',flush=True)
        if r.status_code==429: raise SystemExit('PLAY 429 hard stop')
        return r
    return base,up,h,call

def inspect():
    from asc_creative_generic import C
    c=C()
    apps=c.all('/v1/apps',**{'filter[bundleId]':PKG,'limit':5})
    assert len(apps)==1,apps
    app=apps[0]['id']; print('ASC_APP',app,apps[0]['attributes'].get('name'),flush=True)
    vers=c.all(f'/v1/apps/{app}/appStoreVersions',**{'filter[platform]':'IOS','limit':20})
    for v in vers:
        a=v['attributes']
        build=None
        try:
            b=c.call('GET',f"/v1/appStoreVersions/{v['id']}/build")
            if b.get('data'): build=(b['data']['attributes'].get('version'),b['data']['attributes'].get('processingState'),b['data']['id'])
        except Exception as e: build=f'err {e}'
        print('ASC_VERSION',a.get('versionString'),a.get('appStoreState'),a.get('releaseType'),'build',build,flush=True)
    builds=c.all('/v1/builds',**{'filter[app]':app,'limit':20,'sort':'-uploadedDate'})
    for b in builds[:10]:
        a=b['attributes']; print('ASC_BUILD',a.get('version'),a.get('processingState'),a.get('uploadedDate'),b['id'],flush=True)
    base,up,h,call=play()
    r=call('POST',f'{base}/edits',json={}); assert r.status_code<400
    edit=r.json()['id']
    listings=call('GET',f'{base}/edits/{edit}/listings').json().get('listings',[])
    for l in listings:
        lang=l['language']
        icons=call('GET',f'{base}/edits/{edit}/listings/{lang}/icon').json().get('images',[])
        print('PLAY_LISTING',lang,l.get('title'),'icon',[(i.get('id'),i.get('sha1')) for i in icons],flush=True)
    tracks=call('GET',f'{base}/edits/{edit}/tracks').json().get('tracks',[])
    for t in tracks:
        for rel in t.get('releases',[]):
            print('PLAY_TRACK',t.get('track'),rel.get('name'),rel.get('status'),rel.get('versionCodes'),flush=True)
    call('DELETE',f'{base}/edits/{edit}')
    print('INSPECT_OK',SLUG,flush=True)

def play_icon():
    assert SLUG in PLAY_ICON, f'play-icon not allowed for {SLUG} (waiting/shipped mismatch guard)'
    data=open('app-src/store/icon-512.png','rb').read()
    assert Image.open(io.BytesIO(data)).size==(512,512)
    sha1=hashlib.sha1(data).hexdigest()
    print('ICON512',len(data),'sha1',sha1,'sha256',hashlib.sha256(data).hexdigest(),flush=True)
    base,up,h,call=play()
    r=call('POST',f'{base}/edits',json={}); assert r.status_code<400
    edit=r.json()['id']
    listings=call('GET',f'{base}/edits/{edit}/listings').json().get('listings',[])
    assert listings,'no listings'
    for l in listings:
        lang=l['language']
        old=call('GET',f'{base}/edits/{edit}/listings/{lang}/icon').json().get('images',[])
        print('BEFORE',lang,[(i.get('id'),i.get('sha1')) for i in old],flush=True)
        for im in old:
            rr=call('DELETE',f"{base}/edits/{edit}/listings/{lang}/icon/{im['id']}"); assert rr.status_code<400
        rr=requests.post(f'{up}/edits/{edit}/listings/{lang}/icon?uploadType=media',headers={**h,'Content-Type':'image/png'},data=data,timeout=300)
        print('UPLOAD',lang,rr.status_code,rr.text[:400],flush=True)
        if rr.status_code==429: raise SystemExit('PLAY 429 hard stop')
        assert rr.status_code<400
    r=call('POST',f'{base}/edits/{edit}:validate',json={}); assert r.status_code<400,'validate failed, no commit'
    r=call('POST',f'{base}/edits/{edit}:commit',json={}); assert r.status_code<400,'commit failed'
    print('COMMITTED',flush=True)
    r=call('POST',f'{base}/edits',json={}); edit2=r.json()['id']
    for l in listings:
        lang=l['language']
        icons=call('GET',f'{base}/edits/{edit2}/listings/{lang}/icon').json().get('images',[])
        print('AFTER',lang,[(i.get('id'),i.get('sha1')) for i in icons],flush=True)
        assert len(icons)==1
    call('DELETE',f'{base}/edits/{edit2}')
    print('PLAY_ICON_OK',SLUG,flush=True)

if __name__=='__main__':
    print('MODE',MODE,'SLUG',SLUG,'PKG',PKG,flush=True)
    {'inspect':inspect,'play-icon':play_icon}[MODE]()
