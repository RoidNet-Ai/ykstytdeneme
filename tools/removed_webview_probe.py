import json,sys,base64,subprocess,os
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
pkgs=["com.azyaona.app","com.mousa.travel","com.orient.store"]
c=service_account.Credentials.from_service_account_file('play-sa.json',scopes=['https://www.googleapis.com/auth/androidpublisher'])
s=AuthorizedSession(c)
for pkg in pkgs:
    B=f'https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}'
    print('===',pkg)
    e=s.post(B+'/edits',json={}); print('EDIT',e.status_code)
    if e.status_code!=200:
        print(e.text[:300]); continue
    eid=e.json()['id']
    t=s.get(B+f'/edits/{eid}/tracks')
    for tr in t.json().get('tracks',[]):
        print('TRACK',tr['track'],[(r.get('status'),r.get('versionCodes'),r.get('name')) for r in tr.get('releases',[])])
    b=s.get(B+f'/edits/{eid}/bundles'); print('BUNDLES',b.status_code,[(x.get('versionCode'),x.get('sha256')) for x in b.json().get('bundles',[])][:10])
    a=s.get(B+f'/edits/{eid}/apks'); print('APKS',a.status_code,[(x.get('versionCode'),(x.get('binary') or {}).get('sha256')) for x in a.json().get('apks',[])][:10])
    l=s.get(B+f'/edits/{eid}/listings'); print('LISTINGS',l.status_code,[(x.get('language'),x.get('title')) for x in l.json().get('listings',[])])
    d=s.get(B+f'/edits/{eid}/details'); print('DETAILS',d.status_code,d.json())
    s.delete(B+f'/edits/{eid}')
    # generated apks for highest bundle/apk version
    vers=[x.get('versionCode') for x in b.json().get('bundles',[])]+[x.get('versionCode') for x in a.json().get('apks',[])]
    if vers:
        vc=max(vers)
        g=s.get(B+f'/generatedApks/{vc}'); print('GENAPKS',vc,g.status_code,g.text[:600])
# our keystore fingerprint
ks=os.environ.get('KEYSTORE_BASE64','')
print('KEYSTORE secret present:',bool(ks),'alias present:',bool(os.environ.get('KEYSTORE_KEY_ALIAS')))
if ks:
    open('/tmp/ks.jks','wb').write(base64.b64decode(ks))
    out=subprocess.run(['keytool','-list','-v','-keystore','/tmp/ks.jks','-storepass',os.environ.get('KEYSTORE_PASSWORD','')],capture_output=True,text=True)
    for line in out.stdout.splitlines():
        if 'SHA256' in line or 'Alias name' in line: print('OURKEY',line.strip())
    if out.returncode: print('keytool err',out.stderr[:300])
