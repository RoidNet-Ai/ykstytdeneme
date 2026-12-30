#!/usr/bin/env python3
"""Match learnarabic Play lifetime prices to Apple (Muhammad 2026-12-30).
Play only. Never touches Apple/RevenueCat/subscriptions/listings."""
import base64, copy, json, os, sys, time, urllib.error, urllib.parse, urllib.request
PKG="com.roidnet.learnarabic"
TARGETS={PKG+".pro_lifetime":69.99, PKG+".pro_lifetime_discount":46.49}
BEFORE={PKG+".pro_lifetime":79.99, PKG+".pro_lifetime_discount":52.99}
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def token():
    raw=""
    for n in ("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON","FIREBASE_SA_JSON","PLAY_SA_JSON"):
        if os.environ.get(n,"").strip(): raw=os.environ[n].strip(); print("PLAY_SA_FROM",n); break
    sa=json.loads(raw); now=int(time.time())
    h=b64u(json.dumps({"alg":"RS256","typ":"JWT"}).encode())
    c=b64u(json.dumps({"iss":sa["client_email"],"scope":"https://www.googleapis.com/auth/androidpublisher","aud":"https://oauth2.googleapis.com/token","iat":now,"exp":now+3600}).encode())
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    k=serialization.load_pem_private_key(sa["private_key"].encode(),password=None)
    sig=k.sign(f"{h}.{c}".encode(),padding.PKCS1v15(),hashes.SHA256())
    body=urllib.parse.urlencode({"grant_type":"urn:ietf:params:oauth:grant-type:jwt-bearer","assertion":f"{h}.{c}.{b64u(sig)}"}).encode()
    with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token",data=body,method="POST"),timeout=60) as r:
        return json.loads(r.read())["access_token"]
T=token(); B=f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}"
def http(m,url,body=None):
    req=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,method=m,headers={"Authorization":f"Bearer {T}","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=180) as r:
            p=r.read().decode(); return r.status,json.loads(p or "{}")
    except urllib.error.HTTPError as e:
        p=e.read().decode(errors="replace")
        try: return e.code,json.loads(p)
        except Exception: return e.code,{"raw":p[:800]}
def usd(m): return float(m.get("units",0))+m.get("nanos",0)/1e9
def money(v):
    u=int(v); n=int(round((v-u)*1e9)); return {"currencyCode":"USD","units":str(u),"nanos":n}
def read(pid):
    st,d=http("GET",f"{B}/oneTimeProducts/{pid}"); print("READ",pid,st)
    assert st==200,d
    po=d["purchaseOptions"][0]; cfgs=po["regionalPricingAndAvailabilityConfigs"]
    us=next(c["price"] for c in cfgs if c["regionCode"]=="US")
    print("STATE",pid,po.get("purchaseOptionId"),po.get("state"),"US",usd(us),"regions",len(cfgs),"regionsVersion",(d.get("regionsVersion") or {}).get("version"))
    return d,usd(us),len(cfgs)
reqs=[]
for pid,target in TARGETS.items():
    d,before,n=read(pid)
    assert before in (BEFORE[pid],target,45.99),f"unexpected before {pid} {before}"
    if before==target:
        print("ALREADY",pid,target); continue
    st,conv=http("POST",f"{B}/pricing:convertRegionPrices",{"price":money(target)})
    print("CONVERT",pid,target,st,"regions",len(conv.get("convertedRegionPrices",{})))
    assert st==200,conv
    nd=copy.deepcopy(d); po=nd["purchaseOptions"][0]; po.pop("state",None)
    converted=conv.get("convertedRegionPrices",{})
    missing=[]
    for cfg in po["regionalPricingAndAvailabilityConfigs"]:
        c=converted.get(cfg["regionCode"])
        if cfg["regionCode"]=="US": cfg["price"]=money(target)
        elif c and c.get("price"): cfg["price"]=c["price"]
        else: missing.append(cfg["regionCode"])
    other=conv.get("convertedOtherRegionsPrice") or {}
    if other.get("usdPrice"): po["newRegionsConfig"]["usdPrice"]=other["usdPrice"]
    if other.get("eurPrice"): po["newRegionsConfig"]["eurPrice"]=other["eurPrice"]
    print("MISSING_REGIONS",pid,missing)
    reqs.append({"oneTimeProduct":nd,"updateMask":"purchaseOptions","regionsVersion":d["regionsVersion"],"allowMissing":False,"latencyTolerance":"PRODUCT_UPDATE_LATENCY_TOLERANCE_LATENCY_TOLERANT"})
if reqs:
    st,d=http("POST",f"{B}/oneTimeProducts:batchUpdate",{"requests":reqs})
    print("BATCH_UPDATE",st,json.dumps(d)[:1000]); assert st==200,d
for pid,target in TARGETS.items():
    d,after,n=read(pid)
    print("AFTER",pid,after,"target",target,"regions",n)
    assert abs(after-target)<0.001
print("RESULT OK Play lifetime prices match Apple 69.99/46.49")
