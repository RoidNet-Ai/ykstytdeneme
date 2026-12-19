#!/usr/bin/env python3
"""Read-only Apple images audit for the 29 placements_missing apps (2026-12-19).
Guard: com.roidnet.* AND in .github/factory_apps.json. 429 hard stop."""
import base64, json, os, sys, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path
ASC_KEY_ID="XNCL6YSP92"; ASC_ISSUER="b2ce6a35-e81a-49bf-8d70-71266b8ae739"
BASE="https://api.appstoreconnect.apple.com"
EDITABLE={"PREPARE_FOR_SUBMISSION","DEVELOPER_REJECTED","REJECTED","METADATA_REJECTED","INVALID_BINARY","READY_FOR_REVIEW"}
SLUGS="""ai.math.solver.tutor.camera.exercise airesumebuilder.atscv asvabprep cdl currency.syria.usd dgsprep godoctory hemma.challenge hifzalquranalkareem ielts invoice kpssales mental.math.battle nclexrn nusuk.hajj.omra percentagediscount.calculator phonewallpaper pmpprep realestateprep satprep series7series63 toddlerspeech vape virtualsim.tempnumber.american wallpapers.letters.backgrounds wassel.delivery.order wassel.delivery.order.admin ykstytdeneme zakat""".split()
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
class ASC:
    def __init__(self): self.token=None; self.at=0; self.calls=0; self.statuses=Counter()
    def _token(self):
        if self.token and time.time()-self.at<600: return self.token
        key=os.environ.get("ASC_KEY_P8") or ""
        if not key: raise SystemExit("ASC_KEY_P8 absent")
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, utils
        pem=key if "BEGIN" in key else "-----BEGIN PRIVATE KEY-----\n"+key+"\n-----END PRIVATE KEY-----"
        priv=serialization.load_pem_private_key(pem.encode(),None); now=int(time.time())
        head=b64u(json.dumps({"alg":"ES256","kid":ASC_KEY_ID,"typ":"JWT"}).encode())
        pay=b64u(json.dumps({"iss":ASC_ISSUER,"iat":now,"exp":now+900,"aud":"appstoreconnect-v1"}).encode())
        der=priv.sign(f"{head}.{pay}".encode(),ec.ECDSA(hashes.SHA256()))
        r,s=utils.decode_dss_signature(der)
        self.token=f"{head}.{pay}.{b64u(r.to_bytes(32,'big')+s.to_bytes(32,'big'))}"; self.at=time.time(); return self.token
    def call(self,path):
        req=urllib.request.Request(BASE+path if not path.startswith("http") else path,headers={"Authorization":f"Bearer {self._token()}","Accept":"application/json"})
        self.calls+=1; time.sleep(0.12)
        try:
            with urllib.request.urlopen(req,timeout=60) as resp:
                self.statuses[resp.status]+=1; return resp.status,json.loads(resp.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            self.statuses[e.code]+=1
            if e.code==429: raise SystemExit("429 HARD STOP")
            try: return e.code,json.loads(e.read().decode() or "{}")
            except Exception: return e.code,{}
    def get_all(self,path,cap=600):
        items,inc,url=[],[],path
        while url and len(items)<cap:
            st,d=self.call(url)
            if st>=400: return st,items,inc
            items+=d.get("data") or []; inc+=d.get("included") or []
            url=(d.get("links") or {}).get("next")
        return 200,items,inc
def main():
    worked=dict(json.loads(Path(".github/factory_apps.json").read_text()).get("apps",[]))
    asc=ASC(); out=[]
    for slug in SLUGS:
        pkg=worked.get(slug)
        rec={"slug":slug,"package":pkg}
        if not pkg or not pkg.startswith("com.roidnet."):
            rec["error"]="not in worked guard"; out.append(rec); continue
        st,apps,_,=asc.get_all(f"/v1/apps?filter[bundleId]={pkg}&limit=5")
        if not apps: rec["exists"]=False; out.append(rec); continue
        app=apps[0]; aid=app["id"]; rec.update(exists=True,app_id=aid,name=(app.get("attributes") or {}).get("name"))
        st,vers,_,=asc.get_all(f"/v1/apps/{aid}/appStoreVersions?limit=5&filter[platform]=IOS&fields[appStoreVersions]=versionString,appStoreState,releaseType,createdDate")
        vs=[{"id":v["id"],"version":(v.get("attributes") or {}).get("versionString"),"state":(v.get("attributes") or {}).get("appStoreState"),"release_type":(v.get("attributes") or {}).get("releaseType")} for v in vers]
        rec["versions"]=vs
        target=next((v for v in vs if v["state"] in EDITABLE), vs[0] if vs else None)
        rec["target"]=target
        rec["locales"]={}
        if target:
            st,locs,inc=asc.get_all(f"/v1/appStoreVersions/{target['id']}/appStoreVersionLocalizations?limit=50&include=appScreenshotSets,appScreenshotSets.appScreenshots")
            sets={x["id"]:x for x in inc if x.get("type")=="appScreenshotSets"}
            shots={x["id"]:x for x in inc if x.get("type")=="appScreenshots"}
            for x in locs:
                loc=(x.get("attributes") or {}).get("locale")
                sids=[s["id"] for s in (((x.get("relationships") or {}).get("appScreenshotSets") or {}).get("data") or [])]
                setinfo=[]
                for sid in sids:
                    sx=sets.get(sid) or {}; sa=sx.get("attributes") or {}
                    shot_ids=[s["id"] for s in (((sx.get("relationships") or {}).get("appScreenshots") or {}).get("data") or [])]
                    states=Counter(); dims=Counter()
                    for shid in shot_ids:
                        sha=(shots.get(shid) or {}).get("attributes") or {}
                        states[(sha.get("assetDeliveryState") or {}).get("state")]+=1
                        dims[f"{sha.get('imageAsset',{}).get('width')}x{sha.get('imageAsset',{}).get('height')}" if sha.get("imageAsset") else "?"]+=1
                    setinfo.append({"display":sa.get("screenshotDisplayType"),"count":len(shot_ids),"states":dict(states),"dims":dict(dims)})
                st3,pls,_,=asc.get_all(f"/v1/appStoreVersionLocalizations/{x['id']}/placements?limit=50")
                rec["locales"][loc]={"screenshot_sets":setinfo,"placement_types":sorted({(p.get("attributes") or {}).get("placementType") for p in pls})}
        st,lib=asc.call(f"/v1/apps/{aid}/assetLibrary")
        rec["library"]={}
        if isinstance(lib,dict) and lib.get("data"):
            lid=lib["data"]["id"]
            st2,assets,_,=asc.get_all(f"/v1/appAssetLibraries/{lid}/images?limit=200")
            rec["library"]={"total":len(assets),
              "by_category":dict(Counter((a.get("attributes") or {}).get("category") for a in assets)),
              "creative_states":dict(Counter((a.get("attributes") or {}).get("state") for a in assets if (a.get("attributes") or {}).get("category")=="CREATIVE_ASSETS")),
              "creative_dims":dict(Counter(f"{(a.get('attributes') or {}).get('width')}x{(a.get('attributes') or {}).get('height')}" for a in assets if (a.get("attributes") or {}).get("category")=="CREATIVE_ASSETS"))}
        out.append(rec); print(slug, rec.get("target"), "locales", len(rec["locales"]), flush=True)
    Path("apple-images29-report.json").write_text(json.dumps({"calls":asc.calls,"statuses":dict(asc.statuses),"apps":out},ensure_ascii=False,indent=1))
    print("CALLS",asc.calls,dict(asc.statuses))
if __name__=="__main__": main()
