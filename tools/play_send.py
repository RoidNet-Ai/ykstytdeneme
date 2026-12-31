import os, json, sys
import requests
from google.oauth2 import service_account
import google.auth.transport.requests as gtr
slug=os.environ["SLUG"]; PKG=f"com.roidnet.{slug}"
sa=json.loads(os.environ["PLAY_SA_JSON"])
creds=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(gtr.Request()); PH={"Authorization":"Bearer "+creds.token}
PB=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
def play(m,path,body=None):
 r=requests.request(m,PB+path,headers=PH,json=body,timeout=300)
 try: d=r.json()
 except: d={"raw":r.text[:600]}
 print("PLAY",m,path,r.status_code,json.dumps(d)[:800],flush=True); return r.status_code,d
s,d=play("POST","/edits",{}); eid=d["id"]
s,d=play("GET",f"/edits/{eid}/tracks/production")
rel=(d.get("releases") or [{}])[0]; vc=(rel.get("versionCodes") or [None])[0]
print("CURRENT",rel.get("status"),vc,rel.get("name"),flush=True)
if not vc: sys.exit(1)
notes=rel.get("releaseNotes") or [{"language":"en-US","text":"✨ First release, in English and Arabic."},{"language":"ar","text":"✨ الإصدار الأول، بالعربية والإنجليزية."}]
play("PUT",f"/edits/{eid}/tracks/production",{"track":"production","releases":[{"name":rel.get("name") or "1.1.0","versionCodes":[str(vc)],"status":"completed","releaseNotes":notes}]})
s,d=play("POST",f"/edits/{eid}:validate",{}); print("VALIDATE",s,json.dumps(d)[:2000],flush=True)
s,d=play("POST",f"/edits/{eid}:commit",{}); print("COMMIT_SEND",s,json.dumps(d)[:2000],flush=True)
s,d=play("POST","/edits",{}); e2=d["id"]
play("GET",f"/edits/{e2}/tracks/production"); play("DELETE",f"/edits/{e2}")
print("PLAY_SEND_DONE",PKG,vc,flush=True)
