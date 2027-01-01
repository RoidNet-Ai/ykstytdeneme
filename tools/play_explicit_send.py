import os,json,requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request
pkgs=[p.strip() for p in os.environ["PACKAGES"].split(",") if p.strip()]
assert all(p.startswith("com.roidnet.") for p in pkgs), pkgs
sa=json.loads(os.environ["PLAY_SA_JSON"])
cred=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
cred.refresh(Request()); H={"Authorization":f"Bearer {cred.token}","Content-Type":"application/json"}
B="https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
def rels(pkg,eid):
 t=requests.get(f"{B}/{pkg}/edits/{eid}/tracks/production",headers=H)
 return t.status_code,(t.json().get("releases",[]) if t.status_code<400 else [])
def show(tag,pkg,rs):
 for r in rs: print(tag,pkg,r.get("name"),r.get("versionCodes"),r.get("status"),[(n.get("language"),len(n.get("text") or "")) for n in r.get("releaseNotes",[])],flush=True)
 if not rs: print(tag,pkg,"NO_RELEASES",flush=True)
for pkg in pkgs:
 r=requests.post(f"{B}/{pkg}/edits",headers=H,json={}); print(pkg,"edit",r.status_code,flush=True)
 if r.status_code>=400: print(r.text[:500]); continue
 eid=r.json()["id"]; sc,rs=rels(pkg,eid); show("TRACK",pkg,rs)
 if not rs or all(x.get("status")!="draft" for x in rs):
  print(pkg,"SKIP_NOT_DRAFT",flush=True); requests.delete(f"{B}/{pkg}/edits/{eid}",headers=H); continue
 promoted=[]
 for x in rs:
  y=dict(x)
  if y.get("status")=="draft": y["status"]="completed"
  promoted.append(y)
 p=requests.put(f"{B}/{pkg}/edits/{eid}/tracks/production",headers=H,json={"track":"production","releases":promoted})
 print(pkg,"put_completed",p.status_code,p.text[:500] if p.status_code>=400 else "",flush=True)
 v=requests.post(f"{B}/{pkg}/edits/{eid}:validate",headers=H,json={})
 print(pkg,"validate_completed",v.status_code,v.text[:800] if v.status_code>=400 else "",flush=True)
 if v.status_code>=400 and "status draft may be created on draft app" in v.text:
  print(pkg,"DRAFT_APP_APP_CONTENT_INCOMPLETE",flush=True)
  p=requests.put(f"{B}/{pkg}/edits/{eid}/tracks/production",headers=H,json={"track":"production","releases":rs})
  print(pkg,"put_draft_fallback",p.status_code,flush=True)
  v=requests.post(f"{B}/{pkg}/edits/{eid}:validate",headers=H,json={})
  print(pkg,"validate_draft",v.status_code,v.text[:500] if v.status_code>=400 else "",flush=True)
 if v.status_code>=400:
  print(pkg,"VALIDATE_FAILED_NO_COMMIT",flush=True); requests.delete(f"{B}/{pkg}/edits/{eid}",headers=H); continue
 c=requests.post(f"{B}/{pkg}/edits/{eid}:commit?changesNotSentForReview=false",headers=H,json={})
 print(pkg,"commit_send",c.status_code,c.text[:800] if c.status_code>=400 else "",flush=True)
 if c.status_code==400 and "must not be set" in c.text:
  c=requests.post(f"{B}/{pkg}/edits/{eid}:commit",headers=H,json={})
  print(pkg,"commit_send_plain",c.status_code,c.text[:500] if c.status_code>=400 else "",flush=True)
 r2=requests.post(f"{B}/{pkg}/edits",headers=H,json={}); eid2=r2.json().get("id")
 sc,rs2=rels(pkg,eid2); show("READBACK",pkg,rs2)
 requests.delete(f"{B}/{pkg}/edits/{eid2}",headers=H)
