import glob,sys
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
c=service_account.Credentials.from_service_account_file('play-sa.json',scopes=['https://www.googleapis.com/auth/androidpublisher'])
s=AuthorizedSession(c)
mapping={'com.azyaona.app':'azyaona','com.mousa.travel':'mousa','com.orient.store':'orient'}
for pkg,fl in mapping.items():
    files=glob.glob(f'probe/app/build/outputs/bundle/{fl}Release/*.aab')
    print('===',pkg,files)
    if not files: continue
    B=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}'
    e=s.post(B+'/edits',json={}); print('EDIT',e.status_code)
    if e.status_code!=200: print(e.text[:300]); continue
    eid=e.json()['id']
    up=f'https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{pkg}/edits/{eid}/bundles?uploadType=media'
    with open(files[0],'rb') as f: data=f.read()
    r=s.post(up,data=data,headers={'Content-Type':'application/octet-stream'})
    print('UPLOAD',r.status_code,r.text[:600])
    d=s.delete(B+f'/edits/{eid}'); print('EDIT_DELETED',d.status_code)
