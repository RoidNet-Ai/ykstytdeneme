import os, time, json, requests, jwt
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GReq

# ---- Apple ASC: list ALL apps ----
tok = jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": int(time.time()),
                  "exp": int(time.time())+1200, "aud": "appstoreconnect-v1"},
                 os.environ["ASC_KEY_P8"], algorithm="ES256",
                 headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})
H = {"Authorization": f"Bearer {tok}"}
apps, url = [], "https://api.appstoreconnect.apple.com/v1/apps?limit=200&fields[apps]=name,bundleId,sku,primaryLocale"
while url:
    r = requests.get(url, headers=H, timeout=60); r.raise_for_status()
    d = r.json(); apps += d["data"]; url = d.get("links", {}).get("next")
print(f"ASC_TOTAL_APPS {len(apps)}")
for a in apps:
    at = a["attributes"]; hay = (at.get("name","")+" "+at.get("bundleId","")+" "+str(at.get("sku"))).lower()
    if any(k in hay for k in ["resume","atscv","ats.",".cv","cvbuilder","curriculum"]):
        print("ASC_MATCH", a["id"], at.get("name"), at.get("bundleId"), "sku=", at.get("sku"))
for aid in ["6741753198","6825751601"]:
    r = requests.get(f"https://api.appstoreconnect.apple.com/v1/apps/{aid}?fields[apps]=name,bundleId,sku", headers=H, timeout=60)
    print("ASC_ID", aid, r.status_code, json.dumps(r.json().get("data", r.json()), ensure_ascii=False)[:400])
    if r.status_code == 200:
        r2 = requests.get(f"https://api.appstoreconnect.apple.com/v1/apps/{aid}/appStoreVersions?limit=5&fields[appStoreVersions]=versionString,appStoreState,platform", headers=H, timeout=60)
        print("ASC_ID_VERSIONS", aid, [(v["attributes"].get("versionString"), v["attributes"].get("appStoreState")) for v in r2.json().get("data",[])])

# ---- Google Play: probe candidate packages ----
sa = json.loads(os.environ["GOOGLE_PLAY_SERVICE_ACCOUNT_JSON"])
creds = service_account.Credentials.from_service_account_info(
    sa, scopes=["https://www.googleapis.com/auth/androidpublisher"])
creds.refresh(GReq())
PH = {"Authorization": f"Bearer {creds.token}"}
print("PLAY_SA", sa.get("client_email"))
r = requests.get("https://androidpublisher.googleapis.com/androidpublisher/v3/applications", headers=PH, timeout=60)
print("PLAY_LIST_ATTEMPT", r.status_code, r.text[:300])
cands = """com.roidnet.airesumebuilder.atscv com.roidnet.airesumebuilder com.roidnet.airesume
com.roidnet.airesumebuilderatscv com.roidnet.resume com.roidnet.resumebuilder com.roidnet.cvbuilder
com.roidnet.atscv com.roidnet.atsresume com.roidnet.ai.resume com.roidnet.resume.ai
com.roidnet.resumemaker com.roidnet.cvmaker com.roidnet.ai.cv com.roidnet.cv
com.roidnet.airesumebuilder.ats com.roidnet.resume.ats com.roidnet.ats.cv
com.roidnet.smartcv com.roidnet.professionalcv com.roidnet.cv.resume""".split()
for pkg in cands:
    r = requests.post(f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}/edits",
                      headers=PH, json={}, timeout=60)
    if r.status_code == 200:
        eid = r.json()["id"]
        rl = requests.get(f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}/edits/{eid}/listings",
                          headers=PH, timeout=60)
        titles = [(l.get("language"), l.get("title")) for l in rl.json().get("listings",[])] if rl.status_code==200 else rl.text[:200]
        rt = requests.get(f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}/edits/{eid}/tracks",
                          headers=PH, timeout=60)
        tracks = [(t.get("track"), [rel.get("status") for rel in t.get("releases",[])]) for t in rt.json().get("tracks",[])] if rt.status_code==200 else rt.text[:200]
        print("PLAY_FOUND", pkg, "listings=", titles, "tracks=", tracks)
        requests.delete(f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}/edits/{eid}",
                        headers=PH, timeout=60)
    else:
        print("PLAY_PROBE", pkg, r.status_code)
print("SEARCH_DONE")
