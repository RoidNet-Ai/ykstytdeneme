#!/usr/bin/env python3
"""phonewallpaper Play listings + regional prices (omar2-audit #27).
Modes: inspect (read-only), apply (localize listings + reprice stale regions, explicit send), verify (read-only assert).
Play only; never touches Apple/RevenueCat."""
import base64, copy, json, os, sys, time, urllib.error, urllib.parse, urllib.request
PKG="com.roidnet.phonewallpaper"
MODE=os.environ.get("MODE","inspect")
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def token():
    errs=[]
    for n in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON","FIREBASE_SA_JSON","PLAY_SA_JSON"):
        raw=os.environ.get(n,"").strip()
        if not raw: continue
        try:
            try: sa=json.loads(raw)
            except Exception: sa=json.loads(base64.b64decode(raw))
            now=int(time.time())
            h=b64u(json.dumps({"alg":"RS256","typ":"JWT"}).encode())
            c=b64u(json.dumps({"iss":sa["client_email"],"scope":"https://www.googleapis.com/auth/androidpublisher","aud":"https://oauth2.googleapis.com/token","iat":now,"exp":now+3600}).encode())
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import padding
            pk=sa["private_key"].replace("\\n","\n")
            k=serialization.load_pem_private_key(pk.encode(),password=None)
            sig=k.sign(f"{h}.{c}".encode(),padding.PKCS1v15(),hashes.SHA256())
            body=urllib.parse.urlencode({"grant_type":"urn:ietf:params:oauth:grant-type:jwt-bearer","assertion":f"{h}.{c}.{b64u(sig)}"}).encode()
            with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token",data=body,method="POST"),timeout=60) as r:
                print("PLAY_SA_FROM",n); return json.loads(r.read())["access_token"]
        except urllib.error.HTTPError as e:
            errs.append((n,e.code,e.read().decode(errors="replace")[:300]))
        except Exception as e:
            errs.append((n,type(e).__name__,str(e)[:300]))
    raise SystemExit(f"SA token failed {errs}")
T=token(); B=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
def http(m,url,body=None):
    req=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,method=m,headers={"Authorization":f"Bearer {T}","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=180) as r:
            p=r.read().decode(); return r.status,json.loads(p or "{}")
    except urllib.error.HTTPError as e:
        p=e.read().decode(errors="replace")
        try: return e.code,json.loads(p)
        except Exception: return e.code,{"raw":p[:1200]}
def val(m): return float(m.get("units",0))+m.get("nanos",0)/1e9
def money(v,cur="USD"):
    u=int(v); n=int(round((v-u)*1e9)); return {"currencyCode":cur,"units":str(u),"nanos":n}
def fmt(m): return f"{m.get('currencyCode')} {val(m):.2f}"

def read_state(tag):
    st,ed=http("POST",f"{B}/edits",{}); assert st==200,ed; eid=ed["id"]
    try:
        st,det=http("GET",f"{B}/edits/{eid}/details"); print(tag,"DETAILS",st,json.dumps(det)[:600])
        st,ls=http("GET",f"{B}/edits/{eid}/listings"); assert st==200,ls
        listings=ls.get("listings",[])
        print(tag,"LISTINGS",len(listings))
        titles={}; shorts={}
        for l in listings:
            titles.setdefault(l.get("title"),[]).append(l["language"])
            shorts.setdefault(l.get("shortDescription"),[]).append(l["language"])
            print(tag,"LANG",l["language"],"title=",repr(l.get("title")),"shortlen",len(l.get("shortDescription") or ""),"fulllen",len(l.get("fullDescription") or ""))
        print(tag,"DISTINCT_TITLES",len(titles),[(t,len(v)) for t,v in titles.items()])
        print(tag,"DISTINCT_SHORTS",len(shorts),[len(v) for v in shorts.values()])
        for l in listings:
            if l["language"] in ("en-US","ar","tr-TR"):
                print(tag,"FULL",l["language"],repr(l.get("shortDescription")))
                print(tag,"FULLDESC",l["language"],repr((l.get("fullDescription") or "")[:2500]))
        st,tr=http("GET",f"{B}/edits/{eid}/tracks/production"); print(tag,"TRACK",st,json.dumps(tr)[:900])
        return listings,det
    finally:
        http("DELETE",f"{B}/edits/{eid}")

def read_products(tag):
    st,subs=http("GET",f"{B}/subscriptions?pageSize=50"); print(tag,"SUBS",st)
    out={}
    for s in subs.get("subscriptions",[]):
        pid=s["productId"]; out[pid]=s
        for bp in s.get("basePlans",[]):
            cfgs=(bp.get("regionalConfigs") or [])
            pick={c["regionCode"]:c.get("price") for c in cfgs if c["regionCode"] in ("US","TR","SA","EG","AE")}
            print(tag,"SUB",pid,bp.get("basePlanId"),bp.get("state"),"regions",len(cfgs),{k:fmt(v) for k,v in pick.items() if v})
    st,ots=http("GET",f"{B}/oneTimeProducts?pageSize=50"); print(tag,"ONETIME",st)
    for s in ots.get("oneTimeProducts",[]):
        pid=s["productId"]; out[pid]=s
        for po in s.get("purchaseOptions",[]):
            cfgs=po.get("regionalPricingAndAvailabilityConfigs",[])
            pick={c["regionCode"]:c.get("price") for c in cfgs if c["regionCode"] in ("US","TR","SA","EG","AE")}
            print(tag,"OTP",pid,po.get("purchaseOptionId"),po.get("state"),"regions",len(cfgs),{k:fmt(v) for k,v in pick.items() if v})
    return out

if MODE=="inspect":
    read_state("INSPECT"); read_products("INSPECT"); print("RESULT INSPECT OK"); sys.exit(0)
print("MODE",MODE,"not implemented yet"); sys.exit(2)
