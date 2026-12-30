import os,json,sys,urllib.request,urllib.error
PKG="com.roidnet.currency.syria.usd"; CODE=4
from google.oauth2 import service_account
import google.auth.transport.requests as gtr
sa=json.loads(os.environ["PLAY_SA_JSON"])
creds=service_account.Credentials.from_service_account_info(sa,scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(gtr.Request()); H={"Authorization":"Bearer "+creds.token}
B=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
UP=f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}"
def http(method,url,body=None,raw=None,ctype="application/json"):
    data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    r=urllib.request.Request(url,data=data,method=method,headers={**H,"Content-Type":ctype})
    try:
        with urllib.request.urlopen(r,timeout=300) as x:
            b=x.read(); return x.status,(json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        b=e.read().decode('utf-8','replace'); print(method,url,"->",e.code,b[:900],flush=True)
        try:return e.code,json.loads(b)
        except:return e.code,{"raw":b[:900]}
mode=sys.argv[1] if len(sys.argv)>1 else "verify"
def readback():
    s,d=http("POST",B+"/edits",{}); eid=d["id"]
    s,d=http("GET",f"{B}/edits/{eid}/tracks"); print("TRACKS",s,json.dumps(d)[:2500])
    s,d=http("GET",f"{B}/subscriptions?pageSize=50")
    for sub in d.get("subscriptions",[]):
        for bp in sub.get("basePlans",[]):
            us=[c for c in bp.get("regionalConfigs",[]) if c.get("regionCode")=="US"]
            print("PLAY_PRODUCT",sub.get("productId"),bp.get("basePlanId"),bp.get("state"),us)
    http("DELETE",f"{B}/edits/{eid}")
if mode=="verify":
    readback(); print("PLAY_DONE verify"); sys.exit(0)
aab=sys.argv[2]
s,d=http("POST",B+"/edits",{}); assert s==200,d; eid=d["id"]; print("edit",eid)
data=open(aab,'rb').read(); print("aab bytes",len(data))
s,d=http("POST",f"{UP}/edits/{eid}/bundles?uploadType=media",raw=data,ctype="application/octet-stream")
print("bundle upload",s,d); assert s==200 and d.get("versionCode")==CODE,d
notes=[{"language":"en-US","text":"- Faster, lighter ads: ads now load only when needed\n- Watch a video to hide ads for 24 hours\n- Stability and performance fixes"},
{"language":"ar","text":"- إعلانات أخف وأسرع: تُحمَّل فقط عند الحاجة\n- شاهد فيديو واخفِ الإعلانات 24 ساعة\n- إصلاحات للاستقرار والأداء"}]
track={"track":"production","releases":[{"name":"4 (1.0.1)","versionCodes":[str(CODE)],"releaseNotes":notes,"status":"completed"}]}
s,d=http("PUT",f"{B}/edits/{eid}/tracks/production",track); print("track put",s,json.dumps(d)[:1200]); assert s==200,d
s,d=http("POST",f"{B}/edits/{eid}:validate",{}); print("validate",s,json.dumps(d)[:600])
s,d=http("POST",f"{B}/edits/{eid}:commit?changesNotSentForReview=false",{})
print("COMMIT explicit send",s,json.dumps(d)[:1200]); assert s==200,d
readback()
print("PLAY_DONE send")
