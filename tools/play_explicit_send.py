
import os,json,requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request
pkgs=[p.strip() for p in os.environ["PACKAGES"].split(",") if p.strip()]
assert all(p.startswith("com.roidnet.") for p in pkgs), pkgs
sa=json.loads(os.environ["PLAY_SA_JSON"])
cred=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
cred.refresh(Request()); H={"Authorization":f"Bearer {cred.token}","Content-Type":"application/json"}
B="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
for pkg in pkgs:
 r=requests.post(f"{B}/{pkg}/edits",headers=H,json={}); print(pkg,"edit",r.status_code)
 if r.status_code>=400: print(r.text[:500]); continue
 eid=r.json()["id"]
 t=requests.get(f"{B}/{pkg}/edits/{eid}/tracks/production",headers=H)
 print(pkg,"track",t.status_code,json.dumps(t.json().get("releases",[]))[:600])
 v=requests.post(f"{B}/{pkg}/edits/{eid}:validate",headers=H,json={})
 print(pkg,"validate",v.status_code,v.text[:800])
 if v.status_code>=400: continue
 c=requests.post(f"{B}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",headers=H,json={})
 print(pkg,"commit_send",c.status_code,c.text[:800])
 r2=requests.post(f"{B}/{pkg}/edits",headers=H,json={}); eid2=r2.json().get("id")
 t2=requests.get(f"{B}/{pkg}/edits/{eid2}/tracks/production",headers=H)
 print(pkg,"readback",t2.status_code,json.dumps(t2.json().get("releases",[]))[:600])
